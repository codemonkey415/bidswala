"""Bid history screen."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QAbstractItemView, QScrollArea, QSizePolicy, QDialog,
    QTextEdit, QDialogButtonBox,
)
from PySide6.QtCore import Qt, Signal
from ui.components import Chip, Segmented, Card, SectionLabel, HDivider, Avatar
from models import Bid, BidStatus


class BidDetailDialog(QDialog):
    def __init__(self, bid: Bid, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bid detail")
        self.setFixedWidth(580)
        self.setModal(True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # header
        hdr = QFrame()
        hdr.setStyleSheet("background:white; border-bottom:1px solid #e2e5eb;")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(16, 12, 16, 12)
        hdr_lay.setSpacing(10)
        chip = Chip(status=bid.status)
        hdr_lay.addWidget(chip)
        title_lbl = QLabel(bid.project_title)
        title_lbl.setStyleSheet("font-size:13px; font-weight:700;")
        title_lbl.setWordWrap(True)
        hdr_lay.addWidget(title_lbl, 1)
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(28, 28)
        close_btn.setStyleSheet("QPushButton{background:#f7f8fa;border:1px solid #e2e5eb;border-radius:5px;} QPushButton:hover{background:#eef0f4;}")
        close_btn.clicked.connect(self.reject)
        hdr_lay.addWidget(close_btn)
        lay.addWidget(hdr)

        # meta row
        meta_frame = QFrame()
        meta_frame.setStyleSheet("background:white; border-bottom:1px solid #e2e5eb;")
        meta_lay = QHBoxLayout(meta_frame)
        meta_lay.setContentsMargins(16, 12, 16, 12)
        meta_lay.setSpacing(20)
        for label, value in [
            ("Amount", f"${bid.amount:,.0f}"),
            ("Delivery", f"{bid.period} days"),
            ("Model", bid.model),
            ("Source", "Auto-bid" if bid.auto else "Manual"),
        ]:
            col = QVBoxLayout()
            k = QLabel(label)
            k.setStyleSheet("font-size:10px; color:#7c8494;")
            v = QLabel(value)
            v.setStyleSheet("font-size:13px; font-weight:700; font-family:'JetBrains Mono';")
            col.addWidget(k)
            col.addWidget(v)
            meta_lay.addLayout(col)
        meta_lay.addStretch(1)
        lay.addWidget(meta_frame)

        # proposal
        body = QFrame()
        body.setStyleSheet("background:white;")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(16, 14, 16, 14)
        body_lay.setSpacing(8)
        body_lay.addWidget(SectionLabel("Submitted proposal"))
        proposal_box = QTextEdit()
        proposal_box.setReadOnly(True)
        proposal_box.setPlainText(bid.proposal or "(no proposal text)")
        proposal_box.setMinimumHeight(200)
        proposal_box.setStyleSheet("background:#f7f8fa; border:1px solid #e2e5eb; border-radius:6px; font-size:12px; padding:8px;")
        body_lay.addWidget(proposal_box)
        lay.addWidget(body, 1)

        # footer
        footer = QFrame()
        footer.setStyleSheet("background:white; border-top:1px solid #e2e5eb;")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(16, 10, 16, 10)
        footer_lay.setSpacing(8)
        footer_lay.addStretch(1)
        close2 = QPushButton("Close")
        close2.setObjectName("btn-default")
        close2.clicked.connect(self.reject)
        footer_lay.addWidget(close2)
        lay.addWidget(footer)


class BidsScreen(QWidget):
    navigate = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bids: list[Bid] = []
        self._filter = "all"
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # summary bar
        summary = QFrame()
        summary.setStyleSheet("background:white; border-bottom:1px solid #e2e5eb;")
        sum_lay = QHBoxLayout(summary)
        sum_lay.setContentsMargins(16, 14, 16, 14)
        sum_lay.setSpacing(20)

        self._summary_labels: dict[str, QLabel] = {}
        for key in ["Total bids", "Awarded", "In pipeline", "Won value"]:
            col = QVBoxLayout()
            k = QLabel(key.upper())
            k.setStyleSheet("font-size:10px; font-weight:700; color:#7c8494; letter-spacing:.06em;")
            v = QLabel("—")
            colors = {"Awarded": "#16a34a", "In pipeline": "#2563eb", "Won value": "#16a34a"}
            v.setStyleSheet(f"font-size:24px; font-weight:700; color:{colors.get(key, '#0d1117')};")
            col.addWidget(k)
            col.addWidget(v)
            sum_lay.addLayout(col)
            self._summary_labels[key] = v

        sum_lay.addStretch(1)

        self._filter_seg = Segmented(
            [{"value": "all", "label": "All"},
             {"value": "pending", "label": "Pending"},
             {"value": "awarded", "label": "Awarded"},
             {"value": "lost", "label": "Not won"}],
            "all"
        )
        self._filter_seg.changed.connect(self._apply_filter)
        sum_lay.addWidget(self._filter_seg)
        lay.addWidget(summary)

        # table
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        scroll_lay = QVBoxLayout(scroll_content)
        scroll_lay.setContentsMargins(16, 16, 16, 16)

        table_card = Card(pad=False)
        table_card_lay = QVBoxLayout(table_card)
        table_card_lay.setContentsMargins(0, 0, 0, 0)

        self._table = QTableWidget()
        self._table.setColumnCount(8)
        self._table.setHorizontalHeaderLabels(
            ["Project", "Amount", "Delivery", "Model", "Source", "Status", "Submitted", ""]
        )
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for col, w in [(1, 90), (2, 72), (3, 90), (4, 80), (5, 100), (6, 120), (7, 36)]:
            self._table.horizontalHeader().setSectionResizeMode(col, QHeaderView.Fixed)
            self._table.setColumnWidth(col, w)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionMode(QAbstractItemView.NoSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setShowGrid(False)
        self._table.cellClicked.connect(self._on_row_click)
        self._table.setStyleSheet("QTableWidget { border: none; } QTableWidget::item { padding: 10px 12px; }")

        table_card_lay.addWidget(self._table)
        scroll_lay.addWidget(table_card)
        scroll.setWidget(scroll_content)
        lay.addWidget(scroll, 1)

    def set_bids(self, bids: list[Bid]):
        self._bids = bids
        self._update_summary()
        self._apply_filter(self._filter)

    def _update_summary(self):
        total = len(self._bids)
        awarded = sum(1 for b in self._bids if b.status == BidStatus.AWARDED)
        pipeline = sum(1 for b in self._bids if b.status in (BidStatus.PENDING, BidStatus.VIEWED, BidStatus.SHORTLISTED))
        won_value = sum(b.amount for b in self._bids if b.status == BidStatus.AWARDED)
        self._summary_labels["Total bids"].setText(str(total))
        self._summary_labels["Awarded"].setText(str(awarded))
        self._summary_labels["In pipeline"].setText(str(pipeline))
        self._summary_labels["Won value"].setText(f"${won_value:,.0f}")

    def _apply_filter(self, filt: str):
        self._filter = filt
        if filt == "all":
            rows = self._bids
        elif filt == "lost":
            rows = [b for b in self._bids if b.status == BidStatus.LOST]
        else:
            rows = [b for b in self._bids if b.status.value == filt]

        self._table.setRowCount(len(rows))
        for i, bid in enumerate(rows):
            self._table.setRowHeight(i, 48)

            title_item = QTableWidgetItem(bid.project_title)
            title_item.setFont(self._table.font())
            self._table.setItem(i, 0, title_item)

            amount_item = QTableWidgetItem(f"${bid.amount:,.0f}")
            amount_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(i, 1, amount_item)

            period_item = QTableWidgetItem(f"{bid.period}d")
            period_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(i, 2, period_item)

            model_item = QTableWidgetItem(bid.model)
            model_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(i, 3, model_item)

            # source chip
            src_w = QWidget()
            src_lay = QHBoxLayout(src_w)
            src_lay.setContentsMargins(8, 8, 8, 8)
            src_chip = Chip("Auto" if bid.auto else "Manual",
                            tone="#1b8a5a" if bid.auto else "#7c8494")
            src_lay.addWidget(src_chip)
            src_lay.addStretch(1)
            self._table.setCellWidget(i, 4, src_w)

            # status chip
            st_w = QWidget()
            st_lay = QHBoxLayout(st_w)
            st_lay.setContentsMargins(8, 8, 8, 8)
            st_chip = Chip(status=bid.status.value)
            st_lay.addWidget(st_chip)
            st_lay.addStretch(1)
            self._table.setCellWidget(i, 5, st_w)

            when_item = QTableWidgetItem(bid.when)
            when_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(i, 6, when_item)

            arr_item = QTableWidgetItem("›")
            arr_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(i, 7, arr_item)

        # store rows for click handler
        self._visible_rows = rows if filt != "all" else self._bids[:len(rows)]

    def _on_row_click(self, row: int, col: int):
        bids = getattr(self, "_visible_rows", self._bids)
        if row < len(bids):
            dlg = BidDetailDialog(bids[row], self)
            dlg.exec()
