import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

from repolens.filesystem.scanner import FilesystemScanner, DirectoryNode
from repolens.git.git_manager import GitManager
from repolens.analyzers.analyzer_registry import analyzer_registry
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.sync import GraphSyncEngine
from repolens.storage.db import StorageDB


class RepositoryManager:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path).resolve()
        self.repo_id = self.repo_path.name or "root"
        
        self.scanner = FilesystemScanner()
        self.git_manager = GitManager(self.repo_path)
        self.graph_engine = RepositoryGraphEngine()
        self.sync_engine = GraphSyncEngine(self.graph_engine)
        
        # SQLite database located inside repo directory as `.repolens.db`
        db_file = self.repo_path / ".repolens.db"
        self.db = StorageDB(db_file)
        
        self.tree_root: Optional[DirectoryNode] = None

    def initialize_git_if_needed(self) -> tuple[bool, str]:
        """Check if Git repo exists. If not, return request confirmation status."""
        if self.git_manager.has_git():
            return True, "Git repository detected."
        return False, "This directory is not currently a Git repository."

    def execute_git_init(self) -> bool:
        return self.git_manager.initialize_git()

    def scan_and_ingest(self) -> Dict[str, Any]:
        """
        Executes complete repository discovery, AST extraction, graph construction, and persistence.
        """
        # 1. Scan filesystem
        self.tree_root, current_file_hashes, tracked_file_paths = self.scanner.scan_repository(self.repo_path)
        
        # 2. Build initial filesystem graph nodes
        self.graph_engine.clear()
        self.sync_engine.build_initial_filesystem_graph(self.tree_root, self.repo_id)

        # 3. Analyze supported source files
        analyzed_count = 0
        failed: List[Dict[str, str]] = []
        for f_path in tracked_file_paths:
            rel_path = os.path.relpath(f_path, self.repo_path).replace("\\", "/")
            try:
                with open(f_path, "r", encoding="utf-8", errors="ignore") as f:
                    code_content = f.read()
                
                result = analyzer_registry.analyze_file(f_path, code_content, rel_path)
                self.sync_engine.process_analysis_result(result)
                
                # Persist file state
                file_hash = current_file_hashes.get(rel_path, "")
                f_size = f_path.stat().st_size if f_path.exists() else 0
                self.db.save_file_state(rel_path, file_hash, f_size, datetime.now().isoformat())
                analyzed_count += 1
            except (OSError, ValueError, RecursionError) as exc:
                failed.append({"file": rel_path, "error": str(exc)})

        # Cross-file edges need every file's symbols, so link after the loop
        link_stats = self.sync_engine.relink()

        # 4. Save metadata & persistent graph
        git_info = self.git_manager.get_repository_info()
        self.db.save_meta(
            repo_id=self.repo_id,
            root_path=str(self.repo_path),
            branch=git_info.get("current_branch") or "main",
            commit=git_info.get("current_commit") or "none",
            last_scanned=datetime.now().isoformat(),
        )
        self.db.save_graph(self.graph_engine.get_all_nodes(), self.graph_engine.get_all_edges())

        return {
            "repo_id": self.repo_id,
            "root_path": str(self.repo_path),
            "files_scanned": len(tracked_file_paths),
            "files_analyzed": analyzed_count,
            "files_failed": failed,
            "links": link_stats,
            "git": git_info,
            "graph_summary": self.graph_engine.get_summary(),
        }

    def sync_incremental_changes(self) -> Dict[str, Any]:
        """
        Detects file modifications, creations, and deletions using SHA-256 hashes.
        Updates only the affected graph nodes/edges and persists state.
        """
        stored_hashes = self.db.get_file_hashes()
        if not self.graph_engine.graph.number_of_nodes() and stored_hashes:
            # A fresh process starts empty. Without this, the save below would
            # replace the stored graph with only the files that just changed.
            self._restore_graph()
        _, current_file_hashes, tracked_file_paths = self.scanner.scan_repository(self.repo_path)

        created_files = []
        modified_files = []
        deleted_files = []

        # Find created and modified files
        for rel_path, curr_hash in current_file_hashes.items():
            if rel_path not in stored_hashes:
                created_files.append(rel_path)
            elif stored_hashes[rel_path] != curr_hash:
                modified_files.append(rel_path)

        # Find deleted files
        for rel_path in stored_hashes.keys():
            if rel_path not in current_file_hashes:
                deleted_files.append(rel_path)

        # Apply incremental graph updates
        for rel_path in deleted_files:
            self.sync_engine.handle_file_deleted(rel_path)
            self.db.delete_file_state(rel_path)

        for rel_path in created_files + modified_files:
            abs_path = self.repo_path / rel_path
            if abs_path.exists():
                try:
                    with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                        code_content = f.read()
                    result = analyzer_registry.analyze_file(abs_path, code_content, rel_path)
                    
                    if rel_path in created_files:
                        self.sync_engine.handle_file_created(rel_path, result)
                    else:
                        self.sync_engine.handle_file_modified(rel_path, result)

                    curr_hash = current_file_hashes[rel_path]
                    f_size = abs_path.stat().st_size
                    self.db.save_file_state(rel_path, curr_hash, f_size, datetime.now().isoformat())
                except (OSError, ValueError, RecursionError):
                    continue

        if created_files or modified_files or deleted_files:
            self.sync_engine.relink()

        # Save updated graph to DB
        self.db.save_graph(self.graph_engine.get_all_nodes(), self.graph_engine.get_all_edges())

        return {
            "created": created_files,
            "modified": modified_files,
            "deleted": deleted_files,
            "total_changes": len(created_files) + len(modified_files) + len(deleted_files),
            "graph_summary": self.graph_engine.get_summary(),
        }

    def _restore_graph(self):
        nodes, edges = self.db.load_graph()
        for node in nodes:
            self.graph_engine.add_node(node)
        for edge in edges:
            self.graph_engine.add_edge(edge)

    def get_status(self) -> Dict[str, Any]:
        git_info = self.git_manager.get_repository_info()
        return {
            "repo_id": self.repo_id,
            "root_path": str(self.repo_path),
            "git": git_info,
            "graph_summary": self.graph_engine.get_summary(),
        }
