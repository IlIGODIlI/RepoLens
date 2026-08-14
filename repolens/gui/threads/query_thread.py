from PySide6.QtCore import QThread, Signal
from typing import Dict, Any
from repolens.core.repository import RepositoryManager
from repolens.context.retriever import ContextRetriever
from repolens.llm.gemini_provider import GeminiProvider


class QueryWorkerThread(QThread):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, manager: RepositoryManager, query_text: str):
        super().__init__()
        self.manager = manager
        self.query_text = query_text

    def run(self):
        try:
            if self.manager.graph_engine.graph.number_of_nodes() == 0:
                self.manager.scan_and_ingest()

            retriever = ContextRetriever(self.manager.repo_path, self.manager.graph_engine)
            ctx = retriever.build_context(self.query_text)

            llm = GeminiProvider()
            system_prompt = (
                "You are RepoLens, a native repository intelligence desktop tool. "
                "Use the provided graph relationships, symbol structure, and source code context to answer the developer's question accurately. "
                "Be concise, technical, and refer directly to files, functions, and architecture where appropriate."
            )

            full_prompt = f"{ctx['context_prompt']}\n\nUSER QUESTION: {self.query_text}"
            answer = llm.generate_response(prompt=full_prompt, system_instruction=system_prompt)

            self.finished.emit({
                "query": self.query_text,
                "answer": answer,
                "retrieved_files": ctx["retrieved_files"],
                "matched_nodes_count": ctx["matched_node_count"],
            })
        except Exception as e:
            self.failed.emit(str(e))
