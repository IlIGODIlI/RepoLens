from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class NodeType(str, Enum):
    REPOSITORY = "Repository"
    DIRECTORY = "Directory"
    FILE = "File"
    CLASS = "Class"
    FUNCTION = "Function"
    METHOD = "Method"
    VARIABLE = "Variable"
    MODULE = "Module"
    PACKAGE = "Package"
    API = "API"
    ENDPOINT = "Endpoint"
    DATABASE_MODEL = "DatabaseModel"
    DATABASE_TABLE = "DatabaseTable"
    DEPENDENCY = "Dependency"
    TEST = "Test"
    CONFIGURATION = "Configuration"
    DOCUMENTATION = "Documentation"
    GIT_COMMIT = "GitCommit"


class Node(BaseModel):
    id: str
    label: str
    type: NodeType
    properties: Dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "type": self.type.value,
            "properties": self.properties,
        }
