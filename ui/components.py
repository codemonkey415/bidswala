"""Reusable Qt widgets matching the Bidswala UI kit."""
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QFrame, QSizePolicy, QScrollArea, QGraphicsDropShadowEffect,
)
from PySide6.QtCore import Qt, Signal, QSize, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath,
    QLinearGradient, QFontMetrics, QConicalGradient,
)
import math


# ── helpers ──────────────────────────────────────────────────────────────────

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def hex_to_qcolor(h: str, alpha: float = 1.0) -> QColor:
    c = QColor(h)
    if alpha < 1.0:
        c.setAlphaF(alpha)
    return c


STATUS_COLORS = {
    "awarded":     ("#16a34a", "#dcfce7"),
    "shortlisted": ("#1b8a5a", "#d1fae5"),
    "pending":     ("#7c8494", "#eef0f4"),
    "viewed":      ("#d97706", "#fef3c7"),
    "lost":        ("#dc2626", "#fee2e2"),
    "skipped":     ("#7c8494", "#eef0f4"),
}
STATUS_LABELS = {
    "awarded": "Awarded", "shortlisted": "Shortlisted",
    "pending": "Pending", "viewed": "Viewed",
    "lost": "Not won", "skipped": "Skipped",
}


# ── Chip ─────────────────────────────────────────────────────────────────────

class Chip(QLabel):
    def __init__(self, text="", status: str = None, tone: str = None, parent=None):
        super().__init__(parent)
        self._text = ""
        self._fg = "#7c8494"
        self._bg = "#eef0f4"
        if status and status in STATUS_COLORS:
            self._fg, self._bg = STATUS_COLORS[status]
            text = text or STATUS_LABELS.get(status, status)
        elif tone:
            self._fg = tone
            self._bg = _soft(tone)
        self._text = text
        self.setText(text)
        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet(
            f"background:{self._bg}; color:{self._fg}; border-radius:4px;"
            f"padding:1px 8px; font-size:11px; font-weight:700;"
        )
        self.setFixedHeight(20)

    def set_status(self, status: str):
        if status in STATUS_COLORS:
            self._fg, self._bg = STATUS_COLORS[status]
            self._text = STATUS_LABELS.get(status, status)
            self.setText(self._text)
            self._apply_style()


def _soft(hex_color: str) -> str:
    c = QColor(hex_color)
    c.setAlphaF(0.15)
    r, g, b = c.red(), c.green(), c.blue()
    # blend with white for a solid approximate
    r = int(r * 0.15 + 255 * 0.85)
    g = int(g * 0.15 + 255 * 0.85)
    b = int(b * 0.15 + 255 * 0.85)
    return f"#{r:02x}{g:02x}{b:02x}"


# ── Toggle ────────────────────────────────────────────────────────────────────

class Toggle(QWidget):
    toggled = Signal(bool)

    def __init__(self, on: bool = False, size: str = "md", parent=None):
        super().__init__(parent)
        self._on = on
        self._w = 34 if size == "sm" else 42
        self._h = 19 if size == "sm" else 24
        self._k = self._h - 6
        self._anim = 0.0  # 0.0 = off, 1.0 = on
        self._anim = 1.0 if on else 0.0
        self.setFixedSize(self._w, self._h)
        self.setCursor(Qt.PointingHandCursor)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._animate)

    def is_on(self):
        return self._on

    def set_on(self, value: bool, silent: bool = False):
        if self._on == value:
            return
        self._on = value
        self._timer.start()
        if not silent:
            self.toggled.emit(value)

    def mousePressEvent(self, e):
        self.set_on(not self._on)

    def _animate(self):
        target = 1.0 if self._on else 0.0
        diff = target - self._anim
        if abs(diff) < 0.05:
            self._anim = target
            self._timer.stop()
        else:
            self._anim += diff * 0.3
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # track
        if self._on:
            track_color = QColor("#1b8a5a")
        else:
            track_color = QColor("#c8cdd8")
        p.setBrush(track_color)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, self._w, self._h, self._h / 2, self._h / 2)
        # thumb
        p.setBrush(QColor("#ffffff"))
        shadow = QColor(0, 0, 0, 60)
        thumb_x = 2 + self._anim * (self._w - self._k - 4)
        p.drawEllipse(QRectF(thumb_x, 2, self._k, self._k))
        p.end()


