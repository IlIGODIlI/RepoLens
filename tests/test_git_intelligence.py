import pytest
from pathlib import Path
from repolens.git.git_intelligence import GitIntelligence
from repolens.core.repository import RepositoryManager
from repolens.graph.graph_engine import RepositoryGraphEngine


def test_git_intelligence_and_cache(tmp_path: Path):
    manager = RepositoryManager(str(tmp_path))
    
    # Initialize Git
    manager.execute_git_init()

    # Create initial commit
    f1 = tmp_path / "main.py"
    f1.write_text("def init_app():\n    pass\n", encoding="utf-8")
    
    manager.git_manager._run_git_cmd(["add", "main.py"])
    manager.git_manager._run_git_cmd(["commit", "-m", "Initial commit"])

    git_intel = GitIntelligence(tmp_path, manager.graph_engine)
    history = git_intel.get_commit_history()

    assert len(history) >= 1
    latest_sha = history[0]["sha"]
    assert history[0]["message"] == "Initial commit"

    details = git_intel.get_commit_details(latest_sha)
    file_paths = [f["file_path"] for f in details["changed_files"]]
    assert "main.py" in file_paths

    # Test SQLite commit analysis cache
    test_analysis = {"commit_sha": latest_sha, "explanation": "Initial commit analysis"}
    manager.db.save_commit_analysis(latest_sha, test_analysis, "2026-08-14T22:00:00")
    
    cached = manager.db.get_commit_analysis(latest_sha)
    assert cached is not None
    assert cached["explanation"] == "Initial commit analysis"
