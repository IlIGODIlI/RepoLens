import subprocess
import os
from pathlib import Path
from typing import Dict, List, Set, Any, Optional

from repolens.llm.gemini_provider import GeminiProvider


class GitService:
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path.resolve()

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

    def get_detailed_status(self) -> Dict[str, Any]:
        """Collects complete working tree status, branch, upstream, ahead/behind counts."""
        branch = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"]) or "main"
        
        # Upstream & ahead/behind counts
        upstream = self._run_git(["rev-parse", "--abbrev-ref", "@{u}"])
        ahead = 0
        behind = 0

        if upstream:
            counts_str = self._run_git(["rev-list", "--left-right", "--count", f"{branch}...{upstream}"])
            if counts_str:
                parts = counts_str.split()
                if len(parts) == 2:
                    ahead, behind = int(parts[0]), int(parts[1])

        # Porcelain status for file-level status tracking
        status_raw = self._run_git(["status", "--porcelain=v1"])
        
        staged_files: List[Dict[str, str]] = []
        unstaged_files: List[Dict[str, str]] = []
        untracked_files: List[str] = []
        conflicted_files: List[str] = []

        if status_raw:
            for line in status_raw.splitlines():
                if len(line) >= 4:
                    x, y = line[0], line[1]
                    f_path = line[3:].strip()
                    if "->" in f_path:
                        f_path = f_path.split("->")[-1].strip()

                    # Merge conflicts
                    if (x, y) in [("U", "U"), ("A", "A"), ("D", "D"), ("A", "U"), ("U", "A")]:
                        conflicted_files.append(f_path)
                    else:
                        # Staged status (X column)
                        if x in ["M", "A", "D", "R"]:
                            status_lbl = "MODIFIED"
                            if x == "A": status_lbl = "ADDED"
                            elif x == "D": status_lbl = "DELETED"
                            elif x == "R": status_lbl = "RENAMED"
                            staged_files.append({"file_path": f_path, "status": status_lbl})

                        # Unstaged status (Y column)
                        if y in ["M", "D"]:
                            status_lbl = "MODIFIED" if y == "M" else "DELETED"
                            unstaged_files.append({"file_path": f_path, "status": status_lbl})

                        # Untracked files (??)
                        if x == "?" and y == "?":
                            untracked_files.append(f_path)

        is_clean = (len(staged_files) == 0 and len(unstaged_files) == 0 and len(untracked_files) == 0 and len(conflicted_files) == 0)

        return {
            "branch": branch,
            "upstream": upstream or "None",
            "ahead": ahead,
            "behind": behind,
            "is_clean": is_clean,
            "staged_files": staged_files,
            "unstaged_files": unstaged_files,
            "untracked_files": untracked_files,
            "conflicted_files": conflicted_files,
        }

    def get_file_diff(self, file_path: str, staged: bool = False) -> str:
        """Get line-level diff for a specific file."""
        args = ["diff"]
        if staged:
            args.append("--staged")
        args.append("--")
        args.append(file_path)
        diff_out = self._run_git(args)
        if not diff_out and not staged:
            # If untracked or empty diff, try show file content
            abs_p = self.repo_path / file_path
            if abs_p.exists() and abs_p.is_file():
                try:
                    with open(abs_p, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()[:100]
                    return f"--- /dev/null\n+++ b/{file_path}\n" + "".join([f"+{line}" for line in lines])
                except Exception:
                    pass
        return diff_out or "(No diff available)"

    def stage_files(self, file_paths: List[str]) -> bool:
        """Stage specified files (`git add`)."""
        if not file_paths:
            return True
        return self._run_git(["add", "--"] + file_paths) is not None

    def unstage_files(self, file_paths: List[str]) -> bool:
        """Unstage specified files (`git restore --staged`)."""
        if not file_paths:
            return True
        return self._run_git(["restore", "--staged", "--"] + file_paths) is not None

    def stage_all(self) -> bool:
        """Stage all changes (`git add -A`)."""
        return self._run_git(["add", "-A"]) is not None

    def unstage_all(self) -> bool:
        """Unstage all changes (`git reset`)."""
        return self._run_git(["reset"]) is not None

    def commit(self, message: str) -> tuple[bool, str]:
        """Execute commit (`git commit -m`)."""
        if not message.strip():
            return False, "Commit message cannot be empty."
        try:
            res = subprocess.run(
                ["git", "commit", "-m", message.strip()],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if res.returncode == 0:
                return True, res.stdout.strip()
            return False, res.stderr.strip() or res.stdout.strip()
        except Exception as e:
            return False, str(e)

    def push(self, remote: str = "origin", branch: Optional[str] = None) -> tuple[bool, str]:
        """Push commits to remote (`git push`)."""
        cur_branch = branch or self._run_git(["rev-parse", "--abbrev-ref", "HEAD"]) or "main"
        try:
            # First try normal push
            res = subprocess.run(
                ["git", "push", remote, cur_branch],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if res.returncode == 0:
                return True, res.stdout.strip() or "Push completed successfully."

            # If initial push failed (e.g. no upstream branch set), retry with -u
            res_u = subprocess.run(
                ["git", "push", "-u", remote, cur_branch],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if res_u.returncode == 0:
                return True, res_u.stdout.strip() or "Push completed successfully."

            return False, res.stderr.strip() or res.stdout.strip() or res_u.stderr.strip()
        except Exception as e:
            return False, str(e)

    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> tuple[bool, str]:
        """Pull changes from remote (`git pull`)."""
        cur_branch = branch or self._run_git(["rev-parse", "--abbrev-ref", "HEAD"]) or "main"
        try:
            res = subprocess.run(
                ["git", "pull", remote, cur_branch],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            if res.returncode == 0:
                return True, res.stdout.strip() or "Pull completed successfully."
            return False, res.stderr.strip() or res.stdout.strip()
        except Exception as e:
            return False, str(e)

    def fetch(self, remote: str = "origin") -> bool:
        """Fetch remote refs (`git fetch`)."""
        return self._run_git(["fetch", remote]) is not None

    def generate_ai_commit_message(self, staged_files: List[str]) -> str:
        """Generate AI suggested commit message using Gemini reasoning over staged diffs."""
        llm = GeminiProvider()
        if not llm.is_connected():
            return "⚠️ Gemini isn't connected. Please connect Gemini in Settings to generate AI commit messages."

        diffs = []
        for f in staged_files[:5]:
            d = self.get_file_diff(f, staged=True)
            diffs.append(f"--- File: {f} ---\n{d[:500]}")

        combined_diff = "\n\n".join(diffs)
        prompt = (
            f"Generate a concise, professional 1-line Git commit message (following Conventional Commits format, e.g. 'feat: add auth middleware' or 'fix: resolve database connection leak') "
            f"for the following staged changes:\n\n{combined_diff}"
        )

        suggestion = llm.generate_response(prompt)
        return suggestion.strip().strip('"').strip("'")
