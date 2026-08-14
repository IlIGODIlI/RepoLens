import re
from pathlib import Path
from repolens.analyzers.base import (
    BaseAnalyzer,
    AnalysisResult,
    ClassSymbol,
    FunctionSymbol,
    ImportSymbol,
    CallSymbol,
    ApiEndpointSymbol,
)


class JsTsAnalyzer(BaseAnalyzer):
    def supports_file(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in [".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"]

    def analyze(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        lang = "typescript" if file_path.suffix.lower() in [".ts", ".tsx"] else "javascript"
        result = AnalysisResult(file_path=rel_path, language=lang)

        if not code_content.strip():
            return result

        lines = code_content.splitlines()

        # 1. Extract Imports
        # ES6: import { a, b } from './module'; or import defaultExport from 'module';
        es6_import_re = re.compile(r'import\s+(?:([\w\$\s{},*]+)\s+from\s+)?[\'"]([^\'"]+)[\'"]')
        # CommonJS: const x = require('module');
        cjs_import_re = re.compile(r'(?:const|let|var)\s+(?:{?[\w\$\s,]+}?)\s*=\s*require\([\'"]([^\'"]+)[\'"]\)')

        for line_num, line in enumerate(lines, 1):
            for match in es6_import_re.finditer(line):
                imports_part, module_name = match.groups()
                result.imports.append(
                    ImportSymbol(module=module_name, name=imports_part.strip() if imports_part else None)
                )
            for match in cjs_import_re.finditer(line):
                module_name = match.group(1)
                result.imports.append(ImportSymbol(module=module_name))

        # 2. Extract Classes
        class_re = re.compile(r'class\s+([A-Za-z0-9_\$]+)(?:\s+extends\s+([A-Za-z0-9_\$]+))?')
        for line_num, line in enumerate(lines, 1):
            match = class_re.search(line)
            if match:
                cls_name, base_cls = match.groups()
                result.classes.append(
                    ClassSymbol(
                        name=cls_name,
                        line_start=line_num,
                        line_end=line_num,
                        bases=[base_cls] if base_cls else [],
                    )
                )

        # 3. Extract Functions & Arrow Functions
        func_re = re.compile(
            r'(?:async\s+)?function\s+([A-Za-z0-9_\$]+)\s*\(([^)]*)\)|(?:const|let|var)\s+([A-Za-z0-9_\$]+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>'
        )

        for line_num, line in enumerate(lines, 1):
            match = func_re.search(line)
            if match:
                f1, args1, f2, args2 = match.groups()
                func_name = f1 or f2
                args_str = args1 if f1 else args2
                args_list = [a.strip() for a in args_str.split(",") if a.strip()] if args_str else []
                is_async = "async" in line

                if func_name:
                    result.functions.append(
                        FunctionSymbol(
                            name=func_name,
                            line_start=line_num,
                            line_end=line_num,
                            args=args_list,
                            is_async=is_async,
                        )
                    )

        # 4. Extract Express / API routes
        route_re = re.compile(r'(?:app|router|server)\.(get|post|put|delete|patch)\([\'"]([^\'"]+)[\'"]')
        for line in lines:
            match = route_re.search(line)
            if match:
                method, path = match.groups()
                result.api_routes.append(
                    ApiEndpointSymbol(path=path, http_method=method.upper(), handler="route_handler")
                )

        # 5. Extract Exports
        export_re = re.compile(r'export\s+(?:default\s+)?(?:class|function|const|let|var)?\s*([A-Za-z0-9_\$]+)?')
        for line in lines:
            match = export_re.search(line)
            if match and match.group(1):
                result.exports.append(match.group(1))

        return result
