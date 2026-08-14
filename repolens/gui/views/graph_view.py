from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QFrame,
)
from PySide6.QtCore import Qt
from typing import Dict, List, Any
from repolens.graph.graph_engine import RepositoryGraphEngine


class GraphView(QWidget):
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

        title = QLabel("Repository Graph")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        hdr_layout.addWidget(title)
        hdr_layout.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search nodes (function, class, file...)")
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(self._filter_nodes)
        hdr_layout.addWidget(self.search_input)

        root.addWidget(hdr)

        # ── Splitter ──────────────────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        # Left: nodes table
        left_widget = QWidget()
        left_widget.setStyleSheet("background-color: #0d1117; border-right: 1px solid #21262d;")
        left_v = QVBoxLayout(left_widget)
        left_v.setContentsMargins(0, 0, 0, 0)
        left_v.setSpacing(0)

        # Column header label
        nodes_lbl = QWidget()
        nodes_lbl.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        nl_layout = QHBoxLayout(nodes_lbl)
        nl_layout.setContentsMargins(16, 8, 16, 8)
        nl = QLabel("Graph Nodes")
        nl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #8b949e; letter-spacing: 0.3px; "
            "border: none; background: transparent;"
        )
        nl_layout.addWidget(nl)
        left_v.addWidget(nodes_lbl)

        self.nodes_table = QTableWidget()
        self.nodes_table.setColumnCount(3)
        self.nodes_table.setHorizontalHeaderLabels(["Name", "Type", "File"])
        self.nodes_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.nodes_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.nodes_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.nodes_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.nodes_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.nodes_table.itemSelectionChanged.connect(self._on_node_selected)
        self.nodes_table.setStyleSheet(
            "QTableWidget { border: none; font-size: 12px; gridline-color: #21262d; background-color: #0d1117; }"
            "QTableWidget::item { padding: 5px 8px; border-bottom: 1px solid #161b22; color: #c9d1d9; }"
            "QTableWidget::item:selected { background-color: #1f2937; color: #58a6ff; }"
        )
        left_v.addWidget(self.nodes_table)

        splitter.addWidget(left_widget)

        # Right: relationships
        right_widget = QWidget()
        right_widget.setStyleSheet("background-color: #0d1117;")
        right_v = QVBoxLayout(right_widget)
        right_v.setContentsMargins(0, 0, 0, 0)
        right_v.setSpacing(0)

        rel_lbl_widget = QWidget()
        rel_lbl_widget.setStyleSheet("background-color: #161b22; border-bottom: 1px solid #21262d;")
        rl_layout = QHBoxLayout(rel_lbl_widget)
        rl_layout.setContentsMargins(16, 8, 16, 8)
        rl = QLabel("Relationships")
        rl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #8b949e; letter-spacing: 0.3px; "
            "border: none; background: transparent;"
        )
        rl_layout.addWidget(rl)
        right_v.addWidget(rel_lbl_widget)

        self.rel_tree = QTreeWidget()
        self.rel_tree.setHeaderLabels(["Source", "Relationship", "Target"])
        self.rel_tree.header().setSectionResizeMode(QHeaderView.Stretch)
        self.rel_tree.setStyleSheet(
            "QTreeWidget { border: none; font-size: 12px; background: #0d1117; }"
            "QTreeWidget::item { padding: 5px 8px; border-bottom: 1px solid #161b22; color: #c9d1d9; }"
            "QTreeWidget::item:selected { background-color: #1f2937; color: #58a6ff; }"
        )
        right_v.addWidget(self.rel_tree)

        splitter.addWidget(right_widget)
        splitter.setSizes([550, 430])
        root.addWidget(splitter)

        self.graph_engine: RepositoryGraphEngine = None

    def update_graph(self, engine: RepositoryGraphEngine):
        self.graph_engine = engine
        self._populate_nodes(engine.get_all_nodes())

    def _populate_nodes(self, nodes):
        self.nodes_table.setRowCount(0)
        for row_idx, n in enumerate(nodes):
            self.nodes_table.insertRow(row_idx)
            item_label = QTableWidgetItem(n.label)
            item_type = QTableWidgetItem(n.type.value)
            f_path = n.properties.get("file_path") or n.properties.get("path") or "—"
            item_file = QTableWidgetItem(f_path)
            item_label.setData(Qt.UserRole, n.id)
            self.nodes_table.setItem(row_idx, 0, item_label)
            self.nodes_table.setItem(row_idx, 1, item_type)
            self.nodes_table.setItem(row_idx, 2, item_file)

    def _filter_nodes(self, query: str):
        if not self.graph_engine:
            return
        if not query.strip():
            self._populate_nodes(self.graph_engine.get_all_nodes())
        else:
            matched = self.graph_engine.search_nodes(query.strip())
            self._populate_nodes(matched)

    def _on_node_selected(self):
        selected_items = self.nodes_table.selectedItems()
        if not selected_items or not self.graph_engine:
            return
        node_id = self.nodes_table.item(selected_items[0].row(), 0).data(Qt.UserRole)
        nb = self.graph_engine.get_neighborhood(node_id, depth=1)
        self.rel_tree.clear()
        for edge in nb.get("edges", []):
            item = QTreeWidgetItem([edge["source"], edge["type"], edge["target"]])
            self.rel_tree.addTopLevelItem(item)