# ── Ring (donut progress) ─────────────────────────────────────────────────────

class Ring(QWidget):
    def __init__(self, value: float = 0, maximum: float = 1, size: int = 96,
                 stroke_width: int = 9, color: str = "#1b8a5a", parent=None):
        super().__init__(parent)
        self._value = value
        self._max = maximum
        self._size = size
        self._sw = stroke_width
        self._color = color
        self.setFixedSize(size, size)
        self._inner = QWidget(self)
        self._inner.setGeometry(stroke_width, stroke_width,
                                size - 2 * stroke_width, size - 2 * stroke_width)
        layout = QVBoxLayout(self._inner)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        self._layout = layout

    def add_center_widget(self, w: QWidget):
        self._layout.addWidget(w, alignment=Qt.AlignCenter)

    def set_value(self, v: float):
        self._value = v
        self.update()

    def set_color(self, c: str):
        self._color = c
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = (self._size - self._sw) / 2
        cx = cy = self._size / 2
        rect = QRectF(cx - r, cy - r, r * 2, r * 2)
        pct = clamp(self._value / max(self._max, 1), 0, 1)

        # track
        pen = QPen(QColor("#e2e5eb"), self._sw, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 0, 360 * 16)

        # filled arc
        if pct > 0:
            pen2 = QPen(QColor(self._color), self._sw, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen2)
            start_angle = 90 * 16  # 12 o'clock
            span = int(-pct * 360 * 16)
            p.drawArc(rect, start_angle, span)
        p.end()


# ── ScoreBar ──────────────────────────────────────────────────────────────────

