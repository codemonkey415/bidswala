"""Projects screen — table + AI bid-composer drawer."""
import threading
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QSizePolicy, QLineEdit, QTextEdit, QScrollArea,
    QAbstractItemView, QSpinBox,
)
from PySide6.QtCore import Qt, Signal, QTimer, QThread, QObject
from PySide6.QtGui import QColor
from ui.components import Chip, Toggle, ScoreBar, Segmented, Card, SectionLabel, HDivider
from models import Project, AIModel


class ProposalWorker(QObject):
    token = Signal(str)
    finished = Signal()
    error = Signal(str)

    def __init__(self, project, config):
        super().__init__()
        self._project = project
        self._config = config
        self._cancelled = False

    def run(self):
        try:
            from api.ai import generate_proposal
            model = AIModel(self._config.get("ai_model", AIModel.CLAUDE.value))
            cfg = {
                "anthropic_key": self._config.get("anthropic_key", ""),
                "openai_key": self._config.get("openai_key", ""),
                "ollama_base_url": self._config.get("ollama_base_url", "http://localhost:11434"),
                "ollama_model": self._config.get("ollama_model", "llama3"),
            }
            for tok in generate_proposal(
                self._project,
                self._config.get("profile", ""),
                self._config.get("proposal_template", ""),
                model,
                cfg,
            ):
                if self._cancelled:
                    break
                self.token.emit(tok)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))

    def cancel(self):
        self._cancelled = True


