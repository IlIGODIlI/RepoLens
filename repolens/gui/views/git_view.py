from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QTextEdit,
    QPlainTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QSplitter,
    QFrame,
)
from PySide6.QtCore import Qt
from typing import Dict, List, Any, Optional

from repolens.core.repository import RepositoryManager
from repolens.git.git_intelligence import GitIntelligence
from repolens.gui.threads.commit_explain_thread import CommitExplainWorkerThread


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #8b949e; letter-spacing: 0.5px; "
        "border: none; background: transparent; padding: 0; margin: 0;"
    )
    return lbl


class GitView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager: Optional[RepositoryManager] = None
        self.git_intel: Optional[GitIntelligence] = None
        self.commits: List[Dict[str, Any]] = []
        self.selected_commit: Optional[Dict[str, Any]] = None
        self.explain_thread: Optional[CommitExplainWorkerThread] = None

        self.setStyleSheet("background-color: #0d1117;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        hdr_layout = QHBoxLayout(hdr)
        hdr_layout.setContentsMargins(20, 12, 20, 12)

        title = QLabel("Git History")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        hdr_layout.addWidget(title)
        hdr_layout.addStretch()

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.load_git_history)
        hdr_layout.addWidget(self.btn_refresh)

        root.addWidget(hdr)

        # ── Splitter ──────────────────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        # Left panel: commit list
        left_widget = QWidget()
        left_widget.setStyleSheet("background-color: #0d1117; border-right: 1px solid #21262d;")
        left_widget.setMinimumWidth(260)
        left_widget.setMaximumWidth(340)
        left_v = QVBoxLayout(left_widget)
        left_v.setContentsMargins(12, 12, 12, 12)
        left_v.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter commits...")
        self.search_input.textChanged.connect(self._filter_commits)
        left_v.addWidget(self.search_input)

        self.commit_list = QListWidget()
        self.commit_list.setStyleSheet(
            "QListWidget { border: none; background: transparent; font-size: 13px; }"
            "QListWidget::item { padding: 10px 8px; border-bottom: 1px solid #21262d; color: #c9d1d9; border-radius: 0; }"
            "QListWidget::item:hover { background-color: #161b22; }"
            "QListWidget::item:selected { background-color: #1f2937; color: #58a6ff; border-left: 2px solid #58a6ff; }"
        )
        self.commit_list.currentRowChanged.connect(self._on_commit_selected)
        left_v.addWidget(self.commit_list)

        splitter.addWidget(left_widget)

        # Right panel: commit detail
        right_widget = QWidget()
        right_widget.setStyleSheet("background-color: #0d1117;")
        right_v = QVBoxLayout(right_widget)
        right_v.setContentsMargins(0, 0, 0, 0)
        right_v.setSpacing(0)

        # Commit header info
        self.detail_header = QWidget()
        self.detail_header.setStyleSheet(
            "background-color: #161b22; border-bottom: 1px solid #21262d;"
        )
        dh_layout = QVBoxLayout(self.detail_header)
        dh_layout.setContentsMargins(20, 16, 20, 16)
        dh_layout.setSpacing(4)

        top_row = QHBoxLayout()
        self.lbl_commit_msg = QLabel("Select a commit")
        self.lbl_commit_msg.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        top_row.addWidget(self.lbl_commit_msg)
        top_row.addStretch()

        self.btn_explain = QPushButton("Explain with Gemini")
        self.btn_explain.setObjectName("PrimaryBtn")
        self.btn_explain.setCursor(Qt.PointingHandCursor)
        self.btn_explain.clicked.connect(self._explain_current_commit)
        top_row.addWidget(self.btn_explain)

        dh_layout.addLayout(top_row)

        self.lbl_commit_meta = QLabel("")
        self.lbl_commit_meta.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        dh_layout.addWidget(self.lbl_commit_meta)

        right_v.addWidget(self.detail_header)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabWidget::pane { border: none; } QTabBar::tab { padding: 8px 16px; }")

        # Tab 1: Overview / Gemini
        self.overview_edit = QTextEdit()
        self.overview_edit.setReadOnly(True)
        self.overview_edit.setStyleSheet(
            "border: none; background-color: #0d1117; color: #c9d1d9; "
            "font-size: 13px; padding: 16px; line-height: 1.6;"
        )
        self.tabs.addTab(self.overview_edit, "Overview")

        # Tab 2: Symbol Changes
        self.symbol_tree = QTreeWidget()
        self.symbol_tree.setHeaderLabels(["Change", "Kind", "Name", "File"])
        self.symbol_tree.header().setDefaultSectionSize(140)
        self.symbol_tree.setStyleSheet(
            "border: none; background: #0d1117; font-size: 12px; color: #c9d1d9;"
        )
        self.tabs.addTab(self.symbol_tree, "Symbols")

        # Tab 3: Graph Impact
        self.impact_tree = QTreeWidget()
        self.impact_tree.setHeaderLabels(["Impact", "File"])
        self.impact_tree.header().setDefaultSectionSize(160)
        self.impact_tree.setStyleSheet(
            "border: none; background: #0d1117; font-size: 12px; color: #c9d1d9;"
        )
        self.tabs.addTab(self.impact_tree, "Impact")

        # Tab 4: Diff
        self.diff_edit = QPlainTextEdit()
        self.diff_edit.setReadOnly(True)
        self.diff_edit.setStyleSheet(
            "font-family: 'Consolas', 'Fira Code', 'Courier New', monospace; font-size: 12px; "
            "background-color: #161b22; border: none; color: #c9d1d9; padding: 16px; line-height: 1.5;"
        )
        self.tabs.addTab(self.diff_edit, "Diff")

        right_v.addWidget(self.tabs)
        splitter.addWidget(right_widget)
        splitter.setSizes([290, 710])
        root.addWidget(splitter)

    # ------------------------------------------------------------------
    def set_manager(self, manager: RepositoryManager):
        self.manager = manager
        self.git_intel = GitIntelligence(manager.repo_path, manager.graph_engine)
        self.load_git_history()

    def load_git_history(self):
        if not self.git_intel:
            return
        self.commits = self.git_intel.get_commit_history(max_count=50)
        self._populate_commit_list(self.commits)

    def _populate_commit_list(self, commit_list: List[Dict[str, Any]]):
        self.commit_list.clear()
        for c in commit_list:
            sha = c["short_sha"]
            msg = c["message"]
            date = c.get("date", "")
            item_text = f"{sha}  {msg}\n  {date}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, c)
            self.commit_list.addItem(item)
        if commit_list:
            self.commit_list.setCurrentRow(0)

    def _filter_commits(self, query: str):
        q = query.strip().lower()
        if not q:
            self._populate_commit_list(self.commits)
        else:
            filtered = [
                c for c in self.commits
                if q in c["message"].lower() or q in c["author"].lower() or q in c["sha"].lower()
            ]
            self._populate_commit_list(filtered)

    def _on_commit_selected(self, row: int):
        item = self.commit_list.currentItem()
        if not item or not self.git_intel:
            return

        c = item.data(Qt.UserRole)
        self.selected_commit = c
        self.lbl_commit_msg.setText(f"{c['short_sha']} — {c['message']}")

        details = self.git_intel.get_commit_details(c["sha"])
        symbol_diffs = self.git_intel.extract_symbol_diffs(c["sha"], details["changed_files"])
        graph_impact = self.git_intel.get_graph_dependency_impact(details["changed_files"])

        meta = (
            f"{c['author']} · {c['date']} · "
            f"{len(details['changed_files'])} files · "
            f"+{details['insertions']} / −{details['deletions']}"
        )
        self.lbl_commit_meta.setText(meta)

        # Overview tab
        cached_analysis = self.manager.db.get_commit_analysis(c["sha"])
        if cached_analysis:
            self._render_explanation(cached_analysis["explanation"], is_cached=True)
        else:
            self.overview_edit.setHtml(
                f"<div style='color: #c9d1d9; padding: 4px;'>"
                f"<p><b>Files changed:</b> {len(details['changed_files'])}</p>"
                f"<p><b>Symbols:</b> {len(symbol_diffs['added_symbols'])} added, "
                f"{len(symbol_diffs['modified_symbols'])} modified, "
                f"{len(symbol_diffs['removed_symbols'])} removed.</p>"
                f"<p><b>Graph impact:</b> {graph_impact['total_impacted_count']} files affected.</p>"
                f"<p style='color: #58a6ff; margin-top: 12px;'>Click <b>Explain with Gemini</b> for architectural analysis.</p>"
                f"</div>"
            )

        # Symbols tab
        self.symbol_tree.clear()
        for s in symbol_diffs["added_symbols"]:
            self.symbol_tree.addTopLevelItem(QTreeWidgetItem(["+ Added", s["kind"], s["name"], s["file_path"]]))
        for s in symbol_diffs["modified_symbols"]:
            self.symbol_tree.addTopLevelItem(QTreeWidgetItem(["~ Modified", s["kind"], s["name"], s["file_path"]]))
        for s in symbol_diffs["removed_symbols"]:
            self.symbol_tree.addTopLevelItem(QTreeWidgetItem(["− Removed", s["kind"], s["name"], s["file_path"]]))

        # Impact tab
        self.impact_tree.clear()
        for f in graph_impact["directly_affected_files"]:
            self.impact_tree.addTopLevelItem(QTreeWidgetItem(["Direct", f]))
        for f in graph_impact["indirectly_affected_files"]:
            self.impact_tree.addTopLevelItem(QTreeWidgetItem(["Indirect", f]))

        # Diff tab
        self.diff_edit.setPlainText(details["diff_text"])

    def _explain_current_commit(self):
        if not self.selected_commit or not self.manager:
            return
        self.btn_explain.setEnabled(False)
        self.btn_explain.setText("Analyzing...")
        self.overview_edit.setHtml(
            "<div style='color: #58a6ff; padding: 4px;'>"
            "Analyzing with Gemini — analyzing diff, symbols, and repository graph..."
            "</div>"
        )
        self.explain_thread = CommitExplainWorkerThread(self.manager, self.selected_commit)
        self.explain_thread.finished.connect(self._on_explain_finished)
        self.explain_thread.failed.connect(self._on_explain_failed)
        self.explain_thread.start()

    def _on_explain_finished(self, result: Dict[str, Any]):
        self.btn_explain.setEnabled(True)
        self.btn_explain.setText("Explain with Gemini")
        self._render_explanation(result["explanation"], is_cached=result.get("cached", False))

    def _on_explain_failed(self, err_msg: str):
        self.btn_explain.setEnabled(True)
        self.btn_explain.setText("Explain with Gemini")
        self.overview_edit.setHtml(
            f"<div style='color: #f85149; padding: 4px;'>Error: {err_msg}</div>"
        )

    def _render_explanation(self, explanation_text: str, is_cached: bool = False):
        cached_note = ""
        if is_cached:
            cached_note = "<p style='color: #8b949e; font-size: 11px; margin-bottom: 12px;'>Cached analysis</p>"
        formatted = (
            explanation_text
            .replace("\n\n", "<br><br>")
            .replace("\n", "<br>")
            .replace("## ", "<h3 style='color: #f0f6fc; margin: 12px 0 4px;'>")
            .replace("### ", "<h4 style='color: #c9d1d9; margin: 10px 0 4px;'>")
        )
        self.overview_edit.setHtml(
            f"<div style='line-height: 1.6; padding: 4px; color: #c9d1d9; font-size: 13px;'>"
            f"{cached_note}{formatted}</div>"
        )
