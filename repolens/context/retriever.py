import os
import re
from pathlib import Path
from typing import Dict, List, Set, Any
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.nodes import Node, NodeType


class ContextRetriever:
    def __init__(self, repo_path: Path, graph_engine: RepositoryGraphEngine):
        self.repo_path = repo_path.resolve()
        self.graph = graph_engine

    def _extract_keywords(self, query: str) -> List[str]:
        words = re.findall(r'[A-Za-z0-9_]+', query)
        stopwords = {
            "how", "what", "where", "which", "why", "who", "is", "are", "do", "does",
            "the", "a", "an", "in", "on", "for", "with", "this", "app", "application",
            "repository", "codebase", "show", "me", "find", "explain"
        }
        return [w.lower() for w in words if w.lower() not in stopwords and len(w) > 2]

    def build_context(self, query: str) -> Dict[str, Any]:
        """
        Retrieves targeted graph nodes, relationships, and source code snippets relevant to query.
        Returns context dict with graph_context string and retrieved_files list.
        """
        keywords = self._extract_keywords(query)
        matched_nodes: List[Node] = []
        seen_node_ids: Set[str] = set()

        # 1. Match graph nodes based on keywords
        if not keywords:
            # Fallback to top file/class nodes if query is very generic
            matched_nodes = self.graph.get_all_nodes()[:10]
        else:
            for kw in keywords:
                nodes = self.graph.search_nodes(kw)
                for n in nodes:
                    if n.id not in seen_node_ids:
                        matched_nodes.append(n)
                        seen_node_ids.add(n.id)

        # 2. Collect graph neighborhoods for matched nodes
        neighborhood_nodes: List[Dict[str, Any]] = []
        neighborhood_edges: List[Dict[str, Any]] = []
        relevant_file_paths: Set[str] = set()

        for n in matched_nodes[:15]:
            nb = self.graph.get_neighborhood(n.id, depth=1)
            neighborhood_nodes.extend(nb["nodes"])
            neighborhood_edges.extend(nb["edges"])

            # Extract file path if available
            f_path = n.properties.get("file_path") or n.properties.get("path")
            if f_path:
                relevant_file_paths.add(f_path)

        # 3. Read relevant source snippets (capped size)
        source_snippets: List[Dict[str, str]] = []
        for rel_path in list(relevant_file_paths)[:5]:
            abs_path = self.repo_path / rel_path
            if abs_path.exists() and abs_path.is_file():
                try:
                    with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                    snippet = "".join(lines[:150])  # Cap at 150 lines per file
                    source_snippets.append({"file": rel_path, "content": snippet})
                except Exception:
                    continue

        # 4. Construct formatted context string
        graph_summary = self.graph.get_summary()
        context_str = f"### REPOSITORY GRAPH METRICS ###\n"
        context_str += f"- Total Graph Nodes: {graph_summary['total_nodes']}\n"
        context_str += f"- Total Relationships: {graph_summary['total_edges']}\n\n"

        context_str += "### RELEVANT GRAPH NODES & SYMBOLS ###\n"
        for node in matched_nodes[:15]:
            context_str += f"- [{node.type.value}] {node.label} (ID: {node.id})\n"
            if node.properties:
                props_str = ", ".join([f"{k}={v}" for k, v in node.properties.items() if k != "docstring"])
                context_str += f"  Props: {props_str}\n"

        if neighborhood_edges:
            context_str += "\n### RELEVANT RELATIONSHIPS ###\n"
            for edge in neighborhood_edges[:20]:
                context_str += f"- {edge['source']} --[{edge['type']}]--> {edge['target']}\n"

        if source_snippets:
            context_str += "\n### SOURCE CODE SNIPPETS ###\n"
            for snip in source_snippets:
                context_str += f"--- File: {snip['file']} ---\n"
                context_str += f"```\n{snip['content']}\n```\n\n"

        return {
            "query": query,
            "matched_node_count": len(matched_nodes),
            "retrieved_files": list(relevant_file_paths),
            "context_prompt": context_str,
        }
