import os
from pathlib import Path
from typing import Set
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()


class Config:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Default directories and files to exclude during ingestion
    DEFAULT_IGNORE_DIRS: Set[str] = {
        ".git",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        "dist",
        "build",
        "coverage",
        "target",
        "bin",
        "obj",
        ".idea",
        ".vscode",
        ".mypy_cache",
        ".pytest_cache",
    }

    DEFAULT_IGNORE_EXTENSIONS: Set[str] = {
        ".pyc",
        ".pyo",
        ".pyd",
        ".so",
        ".dll",
        ".exe",
        ".bin",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".db",
        ".sqlite",
    }


config = Config()
