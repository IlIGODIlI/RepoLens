import re
from pathlib import Path
from repolens.analyzers.base import (
    BaseAnalyzer,
    AnalysisResult,
    ClassSymbol,
    FunctionSymbol,
    ImportSymbol,
    ApiEndpointSymbol,
    DatabaseModelSymbol,
)


class JavaAnalyzer(BaseAnalyzer):
    def supports_file(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".java"

    def analyze(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        result = AnalysisResult(file_path=rel_path, language="java")

        if not code_content.strip():
            return result

        lines = code_content.splitlines()

        # 1. Imports
        import_re = re.compile(r'import\s+([\w\.]+);')
        for line in lines:
            match = import_re.search(line)
            if match:
                result.imports.append(ImportSymbol(module=match.group(1)))

        # 2. Classes & Spring Controller / Entity Annotations
        class_re = re.compile(
            r'(?:public|protected|private)?\s*(?:static\s+)?(?:final\s+)?(class|interface|enum)\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_]+))?'
        )

        for line_num, line in enumerate(lines, 1):
            match = class_re.search(line)
            if match:
                kind, cls_name, base_cls = match.groups()
                result.classes.append(
                    ClassSymbol(
                        name=cls_name,
                        line_start=line_num,
                        line_end=line_num,
                        bases=[base_cls] if base_cls else [],
                    )
                )

                # Check if JPA Entity / Table
                if "@Entity" in code_content or "@Table" in code_content:
                    result.database_models.append(
                        DatabaseModelSymbol(name=cls_name, table_name=cls_name.lower())
                    )

        # 3. Methods
        method_re = re.compile(
            r'(?:public|protected|private|static|\s)+[\w<>\[\]]+\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*(?:throws\s+[\w,\s]+)?\s*\{'
        )

        for line_num, line in enumerate(lines, 1):
            match = method_re.search(line)
            if match:
                method_name, args_str = match.groups()
                if method_name not in ["if", "for", "while", "switch", "catch"]:
                    args_list = [a.strip().split()[-1] for a in args_str.split(",") if a.strip()] if args_str else []
                    result.functions.append(
                        FunctionSymbol(
                            name=method_name,
                            line_start=line_num,
                            line_end=line_num,
                            args=args_list,
                        )
                    )

        # 4. Spring Endpoints (@GetMapping, @PostMapping, etc.)
        spring_endpoint_re = re.compile(r'@(Get|Post|Put|Delete|Patch|Request)Mapping\((?:value\s*=\s*)?[\'"]([^\'"]+)[\'"]\)')
        for line in lines:
            match = spring_endpoint_re.search(line)
            if match:
                http_method, path = match.groups()
                result.api_routes.append(
                    ApiEndpointSymbol(
                        path=path,
                        http_method=http_method.upper() if http_method != "Request" else "GET",
                        handler="spring_handler",
                    )
                )

        return result