class BidDrawer(QFrame):
    submitted = Signal(object, float, int, str, str)
    closed = Signal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._project = None
        self._worker = None
        self._thread = None
        self._proposal = ""
        self._phase = "idle"
        self.setObjectName("bid-drawer")
        self.setFixedWidth(560)
        self.setStyleSheet(
            "#bid-drawer { background: white; border-left: 1px solid #e2e5eb; }"
        )
        self._build()
        self.hide()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # header
        hdr = QFrame()
        hdr.setStyleSheet("border-bottom: 1px solid #e2e5eb; background: white;")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(14, 12, 14, 12)
        hdr_lay.setSpacing(10)
        icon = QLabel("◆")
        icon.setFixedSize(30, 30)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("background:rgba(27,138,90,0.12); border-radius:6px; color:#1b8a5a; font-size:14px;")
        hdr_lay.addWidget(icon)
        title_col = QVBoxLayout()
        title_lbl = QLabel("Compose bid")
        title_lbl.setStyleSheet("font-size:13px; font-weight:700;")
        self._proj_id_lbl = QLabel("Project #—")
        self._proj_id_lbl.setStyleSheet("font-size:10px; color:#7c8494;")
        title_col.addWidget(title_lbl)
        title_col.addWidget(self._proj_id_lbl)
        hdr_lay.addLayout(title_col, 1)
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setStyleSheet("QPushButton{background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; font-size:12px; color:#3d4452;} QPushButton:hover{background:#eef0f4;}")
        close_btn.clicked.connect(self._close)
        hdr_lay.addWidget(close_btn)
        lay.addWidget(hdr)

        # scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(16, 16, 16, 16)
        body_lay.setSpacing(14)

        # project info
        self._proj_title = QLabel()
        self._proj_title.setStyleSheet("font-size:14px; font-weight:700; line-height:1.35;")
        self._proj_title.setWordWrap(True)
        body_lay.addWidget(self._proj_title)

        self._skills_row = QHBoxLayout()
        self._skills_row.setSpacing(6)
        body_lay.addLayout(self._skills_row)

        self._proj_meta = QLabel()
        self._proj_meta.setStyleSheet("font-size:12px; color:#3d4452;")
        body_lay.addWidget(self._proj_meta)

        self._proj_desc = QLabel()
        self._proj_desc.setWordWrap(True)
        self._proj_desc.setStyleSheet(
            "font-size:12px; color:#3d4452; line-height:1.5; padding:10px;"
            "background:#f7f8fa; border-radius:6px; border:1px solid #e2e5eb;"
        )
        body_lay.addWidget(self._proj_desc)

        # amount + period
        fields_row = QHBoxLayout()
        fields_row.setSpacing(12)

        amount_col = QVBoxLayout()
        amount_lbl = QLabel("Bid amount")
        amount_lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
        amount_col.addWidget(amount_lbl)
        self._amount_input = QLineEdit()
        self._amount_input.setPlaceholderText("0")
        self._amount_input.setStyleSheet("padding-left: 18px;")
        amount_col.addWidget(self._amount_input)
        fields_row.addLayout(amount_col)

        period_col = QVBoxLayout()
        self._period_lbl = QLabel("Delivery (days)")
        self._period_lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
        period_col.addWidget(self._period_lbl)
        self._period_input = QSpinBox()
        self._period_input.setRange(1, 365)
        self._period_input.setValue(14)
        period_col.addWidget(self._period_input)
        fields_row.addLayout(period_col)
        body_lay.addLayout(fields_row)

        # model selector
        model_hdr = QHBoxLayout()
        prop_lbl = SectionLabel("Proposal")
        model_hdr.addWidget(prop_lbl, 1)
        self._model_seg = Segmented(
            [{"value": "claude", "label": "Claude"},
             {"value": "openai", "label": "GPT-4o"},
             {"value": "ollama", "label": "Llama"}],
            "claude"
        )
        self._model_seg.changed.connect(self._regen)
        model_hdr.addWidget(self._model_seg)
        body_lay.addLayout(model_hdr)

        # proposal text
        self._proposal_box = QTextEdit()
        self._proposal_box.setReadOnly(False)
        self._proposal_box.setMinimumHeight(220)
        self._proposal_box.setStyleSheet(
            "background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; padding:12px; font-size:12px;"
        )
        body_lay.addWidget(self._proposal_box)

        regen_row = QHBoxLayout()
        regen_row.setSpacing(8)
        self._regen_btn = QPushButton("↺ Regenerate")
        self._regen_btn.setObjectName("btn-ghost")
        self._regen_btn.clicked.connect(self._regen)
        regen_row.addWidget(self._regen_btn)
        shorter_btn = QPushButton("✦ Make it shorter")
        shorter_btn.setObjectName("btn-ghost")
        regen_row.addWidget(shorter_btn)
        regen_row.addStretch(1)
        self._ready_chip = Chip("Generating…", tone="#2563eb")
        regen_row.addWidget(self._ready_chip)
        body_lay.addLayout(regen_row)

        scroll.setWidget(body)
        lay.addWidget(scroll, 1)

        # footer
        footer = QFrame()
        footer.setStyleSheet("border-top: 1px solid #e2e5eb; background: white;")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(14, 12, 14, 12)
        footer_lay.setSpacing(10)
        self._footer_lbl = QLabel("Bidding $— · Claude")
        self._footer_lbl.setStyleSheet("font-size:11px; color:#7c8494;")
        footer_lay.addWidget(self._footer_lbl, 1)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("btn-ghost")
        cancel_btn.clicked.connect(self._close)
        footer_lay.addWidget(cancel_btn)
        self._submit_btn = QPushButton("Submit bid")
        self._submit_btn.setObjectName("btn-primary")
        self._submit_btn.setEnabled(False)
        self._submit_btn.clicked.connect(self._submit)
        footer_lay.addWidget(self._submit_btn)
        lay.addWidget(footer)

    def open_for(self, project: Project):
        self._project = project
        self._proposal = ""
        self._submit_btn.setEnabled(False)
        self._proj_id_lbl.setText(f"Project #{project.id}")
        self._proj_title.setText(project.title)
        self._proj_meta.setText(
            f"{project.flag} {project.country}  ·  "
            f"{project.currency}{project.min_budget:,.0f}–{project.currency}{project.max_budget:,.0f} {project.project_type.value}"
            f"  ·  {project.bid_count} bids"
        )
        self._proj_desc.setText(project.desc[:400])
        mid = int((project.min_budget + project.max_budget) / 2)
        self._amount_input.setText(str(mid))
        period = 30 if project.project_type.value == "hourly" else 14
        self._period_lbl.setText("Hours / week" if project.project_type.value == "hourly" else "Delivery (days)")
        self._period_input.setValue(period)
        # clear skill chips
        while self._skills_row.count():
            item = self._skills_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for skill in project.skills[:4]:
            self._skills_row.addWidget(Chip(skill, tone="#3d4452"))
        self._skills_row.addStretch(1)
        self.show()
        self._regen()

    def _regen(self):
        if not self._project:
            return
        if self._thread and self._thread.isRunning():
            self._worker.cancel()
            self._thread.quit()
            self._thread.wait()
        self._proposal = ""
        self._proposal_box.clear()
        self._ready_chip.set_status("pending")
        self._ready_chip.setText("Generating…")
        self._submit_btn.setEnabled(False)

        # swap model in config temporarily
        self._config.set("ai_model", self._model_seg.value())

        self._worker = ProposalWorker(self._project, self._config)
        self._thread = QThread()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.token.connect(self._on_token)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self._thread.start()

    def _on_token(self, tok: str):
        self._proposal += tok
        self._proposal_box.setPlainText(self._proposal)
        # scroll to bottom
        sb = self._proposal_box.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_done(self):
        self._submit_btn.setEnabled(True)
        words = len(self._proposal.split())
        self._ready_chip.setText(f"Ready · {words} words")
        self._footer_lbl.setText(
            f"Bidding {self._config.get('freelancer_token', '') and '$' or '$'}{self._amount_input.text()} · {self._model_seg.value()}"
        )
        self._thread.quit()

    def _on_error(self, msg: str):
        self._proposal_box.setPlainText(f"[Error generating proposal]\n{msg}")
        self._ready_chip.setText("Error")
        self._submit_btn.setEnabled(False)
        self._thread.quit()

    def _submit(self):
        if not self._project:
            return
        try:
            amount = float(self._amount_input.text())
        except ValueError:
            amount = 0
        period = self._period_input.value()
        proposal = self._proposal_box.toPlainText()
        model_name = self._model_seg.value()
        self.submitted.emit(self._project, amount, period, proposal, model_name)
        self.hide()

    def _close(self):
        if self._thread and self._thread.isRunning():
            self._worker.cancel()
            self._thread.quit()
            self._thread.wait()
        self.hide()
        self.closed.emit()


