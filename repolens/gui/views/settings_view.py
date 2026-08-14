from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QFrame,
)
from PySide6.QtCore import Qt
from repolens.credentials.windows_store import credential_store
from repolens.config import config
from repolens.llm.gemini_provider import GeminiProvider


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
    f.setStyleSheet("background-color: #21262d; border: none; max-height: 1px; margin: 8px 0;")
    return f


class SettingsView(QWidget):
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
        title = QLabel("Settings")
        title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f0f6fc; border: none; background: transparent;"
        )
        hdr_layout.addWidget(title)
        root.addWidget(hdr)

        # ── Content (constrained width) ───────────────────────────
        content_wrapper = QWidget()
        content_wrapper.setStyleSheet("background-color: #0d1117;")
        content_layout = QVBoxLayout(content_wrapper)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(0)
        content_layout.setAlignment(Qt.AlignTop)

        # Section: Gemini API
        content_layout.addWidget(_section_label("GEMINI API"))
        content_layout.addSpacing(10)

        api_desc = QLabel(
            "RepoLens uses Gemini for commit analysis and repository Q&A. "
            "Local analysis, graph, and context generation work without an API key."
        )
        api_desc.setWordWrap(True)
        api_desc.setStyleSheet(
            "font-size: 13px; color: #8b949e; border: none; background: transparent;"
        )
        content_layout.addWidget(api_desc)
        content_layout.addSpacing(14)

        key_lbl = QLabel("API Key")
        key_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #c9d1d9; border: none; background: transparent;")
        content_layout.addWidget(key_lbl)
        content_layout.addSpacing(6)

        storage_note = QLabel("Stored securely in Windows Credential Manager.")
        storage_note.setStyleSheet(
            "font-size: 12px; color: #6e7681; border: none; background: transparent; margin-bottom: 8px;"
        )
        content_layout.addWidget(storage_note)

        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.Password)
        self.key_input.setPlaceholderText("AIzaSy...")
        self.key_input.setMaximumWidth(400)
        current_key = credential_store.get_api_key()
        if current_key:
            self.key_input.setText(current_key)
        key_row.addWidget(self.key_input)

        self.btn_save_key = QPushButton("Save")
        self.btn_save_key.setObjectName("PrimaryBtn")
        self.btn_save_key.setCursor(Qt.PointingHandCursor)
        self.btn_save_key.clicked.connect(self._save_key)
        key_row.addWidget(self.btn_save_key)

        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.setCursor(Qt.PointingHandCursor)
        self.btn_disconnect.clicked.connect(self._disconnect_key)
        key_row.addWidget(self.btn_disconnect)

        self.btn_test = QPushButton("Test Connection")
        self.btn_test.setCursor(Qt.PointingHandCursor)
        self.btn_test.clicked.connect(self._test_connection)
        key_row.addWidget(self.btn_test)

        key_row.addStretch()
        content_layout.addLayout(key_row)

        content_layout.addSpacing(10)

        self.status_label = QLabel()
        self._update_status_label()
        content_layout.addWidget(self.status_label)

        content_layout.addSpacing(28)
        content_layout.addWidget(_divider())
        content_layout.addSpacing(20)

        # Section: Model
        content_layout.addWidget(_section_label("MODEL"))
        content_layout.addSpacing(10)

        model_lbl = QLabel(f"Active model:  {config.GEMINI_MODEL}")
        model_lbl.setStyleSheet(
            "font-size: 13px; color: #c9d1d9; font-weight: 500; border: none; background: transparent;"
        )
        content_layout.addWidget(model_lbl)

        content_layout.addSpacing(6)

        fallback_lbl = QLabel(
            "Fallback chain: gemini-2.5-flash  ›  gemini-2.5-pro  ›  gemini-1.5-flash"
        )
        fallback_lbl.setStyleSheet(
            "font-size: 12px; color: #8b949e; font-family: 'Consolas', monospace; "
            "border: none; background: transparent;"
        )
        content_layout.addWidget(fallback_lbl)

        content_layout.addStretch()

        root.addWidget(content_wrapper)

    def _update_status_label(self):
        key = credential_store.get_api_key()
        if key:
            self.status_label.setText("API key configured")
            self.status_label.setStyleSheet(
                "color: #3fb950; font-size: 12px; font-weight: 500; border: none; background: transparent;"
            )
        else:
            self.status_label.setText("No API key — local features work offline")
            self.status_label.setStyleSheet(
                "color: #d29922; font-size: 12px; border: none; background: transparent;"
            )

    def _save_key(self):
        val = self.key_input.text().strip()
        if val:
            credential_store.set_api_key(val)
            QMessageBox.information(self, "Saved", "API key saved to Windows Credential Manager.")
            self._update_status_label()
        else:
            self._disconnect_key()

    def _disconnect_key(self):
        credential_store.delete_api_key()
        self.key_input.clear()
        QMessageBox.information(self, "Disconnected", "Gemini API key removed.")
        self._update_status_label()

    def _test_connection(self):
        llm = GeminiProvider()
        if not llm.is_connected():
            QMessageBox.warning(self, "Not Connected", "Enter and save an API key first.")
            return
        res = llm.generate_response("Respond with 'OK' if the API connection is working.")
        if "❌" in res or "⚠️" in res:
            QMessageBox.critical(self, "Connection Failed", res)
        else:
            QMessageBox.information(
                self, "Connected", f"Gemini is connected.\n\nActive model: {llm.model_name}"
            )
