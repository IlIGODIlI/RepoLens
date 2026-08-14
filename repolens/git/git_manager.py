import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any


class GitManager:
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path.resolve()

    def has_git(self) -> bool:
        """Check whether the repository contains a .git directory or is a git repo."""
        git_dir = self.repo_path / ".git"
        if git_dir.exists():
            return True
        try:
            res = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            return res.returncode == 0
        except Exception:
            return False

    def initialize_git(self) -> bool:
        """Initialize a new git repository (`git init`)."""
        try:
            res = subprocess.run(
                ["git", "init"],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True,
            )
            return res.returncode == 0
        except Exception:
            return False

    def _run_git_cmd(self, args: List[str]) -> Optional[str]:
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            if res.returncode == 0:
                return res.stdout.strip()
            return None
        except Exception:
            return None

    def get_repository_info(self) -> Dict[str, Any]:
        """Collect Git metadata (branch, commit, status, tracked/modified files)."""
        if not self.has_git():
            return {
                "is_git_repo": False,
                "current_branch": None,
                "current_commit": None,
                "remotes": [],
                "modified_files": [],
                "untracked_files": [],
                "git_status_clean": True,
            }

        branch = self._run_git_cmd(["rev-parse", "--abbrev-ref", "HEAD"])
        commit = self._run_git_cmd(["rev-parse", "HEAD"])
        remotes_raw = self._run_git_cmd(["remote", "-v"])
        remotes = list(set([line.split()[0] for line in remotes_raw.splitlines()])) if remotes_raw else []

        status_raw = self._run_git_cmd(["status", "--porcelain"])
        modified_files = []
        untracked_files = []

        if status_raw:
            for line in status_raw.splitlines():
                if len(line) >= 4:
                    code = line[:2]
                    file_path = line[3:].strip()
                    if "??" in code:
                        untracked_files.append(file_path)
                    else:
                        modified_files.append(file_path)

        return {
            "is_git_repo": True,
            "current_branch": branch or "main",
            "current_commit": commit or "initial",
            "remotes": remotes,
            "modified_files": modified_files,
            "untracked_files": untracked_files,
            "git_status_clean": len(modified_files) == 0 and len(untracked_files) == 0,
        }
