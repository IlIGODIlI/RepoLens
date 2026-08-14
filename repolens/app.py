import os
import sys
import warnings

# Suppress SDK warnings & deprecation notices globally
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"

import argparse
from pathlib import Path
from PySide6.QtWidgets import QApplication
from repolens.gui.main_window import RepoLensMainWindow


def main():
    parser = argparse.ArgumentParser(description="RepoLens Native Desktop Application")
    parser.add_argument("--repo", type=str, default=None, help="Initial repository path to load")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setApplicationName("RepoLens")
    app.setOrganizationName("RepoLens")

    initial_path = args.repo
    if not initial_path and len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        initial_path = sys.argv[1]

    window = RepoLensMainWindow(initial_repo_path=initial_path)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
