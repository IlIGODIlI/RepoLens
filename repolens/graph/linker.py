"""Turns per-file facts (imports and calls) into cross-file edges.

The rule is to add an edge only when the target can be resolved. A call through
an object of unknown type, such as ``client.save()``, is counted as unresolved
instead of being matched to every method called ``save``.
"""
import posixpath
from typing import Dict, List, Optional, Tuple

from repolens.graph.edges import Edge, EdgeType
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.nodes import NodeType

JS_SUFFIXES = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
# (file path, symbol name). Symbol is None when the name refers to the module itself.
Binding = Tuple[str, Optional[str]]


class GraphLinker:
    def __init__(self, graph_engine: RepositoryGraphEngine):
        self.graph = graph_engine

    def relink(self) -> Dict[str, int]:
        self.graph.remove_edges_of_type(EdgeType.DEPENDS_ON, EdgeType.CALLS)

        files = {
            n.properties["path"]: n.properties.get("facts") or {}
            for n in self.graph.get_all_nodes()
            if n.type == NodeType.FILE and n.properties.get("path")
        }
        suffixes = self._index_suffixes(files)
        stats = {"file_dependencies": 0, "calls_resolved": 0, "calls_unresolved": 0}

        for path, facts in files.items():
            bindings: Dict[str, Binding] = {}
            targets = set()
            for imp in facts.get("imports", []):
                target, symbol = self._resolve_import(path, imp, files, suffixes)
                if not target:
                    continue
                if target != path:
                    targets.add(target)
                for local_name, bound_symbol in self._local_names(path, imp, symbol):
                    bindings[local_name] = (target, bound_symbol)

            for target in sorted(targets):
                self.graph.add_edge(
                    Edge(source=f"file:{path}", target=f"file:{target}", type=EdgeType.DEPENDS_ON)
                )
            stats["file_dependencies"] += len(targets)

            for call in facts.get("calls", []):
                source = self._caller_id(path, call.get("caller"))
                target_id = self._resolve_call(path, call, bindings)
                if not target_id:
                    stats["calls_unresolved"] += 1
                    continue
                stats["calls_resolved"] += 1
                if source != target_id and not self.graph.graph.has_edge(source, target_id):
                    self.graph.add_edge(
                        Edge(source=source, target=target_id, type=EdgeType.CALLS,
                             properties={"line": call.get("line", 0)})
                    )
        return stats

    # -- imports -----------------------------------------------------------

    @staticmethod
    def _index_suffixes(files) -> Dict[str, List[str]]:
        """Map every path suffix to its files, so 'pkg/mod.py' finds 'src/pkg/mod.py'."""
        index: Dict[str, List[str]] = {}
        for path in files:
            parts = path.split("/")
            for i in range(len(parts)):
                index.setdefault("/".join(parts[i:]), []).append(path)
        return index

    @staticmethod
    def _find(candidate: str, files, suffixes) -> Optional[str]:
        if candidate in files:
            return candidate
        matches = suffixes.get(candidate, [])
        return matches[0] if len(matches) == 1 else None  # ambiguous means unknown

    def _resolve_import(self, path, imp, files, suffixes) -> Binding:
        module, name = imp.get("module") or "", imp.get("name")
        folder = posixpath.dirname(path)

        if path.endswith(".py"):
            level = len(module) - len(module.lstrip("."))
            base = module.lstrip(".").replace(".", "/")
            if level:
                root = folder
                for _ in range(level - 1):
                    root = posixpath.dirname(root)
                base = posixpath.join(root, base) if base else root
            if name:  # "from pkg import module" beats "from module import symbol"
                submodule = posixpath.join(base, name)
                for candidate in (f"{submodule}.py", f"{submodule}/__init__.py"):
                    found = candidate if level and candidate in files else None
                    found = found or (None if level else self._find(candidate, files, suffixes))
                    if found:
                        return found, None
            for candidate in (f"{base}.py", posixpath.join(base, "__init__.py")):
                found = candidate if level and candidate in files else None
                found = found or (None if level else self._find(candidate, files, suffixes))
                if found:
                    return found, name
            return None, None

        if path.endswith(JS_SUFFIXES):
            if not module.startswith("."):
                return None, None
            base = posixpath.normpath(posixpath.join(folder, module))
            options = [base] + [base + s for s in JS_SUFFIXES] + [f"{base}/index{s}" for s in JS_SUFFIXES]
            return next((o for o in options if o in files), None), name

        if path.endswith(".java"):
            return self._find(module.replace(".", "/") + ".java", files, suffixes), None

        return None, None

    @staticmethod
    def _local_names(path, imp, symbol) -> List[Tuple[str, Optional[str]]]:
        """Names this import makes usable in the file, with the symbol each refers to."""
        if path.endswith(".py"):
            local = imp.get("alias") or imp.get("name") or imp.get("module", "")
            return [(local, symbol)]
        return []

    # -- calls ---------------------------------------------------------------

    @staticmethod
    def _caller_id(path: str, caller: Optional[str]) -> str:
        if not caller:
            return f"file:{path}"
        if "." in caller:
            cls, method = caller.split(".", 1)
            return f"method:{path}:{cls}:{method}"
        return f"func:{path}:{caller}"

    def _symbol(self, path: str, name: str) -> Optional[str]:
        for node_id in (f"func:{path}:{name}", f"class:{path}:{name}"):
            if self.graph.graph.has_node(node_id):
                return node_id
        return None

    def _resolve_call(self, path, call, bindings: Dict[str, Binding]) -> Optional[str]:
        callee, receiver, caller = call["callee"], call.get("receiver"), call.get("caller") or ""

        if receiver is None:
            if callee in bindings and bindings[callee][1]:
                target, symbol = bindings[callee]
                return self._symbol(target, symbol)
            return self._symbol(path, callee)

        if receiver in ("self", "cls") and "." in caller:
            method_id = f"method:{path}:{caller.split('.', 1)[0]}:{callee}"
            return method_id if self.graph.graph.has_node(method_id) else None

        if receiver in bindings:
            target, symbol = bindings[receiver]
            if symbol is None:
                return self._symbol(target, callee)
            method_id = f"method:{target}:{symbol}:{callee}"
            return method_id if self.graph.graph.has_node(method_id) else None

        method_id = f"method:{path}:{receiver}:{callee}"
        return method_id if self.graph.graph.has_node(method_id) else None
