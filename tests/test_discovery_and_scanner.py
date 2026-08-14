import os
import pytest
from pathlib import Path
from repolens.filesystem.scanner import FilesystemScanner
from repolens.git.git_manager import GitManager


def test_scanner_hashing_and_ignore(tmp_path: Path):
    # Setup test folder structure
    (tmp_path / ".git").mkdir()
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "src").mkdir()

    f1 = tmp_path / "src" / "main.py"
    f1.write_text("print('hello')", encoding="utf-8")

    f_ignore = tmp_path / "node_modules" / "package.js"
    f_ignore.write_text("module.exports = {}", encoding="utf-8")

    scanner = FilesystemScanner()
    tree, hashes, tracked = scanner.scan_repository(tmp_path)

    # Node modules should be ignored
    rel_paths = [os.path.relpath(p, tmp_path).replace("\\", "/") for p in tracked]
    assert "src/main.py" in rel_paths
    assert "node_modules/package.js" not in rel_paths
    assert "src/main.py" in hashes
    assert len(hashes["src/main.py"]) == 64  # SHA-256 length


def test_git_manager_detection(tmp_path: Path):
    gm = GitManager(tmp_path)
    assert gm.has_git() is False

    success = gm.initialize_git()
    assert success is True
    assert gm.has_git() is True
