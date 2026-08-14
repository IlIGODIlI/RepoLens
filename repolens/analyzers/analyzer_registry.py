from pathlib import Path
from typing import List, Optional
from repolens.analyzers.base import BaseAnalyzer, AnalysisResult
from repolens.analyzers.python_analyzer import PythonAnalyzer
from repolens.analyzers.js_ts_analyzer import JsTsAnalyzer
from repolens.analyzers.java_analyzer import JavaAnalyzer


class AnalyzerRegistry:
    def __init__(self):
        self.analyzers: List[BaseAnalyzer] = [
            PythonAnalyzer(),
            JsTsAnalyzer(),
            JavaAnalyzer(),
        ]

    def register_analyzer(self, analyzer: BaseAnalyzer):
        self.analyzers.insert(0, analyzer)

    def get_analyzer_for_file(self, file_path: Path) -> Optional[BaseAnalyzer]:
        for analyzer in self.analyzers:
            if analyzer.supports_file(file_path):
                return analyzer
        return None

    def analyze_file(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        analyzer = self.get_analyzer_for_file(file_path)
        if analyzer:
            return analyzer.analyze(file_path, code_content, rel_path)
        # Default fallback for generic text/config files
        ext = file_path.suffix.lower()
        return AnalysisResult(file_path=rel_path, language=ext.lstrip(".") or "plaintext")


analyzer_registry = AnalyzerRegistry()
