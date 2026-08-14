from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
)
from PySide6.QtCore import Qt
from typing import List


class GitConfirmDialog(QDialog):
    def __init__(self, title: str, description: str, items: List[str] = None, action_name: str = "Confirm", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} — RepoLens")
        self.setFixedSize(460, 300)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        layout.addWidget(t_lbl)

        d_lbl = QLabel(description)
        d_lbl.setWordWrap(True)
        d_lbl.setStyleSheet("font-size: 12px; color: #475569;")
        layout.addWidget(d_lbl)

        if items:
            list_widget = QListWidget()
            list_widget.setStyleSheet("background-color: #f8fafc; border: 1px solid #e2e8f0; font-size: 12px;")
            for it in items:
                list_widget.addItem(f"✓  {it}")
            layout.addWidget(list_widget)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_action = QPushButton(action_name)
        self.btn_action.setObjectName("PrimaryBtn")
        self.btn_action.setCursor(Qt.PointingHandCursor)
        self.btn_action.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_action)

        layout.addLayout(btn_layout)
