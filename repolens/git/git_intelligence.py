import subprocess
import os
from pathlib import Path
from typing import Dict, List, Set, Any, Optional
from datetime import datetime

from repolens.analyzers.analyzer_registry import analyzer_registry
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.nodes import NodeType


class GitIntelligence:
    def __init__(self, repo_path: Path, graph_engine: RepositoryGraphEngine):
        self.repo_path = repo_path.resolve()
        self.graph = graph_engine

    def _run_git(self, args: List[str]) -> Optional[str]:
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if res.returncode == 0:
                return res.stdout.strip()
            return None
        except Exception:
            return None

    def get_commit_history(self, max_count: int = 50) -> List[Dict[str, Any]]:
        """Retrieves chronological commit log metadata."""
        raw = self._run_git(["log", f"-n{max_count}", "--pretty=format:%H|%h|%an|%ae|%at|%s"])
        if not raw:
            return []

        commits = []
        for line in raw.splitlines():
            parts = line.split("|", 5)
            if len(parts) == 6:
                full_sha, short_sha, author, email, timestamp, subject = parts
                dt = datetime.fromtimestamp(int(timestamp)).strftime("%b %d, %Y %H:%M") if timestamp.isdigit() else ""
                commits.append({
                    "sha": full_sha,
                    "short_sha": short_sha,
                    "author": author,
                    "email": email,
                    "date": dt,
                    "message": subject,
                })
        return commits

    def get_commit_details(self, commit_sha: str) -> Dict[str, Any]:
        """Collects level-1 Git facts: stats, status, raw diff."""
        stat_raw = self._run_git(["show", "--stat", "--oneline", commit_sha])
        name_status_raw = self._run_git(["diff-tree", "--root", "--no-commit-id", "--name-status", "-r", commit_sha])
        diff_raw = self._run_git(["show", commit_sha])

        changed_files = []
        if name_status_raw:
            for line in name_status_raw.splitlines():
                parts = line.strip().split("\t")
                if len(parts) >= 2:
                    status_code, f_path = parts[0], parts[1]
                    status_lbl = "MODIFIED"
                    if "A" in status_code: status_lbl = "ADDED"
                    elif "D" in status_code: status_lbl = "DELETED"
                    elif "R" in status_code: status_lbl = "RENAMED"

                    changed_files.append({
                        "file_path": f_path,
                        "status": status_lbl,
                    })

        # Calculate total insertions/deletions from stat
        insertions = 0
        deletions = 0
        if stat_raw:
            lines = stat_raw.splitlines()
            if lines and "changed" in lines[-1]:
                stat_summary = lines[-1]
                parts = [p.strip() for p in stat_summary.split(",")]
                for p in parts:
                    if "insertion" in p:
                        insertions = int(p.split()[0])
                    elif "deletion" in p:
                        deletions = int(p.split()[0])

        return {
            "sha": commit_sha,
            "changed_files": changed_files,
            "insertions": insertions,
            "deletions": deletions,
            "diff_text": diff_raw or "",
        }

    def extract_symbol_diffs(self, commit_sha: str, changed_files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Level-2 Facts: Compares AST symbols before and after commit to extract:
        +Added, ~Modified, -Removed functions, methods, and classes.
        """
        symbol_changes = {
            "added_symbols": [],
            "modified_symbols": [],
            "removed_symbols": [],
        }

        for file_info in changed_files:
            rel_path = file_info["file_path"]
            f_path = self.repo_path / rel_path

            # Retrieve content at commit (after) and parent (before)
            content_after = self._run_git(["show", f"{commit_sha}:{rel_path}"]) or ""
            content_before = self._run_git(["show", f"{commit_sha}~1:{rel_path}"]) or ""

            result_after = analyzer_registry.analyze_file(f_path, content_after, rel_path)
            result_before = analyzer_registry.analyze_file(f_path, content_before, rel_path)

            # Map symbols (functions & classes)
            funcs_after = {fn.name: fn for fn in result_after.functions}
            funcs_before = {fn.name: fn for fn in result_before.functions}

            cls_after = {c.name: c for c in result_after.classes}
            cls_before = {c.name: c for c in result_before.classes}

            # Function diffs
            for name in funcs_after:
                if name not in funcs_before:
                    symbol_changes["added_symbols"].append({
                        "kind": "Function",
                        "name": name,
                        "file_path": rel_path,
                        "args": funcs_after[name].args,
                    })
                else:
                    if funcs_after[name].args != funcs_before[name].args:
                        symbol_changes["modified_symbols"].append({
                            "kind": "Function",
                            "name": name,
                            "file_path": rel_path,
                            "args": funcs_after[name].args,
                        })

            for name in funcs_before:
                if name not in funcs_after:
                    symbol_changes["removed_symbols"].append({
                        "kind": "Function",
                        "name": name,
                        "file_path": rel_path,
                    })

            # Class diffs
            for name in cls_after:
                if name not in cls_before:
                    symbol_changes["added_symbols"].append({
                        "kind": "Class",
                        "name": name,
                        "file_path": rel_path,
                        "bases": cls_after[name].bases,
                    })
                else:
                    symbol_changes["modified_symbols"].append({
                        "kind": "Class",
                        "name": name,
                        "file_path": rel_path,
                    })

            for name in cls_before:
                if name not in cls_after:
                    symbol_changes["removed_symbols"].append({
                        "kind": "Class",
                        "name": name,
                        "file_path": rel_path,
                    })

        return symbol_changes

    def get_graph_dependency_impact(self, changed_files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Level-2 Facts: Queries RepositoryGraphEngine to trace direct and indirect downstream dependents.
        """
        directly_affected: Set[str] = set()
        indirectly_affected: Set[str] = set()

        for file_info in changed_files:
            rel_path = file_info["file_path"]
            file_id = f"file:{rel_path}"
            directly_affected.add(rel_path)

            if self.graph.graph.has_node(file_id):
                nb = self.graph.get_neighborhood(file_id, depth=2)
                for node_dict in nb["nodes"]:
                    prop_path = node_dict.get("properties", {}).get("file_path") or node_dict.get("properties", {}).get("path")
                    if prop_path and prop_path != rel_path:
                        indirectly_affected.add(prop_path)

        return {
            "directly_affected_files": list(directly_affected),
            "indirectly_affected_files": list(indirectly_affected),
            "total_impacted_count": len(directly_affected) + len(indirectly_affected),
        }