class ScoreBar(QWidget):
    def __init__(self, score: int = 0, parent=None):
        super().__init__(parent)
        self._score = score
        self.setFixedHeight(18)
        self.setMinimumWidth(80)

    def set_score(self, score: int):
        self._score = score
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bar_h = 5
        bar_y = (h - bar_h) // 2

        # determine color
        s = self._score
        if s >= 85:
            color = "#16a34a"
        elif s >= 70:
            color = "#1b8a5a"
        elif s >= 50:
            color = "#d97706"
        else:
            color = "#7c8494"

        score_w = 28
        bar_w = w - score_w - 8

        # track
        p.setBrush(QColor("#e2e5eb"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, bar_y, bar_w, bar_h, 2, 2)

        # fill
        fill_w = int(bar_w * clamp(s, 0, 100) / 100)
        if fill_w > 0:
            p.setBrush(QColor(color))
            p.drawRoundedRect(0, bar_y, fill_w, bar_h, 2, 2)

        # label
        p.setPen(QColor(color))
        font = QFont("JetBrains Mono", 10)
        font.setBold(True)
        p.setFont(font)
        p.drawText(bar_w + 8, 0, score_w, h, Qt.AlignVCenter | Qt.AlignLeft, str(s))
        p.end()


# ── Sparkline ─────────────────────────────────────────────────────────────────

class Sparkline(QWidget):
    def __init__(self, data: list[float] = None, color: str = "#1b8a5a",
                 w: int = 120, h: int = 34, parent=None):
        super().__init__(parent)
        self._data = data or []
        self._color = color
        self.setFixedSize(w, h)

    def set_data(self, data: list[float]):
        self._data = data
        self.update()

    def paintEvent(self, e):
        if len(self._data) < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        data = self._data
        mn, mx = min(data), max(data)
        rng = mx - mn or 1

        def pt(i):
            x = i / (len(data) - 1) * w
            y = h - 3 - ((data[i] - mn) / rng) * (h - 6)
            return QPointF(x, y)

        pts = [pt(i) for i in range(len(data))]

        # area fill
        path = QPainterPath()
        path.moveTo(pts[0])
        for q in pts[1:]:
            path.lineTo(q)
        path.lineTo(QPointF(w, h))
        path.lineTo(QPointF(0, h))
        path.closeSubpath()

        grad = QLinearGradient(0, 0, 0, h)
        c = QColor(self._color)
        c.setAlphaF(0.22)
        grad.setColorAt(0, c)
        c2 = QColor(self._color)
        c2.setAlphaF(0)
        grad.setColorAt(1, c2)
        p.fillPath(path, grad)

        # line
        line = QPainterPath()
        line.moveTo(pts[0])
        for q in pts[1:]:
            line.lineTo(q)
        pen = QPen(QColor(self._color), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        p.drawPath(line)

        # dot
        last = pts[-1]
        p.setBrush(QColor(self._color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(last, 3, 3)
        p.end()


# ── BarChart ──────────────────────────────────────────────────────────────────

class BarChart(QWidget):
    def __init__(self, data: list[int] = None, wins: list[int] = None,
                 h: int = 56, accent: str = "#1b8a5a", parent=None):
        super().__init__(parent)
        self._data = data or []
        self._wins = wins or []
        self._accent = accent
        self.setFixedHeight(h)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, data, wins):
        self._data = data
        self._wins = wins
        self.update()

    def paintEvent(self, e):
        if not self._data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = len(self._data)
        mx = max(self._data) or 1
        gap = 3
        bar_w = max(4, (w - gap * (n - 1)) // n)
        wins = self._wins if self._wins else [0] * n
        accent = QColor(self._accent)
        muted = QColor(self._accent)
        muted.setAlphaF(0.28)

        for i, v in enumerate(self._data):
            x = i * (bar_w + gap)
            total_h = int((v / mx) * h)
            win_h = int((wins[i] / mx) * h) if wins[i] else 0
            non_win_h = total_h - win_h

            if non_win_h > 0:
                p.setBrush(muted)
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(x, h - total_h, bar_w, non_win_h, 2, 2)
            if win_h > 0:
                p.setBrush(accent)
                p.setPen(Qt.NoPen)
                p.drawRect(x, h - win_h, bar_w, win_h)
        p.end()


# ── Card ──────────────────────────────────────────────────────────────────────

class Card(QFrame):
    def __init__(self, parent=None, pad: bool = True):
        super().__init__(parent)
        self.setObjectName("card")
        if pad:
            self.setContentsMargins(14, 14, 14, 14)

    def set_bg(self, color: str):
        self.setStyleSheet(f"#card {{ background: {color}; }}")


# ── SectionLabel ──────────────────────────────────────────────────────────────

class SectionLabel(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("label-section")


# ── Avatar ────────────────────────────────────────────────────────────────────

class Avatar(QWidget):
    def __init__(self, name: str, size: int = 32, flag: str = "", parent=None):
        super().__init__(parent)
        self._name = name
        self._flag = flag
        self._size = size
        self.setFixedSize(size + (8 if flag else 0), size + (8 if flag else 0))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        sz = self._size
        initials = "".join(w[0] for w in self._name.split() if w)[:2].upper()
        hue = sum(ord(c) for c in self._name) % 360

        grad = QLinearGradient(0, 0, sz, sz)
        c1 = QColor.fromHsv(hue, 160, 160)
        c2 = QColor.fromHsv((hue + 40) % 360, 160, 128)
        grad.setColorAt(0, c1)
        grad.setColorAt(1, c2)

        p.setBrush(grad)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, sz, sz, 5, 5)

        p.setPen(QColor("#ffffff"))
        font = QFont("Inter", int(sz * 0.34))
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRectF(0, 0, sz, sz), Qt.AlignCenter, initials)

        if self._flag:
            font2 = QFont("Segoe UI Emoji", int(sz * 0.38))
            p.setFont(font2)
            p.drawText(QRectF(sz - 8, sz - 8, 16, 16), Qt.AlignCenter, self._flag)
        p.end()


# ── PulsingDot ────────────────────────────────────────────────────────────────

class PulsingDot(QWidget):
    def __init__(self, color: str = "#16a34a", size: int = 8, parent=None):
        super().__init__(parent)
        self._color = color
        self._size = size
        self._alpha = 1.0
        self._dir = -1
        self.setFixedSize(size + 8, size + 8)
        t = QTimer(self)
        t.setInterval(40)
        t.timeout.connect(self._tick)
        t.start()

    def _tick(self):
        self._alpha += self._dir * 0.04
        if self._alpha <= 0.3:
            self._dir = 1
        elif self._alpha >= 1.0:
            self._dir = -1
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QColor(self._color)
        c.setAlphaF(self._alpha * 0.3)
        p.setBrush(c)
        p.setPen(Qt.NoPen)
        cx = cy = (self._size + 8) // 2
        p.drawEllipse(QPointF(cx, cy), self._size / 2 + 3, self._size / 2 + 3)
        c2 = QColor(self._color)
        p.setBrush(c2)
        p.drawEllipse(QPointF(cx, cy), self._size / 2, self._size / 2)
        p.end()


# ── Segmented control ─────────────────────────────────────────────────────────

class Segmented(QWidget):
    changed = Signal(str)

    def __init__(self, options: list, value: str = "", parent=None):
        super().__init__(parent)
        self._options = []  # list of (value, label)
        for o in options:
            if isinstance(o, dict):
                self._options.append((o["value"], o["label"]))
            else:
                self._options.append((str(o), str(o)))
        self._value = value or (self._options[0][0] if self._options else "")
        self._buttons: list[QPushButton] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        for val, label in self._options:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(val == self._value)
            btn.clicked.connect(lambda _, v=val: self._select(v))
            self._buttons.append(btn)
            lay.addWidget(btn)
        self._refresh_style()

    def _select(self, v: str):
        self._value = v
        for btn, (val, _) in zip(self._buttons, self._options):
            btn.setChecked(val == v)
        self._refresh_style()
        self.changed.emit(v)

    def value(self) -> str:
        return self._value

    def set_value(self, v: str):
        self._value = v
        for btn, (val, _) in zip(self._buttons, self._options):
            btn.setChecked(val == v)
        self._refresh_style()

    def _refresh_style(self):
        for btn, (val, _) in zip(self._buttons, self._options):
            active = val == self._value
            if active:
                btn.setStyleSheet(
                    "QPushButton { background: white; color: #0d1117; border: none; "
                    "border-radius: 4px; padding: 4px 10px; font-size: 11px; font-weight: 600; }"
                )
            else:
                btn.setStyleSheet(
                    "QPushButton { background: transparent; color: #7c8494; border: none; "
                    "border-radius: 4px; padding: 4px 10px; font-size: 11px; font-weight: 600; }"
                )


# ── Divider ───────────────────────────────────────────────────────────────────

class HDivider(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet("background: #e2e5eb;")


class VDivider(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.VLine)
        self.setFixedWidth(1)
        self.setStyleSheet("background: #e2e5eb;")


class Field(QWidget):
    """Label + widget + optional hint stacked vertically."""
    def __init__(self, label: str, widget: QWidget = None, hint: str = "", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5)
        if label:
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size:12px; font-weight:600; color:#3d4452;")
            lay.addWidget(lbl)
        if widget:
            lay.addWidget(widget)
        if hint:
            h = QLabel(hint)
            h.setStyleSheet("font-size:10px; color:#7c8494;")
            lay.addWidget(h)
