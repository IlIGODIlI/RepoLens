"""Regression tests for symbol scope, cross-file edges and incremental sync."""
from pathlib import Path

import pytest

from repolens.analyzers.python_analyzer import PythonAnalyzer
from repolens.context.retriever import ContextRetriever
from repolens.core.repository import RepositoryManager


def write(root: Path, files: dict):
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def edges(manager, kind):
    return {(e.source, e.target) for e in manager.graph_engine.get_all_edges() if e.type.value == kind}


def snapshot(manager):
    return {(e.source, e.type.value, e.target) for e in manager.graph_engine.get_all_edges()}


@pytest.fixture
def project(tmp_path):
    write(tmp_path, {
        "src/app/__init__.py": "",
        "src/app/store.py": "class Store:\n    def save(self):\n        self.flush()\n    def flush(self):\n        pass\n\ndef connect():\n    return Store()\n",
        "src/app/main.py": "from app.store import connect\nfrom . import store as st\n\ndef run(client):\n    connect()\n    st.connect()\n    client.save()\n",
        "web/a.js": "import { b } from './b';\n",
        "web/b.js": "export const b = () => {};\n",
    })
    manager = RepositoryManager(str(tmp_path))
    manager.scan_and_ingest()
    return tmp_path, manager


def test_function_sharing_a_method_name_is_kept():
    code = "class A:\n    def save(self): pass\n\ndef save(): pass\n"
    result = PythonAnalyzer().analyze(Path("a.py"), code, "a.py")
    assert [f.name for f in result.functions] == ["save"]
    assert [m.name for m in result.classes[0].methods] == ["save"]


def test_imports_become_file_dependencies(project):
    _, manager = project
    found = edges(manager, "DEPENDS_ON")
    assert ("file:src/app/main.py", "file:src/app/store.py") in found
    assert ("file:web/a.js", "file:web/b.js") in found


def test_calls_are_resolved(project):
    _, manager = project
    calls = edges(manager, "CALLS")
    assert ("func:src/app/main.py:run", "func:src/app/store.py:connect") in calls
    assert ("method:src/app/store.py:Store:save", "method:src/app/store.py:Store:flush") in calls


def test_unknown_receiver_is_not_guessed(project):
    _, manager = project
    assert ("func:src/app/main.py:run", "method:src/app/store.py:Store:save") not in edges(manager, "CALLS")


def test_file_keeps_language_after_analysis(project):
    _, manager = project
    assert manager.graph_engine.get_node("file:src/app/main.py").properties["language"] == "python"


@pytest.mark.parametrize("change", ["modify", "add", "delete"])
def test_incremental_sync_matches_a_full_scan(project, change):
    root, manager = project
    if change == "modify":
        write(root, {"src/app/store.py": "def connect():\n    return helper()\n\ndef helper():\n    pass\n"})
    elif change == "add":
        write(root, {"src/app/jobs/task.py": "from app.store import Store\n\ndef go():\n    Store()\n"})
    else:
        (root / "web/b.js").unlink()

    manager.sync_incremental_changes()
    synced = snapshot(manager)
    manager.scan_and_ingest()
    assert synced == snapshot(manager)


def test_sync_in_a_new_process_keeps_the_existing_graph(project):
    root, manager = project
    before = snapshot(manager)
    restarted = RepositoryManager(str(root))
    restarted.sync_incremental_changes()
    assert snapshot(restarted) == before


def test_question_context_is_redacted_and_shows_the_right_lines(tmp_path):
    secret = "AIzaSy" + "q" * 33
    filler = "\n".join(f"x{i} = {i}" for i in range(400))
    write(tmp_path, {
        "deep.py": f"{filler}\n\ndef billing_total():\n    key = '{secret}'\n    return 42\n",
        "secrets.json": '{"billing": "top-secret-value"}',
    })
    manager = RepositoryManager(str(tmp_path))
    manager.scan_and_ingest()
    context = ContextRetriever(tmp_path, manager.graph_engine).build_context("where is billing_total?")

    assert "return 42" in context["context_prompt"]
    assert secret not in context["context_prompt"]
    assert "top-secret-value" not in context["context_prompt"]
    assert "secrets.json" not in context["retrieved_files"]
