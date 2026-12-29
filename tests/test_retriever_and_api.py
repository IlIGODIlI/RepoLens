import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from repolens.main import app
from repolens.core.repository import RepositoryManager
from repolens.context.retriever import ContextRetriever


client = TestClient(app, base_url="http://127.0.0.1:8000")


def test_api_scan_and_status(tmp_path: Path):
    # Setup test workspace
    (tmp_path / "src").mkdir()
    f1 = tmp_path / "src" / "app.py"
    f1.write_text("""
class AppService:
    def run(self):
        pass

@app.get("/api/health")
def health():
    return {"status": "ok"}
""", encoding="utf-8")

    # Call /api/repositories/scan
    res = client.post("/api/repositories/scan", json={"repository_path": str(tmp_path)})
    assert res.status_code == 200
    data = res.json()
    assert data["files_scanned"] >= 1
    assert data["graph_summary"]["total_nodes"] > 0

    # Call /api/repositories/status
    res_status = client.get(f"/api/repositories/status?repository_path={tmp_path}")
    assert res_status.status_code == 200
    status_data = res_status.json()
    assert status_data["repo_id"] == tmp_path.name

    # Call /api/repositories/graph
    res_graph = client.get(f"/api/repositories/graph?repository_path={tmp_path}")
    assert res_graph.status_code == 200
    graph_data = res_graph.json()
    assert "nodes" in graph_data
    assert "edges" in graph_data


def test_context_retriever(tmp_path: Path):
    f1 = tmp_path / "auth.py"
    f1.write_text("""
class AuthManager:
    def authenticate(self):
        pass
""", encoding="utf-8")

    manager = RepositoryManager(str(tmp_path))
    manager.scan_and_ingest()

    retriever = ContextRetriever(tmp_path, manager.graph_engine)
    ctx = retriever.build_context("How does AuthManager work?")

    assert ctx["matched_node_count"] >= 1
    assert "auth.py" in ctx["retrieved_files"]
    assert "AuthManager" in ctx["context_prompt"]


def test_other_websites_cannot_use_the_api(tmp_path: Path):
    body = {"repository_path": str(tmp_path)}
    url = "/api/repositories/scan"
    assert client.post(url, json=body, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post(url, json=body, headers={"Origin": "null"}).status_code == 403
    assert client.post(url, json=body, headers={"Host": "evil.example:8000"}).status_code == 400
    assert client.post(url, json=body, headers={"Origin": "http://127.0.0.1:8000"}).status_code == 200
