import ast
from pathlib import Path
from typing import List, Optional
from repolens.analyzers.base import (
    BaseAnalyzer,
    AnalysisResult,
    ClassSymbol,
    FunctionSymbol,
    ImportSymbol,
    CallSymbol,
    ApiEndpointSymbol,
    DatabaseModelSymbol,
)


class PythonAnalyzer(BaseAnalyzer):
    def supports_file(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".py"

    def analyze(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        result = AnalysisResult(file_path=rel_path, language="python")

        if not code_content.strip():
            return result

        try:
            tree = ast.parse(code_content, filename=str(file_path))
        except SyntaxError:
            return result

        current_class: Optional[str] = None

        for node in ast.walk(tree):
            # Imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append(ImportSymbol(module=alias.name, alias=alias.asname))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for alias in node.names:
                    result.imports.append(ImportSymbol(module=mod, name=alias.name, alias=alias.asname))

            # Classes
            elif isinstance(node, ast.ClassDef):
                bases = []
                for b in node.bases:
                    if isinstance(b, ast.Name):
                        bases.append(b.id)
                    elif isinstance(b, ast.Attribute):
                        bases.append(f"{b.value.id if isinstance(b.value, ast.Name) else ''}.{b.attr}")

                doc = ast.get_docstring(node)
                methods = []
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        args = [a.arg for a in item.args.args]
                        m_doc = ast.get_docstring(item)
                        methods.append(
                            FunctionSymbol(
                                name=item.name,
                                line_start=item.lineno,
                                line_end=getattr(item, "end_lineno", item.lineno),
                                args=args,
                                is_async=isinstance(item, ast.AsyncFunctionDef),
                                docstring=m_doc,
                            )
                        )

                cls_sym = ClassSymbol(
                    name=node.name,
                    line_start=node.lineno,
                    line_end=getattr(node, "end_lineno", node.lineno),
                    bases=bases,
                    methods=methods,
                    docstring=doc,
                )
                result.classes.append(cls_sym)

                # Check if DB Model (e.g. inherits Base, Model, DeclarativeBase, BaseModel)
                if any(b in ["Base", "Model", "DeclarativeBase", "db.Model"] for b in bases):
                    fields = []
                    for item in node.body:
                        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                            fields.append(item.target.id)
                        elif isinstance(item, ast.Assign):
                            for target in item.targets:
                                if isinstance(target, ast.Name):
                                    fields.append(target.id)
                    result.database_models.append(
                        DatabaseModelSymbol(name=node.name, table_name=node.name.lower(), fields=fields)
                    )

        # Track method names to separate class methods from top-level functions
        class_method_names = set()
        for cls in result.classes:
            for m in cls.methods:
                class_method_names.add(m.name)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Skip methods inside classes to avoid duplication
                if node.name in class_method_names:
                    continue

                args = [a.arg for a in node.args.args]
                f_doc = ast.get_docstring(node)
                func_sym = FunctionSymbol(
                    name=node.name,
                    line_start=node.lineno,
                    line_end=getattr(node, "end_lineno", node.lineno),
                    args=args,
                    is_async=isinstance(node, ast.AsyncFunctionDef),
                    docstring=f_doc,
                )

                # Check decorators for API routes (FastAPI/Flask/Django)
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call):
                        dec_func = ""
                        if isinstance(dec.func, ast.Attribute):
                            dec_func = dec.func.attr
                        elif isinstance(dec.func, ast.Name):
                            dec_func = dec.func.id

                        if dec_func in ["get", "post", "put", "delete", "patch", "route"]:
                            path = "/"
                            if dec.args and isinstance(dec.args[0], ast.Constant):
                                path = str(dec.args[0].value)
                            result.api_routes.append(
                                ApiEndpointSymbol(
                                    path=path,
                                    http_method=dec_func.upper() if dec_func != "route" else "GET",
                                    handler=node.name,
                                )
                            )

                result.functions.append(func_sym)

            # Calls
            elif isinstance(node, ast.Call):
                callee_name = None
                if isinstance(node.func, ast.Name):
                    callee_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    callee_name = node.func.attr

                if callee_name and callee_name not in ["print", "len", "range", "str", "int", "dict", "list", "set"]:
                    result.calls.append(CallSymbol(callee=callee_name, line=node.lineno))

        return result
