from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
)
from PySide6.QtCore import Qt
from repolens.credentials.windows_store import credential_store


class KeySetupDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gemini API Setup — RepoLens")
        self.setFixedSize(460, 260)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Connect Google Gemini")
        title.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        layout.addWidget(title)

        desc = QLabel(
            "RepoLens uses Gemini as the reasoning layer over your repository graph. "
            "Your API key will be stored securely in Windows Credential Manager on this machine."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 12px; color: #475569;")
        layout.addWidget(desc)

        key_label = QLabel("Gemini API Key")
        key_label.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155;")
        layout.addWidget(key_label)

        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.Password)
        self.key_input.setPlaceholderText("Enter AIzaSy...")
        existing_key = credential_store.get_api_key()
        if existing_key:
            self.key_input.setText(existing_key)
        layout.addWidget(self.key_input)

        layout.addStretch()

        btn_layout = QHBoxLayout()

        self.btn_offline = QPushButton("Continue Offline")
        self.btn_offline.setCursor(Qt.PointingHandCursor)
        self.btn_offline.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_offline)

        btn_layout.addStretch()

        self.btn_save = QPushButton("Connect Gemini")
        self.btn_save.setObjectName("PrimaryBtn")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self._save_key)
        btn_layout.addWidget(self.btn_save)

        layout.addLayout(btn_layout)

    def _save_key(self):
        val = self.key_input.text().strip()
        if val:
            credential_store.set_api_key(val)
            self.accept()
        else:
            self.reject()
