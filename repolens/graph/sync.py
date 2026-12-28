import os
from pathlib import Path
from typing import Dict, List, Set, Any
from repolens.graph.nodes import Node, NodeType
from repolens.graph.edges import Edge, EdgeType
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.linker import GraphLinker
from repolens.analyzers.base import AnalysisResult
from repolens.filesystem.scanner import DirectoryNode


class GraphSyncEngine:
    def __init__(self, graph_engine: RepositoryGraphEngine):
        self.graph = graph_engine
        self.linker = GraphLinker(graph_engine)

    def build_initial_filesystem_graph(self, root_tree: DirectoryNode, repo_id: str):
        """Construct Directory/File tree nodes and CONTAINS relationships."""
        repo_node = Node(
            id=f"repo:{repo_id}",
            label=f"Repo ({repo_id})",
            type=NodeType.REPOSITORY,
            properties={"root": root_tree.name},
        )
        self.graph.add_node(repo_node)

        def traverse(current: DirectoryNode, parent_id: str):
            if current.is_dir:
                dir_path = current.path.replace("\\", "/")
                node_id = f"dir:{dir_path}" if dir_path else "dir:root"
                d_node = Node(
                    id=node_id,
                    label=current.name or "root",
                    type=NodeType.DIRECTORY,
                    properties={"path": current.path.replace("\\", "/")},
                )
                self.graph.add_node(d_node)
                self.graph.add_edge(Edge(source=parent_id, target=node_id, type=EdgeType.CONTAINS))

                for child in current.children:
                    traverse(child, node_id)
            else:
                file_id = f"file:{current.path}"
                f_node = Node(
                    id=file_id,
                    label=current.name,
                    type=NodeType.FILE,
                    properties={
                        "path": current.path,
                        "file_hash": current.file_hash,
                        "size_bytes": current.size_bytes,
                    },
                )
                self.graph.add_node(f_node)
                self.graph.add_edge(Edge(source=parent_id, target=file_id, type=EdgeType.CONTAINS))

        for child in root_tree.children:
            traverse(child, repo_node.id)

    def process_analysis_result(self, result: AnalysisResult):
        """Integrate static analysis symbols (Classes, Functions, Endpoints, Imports) into the graph."""
        file_path = result.file_path
        file_id = f"file:{file_path}"

        # Create or enrich the file node. "facts" keeps what the linker needs to
        # rebuild cross-file edges later without re-reading the source.
        existing = self.graph.get_node(file_id)
        self.graph.add_node(
            Node(
                id=file_id,
                label=os.path.basename(file_path),
                type=NodeType.FILE,
                properties={
                    **(existing.properties if existing else {}),
                    "path": file_path,
                    "language": result.language,
                    "facts": {
                        "imports": [i.model_dump() for i in result.imports],
                        "calls": [c.model_dump() for c in result.calls],
                    },
                },
            )
        )
        self._attach_to_directory(file_path, file_id)

        # 1. Imports -> File IMPORTS Module/File
        for imp in result.imports:
            target_module = imp.module
            module_id = f"module:{target_module}"
            self.graph.add_node(
                Node(
                    id=module_id,
                    label=target_module,
                    type=NodeType.MODULE,
                    properties={"imported_name": imp.name},
                )
            )
            self.graph.add_edge(Edge(source=file_id, target=module_id, type=EdgeType.IMPORTS))

        # 2. Classes -> File DEFINES Class
        for cls_sym in result.classes:
            cls_id = f"class:{file_path}:{cls_sym.name}"
            cls_node = Node(
                id=cls_id,
                label=cls_sym.name,
                type=NodeType.CLASS,
                properties={
                    "file_path": file_path,
                    "line_start": cls_sym.line_start,
                    "line_end": cls_sym.line_end,
                    "bases": cls_sym.bases,
                    "docstring": cls_sym.docstring,
                },
            )
            self.graph.add_node(cls_node)
            self.graph.add_edge(Edge(source=file_id, target=cls_id, type=EdgeType.DEFINES))

            # Class Methods
            for m in cls_sym.methods:
                method_id = f"method:{file_path}:{cls_sym.name}:{m.name}"
                m_node = Node(
                    id=method_id,
                    label=m.name,
                    type=NodeType.METHOD,
                    properties={
                        "file_path": file_path,
                        "class_name": cls_sym.name,
                        "line_start": m.line_start,
                        "line_end": m.line_end,
                        "args": m.args,
                        "is_async": m.is_async,
                    },
                )
                self.graph.add_node(m_node)
                self.graph.add_edge(Edge(source=cls_id, target=method_id, type=EdgeType.CONTAINS))

        # 3. Top-level Functions -> File DEFINES Function
        for func_sym in result.functions:
            func_id = f"func:{file_path}:{func_sym.name}"
            func_node = Node(
                id=func_id,
                label=func_sym.name,
                type=NodeType.FUNCTION,
                properties={
                    "file_path": file_path,
                    "line_start": func_sym.line_start,
                    "line_end": func_sym.line_end,
                    "args": func_sym.args,
                    "is_async": func_sym.is_async,
                    "docstring": func_sym.docstring,
                },
            )
            self.graph.add_node(func_node)
            self.graph.add_edge(Edge(source=file_id, target=func_id, type=EdgeType.DEFINES))

        # 4. API Endpoints -> File DEFINES Endpoint
        for ep in result.api_routes:
            ep_id = f"endpoint:{ep.http_method}:{ep.path}"
            ep_node = Node(
                id=ep_id,
                label=f"{ep.http_method} {ep.path}",
                type=NodeType.ENDPOINT,
                properties={
                    "http_method": ep.http_method,
                    "path": ep.path,
                    "handler": ep.handler,
                    "file_path": file_path,
                },
            )
            self.graph.add_node(ep_node)
            self.graph.add_edge(Edge(source=file_id, target=ep_id, type=EdgeType.DEFINES))

        # 5. Database Models -> File DEFINES DatabaseModel
        for model in result.database_models:
            db_id = f"dbmodel:{model.name}"
            db_node = Node(
                id=db_id,
                label=model.name,
                type=NodeType.DATABASE_MODEL,
                properties={
                    "table_name": model.table_name,
                    "fields": model.fields,
                    "file_path": file_path,
                },
            )
            self.graph.add_node(db_node)
            self.graph.add_edge(Edge(source=file_id, target=db_id, type=EdgeType.DEFINES))

    def _attach_to_directory(self, file_path: str, file_id: str):
        """Give files discovered during a sync the same place in the tree a full scan would."""
        parent = "dir:root"
        current = ""
        for part in Path(file_path).parent.parts:
            current = f"{current}/{part}" if current else part
            node_id = f"dir:{current}"
            if not self.graph.get_node(node_id) and self.graph.get_node(parent):
                self.graph.add_node(
                    Node(id=node_id, label=part, type=NodeType.DIRECTORY, properties={"path": current})
                )
                self.graph.add_edge(Edge(source=parent, target=node_id, type=EdgeType.CONTAINS))
            parent = node_id
        self.graph.add_edge(Edge(source=parent, target=file_id, type=EdgeType.CONTAINS))

    def handle_file_created(self, file_path: str, result: AnalysisResult):
        """Incremental handle for new file."""
        self.process_analysis_result(result)

    def handle_file_modified(self, file_path: str, result: AnalysisResult):
        """Incremental handle for modified file: prune old symbols, re-analyze & insert."""
        self.graph.remove_symbols_for_file(file_path)
        self.process_analysis_result(result)

    def handle_file_deleted(self, file_path: str):
        """Incremental handle for deleted file."""
        self.graph.remove_nodes_for_file(file_path)

    def relink(self) -> Dict[str, int]:
        """Rebuild cross-file edges. Call once after a batch of file changes."""
        return self.linker.relink()
