from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
)
from PySide6.QtCore import Qt


class GitInitDialog(QDialog):
    def __init__(self, folder_path: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Git Repository Not Detected — RepoLens")
        self.setFixedSize(440, 220)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Git Repository Not Detected")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #0f172a;")
        layout.addWidget(title)

        desc = QLabel(
            f"The selected folder is not currently a Git repository:\n\n"
            f"'{folder_path}'\n\n"
            f"RepoLens uses Git to track repository changes and history. "
            f"Would you like RepoLens to initialize Git in this folder?"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 12px; color: #475569; line-height: 1.4;")
        layout.addWidget(desc)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_init = QPushButton("Initialize Git")
        self.btn_init.setObjectName("PrimaryBtn")
        self.btn_init.setCursor(Qt.PointingHandCursor)
        self.btn_init.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_init)

        layout.addLayout(btn_layout)
