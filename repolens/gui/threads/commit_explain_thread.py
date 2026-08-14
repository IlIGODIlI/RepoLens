from datetime import datetime
from PySide6.QtCore import QThread, Signal
from typing import Dict, Any
from repolens.core.repository import RepositoryManager
from repolens.git.git_intelligence import GitIntelligence
from repolens.llm.gemini_provider import GeminiProvider


class CommitExplainWorkerThread(QThread):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, manager: RepositoryManager, commit: Dict[str, Any]):
        super().__init__()
        self.manager = manager
        self.commit = commit

    def run(self):
        try:
            commit_sha = self.commit["sha"]

            # 1. Check persistent SQLite cache
            cached_analysis = self.manager.db.get_commit_analysis(commit_sha)
            if cached_analysis:
                self.finished.emit(cached_analysis)
                return

            # 2. Collect Level-1 & Level-2 Verified Facts
            git_intel = GitIntelligence(self.manager.repo_path, self.manager.graph_engine)
            details = git_intel.get_commit_details(commit_sha)
            symbol_diffs = git_intel.extract_symbol_diffs(commit_sha, details["changed_files"])
            graph_impact = git_intel.get_graph_dependency_impact(details["changed_files"])

            # 3. Format Prompt for Gemini
            prompt = (
                f"### COMMIT METADATA ###\n"
                f"- SHA: {commit_sha}\n"
                f"- Author: {self.commit['author']}\n"
                f"- Date: {self.commit['date']}\n"
                f"- Message: {self.commit['message']}\n"
                f"- Line Changes: +{details['insertions']} / -{details['deletions']}\n\n"

                f"### VERIFIED SYMBOL DIFFS ###\n"
                f"- Added Symbols: {symbol_diffs['added_symbols']}\n"
                f"- Modified Symbols: {symbol_diffs['modified_symbols']}\n"
                f"- Removed Symbols: {symbol_diffs['removed_symbols']}\n\n"

                f"### REPOSITORY GRAPH DEPENDENCY IMPACT ###\n"
                f"- Directly Impacted Files: {graph_impact['directly_affected_files']}\n"
                f"- Indirectly Impacted Files: {graph_impact['indirectly_affected_files']}\n\n"

                f"### ACTUAL GIT DIFF (TRUNCATED) ###\n"
                f"```diff\n{details['diff_text'][:2500]}\n```\n\n"

                "Explain what this commit changed, its architectural impact, and any potential risks. "
                "Explicitly separate verified code facts from inferences."
            )

            system_instruction = (
                "You are RepoLens Git Evolution Intelligence. "
                "Analyze the provided Git diff, symbol diffs, and repository graph impact. "
                "Structure your response with: ## What Changed, ## Symbol-Level Changes, ## Architecture Impact, ## Dependency Impact, ## Potential Risks, and ## Summary."
            )

            llm = GeminiProvider()
            explanation = llm.generate_response(prompt, system_instruction)

            result = {
                "commit_sha": commit_sha,
                "commit_message": self.commit["message"],
                "author": self.commit["author"],
                "date": self.commit["date"],
                "explanation": explanation,
                "details": details,
                "symbol_diffs": symbol_diffs,
                "graph_impact": graph_impact,
                "cached": False,
            }

            # 4. Save to persistent cache
            self.manager.db.save_commit_analysis(commit_sha, result, datetime.now().isoformat())

            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
