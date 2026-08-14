from typing import Dict, List, Any, Optional
from pydantic import BaseModel


class ScanRequest(BaseModel):
    repository_path: str


class GitInitRequest(BaseModel):
    repository_path: str


class SyncRequest(BaseModel):
    repository_path: str


class QueryRequest(BaseModel):
    repository_path: str
    query: str


class QueryResponse(BaseModel):
    query: str
    answer: str
    retrieved_files: List[str]
    matched_nodes_count: int
    context_preview: str
