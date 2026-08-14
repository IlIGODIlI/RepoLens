from PySide6.QtCore import QThread, Signal
from typing import Dict, Any
from repolens.core.repository import RepositoryManager


class ScanWorkerThread(QThread):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, manager: RepositoryManager, is_incremental: bool = False):
        super().__init__()
        self.manager = manager
        self.is_incremental = is_incremental

    def run(self):
        try:
            if self.is_incremental:
                res = self.manager.sync_incremental_changes()
            else:
                res = self.manager.scan_and_ingest()
            self.finished.emit(res)
        except Exception as e:
            self.failed.emit(str(e))
