"""
RepoLens Desktop Application Stylesheet.
Theme: Professional Dark IDE — clean, quiet, high contrast, developer-focused.
Inspired by: VS Code Dark+, Linear Dark, GitHub Dark.
"""

DESKTOP_QSS = """
/* ============================================================
   Global Reset
   ============================================================ */
* {
    outline: none;
}

QWidget {
    background-color: #0d1117;
    color: #c9d1d9;
    font-family: 'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif;
    font-size: 13px;
    border: none;
    selection-background-color: #1f6feb;
    selection-color: #ffffff;
}

QMainWindow {
    background-color: #0d1117;
}

/* ============================================================
   Scrollbars
   ============================================================ */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #30363d;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #8b949e;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none; height: 0;
}

QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #30363d;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #8b949e;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none; width: 0;
}

/* ============================================================
   Header Bar
   ============================================================ */
#HeaderBar {
    background-color: #161b22;
    border-bottom: 1px solid #21262d;
    min-height: 44px;
    max-height: 44px;
}

#AppTitle {
    font-size: 15px;
    font-weight: 700;
    color: #58a6ff;
    letter-spacing: -0.2px;
}

#RepoDivider {
    color: #484f58;
    font-size: 16px;
}

#RepoNameLabel {
    font-size: 13px;
    font-weight: 600;
    color: #e6edf3;
}

#BranchStatusLabel {
    font-size: 12px;
    color: #8b949e;
}

/* ============================================================
   Sidebar
   ============================================================ */
#Sidebar {
    background-color: #161b22;
    border-right: 1px solid #21262d;
    min-width: 192px;
    max-width: 192px;
}

#NavGroupLabel {
    font-size: 11px;
    font-weight: 600;
    color: #8b949e;
    letter-spacing: 0.5px;
    padding: 0 12px;
    margin-top: 4px;
}

#NavList {
    background-color: transparent;
    border: none;
    padding: 4px 6px;
    font-size: 13px;
}

#NavList::item {
    height: 34px;
    padding-left: 10px;
    color: #8b949e;
    font-weight: 500;
    border-radius: 5px;
    margin: 1px 0;
}

#NavList::item:hover {
    background-color: #21262d;
    color: #e6edf3;
}

#NavList::item:selected {
    background-color: #1f2937;
    color: #58a6ff;
    font-weight: 600;
    border-left: 2px solid #58a6ff;
    padding-left: 8px;
}

/* ============================================================
   Buttons
   ============================================================ */
QPushButton {
    background-color: #21262d;
    border: 1px solid #30363d;
    border-radius: 5px;
    color: #c9d1d9;
    font-weight: 500;
    font-size: 13px;
    padding: 5px 12px;
    min-height: 28px;
}

QPushButton:hover {
    background-color: #30363d;
    border-color: #8b949e;
    color: #ffffff;
}

QPushButton:pressed {
    background-color: #161b22;
    border-color: #6e7681;
}

QPushButton#PrimaryBtn {
    background-color: #238636;
    border-color: #2ea043;
    color: #ffffff;
    font-weight: 600;
}

QPushButton#PrimaryBtn:hover {
    background-color: #2ea043;
    border-color: #3fb950;
}

QPushButton#PrimaryBtn:pressed {
    background-color: #1b6528;
}

QPushButton#DangerBtn {
    background-color: #21262d;
    border-color: #f85149;
    color: #f85149;
}

QPushButton#DangerBtn:hover {
    background-color: #da3633;
    color: #ffffff;
}

QPushButton:disabled {
    background-color: #161b22;
    border-color: #21262d;
    color: #484f58;
}

/* ============================================================
   Inputs
   ============================================================ */
QLineEdit {
    background-color: #0d1117;
    border: 1px solid #30363d;
    border-radius: 5px;
    color: #c9d1d9;
    padding: 5px 10px;
    font-size: 13px;
    min-height: 28px;
}

QLineEdit:focus {
    border-color: #58a6ff;
    background-color: #0d1117;
}

QLineEdit::placeholder {
    color: #484f58;
}

QTextEdit, QPlainTextEdit {
    background-color: #0d1117;
    border: 1px solid #21262d;
    border-radius: 5px;
    color: #c9d1d9;
    padding: 8px 10px;
    font-size: 13px;
    line-height: 1.5;
    selection-background-color: #1f6feb;
}

QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #388bfd;
}

QComboBox {
    background-color: #21262d;
    border: 1px solid #30363d;
    border-radius: 5px;
    color: #c9d1d9;
    padding: 5px 10px;
    font-size: 13px;
    min-height: 28px;
}

QComboBox:hover {
    border-color: #8b949e;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #161b22;
    border: 1px solid #30363d;
    color: #c9d1d9;
    selection-background-color: #1f6feb;
    selection-color: #ffffff;
    padding: 2px;
}

/* ============================================================
   Radio Buttons
   ============================================================ */
QRadioButton {
    color: #c9d1d9;
    font-size: 13px;
    spacing: 6px;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    border: 1.5px solid #30363d;
    background-color: #0d1117;
}

QRadioButton::indicator:checked {
    border-color: #58a6ff;
    background-color: #58a6ff;
}

QRadioButton:hover {
    color: #ffffff;
}

/* ============================================================
   List, Tree, Table Widgets
   ============================================================ */
QListWidget, QTreeWidget, QTableWidget {
    background-color: #0d1117;
    border: 1px solid #21262d;
    border-radius: 5px;
    color: #c9d1d9;
    font-size: 13px;
    alternate-background-color: #161b22;
    gridline-color: #21262d;
    show-decoration-selected: 1;
    outline: 0;
}

QListWidget::item, QTreeWidget::item, QTableWidget::item {
    padding: 5px 8px;
    border-radius: 0;
    color: #c9d1d9;
    border-bottom: 1px solid #161b22;
}

QListWidget::item:hover, QTreeWidget::item:hover, QTableWidget::item:hover {
    background-color: #161b22;
    color: #ffffff;
}

QListWidget::item:selected, QTreeWidget::item:selected, QTableWidget::item:selected {
    background-color: #1f2937;
    color: #58a6ff;
    border-left: 2px solid #58a6ff;
}

QHeaderView {
    background-color: #161b22;
    border: none;
}

QHeaderView::section {
    background-color: #161b22;
    color: #8b949e;
    font-weight: 600;
    font-size: 11px;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    border: none;
    border-bottom: 1px solid #21262d;
    border-right: 1px solid #161b22;
    padding: 6px 8px;
}

/* ============================================================
   Tab Widget
   ============================================================ */
QTabWidget {
    background-color: #0d1117;
}

QTabWidget::pane {
    border: 1px solid #21262d;
    border-radius: 0 5px 5px 5px;
    background-color: #0d1117;
}

QTabBar {
    background-color: transparent;
}

QTabBar::tab {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    color: #8b949e;
    padding: 7px 16px;
    font-size: 13px;
    font-weight: 500;
    margin-right: 2px;
}

QTabBar::tab:hover {
    color: #c9d1d9;
    border-bottom: 2px solid #30363d;
}

QTabBar::tab:selected {
    color: #58a6ff;
    border-bottom: 2px solid #58a6ff;
    font-weight: 600;
}

/* ============================================================
   Splitter
   ============================================================ */
QSplitter::handle {
    background-color: #21262d;
}

QSplitter::handle:hover {
    background-color: #58a6ff;
}

QSplitter::handle:horizontal {
    width: 1px;
}

QSplitter::handle:vertical {
    height: 1px;
}

/* ============================================================
   Message / Dialog
   ============================================================ */
QMessageBox {
    background-color: #161b22;
}

QMessageBox QLabel {
    color: #c9d1d9;
    font-size: 13px;
}

QDialog {
    background-color: #161b22;
    border: 1px solid #30363d;
}

/* ============================================================
   Status Bar
   ============================================================ */
QStatusBar {
    background-color: #161b22;
    border-top: 1px solid #21262d;
    color: #8b949e;
    font-size: 12px;
    padding: 0 10px;
}

QStatusBar::item {
    border: none;
}

/* ============================================================
   Tooltips
   ============================================================ */
QToolTip {
    background-color: #21262d;
    border: 1px solid #30363d;
    color: #f0f6fc;
    padding: 5px 8px;
    font-size: 12px;
    border-radius: 4px;
}
"""
