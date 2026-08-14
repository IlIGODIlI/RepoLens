from fastapi import APIRouter, HTTPException
from pathlib import Path
from typing import Dict, Any, Optional

from repolens.api.models import (
    ScanRequest,
    GitInitRequest,
    SyncRequest,
    QueryRequest,
    QueryResponse,
)
from repolens.core.repository import RepositoryManager
from repolens.context.retriever import ContextRetriever
from repolens.llm.gemini_provider import GeminiProvider

router = APIRouter(prefix="/api")

# Active repository manager cache
_active_managers: Dict[str, RepositoryManager] = {}


def get_or_create_manager(repo_path_str: str) -> RepositoryManager:
    abs_path = str(Path(repo_path_str).resolve())
    if abs_path not in _active_managers:
        _active_managers[abs_path] = RepositoryManager(abs_path)
    return _active_managers[abs_path]


@router.post("/repositories/scan")
def scan_repository(req: ScanRequest):
    p = Path(req.repository_path).resolve()
    if not p.exists() or not p.is_dir():
        raise HTTPException(status_code=400, detail=f"Directory path does not exist: {req.repository_path}")

    manager = get_or_create_manager(req.repository_path)
    has_git, git_msg = manager.initialize_git_if_needed()

    res = manager.scan_and_ingest()
    res["git_detected"] = has_git
    res["git_message"] = git_msg
    return res


@router.post("/repositories/git-init")
def initialize_git(req: GitInitRequest):
    manager = get_or_create_manager(req.repository_path)
    success = manager.execute_git_init()
    if not success:
        raise HTTPException(status_code=500, detail="Failed to initialize Git repository.")
    return {"status": "success", "message": "Git repository initialized."}


@router.get("/repositories/status")
def get_repository_status(repository_path: str):
    manager = get_or_create_manager(repository_path)
    return manager.get_status()


@router.get("/repositories/graph")
def get_repository_graph(repository_path: str):
    manager = get_or_create_manager(repository_path)
    return manager.graph_engine.export_elements()


@router.post("/repositories/sync")
def sync_incremental_changes(req: SyncRequest):
    manager = get_or_create_manager(req.repository_path)
    return manager.sync_incremental_changes()


@router.post("/repositories/query", response_model=QueryResponse)
def query_repository(req: QueryRequest):
    manager = get_or_create_manager(req.repository_path)
    if manager.graph_engine.graph.number_of_nodes() == 0:
        # Ingest first if empty
        manager.scan_and_ingest()

    retriever = ContextRetriever(manager.repo_path, manager.graph_engine)
    ctx = retriever.build_context(req.query)

    llm = GeminiProvider()
    system_prompt = (
        "You are RepoLens, an AI repository intelligence system. "
        "Use the provided repository graph relationships, symbol structure, and source code context to answer the user's question accurately. "
        "Be concise, technical, and refer directly to files, functions, and architecture where appropriate."
    )

    full_prompt = (
        f"{ctx['context_prompt']}\n\n"
        f"USER QUESTION: {req.query}"
    )

    answer = llm.generate_response(prompt=full_prompt, system_instruction=system_prompt)

    return QueryResponse(
        query=req.query,
        answer=answer,
        retrieved_files=ctx["retrieved_files"],
        matched_nodes_count=ctx["matched_node_count"],
        context_preview=ctx["context_prompt"][:400] + "...",
    )
