"""Dashboard screen."""
import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QSizePolicy, QGridLayout,
)
from PySide6.QtCore import Qt, Signal
from ui.components import (
    Card, Ring, Sparkline, BarChart, Chip, Toggle, PulsingDot,
    SectionLabel, Avatar, VDivider, HDivider,
)


def _mmss(s: int) -> str:
    m = s // 60
    return f"{m}:{s % 60:02d}"


def _greeting() -> str:
    h = datetime.datetime.now().hour
    if h < 12:
        return "Good morning"
    elif h < 17:
        return "Good afternoon"
    return "Good evening"


class StatCard(Card):
    def __init__(self, label: str, value: str, sub: str = "",
                 data: list = None, tone: str = "#1b8a5a", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setSpacing(8)

        top = QHBoxLayout()
        icon_box = QLabel("▪")
        icon_box.setFixedSize(28, 28)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setStyleSheet(f"background:#eef0f4; border-radius:4px; color:{tone}; font-size:14px;")
        top.addWidget(icon_box)
        lbl = QLabel(label)
        lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
        top.addWidget(lbl, 1)
        lay.addLayout(top)

        bot = QHBoxLayout()
        val_col = QVBoxLayout()
        val_lbl = QLabel(value)
        val_lbl.setStyleSheet(f"font-size:26px; font-weight:700; color:#0d1117; letter-spacing:-0.02em;")
        val_col.addWidget(val_lbl)
        if sub:
            sub_lbl = QLabel(sub)
            sub_lbl.setStyleSheet("font-size:10px; color:#7c8494; margin-top:2px;")
            val_col.addWidget(sub_lbl)
        bot.addLayout(val_col)
        if data:
            spark = Sparkline(data, color=tone, w=76, h=30)
            bot.addWidget(spark, 0, Qt.AlignBottom)
        lay.addLayout(bot)


class EngineHero(Card):
    engine_toggled = Signal(bool)
    scan_requested = Signal()
    navigate = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent, pad=False)
        self._engine = True
        self._remaining = 184
        self._interval = 300
        self._today = 7
        self._max = 10
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── left: status ──
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(16, 16, 16, 16)
        left_lay.setSpacing(14)

        # header
        hdr = QHBoxLayout()
        self._dot = PulsingDot("#1b8a5a", 9)
        hdr.addWidget(self._dot)
        title = QLabel("Auto-Bid Engine")
        title.setStyleSheet("font-size:14px; font-weight:700;")
        hdr.addWidget(title)
        self._chip = Chip("Active", tone="#1b8a5a")
        hdr.addWidget(self._chip)
        hdr.addStretch(1)
        run_lbl = QLabel("Running")
        run_lbl.setStyleSheet("font-size:12px; color:#3d4452;")
        hdr.addWidget(run_lbl)
        self._toggle = Toggle(True)
        self._toggle.toggled.connect(self._on_toggle)
        hdr.addWidget(self._toggle)
        left_lay.addLayout(hdr)

        # rings + stats
        rings_row = QHBoxLayout()
        rings_row.setSpacing(20)

        self._ring_scan = Ring(self._interval - self._remaining, self._interval, 108, 10, "#1b8a5a")
        center_scan = QWidget()
        cs_lay = QVBoxLayout(center_scan)
        cs_lay.setContentsMargins(0, 0, 0, 0)
        cs_lay.setAlignment(Qt.AlignCenter)
        self._scan_lbl = QLabel(_mmss(self._remaining))
        self._scan_lbl.setStyleSheet("font-size:20px; font-weight:700; font-family:'JetBrains Mono'; color:#0d1117;")
        self._scan_lbl.setAlignment(Qt.AlignCenter)
        cs_sub = QLabel("NEXT SCAN")
        cs_sub.setStyleSheet("font-size:9px; color:#7c8494; letter-spacing:.08em;")
        cs_sub.setAlignment(Qt.AlignCenter)
        cs_lay.addWidget(self._scan_lbl)
        cs_lay.addWidget(cs_sub)
        self._ring_scan.add_center_widget(center_scan)
        rings_row.addWidget(self._ring_scan)

        self._ring_bids = Ring(self._today, self._max, 108, 10, "#16a34a")
        center_bids = QWidget()
        cb_lay = QVBoxLayout(center_bids)
        cb_lay.setContentsMargins(0, 0, 0, 0)
        cb_lay.setAlignment(Qt.AlignCenter)
        self._bids_lbl = QLabel(f"{self._today}/{self._max}")
        self._bids_lbl.setStyleSheet("font-size:22px; font-weight:700; color:#0d1117;")
        self._bids_lbl.setAlignment(Qt.AlignCenter)
        cb_sub = QLabel("BIDS TODAY")
        cb_sub.setStyleSheet("font-size:9px; color:#7c8494; letter-spacing:.08em;")
        cb_sub.setAlignment(Qt.AlignCenter)
        cb_lay.addWidget(self._bids_lbl)
        cb_lay.addWidget(cb_sub)
        self._ring_bids.add_center_widget(center_bids)
        rings_row.addWidget(self._ring_bids)

        # mini stats column
        stats_col = QVBoxLayout()
        stats_col.setSpacing(10)
        for label, value in [("Matched this scan", "—"), ("Below quality score", "—"), ("Proposals generated", "—")]:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size:12px; color:#3d4452;")
            row.addWidget(lbl, 1)
            val = QLabel(value)
            val.setStyleSheet("font-size:13px; font-weight:700; font-family:'JetBrains Mono';")
            row.addWidget(val)
            stats_col.addLayout(row)
        rings_row.addLayout(stats_col, 1)
        left_lay.addLayout(rings_row)

        # action buttons
        btns = QHBoxLayout()
        btns.setSpacing(8)
        btn_scan = QPushButton("Run scan now")
        btn_scan.setObjectName("btn-primary")
        btn_scan.clicked.connect(self.scan_requested)
        btns.addWidget(btn_scan)
        btn_rules = QPushButton("Bid rules")
        btn_rules.setObjectName("btn-default")
        btn_rules.clicked.connect(lambda: self.navigate.emit("settings"))
        btns.addWidget(btn_rules)
        btn_activity = QPushButton("View activity")
        btn_activity.setObjectName("btn-ghost")
        btn_activity.clicked.connect(lambda: self.navigate.emit("bids"))
        btns.addWidget(btn_activity)
        btns.addStretch(1)
        left_lay.addLayout(btns)

        outer.addWidget(left, 3)

        # ── divider ──
        div = QFrame()
        div.setFrameShape(QFrame.VLine)
        div.setStyleSheet("color: #e2e5eb;")
        outer.addWidget(div)

        # ── right: rules summary ──
        right = QWidget()
        right.setStyleSheet("background:#f7f8fa;")
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(16, 16, 16, 16)
        right_lay.setSpacing(10)
        right_lay.addWidget(SectionLabel("Active rules"))

        rules = [
            ("Min budget", "$250"),
            ("Max bids / day", "10"),
            ("Keywords", "python, react, automation"),
            ("Excluded", "logo, crypto, nft"),
            ("Min client score", "70 / 100"),
        ]
        self._rule_labels: dict[str, QLabel] = {}
        for key, val in rules:
            row = QHBoxLayout()
            k_lbl = QLabel(key)
            k_lbl.setStyleSheet("font-size:12px; color:#7c8494; min-width:110px;")
            row.addWidget(k_lbl)
            v_lbl = QLabel(val)
            v_lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452; font-family:'JetBrains Mono';")
            row.addWidget(v_lbl, 1)
            right_lay.addLayout(row)
            self._rule_labels[key] = v_lbl

        right_lay.addStretch(1)

        tg_row = QHBoxLayout()
        tg_row.setSpacing(8)
        tg_icon = QLabel("✈")
        tg_icon.setStyleSheet("font-size:14px; color:#1b8a5a;")
        tg_row.addWidget(tg_icon)
        tg_lbl = QLabel("Telegram alerts")
        tg_lbl.setStyleSheet("font-size:12px; color:#3d4452;")
        tg_row.addWidget(tg_lbl, 1)
        tg_chip = Chip("Connected", tone="#1b8a5a")
        tg_row.addWidget(tg_chip)
        tg_frame = QFrame()
        tg_frame.setLayout(tg_row)
        tg_frame.setStyleSheet("background:rgba(27,138,90,0.06); border:1px dashed rgba(27,138,90,0.3); border-radius:6px; padding:8px;")
        right_lay.addWidget(tg_frame)

        outer.addWidget(right, 2)

    def _on_toggle(self, on: bool):
        self.engine_toggled.emit(on)

    def update_state(self, engine: bool, remaining: int, interval: int, today: int, max_bids: int):
        self._engine = engine
        self._remaining = remaining
        self._interval = interval
        self._today = today
        self._max = max_bids
        self._toggle.set_on(engine, silent=True)
        self._ring_scan.set_value(interval - remaining)
        self._ring_scan._max = interval
        self._scan_lbl.setText(_mmss(remaining) if engine else "—:—")
        self._ring_bids.set_value(today)
        self._ring_bids._max = max_bids
        self._bids_lbl.setText(f"{today}/{max_bids}")
        self._chip = None  # chip text update skipped for simplicity

    def update_rules(self, rules):
        mapping = {
            "Min budget": f"${rules.min_budget:,.0f}",
            "Max bids / day": str(rules.max_bids_per_day),
            "Keywords": ", ".join(rules.required_keywords[:3]),
            "Excluded": ", ".join(rules.excluded_keywords[:3]),
            "Min client score": f"{rules.min_client_score} / 100",
        }
        for key, val in mapping.items():
            if key in self._rule_labels:
                self._rule_labels[key].setText(val)


