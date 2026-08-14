from enum import Enum
from typing import Dict, Any


class ContextBudgetLevel(str, Enum):
    COMPACT = "Compact"
    BALANCED = "Balanced"
    DETAILED = "Detailed"
    FULL = "Full"


class ContextBudgetConfig:
    # Character & snippet line caps per budget level
    PRESETS: Dict[ContextBudgetLevel, Dict[str, Any]] = {
        ContextBudgetLevel.COMPACT: {
            "max_snippet_lines_per_file": 30,
            "max_files_for_snippets": 3,
            "include_subgraph_depth": 1,
            "max_symbols_list": 15,
            "recommended_target": "5,000 - 10,000 tokens",
        },
        ContextBudgetLevel.BALANCED: {
            "max_snippet_lines_per_file": 80,
            "max_files_for_snippets": 8,
            "include_subgraph_depth": 1,
            "max_symbols_list": 30,
            "recommended_target": "15,000 - 25,000 tokens (Recommended)",
        },
        ContextBudgetLevel.DETAILED: {
            "max_snippet_lines_per_file": 180,
            "max_files_for_snippets": 18,
            "include_subgraph_depth": 2,
            "max_symbols_list": 60,
            "recommended_target": "30,000 - 50,000 tokens",
        },
        ContextBudgetLevel.FULL: {
            "max_snippet_lines_per_file": 500,
            "max_files_for_snippets": 50,
            "include_subgraph_depth": 2,
            "max_symbols_list": 150,
            "recommended_target": "75,000+ tokens",
        },
    }

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Estimate token count for LLMs (~4 characters per token average)."""
        if not text:
            return 0
        return max(1, len(text) // 4)
