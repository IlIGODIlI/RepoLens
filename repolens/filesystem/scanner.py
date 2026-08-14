import os
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Any, Optional
from repolens.config import config


class DirectoryNode:
    def __init__(self, name: str, path: str, is_dir: bool):
        self.name = name
        self.path = path
        self.is_dir = is_dir
        self.children: List['DirectoryNode'] = []
        self.file_hash: Optional[str] = None
        self.size_bytes: int = 0

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "name": self.name,
            "path": self.path,
            "is_dir": self.is_dir,
            "size_bytes": self.size_bytes,
        }
        if self.file_hash:
            res["file_hash"] = self.file_hash
        if self.is_dir:
            res["children"] = [child.to_dict() for child in self.children]
        return res


class FilesystemScanner:
    def __init__(
        self,
        custom_ignore_dirs: Optional[Set[str]] = None,
        custom_ignore_exts: Optional[Set[str]] = None,
    ):
        self.ignore_dirs = custom_ignore_dirs if custom_ignore_dirs is not None else config.DEFAULT_IGNORE_DIRS
        self.ignore_exts = custom_ignore_exts if custom_ignore_exts is not None else config.DEFAULT_IGNORE_EXTENSIONS

    def should_ignore_dir(self, dir_name: str) -> bool:
        return dir_name in self.ignore_dirs or dir_name.startswith(".")

    def should_ignore_file(self, file_path: Path) -> bool:
        if file_path.suffix.lower() in self.ignore_exts:
            return True
        if file_path.name.startswith("."):
            return True
        return False

    @staticmethod
    def calculate_file_hash(file_path: Path) -> str:
        """Calculate SHA-256 hash of a file."""
        hasher = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return ""

    def scan_repository(self, root_path: Path) -> tuple[DirectoryNode, Dict[str, str], List[Path]]:
        """
        Scans directory recursively.
        Returns:
            - root DirectoryNode tree
            - file_hashes map: {rel_path_str: sha256_hash}
            - tracked_file_paths: List[Path] of all valid ingested files
        """
        root_path = root_path.resolve()
        file_hashes: Dict[str, str] = {}
        tracked_files: List[Path] = []

        def build_tree(current_path: Path) -> DirectoryNode:
            rel_path = os.path.relpath(current_path, root_path)
            node = DirectoryNode(
                name=current_path.name or str(root_path),
                path=rel_path if rel_path != "." else "",
                is_dir=True,
            )

            try:
                entries = list(current_path.iterdir())
            except PermissionError:
                return node

            # Sort entries: directories first, then files
            dirs = []
            files = []
            for entry in entries:
                if entry.is_dir():
                    if not self.should_ignore_dir(entry.name):
                        dirs.append(entry)
                elif entry.is_file():
                    if not self.should_ignore_file(entry):
                        files.append(entry)

            dirs.sort(key=lambda d: d.name.lower())
            files.sort(key=lambda f: f.name.lower())

            for d in dirs:
                child_node = build_tree(d)
                node.children.append(child_node)

            for f in files:
                rel_f_path = os.path.relpath(f, root_path).replace("\\", "/")
                file_hash = self.calculate_file_hash(f)
                file_hashes[rel_f_path] = file_hash
                tracked_files.append(f)

                f_node = DirectoryNode(
                    name=f.name,
                    path=rel_f_path,
                    is_dir=False,
                )
                f_node.file_hash = file_hash
                try:
                    f_node.size_bytes = f.stat().st_size
                except Exception:
                    f_node.size_bytes = 0
                node.children.append(f_node)

            return node

        tree_root = build_tree(root_path)
        return tree_root, file_hashes, tracked_files
