from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QButtonGroup,
    QPlainTextEdit,
    QFileDialog,
    QMessageBox,
    QApplication,
    QFrame,
)
from PySide6.QtCore import Qt, Signal
from typing import Optional

from repolens.core.repository import RepositoryManager
from repolens.context.generator import RepositoryContextGenerator
from repolens.context.budget import ContextBudgetLevel, ContextBudgetConfig


def _divider() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("background-color: #21262d; border: none; max-height: 1px; margin: 0;")
    return f


class ContextView(QWidget):
    context_copied = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager: Optional[RepositoryManager] = None
        self.current_markdown: str = ""
        self.current_tokens: int = 0
        self.active_budget: ContextBudgetLevel = ContextBudgetLevel.BALANCED

        self.setStyleSheet("background-color: #0d1117;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        hdr_layout = QHBoxLayout(hdr)
        hdr_layout.setContentsMargins(20, 12, 20, 12)
        hdr_layout.setSpacing(12)

        title = QLabel("Repository Context")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        hdr_layout.addWidget(title)

        hdr_layout.addStretch()

        self.token_lbl = QLabel("0 tokens")
        self.token_lbl.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        hdr_layout.addWidget(self.token_lbl)

        self.btn_export = QPushButton("Export")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.clicked.connect(self.export_markdown_file)
        hdr_layout.addWidget(self.btn_export)

        self.btn_copy = QPushButton("Copy Context")
        self.btn_copy.setObjectName("PrimaryBtn")
        self.btn_copy.setCursor(Qt.PointingHandCursor)
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        hdr_layout.addWidget(self.btn_copy)

        root.addWidget(hdr)

        # ── Controls row ──────────────────────────────────────────
        ctrl_row = QWidget()
        ctrl_row.setStyleSheet(
            "background-color: #161b22; border-bottom: 1px solid #21262d;"
        )
        ctrl_layout = QHBoxLayout(ctrl_row)
        ctrl_layout.setContentsMargins(20, 10, 20, 10)
        ctrl_layout.setSpacing(20)

        lbl_mode = QLabel("Context size:")
        lbl_mode.setStyleSheet(
            "font-size: 12px; font-weight: 600; color: #c9d1d9; border: none; background: transparent;"
        )
        ctrl_layout.addWidget(lbl_mode)

        self.btn_group = QButtonGroup(self)
        self.radio_compact = QRadioButton("Compact")
        self.radio_balanced = QRadioButton("Balanced")
        self.radio_detailed = QRadioButton("Detailed")
        self.radio_full = QRadioButton("Full")
        self.radio_balanced.setChecked(True)

        for i, (radio, level) in enumerate([
            (self.radio_compact, ContextBudgetLevel.COMPACT),
            (self.radio_balanced, ContextBudgetLevel.BALANCED),
            (self.radio_detailed, ContextBudgetLevel.DETAILED),
            (self.radio_full, ContextBudgetLevel.FULL),
        ]):
            self.btn_group.addButton(radio, i)
            ctrl_layout.addWidget(radio)

        self.btn_group.idClicked.connect(self._on_preset_changed)

        ctrl_layout.addStretch()

        self.btn_regen = QPushButton("Regenerate")
        self.btn_regen.setCursor(Qt.PointingHandCursor)
        self.btn_regen.clicked.connect(self.generate_context_preview)
        ctrl_layout.addWidget(self.btn_regen)

        root.addWidget(ctrl_row)

        # ── Description strip ─────────────────────────────────────
        desc_strip = QWidget()
        desc_strip.setStyleSheet("background-color: #0d1117; border-bottom: 1px solid #21262d;")
        desc_layout = QHBoxLayout(desc_strip)
        desc_layout.setContentsMargins(20, 8, 20, 8)
        desc = QLabel(
            "Generate a portable text summary of this repository that can be pasted into ChatGPT, Claude, Gemini, or any LLM."
        )
        desc.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        desc.setWordWrap(True)
        desc_layout.addWidget(desc)
        root.addWidget(desc_strip)

        # ── Preview ───────────────────────────────────────────────
        self.preview_edit = QPlainTextEdit()
        self.preview_edit.setReadOnly(True)
        self.preview_edit.setStyleSheet(
            "font-family: 'Consolas', 'Fira Code', 'Courier New', monospace; font-size: 12px; "
            "background-color: #161b22; border: none; color: #c9d1d9; padding: 16px; line-height: 1.4;"
        )
        root.addWidget(self.preview_edit)

    # ------------------------------------------------------------------
    def set_manager(self, manager: RepositoryManager):
        self.manager = manager
        self.generate_context_preview()

    def _on_preset_changed(self, button_id: int):
        levels = [
            ContextBudgetLevel.COMPACT,
            ContextBudgetLevel.BALANCED,
            ContextBudgetLevel.DETAILED,
            ContextBudgetLevel.FULL,
        ]
        self.active_budget = levels[button_id]
        self.generate_context_preview()

    def generate_context_preview(self):
        if not self.manager:
            return
        gen = RepositoryContextGenerator(
            repo_path=self.manager.repo_path,
            graph_engine=self.manager.graph_engine,
            git_manager=self.manager.git_manager,
        )
        md, tokens = gen.generate_context(budget_level=self.active_budget, enrich_with_llm=False)
        self.current_markdown = md
        self.current_tokens = tokens
        self.preview_edit.setPlainText(md)
        self.token_lbl.setText(f"{tokens:,} tokens · {self.active_budget.value}")

    def copy_to_clipboard(self):
        if not self.current_markdown:
            self.generate_context_preview()
        if self.current_markdown:
            clipboard = QApplication.clipboard()
            clipboard.setText(self.current_markdown)
            self.context_copied.emit()
            QMessageBox.information(
                self,
                "Copied",
                f"Repository context ({self.current_tokens:,} tokens) copied to clipboard.\n\n"
                "Paste into ChatGPT, Claude, Gemini, or any LLM.",
            )

    def export_markdown_file(self):
        if not self.current_markdown:
            self.generate_context_preview()
        if not self.current_markdown:
            return
        default_name = f"{self.manager.repo_id}_context.md" if self.manager else "repository_context.md"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Repository Context",
            default_name,
            "Markdown Files (*.md);;Text Files (*.txt);;All Files (*)",
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(self.current_markdown)
                QMessageBox.information(self, "Exported", f"Context exported to:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"Failed to save:\n{str(e)}")
