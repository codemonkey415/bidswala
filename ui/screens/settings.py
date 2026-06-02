"""Settings screen."""
import threading
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QLineEdit, QTextEdit, QCheckBox,
    QSlider, QSizePolicy, QGridLayout,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QIntValidator, QDoubleValidator
from ui.components import Chip, Toggle, Segmented, Card, SectionLabel, HDivider, Field


def _field_wrap(label: str, widget, hint: str = "") -> QVBoxLayout:
    col = QVBoxLayout()
    col.setSpacing(5)
    lbl = QLabel(label)
    lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
    col.addWidget(lbl)
    col.addWidget(widget)
    if hint:
        h = QLabel(hint)
        h.setStyleSheet("font-size:10px; color:#7c8494;")
        col.addWidget(h)
    return col


class SecretInput(QLineEdit):
    def __init__(self, placeholder: str = "", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setEchoMode(QLineEdit.Password)
        self._show = False
        self._eye_btn = QPushButton("👁", self)
        self._eye_btn.setFixedSize(28, 26)
        self._eye_btn.setStyleSheet("QPushButton{border:none;background:transparent;color:#7c8494;font-size:13px;}")
        self._eye_btn.clicked.connect(self._toggle_show)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._eye_btn.move(self.width() - 32, 2)

    def _toggle_show(self):
        self._show = not self._show
        self.setEchoMode(QLineEdit.Normal if self._show else QLineEdit.Password)


class SCard(Card):
    def __init__(self, icon: str, title: str, desc: str, status_widget=None, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setSpacing(14)

        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        icon_box = QLabel(icon)
        icon_box.setFixedSize(32, 32)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setStyleSheet("background:#eef0f4; border-radius:6px; font-size:16px;")
        hdr.addWidget(icon_box)
        txt_col = QVBoxLayout()
        txt_col.setSpacing(0)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size:13px; font-weight:700;")
        desc_lbl = QLabel(desc)
        desc_lbl.setStyleSheet("font-size:10px; color:#7c8494; margin-top:1px;")
        txt_col.addWidget(title_lbl)
        txt_col.addWidget(desc_lbl)
        hdr.addLayout(txt_col, 1)
        if status_widget:
            hdr.addWidget(status_widget)
        outer.addLayout(hdr)

        self._body_lay = outer

    def add_body(self, widget):
        self._body_lay.addWidget(widget)

    def add_layout(self, layout):
        self._body_lay.addLayout(layout)


class SettingsScreen(QWidget):
    saved = Signal()
    engine_toggled = Signal(bool)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._build()

    def _build(self):
        outer_lay = QVBoxLayout(self)
        outer_lay.setContentsMargins(0, 0, 0, 0)
        outer_lay.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(14)

        # heading
        hdr = QHBoxLayout()
        h1 = QLabel("Settings")
        h1.setStyleSheet("font-size:22px; font-weight:700;")
        sub = QLabel("Configure connections, AI, and automation rules")
        sub.setStyleSheet("font-size:12px; color:#7c8494; margin-left:10px;")
        hdr.addWidget(h1)
        hdr.addWidget(sub)
        hdr.addStretch(1)
        lay.addLayout(hdr)

        # ── row 1: Freelancer + Telegram ──
        row1 = QHBoxLayout()
        row1.setSpacing(14)

        # Freelancer card
        fl_status = Chip("Connected", tone="#16a34a")
        fl_card = SCard("🔗", "Freelancer.com API", "Official OAuth — read projects & submit bids", fl_status)
        fl_inner = QVBoxLayout()
        fl_inner.setSpacing(10)
        self._fl_token = SecretInput("fl-oauth-v1-...")
        self._fl_token.setText(self._config.get("freelancer_token", ""))
        fl_inner.addLayout(_field_wrap("OAuth token", self._fl_token))
        # sandbox toggle
        sb_row = QHBoxLayout()
        sb_info = QVBoxLayout()
        sb_info.setSpacing(0)
        sb_info.addWidget(QLabel("Sandbox mode"))
        sb_sub = QLabel("Test against freelancer-sandbox.com")
        sb_sub.setStyleSheet("font-size:10px; color:#7c8494;")
        sb_info.addWidget(sb_sub)
        sb_row.addLayout(sb_info, 1)
        self._sandbox_toggle = Toggle(self._config.get("freelancer_sandbox", False))
        sb_row.addWidget(self._sandbox_toggle)
        sb_frame = QFrame()
        sb_frame.setLayout(sb_row)
        sb_frame.setStyleSheet("background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; padding:8px 10px;")
        fl_inner.addWidget(sb_frame)
        fl_body = QWidget()
        fl_body.setLayout(fl_inner)
        fl_card.add_body(fl_body)
        row1.addWidget(fl_card)

        # Telegram card
        tg_status = Chip("Linked", tone="#1b8a5a")
        tg_card = SCard("✈", "Telegram alerts", "Forward new messages & wins to your phone", tg_status)
        tg_inner = QVBoxLayout()
        tg_inner.setSpacing(10)
        tg_fields = QHBoxLayout()
        tg_fields.setSpacing(12)
        self._tg_token = SecretInput("7843219:AAFx-bot-token")
        self._tg_token.setText(self._config.get("telegram_bot_token", ""))
        tg_fields.addLayout(_field_wrap("Bot token", self._tg_token))
        self._tg_chat = QLineEdit()
        self._tg_chat.setPlaceholderText("Chat ID")
        self._tg_chat.setStyleSheet("font-family:'JetBrains Mono';")
        self._tg_chat.setText(str(self._config.get("telegram_chat_id", "")))
        tg_fields.addLayout(_field_wrap("Chat ID", self._tg_chat))
        tg_inner.addLayout(tg_fields)

        for label, key in [("New client messages", "telegram_on_message"), ("Bid awarded", "telegram_on_award")]:
            tog_row = QHBoxLayout()
            tog_lbl = QLabel(label)
            tog_lbl.setStyleSheet("font-size:12px; color:#3d4452;")
            tog_row.addWidget(tog_lbl, 1)
            tog = Toggle(self._config.get(key, True), "sm")
            tog.toggled.connect(lambda v, k=key: self._config.set(k, v))
            tog_row.addWidget(tog)
            tg_inner.addLayout(tog_row)

        test_row = QHBoxLayout()
        self._tg_test_btn = QPushButton("Send test message")
        self._tg_test_btn.setObjectName("btn-default")
        self._tg_test_btn.clicked.connect(self._test_telegram)
        test_row.addWidget(self._tg_test_btn)
        self._tg_result_lbl = QLabel("")
        self._tg_result_lbl.setStyleSheet("font-size:12px; color:#16a34a; font-weight:600;")
        test_row.addWidget(self._tg_result_lbl)
        test_row.addStretch(1)
        tg_inner.addLayout(test_row)
        tg_body = QWidget()
        tg_body.setLayout(tg_inner)
        tg_card.add_body(tg_body)
        row1.addWidget(tg_card)
        lay.addLayout(row1)

        # ── AI engine card ──
        model_seg = Segmented(
            [{"value": "claude", "label": "Claude"},
             {"value": "openai", "label": "GPT-4o"},
             {"value": "ollama", "label": "Ollama"}],
            self._config.get("ai_model", "claude")
        )
        ai_card = SCard("⚙", "AI proposal engine", "Choose the model that writes your bids", model_seg)
        ai_inner = QVBoxLayout()
        ai_inner.setSpacing(12)
        self._anthropic_key = SecretInput("sk-ant-api03-...")
        self._anthropic_key.setText(self._config.get("anthropic_key", ""))
        self._openai_key = SecretInput("sk-proj-...")
        self._openai_key.setText(self._config.get("openai_key", ""))
        self._ollama_model_input = QLineEdit(self._config.get("ollama_model", "llama3"))
        self._ollama_url_input = QLineEdit(self._config.get("ollama_base_url", "http://localhost:11434"))
        self._anthropic_row = _field_wrap("Anthropic API key", self._anthropic_key, "Used for proposal generation. Stored locally.")
        ai_inner.addLayout(self._anthropic_row)

        profile_and_template = QHBoxLayout()
        profile_and_template.setSpacing(14)
        self._profile_input = QTextEdit()
        self._profile_input.setPlainText(self._config.get("profile", ""))
        self._profile_input.setFixedHeight(92)
        profile_and_template.addLayout(_field_wrap("Your profile", self._profile_input, "Injected into every proposal"))
        self._template_input = QTextEdit()
        self._template_input.setPlainText(self._config.get("proposal_template", ""))
        self._template_input.setFixedHeight(92)
        self._template_input.setStyleSheet("font-family:'JetBrains Mono'; font-size:11px;")
        profile_and_template.addLayout(_field_wrap("Proposal template", self._template_input, "Variables: {title} {budget} {skills} {profile}"))
        ai_inner.addLayout(profile_and_template)

        ai_body = QWidget()
        ai_body.setLayout(ai_inner)
        ai_card.add_body(ai_body)
        model_seg.changed.connect(lambda m: self._config.set("ai_model", m))
        lay.addWidget(ai_card)

        # ── Automation rules card ──
        engine_toggle = Toggle(self._config.get("auto_bid_enabled", False))
        engine_toggle.toggled.connect(self.engine_toggled)
        tog_row_widget = QWidget()
        tr = QHBoxLayout(tog_row_widget)
        tr.setContentsMargins(0, 0, 0, 0)
        tr.addWidget(QLabel("Auto-bid"))
        tr.addWidget(engine_toggle)
        rules_card = SCard("⚡", "Automation rules", "Guardrails for the auto-bid engine", tog_row_widget)
        rules_inner = QVBoxLayout()
        rules_inner.setSpacing(14)

        # 3 fields
        rules = self._config.get_rules()
        fields3 = QHBoxLayout()
        fields3.setSpacing(14)

        self._min_budget_input = QLineEdit(str(int(rules.min_budget)))
        self._min_budget_input.setValidator(QDoubleValidator(0, 1e7, 2))
        self._min_budget_input.setStyleSheet("font-family:'JetBrains Mono'; font-weight:700;")
        fields3.addLayout(_field_wrap("Minimum budget ($)", self._min_budget_input))

        self._scan_interval_input = QLineEdit(str(rules.scan_interval_minutes))
        self._scan_interval_input.setValidator(QIntValidator(1, 1440))
        self._scan_interval_input.setStyleSheet("font-family:'JetBrains Mono'; font-weight:700;")
        fields3.addLayout(_field_wrap("Scan interval (min)", self._scan_interval_input))

        self._min_score_input = QLineEdit(str(rules.min_client_score))
        self._min_score_input.setValidator(QIntValidator(0, 100))
        self._min_score_input.setStyleSheet("font-family:'JetBrains Mono'; font-weight:700;")
        fields3.addLayout(_field_wrap("Min match score (0-100)", self._min_score_input))
        rules_inner.addLayout(fields3)

        # slider
        self._max_bids_lbl = QLabel(f"Max bids per day — {rules.max_bids_per_day}")
        self._max_bids_lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
        self._max_bids_slider = QSlider(Qt.Horizontal)
        self._max_bids_slider.setRange(1, 30)
        self._max_bids_slider.setValue(rules.max_bids_per_day)
        self._max_bids_slider.valueChanged.connect(
            lambda v: self._max_bids_lbl.setText(f"Max bids per day — {v}")
        )
        rules_inner.addWidget(self._max_bids_lbl)
        rules_inner.addWidget(self._max_bids_slider)

        # keyword fields
        kw_row = QHBoxLayout()
        kw_row.setSpacing(14)
        self._required_kw = QLineEdit(", ".join(rules.required_keywords))
        kw_row.addLayout(_field_wrap("Required keywords", self._required_kw))
        self._excluded_kw = QLineEdit(", ".join(rules.excluded_keywords))
        kw_row.addLayout(_field_wrap("Excluded keywords", self._excluded_kw))
        rules_inner.addLayout(kw_row)

        rules_body = QWidget()
        rules_body.setLayout(rules_inner)
        rules_card.add_body(rules_body)
        lay.addWidget(rules_card)

        lay.addSpacing(16)
        scroll.setWidget(content)
        outer_lay.addWidget(scroll, 1)

        # ── footer ──
        footer = QFrame()
        footer.setStyleSheet("background:#f7f8fa; border-top:1px solid #e2e5eb;")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(16, 10, 16, 10)
        footer_lay.setSpacing(12)
        shield = QLabel("🔒")
        footer_lay.addWidget(shield)
        note = QLabel("Keys are stored locally in ~/.bidswala/config.json and never leave this machine.")
        note.setStyleSheet("font-size:11px; color:#7c8494;")
        footer_lay.addWidget(note, 1)
        self._saved_lbl = QLabel("")
        self._saved_lbl.setStyleSheet("font-size:12px; color:#16a34a; font-weight:600;")
        footer_lay.addWidget(self._saved_lbl)
        reset_btn = QPushButton("Reset")
        reset_btn.setObjectName("btn-ghost")
        footer_lay.addWidget(reset_btn)
        save_btn = QPushButton("Save settings")
        save_btn.setObjectName("btn-primary")
        save_btn.clicked.connect(self._save)
        footer_lay.addWidget(save_btn)
        outer_lay.addWidget(footer)

    def _save(self):
        from models import BidRules
        self._config.set("freelancer_token", self._fl_token.text().strip())
        self._config.set("freelancer_sandbox", self._sandbox_toggle.is_on())
        self._config.set("anthropic_key", self._anthropic_key.text().strip())
        self._config.set("openai_key", self._openai_key.text().strip())
        self._config.set("ollama_model", self._ollama_model_input.text().strip())
        self._config.set("ollama_base_url", self._ollama_url_input.text().strip())
        self._config.set("profile", self._profile_input.toPlainText())
        self._config.set("proposal_template", self._template_input.toPlainText())

        rules = self._config.get_rules()
        try:
            rules.min_budget = float(self._min_budget_input.text())
        except ValueError:
            pass
        try:
            rules.scan_interval_minutes = int(self._scan_interval_input.text())
        except ValueError:
            pass
        try:
            rules.min_client_score = int(self._min_score_input.text())
        except ValueError:
            pass
        rules.max_bids_per_day = self._max_bids_slider.value()
        rules.required_keywords = [k.strip() for k in self._required_kw.text().split(",") if k.strip()]
        rules.excluded_keywords = [k.strip() for k in self._excluded_kw.text().split(",") if k.strip()]
        self._config.set_rules(rules)
        self._config.save()

        self._saved_lbl.setText("✓ Settings saved")
        QTimer.singleShot(2500, lambda: self._saved_lbl.setText(""))
        self.saved.emit()

    def _test_telegram(self):
        self._tg_test_btn.setText("Sending…")
        self._tg_test_btn.setEnabled(False)

        def _run():
            from api.telegram import TelegramClient
            tg = TelegramClient(self._tg_token.text().strip(), self._tg_chat.text().strip())
            ok = tg.send_test()
            # back to main thread
            QTimer.singleShot(0, lambda: self._on_tg_result(ok))

        threading.Thread(target=_run, daemon=True).start()

    def _on_tg_result(self, ok: bool):
        self._tg_test_btn.setText("Send test message")
        self._tg_test_btn.setEnabled(True)
        if ok:
            self._tg_result_lbl.setText("✓ Delivered!")
            QTimer.singleShot(3000, lambda: self._tg_result_lbl.setText(""))
        else:
            self._tg_result_lbl.setText("✗ Failed — check token/chat ID")
            self._tg_result_lbl.setStyleSheet("font-size:12px; color:#dc2626; font-weight:600;")
            QTimer.singleShot(4000, lambda: (
                self._tg_result_lbl.setText(""),
                self._tg_result_lbl.setStyleSheet("font-size:12px; color:#16a34a; font-weight:600;")
            ))
