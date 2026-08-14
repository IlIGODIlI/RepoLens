from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QFrame,
    QSizePolicy,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from typing import Dict, Any, Optional


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #8b949e; letter-spacing: 0.5px;"
        "padding: 0; margin: 0; border: none; background: transparent;"
    )
    return lbl


def _divider() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("background-color: #21262d; border: none; max-height: 1px; margin: 0;")
    return f


class OverviewView(QWidget):
    scan_requested = Signal()
    sync_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._manager = None
        self.setStyleSheet("background-color: #0d1117;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Project Header ───────────────────────────────────────
        self.hdr_widget = QWidget()
        self.hdr_widget.setStyleSheet(
            "background-color: #161b22; border-bottom: 1px solid #21262d;"
        )
        hdr_layout = QVBoxLayout(self.hdr_widget)
        hdr_layout.setContentsMargins(24, 20, 24, 16)
        hdr_layout.setSpacing(6)

        # Row 1: project name + rescan buttons
        row1 = QHBoxLayout()
        row1.setSpacing(10)

        self.lbl_project = QLabel("No repository loaded")
        self.lbl_project.setStyleSheet(
            "font-size: 18px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        row1.addWidget(self.lbl_project)
        row1.addStretch()

        self.btn_sync = QPushButton("Sync")
        self.btn_sync.setCursor(Qt.PointingHandCursor)
        self.btn_sync.clicked.connect(self.sync_requested.emit)
        row1.addWidget(self.btn_sync)

        self.btn_rescan = QPushButton("Full Rescan")
        self.btn_rescan.setCursor(Qt.PointingHandCursor)
        self.btn_rescan.clicked.connect(self.scan_requested.emit)
        row1.addWidget(self.btn_rescan)

        hdr_layout.addLayout(row1)

        # Row 2: branch + meta info
        row2 = QHBoxLayout()
        row2.setSpacing(16)
        self.lbl_branch_meta = QLabel("")
        self.lbl_branch_meta.setStyleSheet(
            "font-size: 12px; color: #8b949e; border: none; background: transparent;"
        )
        row2.addWidget(self.lbl_branch_meta)
        row2.addStretch()
        self.lbl_last_analyzed = QLabel("")
        self.lbl_last_analyzed.setStyleSheet(
            "font-size: 12px; color: #6e7681; border: none; background: transparent;"
        )
        row2.addWidget(self.lbl_last_analyzed)
        hdr_layout.addLayout(row2)

        root.addWidget(self.hdr_widget)

        # ── Body (two columns) ────────────────────────────────────
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # Left column: Status table
        left_col = QWidget()
        left_col.setStyleSheet("background-color: #0d1117; border-right: 1px solid #21262d;")
        left_col.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        left_v = QVBoxLayout(left_col)
        left_v.setContentsMargins(24, 20, 24, 20)
        left_v.setSpacing(12)

        left_v.addWidget(_section_label("REPOSITORY STATUS"))

        self.status_rows: Dict[str, QLabel] = {}
        for key in ["Working tree", "Last commit", "Branch", "Files tracked", "Graph nodes", "Graph edges"]:
            row = QHBoxLayout()
            row.setSpacing(0)
            k = QLabel(key)
            k.setStyleSheet("font-size: 13px; color: #8b949e; border: none; background: transparent;")
            k.setFixedWidth(130)
            v = QLabel("—")
            v.setStyleSheet("font-size: 13px; color: #c9d1d9; font-weight: 500; border: none; background: transparent;")
            row.addWidget(k)
            row.addWidget(v)
            row.addStretch()
            left_v.addLayout(row)
            self.status_rows[key] = v

        left_v.addSpacing(16)
        left_v.addWidget(_divider())
        left_v.addSpacing(16)

        left_v.addWidget(_section_label("SYMBOL TYPES"))
        self.symbol_list = QListWidget()
        self.symbol_list.setStyleSheet(
            "border: none; background: transparent; font-size: 13px; color: #c9d1d9;"
        )
        self.symbol_list.setMaximumHeight(160)
        self.symbol_list.setFixedHeight(160)
        left_v.addWidget(self.symbol_list)

        left_v.addStretch()
        body.addWidget(left_col, 1)

        # Right column: Recent commits
        right_col = QWidget()
        right_col.setStyleSheet("background-color: #0d1117;")
        right_col.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        right_v = QVBoxLayout(right_col)
        right_v.setContentsMargins(24, 20, 24, 20)
        right_v.setSpacing(8)

        right_v.addWidget(_section_label("RECENT COMMITS"))

        self.commits_list = QListWidget()
        self.commits_list.setStyleSheet(
            "border: 1px solid #21262d; border-radius: 5px; background-color: #161b22;"
            "font-size: 13px; color: #c9d1d9;"
        )
        right_v.addWidget(self.commits_list)

        body.addWidget(right_col, 1)
        root.addLayout(body)

    def set_manager(self, manager) -> None:
        self._manager = manager

    def update_metrics(self, data: Dict[str, Any]):
        from datetime import datetime

        summary = data.get("graph_summary", {})
        git_info = data.get("git", {})

        # Project header
        repo_id = data.get("repo_id", "")
        if repo_id:
            self.lbl_project.setText(repo_id)

        branch = git_info.get("current_branch") or "main"
        is_clean = git_info.get("git_status_clean", True)
        mod_count = len(git_info.get("modified_files", []))
        untracked_count = len(git_info.get("untracked_files", []))
        dirty_note = ""
        if not is_clean:
            parts = []
            if mod_count:
                parts.append(f"{mod_count} modified")
            if untracked_count:
                parts.append(f"{untracked_count} untracked")
            dirty_note = "  ·  " + ", ".join(parts) if parts else "  ·  modified"

        self.lbl_branch_meta.setText(f"{branch}{dirty_note}")
        self.lbl_last_analyzed.setText(f"Analyzed {datetime.now().strftime('%H:%M')}")

        # Status rows
        commit = git_info.get("current_commit") or ""
        self.status_rows["Working tree"].setText("Clean" if is_clean else "Modified")
        self.status_rows["Last commit"].setText(commit[:8] if commit else "—")
        self.status_rows["Branch"].setText(branch)
        self.status_rows["Files tracked"].setText(str(data.get("files_scanned", 0)))
        self.status_rows["Graph nodes"].setText(f"{summary.get('total_nodes', 0):,}")
        self.status_rows["Graph edges"].setText(f"{summary.get('total_edges', 0):,}")

        # Symbol types
        self.symbol_list.clear()
        nodes_by_type = summary.get("nodes_by_type", {})
        if nodes_by_type:
            for ntype, count in sorted(nodes_by_type.items(), key=lambda x: -x[1]):
                item = QListWidgetItem(f"{ntype}  ·  {count:,}")
                self.symbol_list.addItem(item)
        else:
            self.symbol_list.addItem(QListWidgetItem("No graph data yet"))

        # Recent commits — use GitIntelligence if manager available
        self.commits_list.clear()
        recent = []
        if self._manager:
            try:
                from repolens.git.git_intelligence import GitIntelligence
                git_intel = GitIntelligence(self._manager.repo_path, self._manager.graph_engine)
                recent = git_intel.get_commit_history(max_count=8)
            except Exception:
                pass

        if recent:
            for c in recent:
                sha = c.get("short_sha", c.get("sha", "")[:7])
                msg = c.get("message", "")
                date = c.get("date", "")
                files = c.get("files_changed", "")
                line2 = f"  {date}" + (f"  ·  {files} files" if files else "")
                item = QListWidgetItem(f"{sha}  {msg}\n{line2}")
                self.commits_list.addItem(item)
        else:
            self.commits_list.addItem(QListWidgetItem("No commits found"))
