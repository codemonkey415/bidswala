"""Main application window — routing, engine loop, theme."""
import threading
from datetime import datetime
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QFrame, QApplication, QLineEdit,
)
from PySide6.QtCore import Qt, Signal, QTimer, Slot
from PySide6.QtGui import QColor, QPalette

from ui.sidebar import Sidebar
from ui.screens.dashboard import Dashboard
from ui.screens.projects import ProjectsScreen
from ui.screens.bids import BidsScreen
from ui.screens.messages import MessagesScreen
from ui.screens.settings import SettingsScreen
from ui.theme import get_tokens, build_stylesheet, ACCENT_OPTIONS
from ui.components import Avatar, Chip, Segmented, VDivider
from engine.scheduler import ScanScheduler
from engine.bidder import BidEngine
from engine.scanner import apply_rules
from models import ActivityItem, BidStatus


class TitleBar(QFrame):
    mode_toggled = Signal()
    route_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("titlebar")
        self.setFixedHeight(48)
        self._mode = "light"
        self._dir = "aurora"
        self._build()

    def _build(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(14)

        # macOS-style dots
        for color in ["#ff5f57", "#febc2e", "#28c840"]:
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{color}; font-size:11px;")
            lay.addWidget(dot)

        div = QFrame()
        div.setFrameShape(QFrame.VLine)
        div.setFixedHeight(20)
        div.setStyleSheet("color:#e2e5eb;")
        lay.addWidget(div)

        # logo + name
        logo = QLabel("✓")
        logo.setFixedSize(22, 22)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background:#1b8a5a; border-radius:4px; color:white; font-size:11px; font-weight:700;")
        lay.addWidget(logo)
        app_name = QLabel("Bidswala")
        app_name.setStyleSheet("font-size:15px; font-weight:700; letter-spacing:-0.01em;")
        lay.addWidget(app_name)
        version_chip = Chip("v1.0")
        lay.addWidget(version_chip)

        # search bar (center)
        lay.addStretch(1)
        search_frame = QFrame()
        search_frame.setStyleSheet(
            "QFrame { background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; }"
        )
        search_frame.setFixedSize(380, 30)
        s_lay = QHBoxLayout(search_frame)
        s_lay.setContentsMargins(10, 0, 10, 0)
        s_lay.setSpacing(6)
        s_icon = QLabel("🔍")
        s_icon.setStyleSheet("font-size:12px; color:#7c8494;")
        s_lay.addWidget(s_icon)
        s_input = QLabel("Search projects, bids, clients…")
        s_input.setStyleSheet("font-size:12px; color:#7c8494;")
        s_lay.addWidget(s_input, 1)
        kbd = QLabel("⌘K")
        kbd.setStyleSheet(
            "font-size:10px; color:#7c8494; font-family:'JetBrains Mono';"
            "background:white; border:1px solid #e2e5eb; border-radius:4px; padding:1px 5px;"
        )
        s_lay.addWidget(kbd)
        lay.addWidget(search_frame)
        lay.addStretch(1)

        # direction segmented
        self._dir_seg = Segmented(
            [{"value": "aurora", "label": "Aurora"},
             {"value": "carbon", "label": "Carbon"},
             {"value": "editorial", "label": "Editorial"}],
            "aurora"
        )
        self._dir_seg.changed.connect(self._on_dir)
        lay.addWidget(self._dir_seg)

        # mode toggle
        self._mode_btn = QPushButton("🌙")
        self._mode_btn.setFixedSize(32, 30)
        self._mode_btn.setStyleSheet(
            "QPushButton{background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; font-size:14px;}"
            "QPushButton:hover{background:#eef0f4;}"
        )
        self._mode_btn.clicked.connect(self.mode_toggled)
        lay.addWidget(self._mode_btn)

        # notification bell
        notif_btn = QPushButton("💬")
        notif_btn.setFixedSize(32, 30)
        notif_btn.setStyleSheet(
            "QPushButton{background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; font-size:13px;}"
        )
        lay.addWidget(notif_btn)

        # avatar
        av = Avatar("Alex Mercer", 28)
        lay.addWidget(av)

    def set_mode(self, mode: str):
        self._mode = mode
        self._mode_btn.setText("☀" if mode == "dark" else "🌙")

    def _on_dir(self, direction: str):
        self._dir = direction
        self.route_changed.emit(direction)  # reused signal for direction changes


class AppWindow(QMainWindow):
    def __init__(self, config):
        super().__init__()
        self._config = config
        self._engine_on = config.get("auto_bid_enabled", False)
        self._today_bids = 0
        self._max_bids = config.get_rules().max_bids_per_day
        self._activity: list[ActivityItem] = []
        self._bids = []
        self._direction = config.get("theme_direction", "aurora")
        self._mode = config.get("theme_mode", "light")
        self._accent = config.get("theme_accent", "#1b8a5a")
        self._density = config.get("theme_density", "regular")

        self._bid_engine = BidEngine(config)
        self._scheduler = ScanScheduler()

        self.setWindowTitle("Bidswala")
        self.setMinimumSize(1100, 700)
        self.resize(1440, 900)
        self._build_ui()
        self._apply_theme()
        self._connect_signals()
        self._load_mock_data()

        if self._engine_on:
            rules = config.get_rules()
            self._scheduler.set_interval(rules.scan_interval_minutes * 60)
            self._scheduler.start()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._titlebar = TitleBar()
        root.addWidget(self._titlebar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._sidebar = Sidebar()
        body.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        self._dashboard = Dashboard()
        self._projects = ProjectsScreen(self._config)
        self._bids_screen = BidsScreen()
        self._messages = MessagesScreen()
        self._settings = SettingsScreen(self._config)

        self._stack.addWidget(self._dashboard)   # 0
        self._stack.addWidget(self._projects)    # 1
        self._stack.addWidget(self._bids_screen) # 2
        self._stack.addWidget(self._messages)    # 3
        self._stack.addWidget(self._settings)    # 4

        body.addWidget(self._stack, 1)
        body_widget = QWidget()
        body_widget.setLayout(body)
        root.addWidget(body_widget, 1)

    def _connect_signals(self):
        # sidebar navigation
        self._sidebar.route_changed.connect(self._navigate)
        self._sidebar.engine_toggled.connect(self._toggle_engine)

        # titlebar
        self._titlebar.mode_toggled.connect(self._toggle_mode)
        self._titlebar.route_changed.connect(self._on_dir_change)

        # dashboard
        self._dashboard.navigate.connect(self._navigate)
        self._dashboard.engine_toggled.connect(self._toggle_engine)
        self._dashboard.scan_requested.connect(self._run_scan)

        # projects
        self._projects.bid_submitted.connect(self._on_bid_submitted)

        # settings
        self._settings.saved.connect(self._on_settings_saved)
        self._settings.engine_toggled.connect(self._toggle_engine)

        # scheduler
        self._scheduler.scan_triggered.connect(self._run_scan)
        self._scheduler.tick.connect(self._on_tick)

    def _navigate(self, route: str):
        idx = {"dashboard": 0, "projects": 1, "bids": 2, "messages": 3, "settings": 4}
        self._stack.setCurrentIndex(idx.get(route, 0))
        self._sidebar.set_route(route)

    def _toggle_engine(self, on: bool):
        self._engine_on = on
        self._config.set("auto_bid_enabled", on)
        rules = self._config.get_rules()
        if on:
            self._scheduler.set_interval(rules.scan_interval_minutes * 60)
            self._scheduler.start()
        else:
            self._scheduler.stop()
        self._update_engine_ui()

    def _toggle_mode(self):
        self._mode = "dark" if self._mode == "light" else "light"
        self._config.set("theme_mode", self._mode)
        self._titlebar.set_mode(self._mode)
        self._apply_theme()

    def _on_dir_change(self, direction: str):
        self._direction = direction
        self._config.set("theme_direction", direction)
        self._apply_theme()

    @Slot(int)
    def _on_tick(self, remaining: int):
        self._sidebar.update_engine(
            self._engine_on, self._today_bids, self._max_bids, remaining
        )
        self._dashboard.update_engine(
            self._engine_on, remaining, self._scheduler.interval,
            self._today_bids, self._max_bids
        )

    def _run_scan(self):
        if not self._config.get("freelancer_token"):
            self._add_activity(ActivityItem(
                "Scan skipped", "No Freelancer token configured",
                datetime.now().strftime("%H:%M"), "skip"
            ))
            return

        self._add_activity(ActivityItem(
            "Scan started", "Fetching projects from Freelancer.com",
            datetime.now().strftime("%H:%M"), "scan"
        ))

        def _fetch():
            try:
                from api.freelancer import FreelancerClient
                fl = FreelancerClient(
                    self._config.get("freelancer_token"),
                    self._config.get("freelancer_sandbox", False),
                )
                rules = self._config.get_rules()
                projects = fl.search_projects(
                    min_budget=rules.min_budget,
                    project_types=rules.project_types,
                )
                matched, skipped = apply_rules(projects, rules)
                QTimer.singleShot(0, lambda: self._on_scan_done(projects, matched, skipped))
            except Exception as e:
                QTimer.singleShot(0, lambda: self._on_scan_error(str(e)))

        threading.Thread(target=_fetch, daemon=True).start()

    def _on_scan_done(self, all_projects, matched, skipped):
        self._projects.set_projects(all_projects)
        self._add_activity(ActivityItem(
            "Scan completed",
            f"{len(all_projects)} projects · {len(matched)} matched rules",
            datetime.now().strftime("%H:%M"), "scan"
        ))
        if self._engine_on and matched:
            for proj in matched[:2]:
                self._bid_engine.auto_bid(
                    proj,
                    on_done=self._on_auto_bid_done,
                    on_error=lambda e, p=proj: self._on_auto_bid_error(p, e),
                )

    def _on_scan_error(self, error: str):
        self._add_activity(ActivityItem(
            "Scan failed", error[:60],
            datetime.now().strftime("%H:%M"), "skip"
        ))

    def _on_auto_bid_done(self, bid):
        self._bids.insert(0, bid)
        self._bids_screen.set_bids(self._bids)
        self._today_bids += 1
        self._add_activity(ActivityItem(
            "Auto-bid submitted",
            f"{bid.project_title[:40]} · ${bid.amount:,.0f}",
            datetime.now().strftime("%H:%M"), "bid"
        ))

    def _on_auto_bid_error(self, project, error: str):
        self._add_activity(ActivityItem(
            "Bid failed", f"{project.title[:40]}: {error[:40]}",
            datetime.now().strftime("%H:%M"), "skip"
        ))

    def _on_bid_submitted(self, project, amount, period, proposal, model_name):
        from models import Bid, BidStatus
        bid = Bid(
            id=f"manual_{project.id}",
            project_title=project.title,
            project_id=project.id,
            amount=amount,
            period=period,
            status=BidStatus.PENDING,
            when=datetime.now().strftime("%H:%M"),
            model=model_name,
            auto=False,
            proposal=proposal,
        )
        self._bids.insert(0, bid)
        self._bids_screen.set_bids(self._bids)
        self._today_bids += 1
        self._add_activity(ActivityItem(
            "Bid submitted",
            f"{project.title[:40]} · ${amount:,.0f}",
            datetime.now().strftime("%H:%M"), "bid"
        ))

        def _submit_bg():
            try:
                from api.freelancer import FreelancerClient
                from api.telegram import TelegramClient
                fl = FreelancerClient(
                    self._config.get("freelancer_token", ""),
                    self._config.get("freelancer_sandbox", False),
                )
                fl.submit_bid(project.id, amount, period, proposal)
                tg = TelegramClient(
                    self._config.get("telegram_bot_token", ""),
                    self._config.get("telegram_chat_id", ""),
                )
                tg.send_bid_submitted(project.title, amount)
            except Exception:
                pass

        threading.Thread(target=_submit_bg, daemon=True).start()

    def _on_settings_saved(self):
        rules = self._config.get_rules()
        self._max_bids = rules.max_bids_per_day
        self._dashboard.update_rules(rules)
        if self._engine_on:
            self._scheduler.set_interval(rules.scan_interval_minutes * 60)

    def _add_activity(self, item: ActivityItem):
        self._activity.insert(0, item)
        self._activity = self._activity[:20]
        self._dashboard.set_activity(self._activity)

    def _update_engine_ui(self):
        rem = self._scheduler.remaining if self._engine_on else self._scheduler.interval
        self._sidebar.update_engine(self._engine_on, self._today_bids, self._max_bids, rem)
        self._dashboard.update_engine(
            self._engine_on, rem, self._scheduler.interval,
            self._today_bids, self._max_bids
        )

    def _apply_theme(self):
        tokens = get_tokens(self._direction, self._mode, self._accent, self._density)
        stylesheet = build_stylesheet(tokens)
        QApplication.instance().setStyleSheet(stylesheet)

    def _load_mock_data(self):
        """Populate UI with mock data until real API is configured."""
        from models import Project, ProjectType, Bid, BidStatus, Thread, Message, ActivityItem

        mock_projects = [
            Project("38842011", "Build a React + Django SaaS dashboard with Stripe billing",
                    "We need an experienced full-stack team to build the admin + customer dashboard.",
                    ["React", "Django", "Stripe", "PostgreSQL"], 1500, 3000, ProjectType.FIXED, "$",
                    "2m ago", 14, "United States", "🇺🇸", True, 96),
            Project("38841977", "Python automation script for invoice scraping + Google Sheets",
                    "Looking for a Python dev to automate downloading invoices.",
                    ["Python", "Web Scraping", "Automation", "Selenium"], 250, 750, ProjectType.FIXED, "$",
                    "6m ago", 22, "Australia", "🇦🇺", True, 91),
            Project("38841902", "Senior backend engineer — FastAPI microservices (ongoing)",
                    "Ongoing hourly engagement to extend our microservice platform.",
                    ["FastAPI", "Python", "Docker", "AWS"], 25, 50, ProjectType.HOURLY, "$",
                    "11m ago", 9, "United Kingdom", "🇬🇧", True, 88),
            Project("38841833", "AI chatbot for customer support using LangChain + OpenAI",
                    "Build a RAG chatbot trained on our help-center docs.",
                    ["LangChain", "OpenAI", "Python", "Vector DB"], 800, 2000, ProjectType.FIXED, "$",
                    "24m ago", 18, "Germany", "🇩🇪", True, 93),
            Project("38841790", "Logo + brand identity for crypto trading platform",
                    "Need a modern logo and brand kit for our new crypto exchange.",
                    ["Logo Design", "Branding", "Illustrator"], 80, 250, ProjectType.FIXED, "$",
                    "29m ago", 47, "UAE", "🇦🇪", False, 38),
            Project("38841744", "Data pipeline: Airflow + dbt + Snowflake setup",
                    "Stand up a modern data stack. Ingest from Postgres + Stripe + HubSpot.",
                    ["Airflow", "dbt", "Snowflake", "Python"], 1200, 2500, ProjectType.FIXED, "$",
                    "34m ago", 7, "United States", "🇺🇸", True, 95),
        ]
        self._projects.set_projects(mock_projects)

        mock_bids = [
            Bid("b901", "Build a React + Django SaaS dashboard", "38842011", 2250, 21, BidStatus.AWARDED,
                "Today 09:14", "Claude", False, "Your Stripe-billed SaaS dashboard is exactly the kind of build I ship end to end."),
            Bid("b900", "Data pipeline: Airflow + dbt + Snowflake", "38841744", 1850, 18, BidStatus.SHORTLISTED,
                "Today 08:51", "Claude", True, ""),
            Bid("b899", "AI chatbot for customer support", "38841833", 1400, 14, BidStatus.PENDING,
                "Today 08:32", "GPT-4o", True, ""),
            Bid("b898", "Senior backend engineer — FastAPI", "38841902", 38, 30, BidStatus.PENDING,
                "Today 08:05", "Claude", True, ""),
            Bid("b895", "Python automation script for invoice scraping", "38841977", 500, 7, BidStatus.LOST,
                "Yesterday 16:10", "GPT-4o", True, ""),
        ]
        self._bids = mock_bids
        self._bids_screen.set_bids(mock_bids)

        mock_threads = [
            Thread("t1", "Michael Robovsky", "mrobovsky", "🇺🇸", "React + Django SaaS dashboard",
                   True, True, "2m", "Great proposal — can you hop on a quick call tomorrow?",
                   [Message(False, "Hi! We reviewed your bid and really liked the weekly-demo approach.", "09:31"),
                    Message(False, "Great proposal — can you hop on a quick call tomorrow?", "09:32")]),
            Thread("t2", "Lena Fischer", "lenaf_de", "🇩🇪", "AI chatbot — LangChain + OpenAI",
                   True, True, "26m", "What vector DB would you recommend for ~12k help-center docs?",
                   [Message(False, "Thanks for the detailed proposal.", "09:05"),
                    Message(False, "What vector DB would you recommend for ~12k help-center docs?", "09:07")]),
            Thread("t3", "James Whitfield", "jwhitfield", "🇬🇧", "FastAPI microservices (ongoing)",
                   False, True, "1h", "Sounds good. Sending over repo access now.",
                   [Message(True, "Happy to start with the test suite audit before touching features.", "08:10"),
                    Message(False, "Sounds good. Sending over repo access now.", "08:14")]),
        ]
        self._messages.set_threads(mock_threads)

        mock_activity = [
            ActivityItem("Bid awarded", "React + Django SaaS dashboard · $2,250", "09:14", "award"),
            ActivityItem("New message", "Michael Robovsky · forwarded to Telegram", "09:32", "msg"),
            ActivityItem("Auto-bid submitted", "Data pipeline: Airflow + dbt · $1,850", "08:51", "bid"),
            ActivityItem("Proposal generated", "Claude · AI chatbot (LangChain)", "08:31", "ai"),
            ActivityItem("Project skipped", "Logo design · below quality score (38)", "07:52", "skip"),
            ActivityItem("Scan completed", "12 new projects · 5 matched rules", "07:50", "scan"),
        ]
        for item in mock_activity:
            self._activity.append(item)
        self._dashboard.set_activity(self._activity)

        from data import MOCK_SERIES, MOCK_WINS
        self._dashboard.set_series(MOCK_SERIES, MOCK_WINS)
        self._dashboard.update_rules(self._config.get_rules())
        self._update_engine_ui()