class ActivityFeed(Card):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setSpacing(0)

        hdr = QHBoxLayout()
        title = QLabel("Activity")
        title.setStyleSheet("font-size:13px; font-weight:700;")
        hdr.addWidget(title)
        self._dot = PulsingDot("#16a34a", 6)
        hdr.addWidget(self._dot)
        hdr.addStretch(1)
        lay.addLayout(hdr)
        lay.addSpacing(10)

        self._feed_layout = QVBoxLayout()
        self._feed_layout.setSpacing(0)
        lay.addLayout(self._feed_layout)
        lay.addStretch(1)

    def set_items(self, items):
        while self._feed_layout.count():
            w = self._feed_layout.takeAt(0).widget()
            if w:
                w.deleteLater()

        kind_icons = {
            "award": ("★", "#16a34a"),
            "msg":   ("✈", "#1b8a5a"),
            "bid":   ("◆", "#1b8a5a"),
            "ai":    ("⚙", "#2563eb"),
            "skip":  ("✕", "#7c8494"),
            "scan":  ("↺", "#3d4452"),
        }
        for i, item in enumerate(items):
            row = QWidget()
            row_lay = QHBoxLayout(row)
            row_lay.setContentsMargins(0, 8, 0, 8)
            row_lay.setSpacing(10)

            if i > 0:
                sep = HDivider()
                self._feed_layout.addWidget(sep)

            ic, col = kind_icons.get(item.kind, ("▪", "#7c8494"))
            icon_box = QLabel(ic)
            icon_box.setFixedSize(26, 26)
            icon_box.setAlignment(Qt.AlignCenter)
            icon_box.setStyleSheet(f"background:#eef0f4; border-radius:4px; color:{col}; font-size:12px;")
            row_lay.addWidget(icon_box)

            text_col = QVBoxLayout()
            text_col.setSpacing(1)
            t_lbl = QLabel(item.title)
            t_lbl.setStyleSheet("font-size:12px; font-weight:600;")
            text_col.addWidget(t_lbl)
            d_lbl = QLabel(item.detail)
            d_lbl.setStyleSheet("font-size:10px; color:#7c8494;")
            d_lbl.setMaximumWidth(240)
            text_col.addWidget(d_lbl)
            row_lay.addLayout(text_col, 1)

            when_lbl = QLabel(item.when)
            when_lbl.setStyleSheet("font-size:10px; color:#7c8494; font-family:'JetBrains Mono';")
            row_lay.addWidget(when_lbl)

            self._feed_layout.addWidget(row)


