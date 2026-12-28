import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

from repolens.context.redactor import secret_redactor
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.nodes import Node, NodeType

STOPWORDS = {
    "how", "what", "where", "which", "why", "who", "is", "are", "do", "does",
    "the", "a", "an", "in", "on", "for", "with", "this", "app", "application",
    "repository", "codebase", "show", "me", "find", "explain", "work", "works",
}
HIDDEN_PROPERTIES = {"docstring", "facts", "file_hash"}

MAX_SYMBOLS = 15
MAX_FILES = 5
MAX_LINES_PER_FILE = 150
CONTEXT_LINES = 3
MIN_WINDOW = 40  # regex analyzers only know where a symbol starts


class ContextRetriever:
    """Selects the symbols and source lines most relevant to a question.

    Everything returned by :meth:`build_context` may be sent to an external
    model, so sensitive files are skipped and the final text is redacted.
    """

    def __init__(self, repo_path: Path, graph_engine: RepositoryGraphEngine):
        self.repo_path = repo_path.resolve()
        self.graph = graph_engine

    def _extract_keywords(self, query: str) -> List[str]:
        words = re.findall(r"[A-Za-z0-9_]+", query.lower())
        return list(dict.fromkeys(w for w in words if w not in STOPWORDS and len(w) > 2))

    @staticmethod
    def _score(node: Node, keywords: List[str]) -> float:
        label = node.label.lower()
        path = str(node.properties.get("file_path") or node.properties.get("path") or "").lower()
        score = 0.0
        for keyword in keywords:
            if label == keyword or label.rsplit(".", 1)[0] == keyword:
                score += 10
            elif keyword in label:
                score += 4
            elif keyword in path:
                score += 1
        return score

    def rank_nodes(self, query: str) -> List[Node]:
        keywords = self._extract_keywords(query)
        nodes = [n for n in self.graph.get_all_nodes() if not self._is_sensitive(n)]
        if not keywords:
            return [n for n in nodes if n.type in (NodeType.FILE, NodeType.CLASS)][:10]
        scored = [(self._score(n, keywords), n) for n in nodes]
        # The id breaks ties, so the same question always gives the same context
        return [n for score, n in sorted(((s, n) for s, n in scored if s > 0),
                                         key=lambda item: (-item[0], item[1].id))]

    @staticmethod
    def _path_of(node: Node) -> str:
        if node.type in (NodeType.DIRECTORY, NodeType.REPOSITORY, NodeType.ENDPOINT):
            return node.properties.get("file_path", "")
        return node.properties.get("file_path") or node.properties.get("path") or ""

    def _is_sensitive(self, node: Node) -> bool:
        path = self._path_of(node)
        return bool(path) and secret_redactor.is_sensitive_file(path)

    def _read_windows(self, rel_path: str, windows: List[Tuple[int, int]]) -> str:
        """Return the lines around the matched symbols, not just the top of the file."""
        lines = (self.repo_path / rel_path).read_text(encoding="utf-8", errors="ignore").splitlines()
        if not windows:
            return "\n".join(lines[:MAX_LINES_PER_FILE])
        wanted: List[int] = []
        seen = set()
        for start, end in windows:
            end = max(end, start + MIN_WINDOW) if end <= start else end
            for i in range(max(1, start - CONTEXT_LINES), min(len(lines), end + CONTEXT_LINES) + 1):
                if i not in seen and len(wanted) < MAX_LINES_PER_FILE:
                    seen.add(i)
                    wanted.append(i)
        output, previous = [], 0
        for i in sorted(wanted):
            if i != previous + 1:
                output.append(f"... (line {i})")
            output.append(lines[i - 1])
            previous = i
        return "\n".join(output)

    def build_context(self, query: str) -> Dict[str, Any]:
        matched = self.rank_nodes(query)
        top = matched[:MAX_SYMBOLS]

        windows: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        for node in top:
            path = self._path_of(node)
            if path:
                windows[path]  # keep rank order of files
                if node.properties.get("line_start"):
                    windows[path].append((node.properties["line_start"], node.properties.get("line_end", 0)))

        snippets, retrieved = [], []
        for path in list(windows)[:MAX_FILES]:
            try:
                snippets.append((path, self._read_windows(path, windows[path])))
                retrieved.append(path)
            except OSError:
                continue

        edges, seen_edges = [], set()
        for node in top:
            for edge in self.graph.get_neighborhood(node.id, depth=1)["edges"]:
                key = (edge["source"], edge["type"], edge["target"])
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append(key)

        summary = self.graph.get_summary()
        parts = [
            "### REPOSITORY GRAPH METRICS ###",
            f"- Total Graph Nodes: {summary['total_nodes']}",
            f"- Total Relationships: {summary['total_edges']}",
            "",
            "### RELEVANT GRAPH NODES & SYMBOLS ###",
        ]
        for node in top:
            parts.append(f"- [{node.type.value}] {node.label} (ID: {node.id})")
            shown = ", ".join(f"{k}={v}" for k, v in node.properties.items() if k not in HIDDEN_PROPERTIES)
            if shown:
                parts.append(f"  Props: {shown}")
        if edges:
            parts += ["", "### RELEVANT RELATIONSHIPS ###"]
            parts += [f"- {s} --[{t}]--> {d}" for s, t, d in edges[:20]]
        if snippets:
            parts += ["", "### SOURCE CODE SNIPPETS ###"]
            for path, content in snippets:
                parts += [f"--- File: {path} ---", "```", content, "```", ""]

        return {
            "query": query,
            "matched_node_count": len(matched),
            "retrieved_files": retrieved,
            "context_prompt": secret_redactor.redact_secrets("\n".join(parts)),
        }
