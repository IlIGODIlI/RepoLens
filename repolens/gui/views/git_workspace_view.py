from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QPlainTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QSplitter,
    QFrame,
    QSizePolicy,
    QMessageBox,
    QLineEdit,
    QTextEdit,
)
from PySide6.QtCore import Qt, Signal
from typing import Optional

from repolens.core.repository import RepositoryManager
from repolens.git.git_service import GitService
from repolens.gui.dialogs.git_confirm_dialog import GitConfirmDialog


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #8b949e; letter-spacing: 0.5px; "
        "border: none; background: transparent; padding: 0; margin: 0;"
    )
    return lbl


def _divider() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("background-color: #21262d; border: none; max-height: 1px; margin: 2px 0;")
    return f


class GitWorkspaceView(QWidget):
    workspace_updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager: Optional[RepositoryManager] = None
        self.git_service: Optional[GitService] = None
        self.current_selected_file: Optional[str] = None
        self.current_is_staged: bool = False

        self.setStyleSheet("background-color: #0d1117;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Branch / Status Header ────────────────────────────────
        self.hdr = QWidget()
        self.hdr.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        hdr_layout = QHBoxLayout(self.hdr)
        hdr_layout.setContentsMargins(20, 12, 20, 12)
        hdr_layout.setSpacing(12)

        self.lbl_branch = QLabel("main")
        self.lbl_branch.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #58a6ff; border: none; background: transparent;"
        )
        hdr_layout.addWidget(self.lbl_branch)

        self.lbl_sync_status = QLabel("")
        self.lbl_sync_status.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        hdr_layout.addWidget(self.lbl_sync_status)

        hdr_layout.addStretch()

        self.btn_fetch = QPushButton("Fetch")
        self.btn_fetch.setCursor(Qt.PointingHandCursor)
        self.btn_fetch.clicked.connect(self._fetch_remote)
        hdr_layout.addWidget(self.btn_fetch)

        self.btn_pull = QPushButton("Pull")
        self.btn_pull.setCursor(Qt.PointingHandCursor)
        self.btn_pull.clicked.connect(self._pull_remote)
        hdr_layout.addWidget(self.btn_pull)

        self.btn_push = QPushButton("Push")
        self.btn_push.setObjectName("PrimaryBtn")
        self.btn_push.setCursor(Qt.PointingHandCursor)
        self.btn_push.clicked.connect(self._push_remote)
        hdr_layout.addWidget(self.btn_push)

        root.addWidget(self.hdr)

        # ── Main Splitter ─────────────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        # Left: file list + commit panel
        left_widget = QWidget()
        left_widget.setStyleSheet("background-color: #0d1117; border-right: 1px solid #21262d;")
        left_widget.setMinimumWidth(280)
        left_widget.setMaximumWidth(360)
        left_v = QVBoxLayout(left_widget)
        left_v.setContentsMargins(16, 16, 16, 16)
        left_v.setSpacing(10)

        # Changes section
        ch_row = QHBoxLayout()
        ch_row.addWidget(_section_label("CHANGES"))
        ch_row.addStretch()
        self.btn_stage_all = QPushButton("Stage All")
        self.btn_stage_all.setCursor(Qt.PointingHandCursor)
        self.btn_stage_all.clicked.connect(self._stage_all)
        ch_row.addWidget(self.btn_stage_all)
        left_v.addLayout(ch_row)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(2)
        self.tree.setColumnWidth(0, 180)
        self.tree.setStyleSheet(
            "QTreeWidget { border: 1px solid #21262d; border-radius: 5px; font-size: 13px; background: #161b22; }"
            "QTreeWidget::item { padding: 4px 6px; color: #c9d1d9; }"
            "QTreeWidget::item:hover { background-color: #21262d; }"
            "QTreeWidget::item:selected { background-color: #1f2937; color: #58a6ff; }"
        )
        self.tree.itemSelectionChanged.connect(self._on_file_selected)
        left_v.addWidget(self.tree)

        # Staging buttons
        stage_row = QHBoxLayout()
        self.btn_stage_sel = QPushButton("Stage")
        self.btn_stage_sel.setCursor(Qt.PointingHandCursor)
        self.btn_stage_sel.clicked.connect(self._stage_selected)
        stage_row.addWidget(self.btn_stage_sel)

        self.btn_unstage_sel = QPushButton("Unstage")
        self.btn_unstage_sel.setCursor(Qt.PointingHandCursor)
        self.btn_unstage_sel.clicked.connect(self._unstage_selected)
        stage_row.addWidget(self.btn_unstage_sel)

        self.btn_unstage_all = QPushButton("Unstage All")
        self.btn_unstage_all.setCursor(Qt.PointingHandCursor)
        self.btn_unstage_all.clicked.connect(self._unstage_all)
        stage_row.addWidget(self.btn_unstage_all)

        left_v.addLayout(stage_row)

        left_v.addWidget(_divider())

        # Commit area
        left_v.addWidget(_section_label("COMMIT"))

        self.lbl_staged_summary = QLabel("0 files staged")
        self.lbl_staged_summary.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        left_v.addWidget(self.lbl_staged_summary)

        self.commit_msg_input = QLineEdit()
        self.commit_msg_input.setPlaceholderText("Commit message...")
        left_v.addWidget(self.commit_msg_input)

        commit_btns = QHBoxLayout()
        self.btn_ai_msg = QPushButton("Suggest")
        self.btn_ai_msg.setToolTip("Generate commit message with Gemini")
        self.btn_ai_msg.setCursor(Qt.PointingHandCursor)
        self.btn_ai_msg.clicked.connect(self._generate_ai_commit_message)
        commit_btns.addWidget(self.btn_ai_msg)

        self.btn_commit = QPushButton("Commit")
        self.btn_commit.setObjectName("PrimaryBtn")
        self.btn_commit.setCursor(Qt.PointingHandCursor)
        self.btn_commit.clicked.connect(self._commit_changes)
        commit_btns.addWidget(self.btn_commit)

        left_v.addLayout(commit_btns)

        left_v.addWidget(_divider())

        # Activity log
        left_v.addWidget(_section_label("ACTIVITY"))
        self.activity_log = QTextEdit()
        self.activity_log.setMaximumHeight(72)
        self.activity_log.setReadOnly(True)
        self.activity_log.setStyleSheet(
            "font-family: 'Consolas', monospace; font-size: 11px; "
            "background-color: #161b22; border: 1px solid #21262d; "
            "border-radius: 4px; color: #8b949e; padding: 6px;"
        )
        left_v.addWidget(self.activity_log)

        splitter.addWidget(left_widget)

        # Right: diff viewer
        right_widget = QWidget()
        right_widget.setStyleSheet("background-color: #0d1117;")
        right_v = QVBoxLayout(right_widget)
        right_v.setContentsMargins(16, 16, 16, 16)
        right_v.setSpacing(8)

        self.diff_label = QLabel("Select a file to preview its diff")
        self.diff_label.setStyleSheet(
            "font-size: 12px; color: #8b949e; font-weight: 500; "
            "border: none; background: transparent;"
        )
        right_v.addWidget(self.diff_label)

        self.diff_edit = QPlainTextEdit()
        self.diff_edit.setReadOnly(True)
        self.diff_edit.setStyleSheet(
            "font-family: 'Consolas', 'Fira Code', 'Courier New', monospace; font-size: 12px; "
            "background-color: #161b22; border: 1px solid #21262d; border-radius: 5px; "
            "color: #c9d1d9; padding: 12px; line-height: 1.5;"
        )
        right_v.addWidget(self.diff_edit)

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 700])
        root.addWidget(splitter)

    def set_manager(self, manager: RepositoryManager):
        self.manager = manager
        self.git_service = GitService(manager.repo_path)
        self.refresh_status()

    def _log_activity(self, msg: str):
        self.activity_log.append(msg)

    def refresh_status(self):
        if not self.git_service:
            return

        status = self.git_service.get_detailed_status()
        self.lbl_branch.setText(status["branch"])

        ahead = status["ahead"]
        behind = status["behind"]
        parts = []
        if ahead:
            parts.append(f"↑ {ahead} ahead")
        if behind:
            parts.append(f"↓ {behind} behind")
        if not parts:
            parts = ["up to date"]
        self.lbl_sync_status.setText("  ·  ".join(parts))

        self.tree.clear()

        staged_root = QTreeWidgetItem(["Staged", f"{len(status['staged_files'])}"])
        staged_root.setExpanded(True)
        staged_root.setFirstColumnSpanned(False)
        for s in status["staged_files"]:
            prefix = self._status_prefix(s["status"])
            item = QTreeWidgetItem([f"{prefix}  {s['file_path']}", "staged"])
            item.setData(0, Qt.UserRole, (s["file_path"], True))
            staged_root.addChild(item)
        self.tree.addTopLevelItem(staged_root)

        unstaged_count = len(status["unstaged_files"]) + len(status["untracked_files"])
        unstaged_root = QTreeWidgetItem(["Unstaged / Untracked", f"{unstaged_count}"])
        unstaged_root.setExpanded(True)
        for u in status["unstaged_files"]:
            prefix = self._status_prefix(u["status"])
            item = QTreeWidgetItem([f"{prefix}  {u['file_path']}", u["status"]])
            item.setData(0, Qt.UserRole, (u["file_path"], False))
            unstaged_root.addChild(item)
        for f_path in status["untracked_files"]:
            item = QTreeWidgetItem([f"?  {f_path}", "untracked"])
            item.setData(0, Qt.UserRole, (f_path, False))
            unstaged_root.addChild(item)
        self.tree.addTopLevelItem(unstaged_root)

        staged_count = len(status["staged_files"])
        self.lbl_staged_summary.setText(f"{staged_count} file{'s' if staged_count != 1 else ''} staged")

    @staticmethod
    def _status_prefix(status: str) -> str:
        status_upper = status.upper()
        if "MODIFIED" in status_upper or status_upper == "M":
            return "M"
        if "ADDED" in status_upper or status_upper == "A":
            return "A"
        if "DELETED" in status_upper or status_upper == "D":
            return "D"
        if "RENAMED" in status_upper or status_upper == "R":
            return "R"
        return "·"

    def _on_file_selected(self):
        item = self.tree.currentItem()
        if not item or not item.data(0, Qt.UserRole):
            return

        file_path, is_staged = item.data(0, Qt.UserRole)
        self.current_selected_file = file_path
        self.current_is_staged = is_staged

        diff_text = self.git_service.get_file_diff(file_path, staged=is_staged)
        self.diff_label.setText(
            f"{file_path}  ({'staged' if is_staged else 'unstaged'})"
        )
        self.diff_edit.setPlainText(diff_text)

    def _get_selected_file(self):
        item = self.tree.currentItem()
        if item and item.data(0, Qt.UserRole):
            return item.data(0, Qt.UserRole)
        return None, None

    def _stage_selected(self):
        file_path, is_staged = self._get_selected_file()
        if file_path and not is_staged:
            self.git_service.stage_files([file_path])
            self._log_activity(f"Staged: {file_path}")
            self.refresh_status()

    def _unstage_selected(self):
        file_path, is_staged = self._get_selected_file()
        if file_path and is_staged:
            self.git_service.unstage_files([file_path])
            self._log_activity(f"Unstaged: {file_path}")
            self.refresh_status()

    def _stage_all(self):
        self.git_service.stage_all()
        self._log_activity("Staged all files")
        self.refresh_status()

    def _unstage_all(self):
        self.git_service.unstage_all()
        self._log_activity("Unstaged all files")
        self.refresh_status()

    def _generate_ai_commit_message(self):
        status = self.git_service.get_detailed_status()
        staged = [s["file_path"] for s in status["staged_files"]]
        if not staged:
            QMessageBox.warning(self, "No Staged Files", "Stage at least one file first.")
            return
        self._log_activity("Generating commit message...")
        msg = self.git_service.generate_ai_commit_message(staged)
        self.commit_msg_input.setText(msg)
        self._log_activity(f"Suggested: {msg}")

    def _commit_changes(self):
        msg = self.commit_msg_input.text().strip()
        status = self.git_service.get_detailed_status()
        staged = [s["file_path"] for s in status["staged_files"]]

        if not staged:
            QMessageBox.warning(self, "Cannot Commit", "No staged files to commit.")
            return
        if not msg:
            QMessageBox.warning(self, "Cannot Commit", "Please enter a commit message.")
            return

        dlg = GitConfirmDialog(
            title="Commit Changes?",
            description=f"Creating commit with {len(staged)} staged file(s):\n\"{msg}\"",
            items=staged,
            action_name="Commit",
            parent=self,
        )

        if dlg.exec() == GitConfirmDialog.Accepted:
            success, output = self.git_service.commit(msg)
            if success:
                self.commit_msg_input.clear()
                self._log_activity(f"Committed: {output[:60]}")
                self.refresh_status()
                if self.manager:
                    self.manager.sync_incremental_changes()
                self.workspace_updated.emit()
            else:
                QMessageBox.critical(self, "Commit Failed", f"Commit failed:\n{output}")

    def _fetch_remote(self):
        self._log_activity("Fetching remote...")
        success = self.git_service.fetch()
        if success:
            self._log_activity("Fetch complete.")
            self.refresh_status()

    def _push_remote(self):
        status = self.git_service.get_detailed_status()
        dlg = GitConfirmDialog(
            title="Push to Remote?",
            description=f"Pushing branch '{status['branch']}' ({status['ahead']} commit(s) ahead) to origin.",
            action_name="Push",
            parent=self,
        )
        if dlg.exec() == GitConfirmDialog.Accepted:
            self._log_activity("Pushing to remote...")
            success, output = self.git_service.push()
            if success:
                self._log_activity(f"Push complete: {output}")
                self.refresh_status()
            else:
                QMessageBox.critical(self, "Push Failed", f"Push failed:\n{output}")

    def _pull_remote(self):
        status = self.git_service.get_detailed_status()
        if not status["is_clean"]:
            QMessageBox.warning(
                self,
                "Uncommitted Changes",
                "You have uncommitted local changes.\n"
                "Commit or stash them before pulling.",
            )
            return

        dlg = GitConfirmDialog(
            title="Pull from Remote?",
            description=f"Pulling remote changes into branch '{status['branch']}'.",
            action_name="Pull",
            parent=self,
        )
        if dlg.exec() == GitConfirmDialog.Accepted:
            self._log_activity("Pulling from remote...")
            success, output = self.git_service.pull()
            if success:
                self._log_activity(f"Pull complete: {output}")
                self.refresh_status()
                if self.manager:
                    self.manager.sync_incremental_changes()
                self.workspace_updated.emit()
            else:
                QMessageBox.critical(self, "Pull Failed", f"Pull failed:\n{output}")
