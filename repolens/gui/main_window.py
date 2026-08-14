import os
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox,
    QFrame,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont
from typing import Optional

from repolens.core.repository import RepositoryManager
from repolens.gui.style import DESKTOP_QSS
from repolens.gui.views.welcome_view import WelcomeView
from repolens.gui.views.overview_view import OverviewView
from repolens.gui.views.context_view import ContextView
from repolens.gui.views.git_workspace_view import GitWorkspaceView
from repolens.gui.views.git_view import GitView
from repolens.gui.views.graph_view import GraphView
from repolens.gui.views.qa_view import QaView
from repolens.gui.views.settings_view import SettingsView
from repolens.gui.dialogs.git_init_dialog import GitInitDialog
from repolens.gui.threads.scan_thread import ScanWorkerThread
from repolens.credentials.windows_store import credential_store


class RepoLensMainWindow(QMainWindow):
    def __init__(self, initial_repo_path: Optional[str] = None):
        super().__init__()
        self.setWindowTitle("RepoLens")
        self.resize(1280, 800)
        self.setStyleSheet(DESKTOP_QSS)

        self.manager: Optional[RepositoryManager] = None
        self.scan_thread: Optional[ScanWorkerThread] = None

        # Root widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Top Header Bar
        self.header = self._build_header_bar()
        main_layout.addWidget(self.header)

        # 2. Body (sidebar + stacked content)
        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self.sidebar = self._build_sidebar()
        body_layout.addWidget(self.sidebar)

        # Central stacked views
        self.stack = QStackedWidget()
        self.stack.setContentsMargins(0, 0, 0, 0)

        self.welcome_view = WelcomeView()
        self.welcome_view.folder_selected.connect(self.load_repository)
        self.stack.addWidget(self.welcome_view)  # Index 0

        self.overview_view = OverviewView()
        self.overview_view.scan_requested.connect(self._run_full_scan)
        self.overview_view.sync_requested.connect(self._run_incremental_sync)
        self.stack.addWidget(self.overview_view)  # Index 1

        self.context_view = ContextView()
        self.stack.addWidget(self.context_view)  # Index 2

        self.git_ws_view = GitWorkspaceView()
        self.git_ws_view.workspace_updated.connect(self._on_workspace_updated)
        self.stack.addWidget(self.git_ws_view)  # Index 3

        self.git_view = GitView()
        self.stack.addWidget(self.git_view)  # Index 4

        self.graph_view = GraphView()
        self.stack.addWidget(self.graph_view)  # Index 5

        self.qa_view = QaView()
        self.stack.addWidget(self.qa_view)  # Index 6

        self.settings_view = SettingsView()
        self.stack.addWidget(self.settings_view)  # Index 7

        body_layout.addWidget(self.stack)
        main_layout.addLayout(body_layout)

        if initial_repo_path and Path(initial_repo_path).exists():
            self.load_repository(initial_repo_path)
        else:
            self.stack.setCurrentIndex(0)

    # ------------------------------------------------------------------
    # Header Bar
    # ------------------------------------------------------------------
    def _build_header_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("HeaderBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(0)

        # Logo
        app_title = QLabel("RepoLens")
        app_title.setObjectName("AppTitle")
        layout.addWidget(app_title)

        # Divider + repo name (hidden until repo loaded)
        self.header_sep = QLabel("  /  ")
        self.header_sep.setObjectName("RepoDivider")
        self.header_sep.setVisible(False)
        layout.addWidget(self.header_sep)

        self.repo_name_lbl = QLabel()
        self.repo_name_lbl.setObjectName("RepoNameLabel")
        self.repo_name_lbl.setVisible(False)
        layout.addWidget(self.repo_name_lbl)

        layout.addSpacing(12)

        self.branch_status_lbl = QLabel()
        self.branch_status_lbl.setObjectName("BranchStatusLabel")
        self.branch_status_lbl.setVisible(False)
        layout.addWidget(self.branch_status_lbl)

        layout.addStretch()

        # Gemini status pill (small, unobtrusive)
        self.gemini_pill = QPushButton()
        self.gemini_pill.setFlat(True)
        self.gemini_pill.setCursor(Qt.PointingHandCursor)
        self.gemini_pill.clicked.connect(self._open_settings)
        self._update_gemini_pill()
        layout.addWidget(self.gemini_pill)

        layout.addSpacing(10)

        # Open Repository button (shows when no repo loaded)
        self.btn_open_repo = QPushButton("Open Repository")
        self.btn_open_repo.setObjectName("PrimaryBtn")
        self.btn_open_repo.setCursor(Qt.PointingHandCursor)
        self.btn_open_repo.clicked.connect(self._browse_repository)
        layout.addWidget(self.btn_open_repo)

        # Settings icon button
        layout.addSpacing(8)
        self.btn_settings = QPushButton("⚙")
        self.btn_settings.setToolTip("Settings")
        self.btn_settings.setCursor(Qt.PointingHandCursor)
        self.btn_settings.setFixedSize(28, 28)
        self.btn_settings.clicked.connect(self._open_settings)
        layout.addWidget(self.btn_settings)

        return bar

    def _update_gemini_pill(self):
        key = credential_store.get_api_key()
        if key:
            self.gemini_pill.setText("● Gemini")
            self.gemini_pill.setStyleSheet(
                "color: #16A34A; font-size: 12px; font-weight: 600; "
                "border: none; background: transparent; padding: 0 4px;"
            )
            self.gemini_pill.setToolTip("Gemini is connected. Click to open settings.")
        else:
            self.gemini_pill.setText("○ Gemini")
            self.gemini_pill.setStyleSheet(
                "color: #9CA3AF; font-size: 12px; font-weight: 500; "
                "border: none; background: transparent; padding: 0 4px;"
            )
            self.gemini_pill.setToolTip(
                "Gemini is not connected.\nLocal analysis works fully offline.\nClick to configure."
            )

    # ------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------
    def _build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setObjectName("Sidebar")
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(0)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("NavList")

        items = [
            "Overview",
            "Context",
            "Changes",
            "History",
            "Graph",
            "Ask Gemini",
        ]
        for label in items:
            self.nav_list.addItem(QListWidgetItem(label))

        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        layout.addWidget(self.nav_list)

        # Spacer + Settings at the bottom
        layout.addStretch()

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #E5E7EB; margin: 0 8px;")
        layout.addWidget(sep)

        settings_item_btn = QPushButton("Settings")
        settings_item_btn.setFlat(True)
        settings_item_btn.setCursor(Qt.PointingHandCursor)
        settings_item_btn.setStyleSheet(
            "text-align: left; padding: 8px 14px; color: #6B7280; font-size: 13px;"
            "font-weight: 500; border: none; background: transparent;"
        )
        settings_item_btn.clicked.connect(self._open_settings)
        layout.addWidget(settings_item_btn)

        return side

    # ------------------------------------------------------------------
    # Navigation & Actions
    # ------------------------------------------------------------------
    def _on_nav_changed(self, row: int):
        # nav rows map to stack indices 1-6 (overview=1 .. qa=6)
        self.stack.setCurrentIndex(row + 1)
        self._update_gemini_pill()

    def _open_settings(self):
        self.nav_list.clearSelection()
        self.stack.setCurrentIndex(7)

    def _browse_repository(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Local Repository Folder",
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if folder:
            self.load_repository(folder)

    # ------------------------------------------------------------------
    # Repository Loading
    # ------------------------------------------------------------------
    def load_repository(self, folder_path: str):
        target_path = Path(folder_path).resolve()
        if not target_path.exists() or not target_path.is_dir():
            QMessageBox.critical(self, "Error", f"Folder path does not exist:\n{folder_path}")
            return

        self.manager = RepositoryManager(str(target_path))

        # Update header
        repo_name = target_path.name
        self.repo_name_lbl.setText(repo_name)
        self.repo_name_lbl.setVisible(True)
        self.header_sep.setVisible(True)
        self.branch_status_lbl.setVisible(True)
        # Hide the open button from header once a repo is loaded (use sidebar nav/overview)
        self.btn_open_repo.setVisible(False)

        # Git detection
        has_git, msg = self.manager.initialize_git_if_needed()
        if not has_git:
            dlg = GitInitDialog(str(target_path), self)
            if dlg.exec() == GitInitDialog.Accepted:
                self.manager.execute_git_init()
                self.branch_status_lbl.setText("main · initialized")
            else:
                self.branch_status_lbl.setText("no git")
        else:
            self.branch_status_lbl.setText("Scanning...")

        self.qa_view.set_manager(self.manager)

        # Run background ingestion scan
        self._run_full_scan()

        # Navigate to overview
        self.nav_list.setCurrentRow(0)

    # ------------------------------------------------------------------
    # Scanning
    # ------------------------------------------------------------------
    def _run_full_scan(self):
        if not self.manager:
            return
        self.statusBar().showMessage("Scanning repository...")
        self.scan_thread = ScanWorkerThread(self.manager, is_incremental=False)
        self.scan_thread.finished.connect(self._on_scan_finished)
        self.scan_thread.failed.connect(self._on_scan_failed)
        self.scan_thread.start()

    def _run_incremental_sync(self):
        if not self.manager:
            return
        self.statusBar().showMessage("Syncing changes...")
        self.scan_thread = ScanWorkerThread(self.manager, is_incremental=True)
        self.scan_thread.finished.connect(self._on_sync_finished)
        self.scan_thread.failed.connect(self._on_scan_failed)
        self.scan_thread.start()

    def _on_scan_finished(self, data: dict):
        self.statusBar().showMessage("Repository ready", 5000)

        # Update branch status in header
        git_info = data.get("git", {})
        branch = git_info.get("current_branch", "main")
        is_clean = git_info.get("git_status_clean", True)
        status_text = "clean" if is_clean else "modified"
        self.branch_status_lbl.setText(f"{branch} · {status_text}")

        self.overview_view.set_manager(self.manager)
        self.overview_view.update_metrics(data)
        self.graph_view.update_graph(self.manager.graph_engine)
        self.context_view.set_manager(self.manager)
        self.git_ws_view.set_manager(self.manager)
        self.git_view.set_manager(self.manager)

    def _on_sync_finished(self, data: dict):
        total_chg = data.get("total_changes", 0)
        self.statusBar().showMessage(f"Sync complete — {total_chg} changes", 5000)
        status_data = self.manager.get_status()
        self.overview_view.set_manager(self.manager)
        self.overview_view.update_metrics(status_data)
        self.graph_view.update_graph(self.manager.graph_engine)
        self.context_view.set_manager(self.manager)
        self.git_ws_view.set_manager(self.manager)
        self.git_view.set_manager(self.manager)

    def _on_workspace_updated(self):
        if self.manager:
            status_data = self.manager.get_status()
            self.overview_view.update_metrics(status_data)
            self.context_view.generate_context_preview()
            self.git_view.load_git_history()

    def _on_scan_failed(self, err_msg: str):
        self.statusBar().showMessage(f"Scan error: {err_msg}", 5000)
        QMessageBox.warning(self, "Scan Error", f"Repository scanning failed:\n{err_msg}")
