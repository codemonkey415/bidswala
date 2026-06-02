"""Sidebar navigation + engine mini widget."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSizePolicy,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from ui.components import Toggle, PulsingDot, SectionLabel, Avatar


NAV_ITEMS = [
    ("dashboard", "Dashboard"),
    ("projects",  "Projects"),
    ("bids",      "Bids"),
    ("messages",  "Messages"),
    ("settings",  "Settings"),
]


def _mmss(s: int) -> str:
    m = s // 60
    return f"{m}:{s % 60:02d}"


class NavButton(QPushButton):
    def __init__(self, label: str, parent=None):
        super().__init__(label, parent)
        self.setObjectName("nav-item")
        self.setCheckable(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._active = False
        self._refresh()

    def set_active(self, active: bool):
        self._active = active
        self.setProperty("active", "true" if active else "false")
        self._refresh()

    def _refresh(self):
        if self._active:
            self.setStyleSheet(
                "QPushButton { background: rgba(27,138,90,0.12); color: #1b8a5a; "
                "border: 1px solid rgba(27,138,90,0.3); border-radius: 6px; "
                "padding: 8px 10px; text-align: left; font-size: 13px; font-weight: 700; }"
            )
        else:
            self.setStyleSheet(
                "QPushButton { background: transparent; color: #3d4452; "
                "border: 1px solid transparent; border-radius: 6px; "
                "padding: 8px 10px; text-align: left; font-size: 13px; font-weight: 550; }"
                "QPushButton:hover { background: #eef0f4; }"
            )


class EngineMini(QWidget):
    engine_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._engine = False
        self._today = 0
        self._max = 10
        self._next_scan = "5:00"
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(11, 11, 11, 11)
        lay.setSpacing(8)

        # header row
        hr = QHBoxLayout()
        hr.setSpacing(8)
        self._dot = PulsingDot("#1b8a5a", 7)
        hr.addWidget(self._dot)
        self._status_lbl = QLabel("Auto-bid paused")
        self._status_lbl.setStyleSheet("font-size:10px; font-weight:700; letter-spacing:.06em; color:#7c8494; text-transform:uppercase;")
        hr.addWidget(self._status_lbl, 1)
        self._toggle = Toggle(False, "sm")
        self._toggle.toggled.connect(self.engine_toggled)
        hr.addWidget(self._toggle)
        lay.addLayout(hr)

        # bids row
        br = QHBoxLayout()
        br.setSpacing(0)
        br.addWidget(QLabel("Today"), 1)
        self._bids_lbl = QLabel("0 / 10 bids")
        self._bids_lbl.setStyleSheet("font-size:11px; font-weight:700; font-family:'JetBrains Mono';")
        br.addWidget(self._bids_lbl)
        lay.addLayout(br)

        # progress bar
        self._bar_track = QFrame()
        self._bar_track.setFixedHeight(5)
        self._bar_track.setStyleSheet("background:#eef0f4; border-radius:3px;")
        self._bar_fill = QFrame(self._bar_track)
        self._bar_fill.setFixedHeight(5)
        self._bar_fill.setStyleSheet("background:#1b8a5a; border-radius:3px;")
        lay.addWidget(self._bar_track)

        # next scan
        self._scan_lbl = QLabel("Scanning stopped")
        self._scan_lbl.setStyleSheet("font-size:10px; color:#7c8494;")
        lay.addWidget(self._scan_lbl)

        self._refresh_style()

    def _refresh_style(self):
        if self._engine:
            self.setStyleSheet(
                "EngineMini { border-radius:8px; border:1px solid rgba(27,138,90,0.3); "
                "background:rgba(27,138,90,0.06); }"
            )
            self._status_lbl.setText("Auto-bid running")
            self._status_lbl.setStyleSheet("font-size:10px; font-weight:700; color:#1b8a5a;")
        else:
            self.setStyleSheet(
                "EngineMini { border-radius:8px; border:1px solid #e2e5eb; background:#f7f8fa; }"
            )
            self._status_lbl.setText("Auto-bid paused")
            self._status_lbl.setStyleSheet("font-size:10px; font-weight:700; color:#7c8494;")

    def update_state(self, engine: bool, today: int, max_bids: int, remaining_secs: int):
        self._engine = engine
        self._today = today
        self._max = max_bids
        self._toggle.set_on(engine, silent=True)
        self._bids_lbl.setText(f"{today} / {max_bids} bids")
        pct = today / max(max_bids, 1)
        track_w = self._bar_track.width()
        self._bar_fill.setFixedWidth(max(0, int(track_w * pct)))
        if engine:
            self._scan_lbl.setText(f"Next scan in {_mmss(remaining_secs)}")
        else:
            self._scan_lbl.setText("Scanning stopped")
        self._refresh_style()


class Sidebar(QWidget):
    route_changed = Signal(str)
    engine_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(230)
        self._route = "dashboard"
        self._nav_buttons: dict[str, NavButton] = {}
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(4)

        workspace_lbl = SectionLabel("Workspace")
        workspace_lbl.setContentsMargins(11, 4, 11, 6)
        lay.addWidget(workspace_lbl)

        for route_id, label in NAV_ITEMS:
            btn = NavButton(label)
            btn.clicked.connect(lambda _, r=route_id: self._navigate(r))
            self._nav_buttons[route_id] = btn
            lay.addWidget(btn)

        lay.addStretch(1)

        self._engine_mini = EngineMini()
        self._engine_mini.engine_toggled.connect(self.engine_toggled)
        lay.addWidget(self._engine_mini)

        # AI model row
        model_row = QHBoxLayout()
        model_row.setContentsMargins(8, 9, 8, 3)
        model_row.setSpacing(8)
        icon_box = QLabel("⚙")
        icon_box.setFixedSize(26, 26)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setStyleSheet("background:#eef0f4; border-radius:4px; color:#1b8a5a; font-size:13px;")
        model_row.addWidget(icon_box)
        model_info = QVBoxLayout()
        model_info.setSpacing(0)
        lbl_ai = QLabel("AI model")
        lbl_ai.setStyleSheet("font-size:10px; color:#7c8494;")
        lbl_model = QLabel("Claude Sonnet")
        lbl_model.setStyleSheet("font-size:12px; font-weight:700;")
        model_info.addWidget(lbl_ai)
        model_info.addWidget(lbl_model)
        model_row.addLayout(model_info, 1)
        dot = QLabel("●")
        dot.setStyleSheet("color:#16a34a; font-size:8px;")
        model_row.addWidget(dot)
        lay.addLayout(model_row)

        self._navigate("dashboard")

    def _navigate(self, route: str):
        self._route = route
        for rid, btn in self._nav_buttons.items():
            btn.set_active(rid == route)
        self.route_changed.emit(route)

    def set_route(self, route: str):
        self._navigate(route)

    def update_engine(self, engine: bool, today: int, max_bids: int, remaining: int):
        self._engine_mini.update_state(engine, today, max_bids, remaining)

    def set_badge(self, route: str, count: int):
        pass  # TODO: add badge overlays to nav buttons
