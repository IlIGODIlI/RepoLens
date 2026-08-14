from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QFrame,
)
from PySide6.QtCore import Qt, Signal


class WelcomeView(QWidget):
    folder_selected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: #0d1117;")

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)
        outer.setContentsMargins(0, 0, 0, 0)

        # Centered card
        card = QWidget()
        card.setFixedWidth(440)
        card.setStyleSheet(
            "background-color: #161b22; border: 1px solid #30363d; border-radius: 8px;"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 40, 40, 40)
        card_layout.setSpacing(0)

        # Wordmark
        wordmark = QLabel("RepoLens")
        wordmark.setStyleSheet(
            "font-size: 22px; font-weight: 700; color: #58a6ff; letter-spacing: -0.5px;"
            "background: transparent; border: none;"
        )
        card_layout.addWidget(wordmark, alignment=Qt.AlignLeft)

        card_layout.addSpacing(6)

        tagline = QLabel("Understand your repository.")
        tagline.setStyleSheet("font-size: 13px; color: #8b949e; background: transparent; border: none;")
        card_layout.addWidget(tagline)

        card_layout.addSpacing(28)

        # Open button
        self.btn_open = QPushButton("Open a repository")
        self.btn_open.setObjectName("PrimaryBtn")
        self.btn_open.setCursor(Qt.PointingHandCursor)
        self.btn_open.setFixedHeight(36)
        self.btn_open.clicked.connect(self._browse_folder)
        card_layout.addWidget(self.btn_open)

        card_layout.addSpacing(20)

        # Divider
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #21262d; border: none; border-top: 1px solid #21262d; background: transparent;")
        card_layout.addWidget(sep)

        card_layout.addSpacing(20)

        # Feature tags
        features = [
            ("Local analysis", "Runs entirely on your computer."),
            ("Git intelligence", "Cross-reference commits with code changes."),
            ("Portable context", "Export a repository summary for any LLM."),
        ]
        for title, desc in features:
            row = QHBoxLayout()
            row.setSpacing(10)
            dot = QLabel("·")
            dot.setStyleSheet("color: #58a6ff; font-size: 16px; font-weight: 700; background: transparent; border: none;")
            dot.setFixedWidth(12)
            row.addWidget(dot, alignment=Qt.AlignTop)

            text_col = QVBoxLayout()
            text_col.setSpacing(1)
            t = QLabel(title)
            t.setStyleSheet("font-weight: 600; font-size: 13px; color: #c9d1d9; background: transparent; border: none;")
            d = QLabel(desc)
            d.setStyleSheet("font-size: 12px; color: #8b949e; background: transparent; border: none;")
            text_col.addWidget(t)
            text_col.addWidget(d)
            row.addLayout(text_col)
            card_layout.addLayout(row)
            card_layout.addSpacing(10)

        outer.addWidget(card, alignment=Qt.AlignCenter)

    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Local Repository Folder",
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if folder:
            self.folder_selected.emit(folder)