class Dashboard(QWidget):
    navigate = Signal(str)
    engine_toggled = Signal(bool)
    scan_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _build(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        # Header
        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        now = datetime.datetime.now()
        self._greeting_lbl = QLabel(f"{_greeting()}, Alex")
        self._greeting_lbl.setStyleSheet("font-size:24px; font-weight:700; letter-spacing:-0.02em;")
        day_str = now.strftime("%A, %B %d").lstrip("0").replace(" 0", " ")
        sub = QLabel(f"{day_str} · engine ready")
        sub.setStyleSheet("font-size:12px; color:#7c8494; margin-top:2px;")
        title_col.addWidget(self._greeting_lbl)
        title_col.addWidget(sub)
        hdr.addLayout(title_col, 1)

        btn_open = QPushButton("Open Freelancer.com")
        btn_open.setObjectName("btn-default")
        scan_btn = QPushButton("Scan projects")
        scan_btn.setObjectName("btn-primary")
        scan_btn.clicked.connect(lambda: self.navigate.emit("projects"))
        hdr.addWidget(btn_open)
        hdr.addWidget(scan_btn)
        lay.addLayout(hdr)

        # Engine hero
        self._engine_hero = EngineHero()
        self._engine_hero.engine_toggled.connect(self.engine_toggled)
        self._engine_hero.scan_requested.connect(self.scan_requested)
        self._engine_hero.navigate.connect(self.navigate)
        lay.addWidget(self._engine_hero)

        # Stat cards
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(12)
        self._stat_cards = []
        stats_data = [
            ("Bids today",    "—",    "3 manual · auto",  [3,5,4,6,5,7,7], "#1b8a5a"),
            ("Active bids",   "—",    "in client pipeline",[10,12,11,14,15,16,18], "#2563eb"),
            ("Win rate",      "—%",   "last 7 days",      [22,25,24,28,27,30,31], "#16a34a"),
            ("Awarded",       "$—",   "last 30 days",     [6,7,9,8,11,12,14], "#16a34a"),
            ("Avg. proposal", "—s",   "AI generation",    [6,5,5,4,4,4,4], "#2563eb"),
        ]
        for label, val, sub, data, tone in stats_data:
            sc = StatCard(label, val, sub, data, tone)
            stats_grid.addWidget(sc)
            self._stat_cards.append(sc)
        lay.addLayout(stats_grid)

        # Bottom row: bid volume + activity
        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        # Bid volume card
        vol_card = Card()
        vol_lay = QVBoxLayout(vol_card)
        vol_hdr = QHBoxLayout()
        vol_lbl = QLabel("Bid volume")
        vol_lbl.setStyleSheet("font-size:13px; font-weight:700;")
        vol_hdr.addWidget(vol_lbl)
        vol_sub = QLabel("last 14 days")
        vol_sub.setStyleSheet("font-size:10px; color:#7c8494; margin-left:8px;")
        vol_hdr.addWidget(vol_sub)
        vol_hdr.addStretch(1)
        vol_lay.addLayout(vol_hdr)

        vol_num = QHBoxLayout()
        self._total_lbl = QLabel("—")
        self._total_lbl.setStyleSheet("font-size:32px; font-weight:700; letter-spacing:-0.02em;")
        vol_num.addWidget(self._total_lbl)
        sub_lbl = QLabel("total bids")
        sub_lbl.setStyleSheet("font-size:10px; color:#7c8494; margin-left:8px;")
        sub_lbl.setAlignment(Qt.AlignBottom)
        vol_num.addWidget(sub_lbl)
        vol_num.addStretch(1)
        self._bar_chart = BarChart(h=90)
        vol_num.addWidget(self._bar_chart, 2)
        vol_lay.addLayout(vol_num)

        # summary row
        summary = QHBoxLayout()
        for label, val, color in [("Acceptance", "—%", "#16a34a"), ("Avg. bid value", "$—", "#0d1117"), ("Response rate", "—%", "#2563eb")]:
            col = QVBoxLayout()
            k = QLabel(label)
            k.setStyleSheet("font-size:10px; color:#7c8494;")
            v = QLabel(val)
            v.setStyleSheet(f"font-size:17px; font-weight:700; color:{color};")
            col.addWidget(k)
            col.addWidget(v)
            summary.addLayout(col)
        vol_lay.addSpacing(8)
        vol_lay.addWidget(HDivider())
        vol_lay.addSpacing(8)
        vol_lay.addLayout(summary)

        bottom.addWidget(vol_card, 3)

        # Activity feed
        self._activity = ActivityFeed()
        bottom.addWidget(self._activity, 2)

        lay.addLayout(bottom)
        lay.addStretch(1)

        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def update_engine(self, engine: bool, remaining: int, interval: int, today: int, max_bids: int):
        self._engine_hero.update_state(engine, remaining, interval, today, max_bids)

    def update_rules(self, rules):
        self._engine_hero.update_rules(rules)

    def set_activity(self, items):
        self._activity.set_items(items)

    def set_series(self, series: list[int], wins: list[int]):
        self._bar_chart.set_data(series, wins)
        self._total_lbl.setText(str(sum(series)))
