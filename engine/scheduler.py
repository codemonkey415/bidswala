"""QTimer-based scan loop that runs in the Qt main thread."""
from PySide6.QtCore import QObject, QTimer, Signal


class ScanScheduler(QObject):
    scan_triggered = Signal()
    tick = Signal(int)  # remaining seconds

    def __init__(self, parent=None):
        super().__init__(parent)
        self._interval = 300  # seconds
        self._remaining = 300
        self._running = False

        self._scan_timer = QTimer(self)
        self._scan_timer.timeout.connect(self._on_scan)

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(1000)
        self._tick_timer.timeout.connect(self._on_tick)

    def set_interval(self, seconds: int):
        self._interval = seconds
        self._remaining = seconds
        if self._running:
            self._scan_timer.setInterval(seconds * 1000)

    def start(self):
        if self._running:
            return
        self._running = True
        self._remaining = self._interval
        self._scan_timer.start(self._interval * 1000)
        self._tick_timer.start()

    def stop(self):
        self._running = False
        self._scan_timer.stop()
        self._tick_timer.stop()

    def run_now(self):
        self._remaining = self._interval
        self._scan_timer.stop()
        if self._running:
            self._scan_timer.start(self._interval * 1000)
        self.scan_triggered.emit()

    @property
    def remaining(self) -> int:
        return self._remaining

    @property
    def interval(self) -> int:
        return self._interval

    def _on_tick(self):
        self._remaining = max(0, self._remaining - 1)
        self.tick.emit(self._remaining)

    def _on_scan(self):
        self._remaining = self._interval
        self.scan_triggered.emit()
