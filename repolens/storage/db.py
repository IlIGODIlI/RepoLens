import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from repolens.graph.nodes import Node, NodeType
from repolens.graph.edges import Edge, EdgeType


class StorageDB:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS repository_meta (
                    id TEXT PRIMARY KEY,
                    root_path TEXT,
                    current_branch TEXT,
                    current_commit TEXT,
                    last_scanned TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS file_states (
                    file_path TEXT PRIMARY KEY,
                    file_hash TEXT,
                    size_bytes INTEGER,
                    last_analyzed TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS graph_nodes (
                    id TEXT PRIMARY KEY,
                    label TEXT,
                    type TEXT,
                    properties JSON
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS graph_edges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT,
                    target TEXT,
                    type TEXT,
                    properties JSON,
                    UNIQUE(source, target, type)
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS commit_analyses (
                    commit_sha TEXT PRIMARY KEY,
                    analysis_json JSON,
                    created_at TEXT
                )
                """
            )
            conn.commit()

    def save_meta(self, repo_id: str, root_path: str, branch: str, commit: str, last_scanned: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO repository_meta (id, root_path, current_branch, current_commit, last_scanned)
                VALUES (?, ?, ?, ?, ?)
                """,
                (repo_id, root_path, branch, commit, last_scanned),
            )
            conn.commit()

    def get_file_hashes(self) -> Dict[str, str]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT file_path, file_hash FROM file_states")
            rows = cursor.fetchall()
            return {row["file_path"]: row["file_hash"] for row in rows}

    def save_file_state(self, file_path: str, file_hash: str, size_bytes: int, last_analyzed: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO file_states (file_path, file_hash, size_bytes, last_analyzed)
                VALUES (?, ?, ?, ?)
                """,
                (file_path, file_hash, size_bytes, last_analyzed),
            )
            conn.commit()

    def delete_file_state(self, file_path: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM file_states WHERE file_path = ?", (file_path,))
            conn.commit()

    def save_graph(self, nodes: List[Node], edges: List[Edge]):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM graph_nodes")
            cursor.execute("DELETE FROM graph_edges")

            for node in nodes:
                cursor.execute(
                    """
                    INSERT INTO graph_nodes (id, label, type, properties)
                    VALUES (?, ?, ?, ?)
                    """,
                    (node.id, node.label, node.type.value, json.dumps(node.properties)),
                )

            for edge in edges:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO graph_edges (source, target, type, properties)
                    VALUES (?, ?, ?, ?)
                    """,
                    (edge.source, edge.target, edge.type.value, json.dumps(edge.properties)),
                )
            conn.commit()

    def load_graph(self) -> tuple[List[Node], List[Edge]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, label, type, properties FROM graph_nodes")
            node_rows = cursor.fetchall()
            nodes = [
                Node(
                    id=row["id"],
                    label=row["label"],
                    type=NodeType(row["type"]),
                    properties=json.loads(row["properties"]) if row["properties"] else {},
                )
                for row in node_rows
            ]

            cursor.execute("SELECT source, target, type, properties FROM graph_edges")
            edge_rows = cursor.fetchall()
            edges = [
                Edge(
                    source=row["source"],
                    target=row["target"],
                    type=EdgeType(row["type"]),
                    properties=json.loads(row["properties"]) if row["properties"] else {},
                )
                for row in edge_rows
            ]

        return nodes, edges

    def save_commit_analysis(self, commit_sha: str, analysis: Dict[str, Any], created_at: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO commit_analyses (commit_sha, analysis_json, created_at)
                VALUES (?, ?, ?)
                """,
                (commit_sha, json.dumps(analysis), created_at),
            )
            conn.commit()

    def get_commit_analysis(self, commit_sha: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT analysis_json FROM commit_analyses WHERE commit_sha = ?", (commit_sha,))
            row = cursor.fetchone()
            if row and row["analysis_json"]:
                return json.loads(row["analysis_json"])
            return None
