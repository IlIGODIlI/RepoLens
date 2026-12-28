import ast
from pathlib import Path
from typing import List, Optional

from repolens.analyzers.base import (
    AnalysisResult,
    ApiEndpointSymbol,
    BaseAnalyzer,
    CallSymbol,
    ClassSymbol,
    DatabaseModelSymbol,
    FunctionSymbol,
    ImportSymbol,
)

HTTP_DECORATORS = {"get", "post", "put", "delete", "patch", "route"}
MODEL_BASES = {"Base", "Model", "DeclarativeBase", "db.Model"}


def _dotted(node: ast.AST) -> Optional[str]:
    """'a.b.c' for a plain attribute chain, None for anything dynamic."""
    parts: List[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return ".".join(reversed(parts))


def _function_symbol(node) -> FunctionSymbol:
    return FunctionSymbol(
        name=node.name,
        line_start=node.lineno,
        line_end=node.end_lineno or node.lineno,
        args=[a.arg for a in node.args.args],
        is_async=isinstance(node, ast.AsyncFunctionDef),
        docstring=ast.get_docstring(node),
    )


class _Collector(ast.NodeVisitor):
    """Walks a module while remembering the enclosing scope.

    Scope is what tells the function ``save`` apart from the method ``A.save``,
    and what makes it possible to say who makes each call.
    """

    def __init__(self, result: AnalysisResult):
        self.result = result
        self.class_name: Optional[str] = None
        self.caller: Optional[str] = None

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.result.imports.append(ImportSymbol(module=alias.name, alias=alias.asname))

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = "." * node.level + (node.module or "")
        for alias in node.names:
            self.result.imports.append(ImportSymbol(module=module, name=alias.name, alias=alias.asname))

    def visit_ClassDef(self, node: ast.ClassDef):
        functions = (ast.FunctionDef, ast.AsyncFunctionDef)
        bases = [b for b in (_dotted(base) for base in node.bases) if b]
        self.result.classes.append(
            ClassSymbol(
                name=node.name,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                bases=bases,
                methods=[_function_symbol(item) for item in node.body if isinstance(item, functions)],
                docstring=ast.get_docstring(node),
            )
        )
        if MODEL_BASES.intersection(bases):
            self.result.database_models.append(self._database_model(node))

        previous = (self.class_name, self.caller)
        self.class_name, self.caller = node.name, None
        self.generic_visit(node)
        self.class_name, self.caller = previous

    @staticmethod
    def _database_model(node: ast.ClassDef) -> DatabaseModelSymbol:
        fields, table_name = [], node.name.lower()
        for item in node.body:
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                fields.append(item.target.id)
            elif isinstance(item, ast.Assign):
                for target in item.targets:
                    if not isinstance(target, ast.Name):
                        continue
                    if target.id == "__tablename__" and isinstance(item.value, ast.Constant):
                        table_name = str(item.value.value)
                    elif not target.id.startswith("__"):
                        fields.append(target.id)
        return DatabaseModelSymbol(name=node.name, table_name=table_name, fields=fields)

    def visit_FunctionDef(self, node):
        is_method = self.class_name is not None and self.caller is None
        if not is_method:
            self.result.functions.append(_function_symbol(node))
        self._record_routes(node)

        previous = (self.class_name, self.caller)
        self.caller = f"{self.class_name}.{node.name}" if is_method else node.name
        if not is_method:
            self.class_name = None
        self.generic_visit(node)
        self.class_name, self.caller = previous

    visit_AsyncFunctionDef = visit_FunctionDef

    def _record_routes(self, node):
        for decorator in node.decorator_list:
            # Require "app.get(...)" so an unrelated "@get(...)" isn't called an endpoint
            if not (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)):
                continue
            verb = decorator.func.attr
            if verb not in HTTP_DECORATORS:
                continue
            path = "/"
            if decorator.args and isinstance(decorator.args[0], ast.Constant):
                path = str(decorator.args[0].value)
            self.result.api_routes.append(
                ApiEndpointSymbol(path=path, http_method="GET" if verb == "route" else verb.upper(),
                                  handler=node.name)
            )

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name):
            self.result.calls.append(CallSymbol(callee=node.func.id, caller=self.caller, line=node.lineno))
        elif isinstance(node.func, ast.Attribute):
            self.result.calls.append(
                CallSymbol(callee=node.func.attr, caller=self.caller, line=node.lineno,
                           receiver=_dotted(node.func.value) or "<expression>")
            )
        self.generic_visit(node)


class PythonAnalyzer(BaseAnalyzer):
    def supports_file(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".py"

    def analyze(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        result = AnalysisResult(file_path=rel_path, language="python")
        try:
            tree = ast.parse(code_content, filename=str(file_path))
        except (SyntaxError, ValueError):
            return result
        _Collector(result).visit(tree)
        return result