class ProjectsScreen(QWidget):
    bid_submitted = Signal(object, float, int, str, str)
    navigate = Signal(str)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._projects: list[Project] = []
        self._done: dict[str, str] = {}
        self._scanning = False
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        main = QWidget()
        main_lay = QVBoxLayout(main)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # filter bar
        bar = QFrame()
        bar.setStyleSheet("background:#f7f8fa; border-bottom:1px solid #e2e5eb;")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(14, 10, 14, 10)
        bar_lay.setSpacing(10)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Keywords…")
        self._search.textChanged.connect(self._filter)
        bar_lay.addWidget(self._search, 1)

        self._type_seg = Segmented(
            [{"value": "fixed", "label": "Fixed"},
             {"value": "hourly", "label": "Hourly"},
             {"value": "both", "label": "All"}],
            "both"
        )
        self._type_seg.changed.connect(self._filter)
        bar_lay.addWidget(self._type_seg)

        bar_lay.addWidget(QLabel("Budget"))
        self._min_budget = QLineEdit("250")
        self._min_budget.setFixedWidth(64)
        self._min_budget.setStyleSheet("font-family:'JetBrains Mono';")
        bar_lay.addWidget(self._min_budget)
        bar_lay.addWidget(QLabel("–"))
        self._max_budget = QLineEdit("10000")
        self._max_budget.setFixedWidth(64)
        self._max_budget.setStyleSheet("font-family:'JetBrains Mono';")
        bar_lay.addWidget(self._max_budget)

        self._scan_btn = QPushButton("Scan")
        self._scan_btn.setObjectName("btn-primary")
        self._scan_btn.clicked.connect(self.request_scan)
        bar_lay.addWidget(self._scan_btn)

        main_lay.addWidget(bar)

        # table
        self._table = QTableWidget()
        self._table.setColumnCount(6)
        self._table.setHorizontalHeaderLabels(["Project", "Budget", "Posted", "Bids", "Match", ""])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for col, w in [(1, 130), (2, 72), (3, 48), (4, 90), (5, 140)]:
            self._table.horizontalHeader().setSectionResizeMode(col, QHeaderView.Fixed)
            self._table.setColumnWidth(col, w)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionMode(QAbstractItemView.NoSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setShowGrid(False)
        self._table.setStyleSheet("QTableWidget { border: none; }")
        main_lay.addWidget(self._table, 1)

        outer.addWidget(main, 1)

        # drawer
        self._drawer = BidDrawer(self._config, self)
        self._drawer.submitted.connect(self._on_submitted)
        outer.addWidget(self._drawer)

    def set_projects(self, projects: list[Project]):
        self._projects = projects
        self._done = {}
        self._render()

    def _filter(self):
        self._render()

    def _render(self):
        kw = self._search.text().lower()
        ptype = self._type_seg.value()
        try:
            min_b = float(self._min_budget.text())
        except ValueError:
            min_b = 0
        try:
            max_b = float(self._max_budget.text())
        except ValueError:
            max_b = 1e9

        visible = []
        for p in self._projects:
            if ptype != "both" and p.project_type.value != ptype:
                continue
            if p.min_budget < min_b or p.min_budget > max_b:
                continue
            if kw:
                haystack = (p.title + " " + " ".join(p.skills) + " " + p.desc).lower()
                if kw not in haystack:
                    continue
            visible.append(p)

        self._table.setRowCount(len(visible))
        self._table.setRowCount(len(visible))
        for row, p in enumerate(visible):
            self._table.setRowHeight(row, 56)
            status = self._done.get(p.id)

            # title cell
            title_widget = QWidget()
            tl = QVBoxLayout(title_widget)
            tl.setContentsMargins(12, 6, 12, 6)
            tl.setSpacing(2)
            title_row = QHBoxLayout()
            title_row.setSpacing(6)
            t_lbl = QLabel(p.title)
            t_lbl.setStyleSheet("font-size:13px; font-weight:650;")
            t_lbl.setMaximumWidth(380)
            title_row.addWidget(t_lbl, 1)
            if p.verified:
                v_lbl = QLabel("✓")
                v_lbl.setStyleSheet("color:#16a34a; font-size:11px;")
                title_row.addWidget(v_lbl)
            tl.addLayout(title_row)
            meta_row = QHBoxLayout()
            meta_row.setSpacing(6)
            country_lbl = QLabel(f"{p.flag} {p.country}")
            country_lbl.setStyleSheet("font-size:10px; color:#7c8494;")
            meta_row.addWidget(country_lbl)
            for skill in p.skills[:3]:
                sl = QLabel(skill)
                sl.setStyleSheet("font-size:10px; color:#3d4452; background:#eef0f4; border-radius:3px; padding:1px 5px;")
                meta_row.addWidget(sl)
            meta_row.addStretch(1)
            tl.addLayout(meta_row)
            self._table.setCellWidget(row, 0, title_widget)

            # budget
            budget_w = QWidget()
            bl = QVBoxLayout(budget_w)
            bl.setContentsMargins(12, 6, 12, 6)
            bl.setSpacing(1)
            bv = QLabel(f"{p.currency}{p.min_budget:,.0f}–{p.currency}{p.max_budget:,.0f}")
            bv.setStyleSheet("font-weight:700; font-family:'JetBrains Mono'; font-size:12px;")
            bt = QLabel(p.project_type.value)
            bt.setStyleSheet("font-size:10px; color:#7c8494;")
            bl.addWidget(bv)
            bl.addWidget(bt)
            self._table.setCellWidget(row, 1, budget_w)

            # posted
            posted_item = QTableWidgetItem(p.posted)
            posted_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(row, 2, posted_item)

            # bids
            bids_item = QTableWidgetItem(str(p.bid_count))
            bids_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(row, 3, bids_item)

            # score
            score_w = QWidget()
            sl2 = QVBoxLayout(score_w)
            sl2.setContentsMargins(12, 18, 12, 18)
            sb = ScoreBar(p.score)
            sl2.addWidget(sb)
            self._table.setCellWidget(row, 4, score_w)

            # action
            action_w = QWidget()
            al = QHBoxLayout(action_w)
            al.setContentsMargins(8, 10, 8, 10)
            al.setSpacing(6)
            al.addStretch(1)
            if status == "bid":
                chip = Chip("Bid placed", status="pending")
                al.addWidget(chip)
            elif status == "skipped":
                chip = Chip("Skipped", status="skipped")
                al.addWidget(chip)
            else:
                bid_btn = QPushButton("Bid")
                bid_btn.setObjectName("btn-primary")
                bid_btn.setFixedHeight(28)
                bid_btn.clicked.connect(lambda _, proj=p: self._open_drawer(proj))
                skip_btn = QPushButton("✕")
                skip_btn.setObjectName("btn-ghost")
                skip_btn.setFixedSize(28, 28)
                skip_btn.clicked.connect(lambda _, pid=p.id: self._skip(pid))
                al.addWidget(bid_btn)
                al.addWidget(skip_btn)
            self._table.setCellWidget(row, 5, action_w)

    def _open_drawer(self, project: Project):
        self._drawer.open_for(project)

    def _skip(self, project_id: str):
        self._done[project_id] = "skipped"
        self._render()

    def _on_submitted(self, project, amount, period, proposal, model_name):
        self._done[project.id] = "bid"
        self._render()
        self.bid_submitted.emit(project, amount, period, proposal, model_name)

    def request_scan(self):
        self._scan_btn.setText("Scanning…")
        self._scan_btn.setEnabled(False)
        QTimer.singleShot(1500, lambda: (
            self._scan_btn.setText("Scan"),
            self._scan_btn.setEnabled(True),
        ))

    def set_auto_bid(self, enabled: bool):
        pass  # could show a chip in the filter bar
