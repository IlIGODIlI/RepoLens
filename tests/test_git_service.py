import pytest
import subprocess
from pathlib import Path
from repolens.git.git_service import GitService
from repolens.git.git_manager import GitManager


def test_git_service_staging_and_commit(tmp_path: Path):
    gm = GitManager(tmp_path)
    gm.initialize_git()

    service = GitService(tmp_path)
    status = service.get_detailed_status()
    assert status["branch"] in ["main", "master"]
    assert status["is_clean"] is True

    # Create file
    f1 = tmp_path / "app.py"
    f1.write_text("print('hello world')\n", encoding="utf-8")

    status_mod = service.get_detailed_status()
    assert status_mod["is_clean"] is False
    assert "app.py" in status_mod["untracked_files"]

    # Stage file
    service.stage_files(["app.py"])
    status_staged = service.get_detailed_status()
    staged_paths = [s["file_path"] for s in status_staged["staged_files"]]
    assert "app.py" in staged_paths

    # Get Diff
    diff_text = service.get_file_diff("app.py", staged=True)
    assert "hello world" in diff_text

    # Commit changes
    success, msg = service.commit("feat: initial application setup")
    assert success is True

    status_after = service.get_detailed_status()
    assert len(status_after["staged_files"]) == 0


def test_git_service_commit_push_pull_workflow(tmp_path: Path):
    # 1. Create bare remote repo
    remote_path = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote_path)], check=True)

    # 2. Local repo 1
    repo1_path = tmp_path / "repo1"
    repo1_path.mkdir()
    gm1 = GitManager(repo1_path)
    gm1.initialize_git()

    # Add origin remote
    subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo1_path, check=True)

    # Make initial commit in repo1
    f1 = repo1_path / "main.py"
    f1.write_text("def main(): pass\n", encoding="utf-8")
    
    service1 = GitService(repo1_path)
    service1.stage_all()
    c_ok, c_msg = service1.commit("Initial commit")
    assert c_ok is True

    # Push commit from repo1 to remote using active branch
    p_ok, p_out = service1.push(remote="origin")
    assert p_ok is True

    # 3. Local repo 2 (Clone from bare remote)
    repo2_path = tmp_path / "repo2"
    subprocess.run(["git", "clone", str(remote_path), str(repo2_path)], check=True)

    # Configure author in repo2 for testing environment
    subprocess.run(["git", "config", "user.name", "RepoLens Tester"], cwd=repo2_path, check=True)
    subprocess.run(["git", "config", "user.email", "test@repolens.ai"], cwd=repo2_path, check=True)

    f2 = repo2_path / "feature.py"
    f2.write_text("def feature(): return True\n", encoding="utf-8")

    service2 = GitService(repo2_path)
    service2.stage_all()
    c2_ok, _ = service2.commit("Add feature in repo2")
    assert c2_ok is True

    p2_ok, _ = service2.push(remote="origin")
    assert p2_ok is True

    # 4. Pull changes back into repo1 using GitService
    pull_ok, pull_out = service1.pull(remote="origin")
    assert pull_ok is True

    # Verify pull brought feature.py into repo1
    assert (repo1_path / "feature.py").exists()
