"""Messages / Inbox screen."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy, QLineEdit, QSplitter,
)
from PySide6.QtCore import Qt, Signal
from ui.components import Chip, Avatar, HDivider
from models import Thread


class ThreadItem(QWidget):
    clicked = Signal(str)

    def __init__(self, thread: Thread, active: bool = False, parent=None):
        super().__init__(parent)
        self._thread = thread
        self._active = active
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)

        av = Avatar(thread.name, 34, thread.flag)
        lay.addWidget(av)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        name_lbl = QLabel(thread.name)
        name_lbl.setStyleSheet(f"font-size:13px; font-weight:{'700' if thread.unread else '600'};")
        top_row.addWidget(name_lbl, 1)
        when_lbl = QLabel(thread.when)
        when_lbl.setStyleSheet("font-size:10px; color:#7c8494; font-family:'JetBrains Mono';")
        top_row.addWidget(when_lbl)
        text_col.addLayout(top_row)

        proj_lbl = QLabel(thread.project)
        proj_lbl.setStyleSheet("font-size:11px; color:#1b8a5a;")
        text_col.addWidget(proj_lbl)

        preview_lbl = QLabel(thread.preview)
        preview_lbl.setStyleSheet(f"font-size:11px; color:{'#3d4452' if thread.unread else '#7c8494'};")
        preview_lbl.setMaximumWidth(200)
        text_col.addWidget(preview_lbl)

        lay.addLayout(text_col, 1)

        if thread.unread:
            dot = QLabel("●")
            dot.setStyleSheet("color:#dc2626; font-size:8px;")
            lay.addWidget(dot, 0, Qt.AlignTop)

        self.setCursor(Qt.PointingHandCursor)
        self._refresh_bg(active)

    def _refresh_bg(self, active: bool):
        if active:
            self.setStyleSheet(
                "ThreadItem { background: white; border-left: 2px solid #1b8a5a; "
                "border-bottom: 1px solid #e2e5eb; }"
            )
        else:
            self.setStyleSheet(
                "ThreadItem { background: transparent; border-left: 2px solid transparent; "
                "border-bottom: 1px solid #e2e5eb; }"
                "ThreadItem:hover { background: rgba(0,0,0,0.02); }"
            )

    def mousePressEvent(self, e):
        self.clicked.emit(self._thread.id)


class MessageBubble(QWidget):
    def __init__(self, text: str, from_me: bool, at: str, forwarded: bool = False, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(2)
        lay.setAlignment(Qt.AlignRight if from_me else Qt.AlignLeft)

        bubble = QLabel(text)
        bubble.setWordWrap(True)
        bubble.setMaximumWidth(420)
        if from_me:
            bubble.setStyleSheet(
                "background:#1b8a5a; color:white; border-radius:12px; "
                "border-bottom-right-radius:3px; padding:10px 13px; font-size:12px; line-height:1.5;"
            )
        else:
            bubble.setStyleSheet(
                "background:#f7f8fa; color:#0d1117; border:1px solid #e2e5eb; border-radius:12px; "
                "border-bottom-left-radius:3px; padding:10px 13px; font-size:12px; line-height:1.5;"
            )

        at_lbl = QLabel(f"{at}" + (" · ✓ forwarded" if not from_me and forwarded else ""))
        at_lbl.setStyleSheet("font-size:10px; color:#7c8494; font-family:'JetBrains Mono'; padding:0 4px;")

        if from_me:
            lay.addWidget(bubble, 0, Qt.AlignRight)
            lay.addWidget(at_lbl, 0, Qt.AlignRight)
        else:
            lay.addWidget(bubble, 0, Qt.AlignLeft)
            lay.addWidget(at_lbl, 0, Qt.AlignLeft)


class MessagesScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._threads: list[Thread] = []
        self._selected_id: str = ""
        self._thread_widgets: dict[str, ThreadItem] = {}
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── left: thread list ──
        left = QFrame()
        left.setFixedWidth(300)
        left.setStyleSheet("QFrame { background:#f7f8fa; border-right:1px solid #e2e5eb; }")
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(0)

        # inbox header
        inbox_hdr = QFrame()
        inbox_hdr.setStyleSheet("background:#f7f8fa; border-bottom:1px solid #e2e5eb;")
        inbox_hdr_lay = QHBoxLayout(inbox_hdr)
        inbox_hdr_lay.setContentsMargins(14, 10, 14, 10)
        inbox_hdr_lay.setSpacing(8)
        inbox_title = QLabel("Inbox")
        inbox_title.setStyleSheet("font-size:13px; font-weight:700;")
        inbox_hdr_lay.addWidget(inbox_title)
        self._unread_chip = Chip("0 new", tone="#dc2626")
        inbox_hdr_lay.addWidget(self._unread_chip)
        inbox_hdr_lay.addStretch(1)
        tg_lbl = QLabel("✈ forwarding")
        tg_lbl.setStyleSheet("font-size:11px; color:#1b8a5a; font-weight:600;")
        inbox_hdr_lay.addWidget(tg_lbl)
        left_lay.addWidget(inbox_hdr)

        # thread scroll
        self._thread_scroll = QScrollArea()
        self._thread_scroll.setWidgetResizable(True)
        self._thread_scroll.setFrameShape(QFrame.NoFrame)
        self._thread_container = QWidget()
        self._thread_layout = QVBoxLayout(self._thread_container)
        self._thread_layout.setContentsMargins(0, 0, 0, 0)
        self._thread_layout.setSpacing(0)
        self._thread_layout.addStretch(1)
        self._thread_scroll.setWidget(self._thread_container)
        left_lay.addWidget(self._thread_scroll, 1)
        outer.addWidget(left)

        # ── right: conversation ──
        self._convo_frame = QFrame()
        self._convo_frame.setStyleSheet("background:white;")
        convo_lay = QVBoxLayout(self._convo_frame)
        convo_lay.setContentsMargins(0, 0, 0, 0)
        convo_lay.setSpacing(0)

        # conversation header
        self._convo_hdr = QFrame()
        self._convo_hdr.setStyleSheet("border-bottom:1px solid #e2e5eb; background:white;")
        convo_hdr_lay = QHBoxLayout(self._convo_hdr)
        convo_hdr_lay.setContentsMargins(14, 10, 14, 10)
        convo_hdr_lay.setSpacing(10)
        self._convo_avatar = Avatar("?", 36)
        convo_hdr_lay.addWidget(self._convo_avatar)
        convo_title_col = QVBoxLayout()
        convo_title_col.setSpacing(0)
        self._convo_name = QLabel("Select a conversation")
        self._convo_name.setStyleSheet("font-size:13px; font-weight:700;")
        self._convo_proj = QLabel("")
        self._convo_proj.setStyleSheet("font-size:11px; color:#1b8a5a;")
        convo_title_col.addWidget(self._convo_name)
        convo_title_col.addWidget(self._convo_proj)
        convo_hdr_lay.addLayout(convo_title_col, 1)
        open_btn = QPushButton("Open project")
        open_btn.setObjectName("btn-default")
        convo_hdr_lay.addWidget(open_btn)
        view_bid_btn = QPushButton("View bid")
        view_bid_btn.setObjectName("btn-soft")
        convo_hdr_lay.addWidget(view_bid_btn)
        convo_lay.addWidget(self._convo_hdr)

        # forward notice
        self._fwd_notice = QFrame()
        self._fwd_notice.setStyleSheet(
            "background:rgba(27,138,90,0.06); border:1px dashed rgba(27,138,90,0.3);"
            "border-radius:6px; margin:10px 16px 0;"
        )
        fwd_lay = QHBoxLayout(self._fwd_notice)
        fwd_lay.setContentsMargins(10, 7, 10, 7)
        fwd_lay.setSpacing(8)
        fwd_icon = QLabel("✈")
        fwd_icon.setStyleSheet("color:#1b8a5a;")
        fwd_lay.addWidget(fwd_icon)
        fwd_txt = QLabel("New messages in this thread are forwarded to your Telegram instantly.")
        fwd_txt.setStyleSheet("font-size:11px; color:#3d4452;")
        fwd_txt.setWordWrap(True)
        fwd_lay.addWidget(fwd_txt, 1)
        self._fwd_notice.hide()
        convo_lay.addWidget(self._fwd_notice)

        # message area
        self._msg_scroll = QScrollArea()
        self._msg_scroll.setWidgetResizable(True)
        self._msg_scroll.setFrameShape(QFrame.NoFrame)
        self._msg_container = QWidget()
        self._msg_layout = QVBoxLayout(self._msg_container)
        self._msg_layout.setContentsMargins(16, 12, 16, 12)
        self._msg_layout.setSpacing(4)
        self._msg_layout.addStretch(1)
        self._msg_scroll.setWidget(self._msg_container)
        convo_lay.addWidget(self._msg_scroll, 1)

        # compose bar
        compose = QFrame()
        compose.setStyleSheet("border-top:1px solid #e2e5eb; background:white;")
        compose_lay = QHBoxLayout(compose)
        compose_lay.setContentsMargins(14, 10, 14, 10)
        compose_lay.setSpacing(10)
        self._compose_input = QLineEdit()
        self._compose_input.setPlaceholderText("Type a reply… or generate one with AI")
        self._compose_input.setStyleSheet("background:#f7f8fa; border:1px solid #e2e5eb; border-radius:8px; padding:6px 12px; font-size:12px;")
        compose_lay.addWidget(self._compose_input, 1)
        draft_btn = QPushButton("✦ Draft reply")
        draft_btn.setObjectName("btn-default")
        compose_lay.addWidget(draft_btn)
        send_btn = QPushButton("Send")
        send_btn.setObjectName("btn-primary")
        compose_lay.addWidget(send_btn)
        convo_lay.addWidget(compose)

        outer.addWidget(self._convo_frame, 1)

    def set_threads(self, threads: list[Thread]):
        self._threads = threads
        # clear existing
        while self._thread_layout.count() > 1:
            item = self._thread_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._thread_widgets = {}

        unread = sum(1 for t in threads if t.unread)
        self._unread_chip.setText(f"{unread} new")

        for thread in threads:
            active = thread.id == self._selected_id
            item = ThreadItem(thread, active)
            item.clicked.connect(self._select_thread)
            self._thread_widgets[thread.id] = item
            self._thread_layout.insertWidget(self._thread_layout.count() - 1, item)

        if threads and not self._selected_id:
            self._select_thread(threads[0].id)

    def _select_thread(self, thread_id: str):
        self._selected_id = thread_id
        for tid, w in self._thread_widgets.items():
            w._refresh_bg(tid == thread_id)

        thread = next((t for t in self._threads if t.id == thread_id), None)
        if not thread:
            return

        # update header
        self._convo_avatar = Avatar(thread.name, 36, thread.flag)
        self._convo_name.setText(f"{thread.name}  @{thread.handle}")
        self._convo_proj.setText(thread.project)

        # forward notice
        if thread.forwarded:
            self._fwd_notice.show()
        else:
            self._fwd_notice.hide()

        # clear and re-populate messages
        while self._msg_layout.count() > 1:
            item = self._msg_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for msg in thread.messages:
            bubble = MessageBubble(msg.text, msg.from_me, msg.at, thread.forwarded)
            self._msg_layout.insertWidget(self._msg_layout.count() - 1, bubble)

        # scroll to bottom
        sb = self._msg_scroll.verticalScrollBar()
        sb.setValue(sb.maximum())
