from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QFrame,
)
from PySide6.QtCore import Qt
from typing import Dict, Any
from repolens.core.repository import RepositoryManager
from repolens.gui.threads.query_thread import QueryWorkerThread
from repolens.llm.gemini_provider import GeminiProvider


class QaView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: #0d1117;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        hdr_layout = QHBoxLayout(hdr)
        hdr_layout.setContentsMargins(20, 12, 20, 12)

        title = QLabel("Ask Gemini")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        hdr_layout.addWidget(title)
        hdr_layout.addStretch()

        self.status_lbl = QLabel()
        self._update_llm_status()
        hdr_layout.addWidget(self.status_lbl)

        root.addWidget(hdr)

        # ── Chat display ──────────────────────────────────────────
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet(
            "border: none; background-color: #0d1117; color: #c9d1d9; "
            "font-size: 13px; padding: 16px; line-height: 1.6;"
        )
        self.chat_display.setHtml(
            "<div style='color: #8b949e; padding: 8px;'>"
            "Ask a question about your repository — architecture, dependencies, file functions, or anything else.<br><br>"
            "Gemini reasons over your structured repository graph."
            "</div>"
        )
        root.addWidget(self.chat_display)

        # ── Input row ─────────────────────────────────────────────
        input_widget = QWidget()
        input_widget.setStyleSheet(
            "background-color: #161b22; border-top: 1px solid #21262d;"
        )
        input_layout = QHBoxLayout(input_widget)
        input_layout.setContentsMargins(16, 10, 16, 10)
        input_layout.setSpacing(8)

        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("Ask a question about this repository...")
        self.query_input.returnPressed.connect(self._send_query)
        input_layout.addWidget(self.query_input)

        self.btn_ask = QPushButton("Ask")
        self.btn_ask.setObjectName("PrimaryBtn")
        self.btn_ask.setFixedWidth(72)
        self.btn_ask.setCursor(Qt.PointingHandCursor)
        self.btn_ask.clicked.connect(self._send_query)
        input_layout.addWidget(self.btn_ask)

        root.addWidget(input_widget)

        self.manager: RepositoryManager = None
        self.query_thread: QueryWorkerThread = None

    def set_manager(self, manager: RepositoryManager):
        self.manager = manager
        self._update_llm_status()

    def _update_llm_status(self):
        llm = GeminiProvider()
        if llm.is_connected():
            self.status_lbl.setText("● Gemini connected")
            self.status_lbl.setStyleSheet(
                "color: #3fb950; font-size: 12px; font-weight: 500; border: none; background: transparent;"
            )
        else:
            self.status_lbl.setText("○ Gemini offline")
            self.status_lbl.setStyleSheet(
                "color: #8b949e; font-size: 12px; border: none; background: transparent;"
            )

    def _send_query(self):
        query = self.query_input.text().strip()
        if not query or not self.manager:
            return
        self.query_input.clear()
        self.btn_ask.setEnabled(False)
        self.btn_ask.setText("...")

        self.chat_display.append(
            f"<div style='margin-top: 14px; padding: 0;'>"
            f"<span style='font-weight: 600; color: #f0f6fc;'>You</span><br>"
            f"{query}</div>"
        )
        self.chat_display.append(
            "<div style='color: #8b949e; font-size: 12px; margin-top: 4px;'>"
            "Retrieving graph context and reasoning...</div>"
        )

        self.query_thread = QueryWorkerThread(self.manager, query)
        self.query_thread.finished.connect(self._on_query_finished)
        self.query_thread.failed.connect(self._on_query_failed)
        self.query_thread.start()

    def _on_query_finished(self, result: Dict[str, Any]):
        self.btn_ask.setEnabled(True)
        self.btn_ask.setText("Ask")

        answer_html = (
            result["answer"]
            .replace("\n\n", "<br><br>")
            .replace("\n", "<br>")
        )
        retrieved_files = result.get("retrieved_files", [])
        ctx_note = ""
        if retrieved_files:
            file_tags = "  ".join(
                [f"<code style='background:#21262d; color:#58a6ff; padding:1px 4px; border-radius:3px;'>{f}</code>"
                 for f in retrieved_files[:6]]
            )
            ctx_note = (
                f"<div style='margin-top: 8px; font-size: 11px; color: #8b949e;'>"
                f"Context: {result['matched_nodes_count']} nodes · {file_tags}</div>"
            )

        self.chat_display.append(
            f"<div style='background-color: #161b22; border-left: 2px solid #58a6ff; "
            f"padding: 12px 14px; margin-top: 8px; border-radius: 0 4px 4px 0;'>"
            f"<span style='font-weight: 600; color: #f0f6fc;'>Gemini</span><br>"
            f"<div style='margin-top: 6px; color: #c9d1d9;'>{answer_html}</div>"
            f"{ctx_note}"
            f"</div>"
        )

    def _on_query_failed(self, err_msg: str):
        self.btn_ask.setEnabled(True)
        self.btn_ask.setText("Ask")
        self.chat_display.append(
            f"<div style='color: #f85149; margin-top: 8px; font-size: 12px;'>Error: {err_msg}</div>"
        )
