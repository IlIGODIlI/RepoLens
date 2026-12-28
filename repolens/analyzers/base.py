from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class FunctionSymbol(BaseModel):
    name: str
    line_start: int
    line_end: int
    args: List[str] = Field(default_factory=list)
    is_async: bool = False
    docstring: Optional[str] = None


class ClassSymbol(BaseModel):
    name: str
    line_start: int
    line_end: int
    bases: List[str] = Field(default_factory=list)
    methods: List[FunctionSymbol] = Field(default_factory=list)
    docstring: Optional[str] = None


class ImportSymbol(BaseModel):
    module: str
    name: Optional[str] = None
    alias: Optional[str] = None


class CallSymbol(BaseModel):
    callee: str
    # "func", "Class.method", or None for module-level code
    caller: Optional[str] = None
    # "self" in self.save(), "db" in db.save(), None for a bare call
    receiver: Optional[str] = None
    line: int = 0


class ApiEndpointSymbol(BaseModel):
    path: str
    http_method: str
    handler: str


class DatabaseModelSymbol(BaseModel):
    name: str
    table_name: Optional[str] = None
    fields: List[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    file_path: str
    language: str
    classes: List[ClassSymbol] = Field(default_factory=list)
    functions: List[FunctionSymbol] = Field(default_factory=list)
    imports: List[ImportSymbol] = Field(default_factory=list)
    exports: List[str] = Field(default_factory=list)
    calls: List[CallSymbol] = Field(default_factory=list)
    api_routes: List[ApiEndpointSymbol] = Field(default_factory=list)
    database_models: List[DatabaseModelSymbol] = Field(default_factory=list)


class BaseAnalyzer(ABC):
    @abstractmethod
    def supports_file(self, file_path: Path) -> bool:
        """Return True if this analyzer handles the given file type."""
        pass

    @abstractmethod
    def analyze(self, file_path: Path, code_content: str, rel_path: str) -> AnalysisResult:
        """Parse source code content and extract structured symbols & relationships."""
        pass
