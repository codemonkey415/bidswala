"""Qt stylesheet and color tokens, mirroring theme.css."""

ACCENT_DEFAULT = "#1b8a5a"

AURORA_LIGHT = {
    "--bg": "#f3f5f8",
    "--panel": "#ffffff",
    "--panel-2": "#f7f8fa",
    "--panel-3": "#eef0f4",
    "--border": "#e2e5eb",
    "--border-strong": "#c8cdd8",
    "--text": "#0d1117",
    "--text-dim": "#3d4452",
    "--text-mute": "#7c8494",
    "--good": "#16a34a",
    "--good-soft": "#dcfce7",
    "--bad": "#dc2626",
    "--bad-soft": "#fee2e2",
    "--warn": "#d97706",
    "--warn-soft": "#fef3c7",
    "--info": "#2563eb",
    "--desk": "#d1d5e0",
}

AURORA_DARK = {
    "--bg": "#0f1117",
    "--panel": "#161b27",
    "--panel-2": "#1a2030",
    "--panel-3": "#202535",
    "--border": "#2a3045",
    "--border-strong": "#3a4560",
    "--text": "#e8ecf4",
    "--text-dim": "#a0aabb",
    "--text-mute": "#606880",
    "--good": "#22c55e",
    "--good-soft": "#14532d",
    "--bad": "#f87171",
    "--bad-soft": "#7f1d1d",
    "--warn": "#fbbf24",
    "--warn-soft": "#78350f",
    "--info": "#60a5fa",
    "--desk": "#08090e",
}

CARBON_LIGHT = {
    "--bg": "#f0f0f0",
    "--panel": "#ffffff",
    "--panel-2": "#f5f5f5",
    "--panel-3": "#e8e8e8",
    "--border": "#d0d0d0",
    "--border-strong": "#b0b0b0",
    "--text": "#161616",
    "--text-dim": "#393939",
    "--text-mute": "#6f6f6f",
    "--good": "#198038",
    "--good-soft": "#defbe6",
    "--bad": "#da1e28",
    "--bad-soft": "#fff1f1",
    "--warn": "#f1c21b",
    "--warn-soft": "#fdf6dd",
    "--info": "#0043ce",
    "--desk": "#c6c6c6",
}

CARBON_DARK = {
    "--bg": "#161616",
    "--panel": "#262626",
    "--panel-2": "#1c1c1c",
    "--panel-3": "#2a2a2a",
    "--border": "#393939",
    "--border-strong": "#525252",
    "--text": "#f4f4f4",
    "--text-dim": "#c6c6c6",
    "--text-mute": "#8d8d8d",
    "--good": "#42be65",
    "--good-soft": "#022d0d",
    "--bad": "#ff8389",
    "--bad-soft": "#2d0709",
    "--warn": "#f1c21b",
    "--warn-soft": "#302400",
    "--info": "#78a9ff",
    "--desk": "#0d0d0d",
}

EDITORIAL_LIGHT = {
    "--bg": "#faf9f6",
    "--panel": "#ffffff",
    "--panel-2": "#f5f3ee",
    "--panel-3": "#ede9e0",
    "--border": "#ddd8cc",
    "--border-strong": "#b8b0a0",
    "--text": "#1a1714",
    "--text-dim": "#44403c",
    "--text-mute": "#78716c",
    "--good": "#15803d",
    "--good-soft": "#dcfce7",
    "--bad": "#b91c1c",
    "--bad-soft": "#fee2e2",
    "--warn": "#b45309",
    "--warn-soft": "#fef3c7",
    "--info": "#1d4ed8",
    "--desk": "#d6d1c8",
}

EDITORIAL_DARK = {
    "--bg": "#12100e",
    "--panel": "#1e1b18",
    "--panel-2": "#252119",
    "--panel-3": "#2c2820",
    "--border": "#3a352c",
    "--border-strong": "#504840",
    "--text": "#f0ece4",
    "--text-dim": "#b8b0a4",
    "--text-mute": "#7a7268",
    "--good": "#4ade80",
    "--good-soft": "#14532d",
    "--bad": "#f87171",
    "--bad-soft": "#7f1d1d",
    "--warn": "#fbbf24",
    "--warn-soft": "#78350f",
    "--info": "#93c5fd",
    "--desk": "#0a0806",
}

_TOKENS = {
    "aurora": {"light": AURORA_LIGHT, "dark": AURORA_DARK},
    "carbon": {"light": CARBON_LIGHT, "dark": CARBON_DARK},
    "editorial": {"light": EDITORIAL_LIGHT, "dark": EDITORIAL_DARK},
}

_DENSITY = {
    "compact": {"pad": 10, "gap": 8, "ctrl_h": 28, "fs": 12, "fs_sm": 11, "fs_xs": 10},
    "regular": {"pad": 14, "gap": 12, "ctrl_h": 32, "fs": 13, "fs_sm": 12, "fs_xs": 11},
    "comfy":   {"pad": 18, "gap": 16, "ctrl_h": 36, "fs": 14, "fs_sm": 13, "fs_xs": 12},
}


def get_tokens(direction: str, mode: str, accent: str, density: str) -> dict:
    base = _TOKENS.get(direction, _TOKENS["aurora"]).get(mode, AURORA_LIGHT).copy()
    d = _DENSITY.get(density, _DENSITY["regular"])
    base.update({
        "--accent": accent,
        "--accent-soft": _alpha(accent, 0.15),
        "--accent-line": _alpha(accent, 0.3),
        "--accent-ghost": _alpha(accent, 0.08),
        "--accent-fg": "#ffffff",
        "--pad": str(d["pad"]),
        "--gap": str(d["gap"]),
        "--ctrl-h": str(d["ctrl_h"]),
        "--fs": str(d["fs"]),
        "--fs-sm": str(d["fs_sm"]),
        "--fs-xs": str(d["fs_xs"]),
    })
    return base


def _alpha(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    a = int(alpha * 255)
    return f"rgba({r},{g},{b},{alpha:.2f})"


def build_stylesheet(tokens: dict) -> str:
    t = tokens
    accent = t["--accent"]
    accent_soft = t["--accent-soft"]
    accent_line = t["--accent-line"]
    bg = t["--bg"]
    panel = t["--panel"]
    panel2 = t["--panel-2"]
    panel3 = t["--panel-3"]
    border = t["--border"]
    border_strong = t["--border-strong"]
    text = t["--text"]
    text_dim = t["--text-dim"]
    text_mute = t["--text-mute"]
    good = t["--good"]
    bad = t["--bad"]
    warn = t["--warn"]
    info = t["--info"]
    fs = int(t["--fs"])
    fs_sm = int(t["--fs-sm"])
    fs_xs = int(t["--fs-xs"])
    pad = int(t["--pad"])
    ctrl_h = int(t["--ctrl-h"])

    return f"""
QWidget {{
    background: transparent;
    color: {text};
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
    font-size: {fs}px;
    border: none;
    outline: none;
}}

QMainWindow, #root {{
    background: {bg};
}}

/* ---------- ScrollArea ---------- */
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollBar:vertical {{
    width: 6px;
    background: transparent;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {border_strong};
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

/* ---------- Sidebar ---------- */
#sidebar {{
    background: {panel2};
    border-right: 1px solid {border};
}}

/* ---------- TitleBar ---------- */
#titlebar {{
    background: {panel2};
    border-bottom: 1px solid {border};
}}

/* ---------- Screen ---------- */
#screen {{
    background: {bg};
}}

/* ---------- Card ---------- */
#card {{
    background: {panel};
    border: 1px solid {border};
    border-radius: 8px;
}}

/* ---------- Buttons ---------- */
QPushButton {{
    border-radius: 6px;
    font-size: {fs_sm}px;
    font-weight: 600;
    padding: 5px 12px;
}}
QPushButton#btn-primary {{
    background: {accent};
    color: #ffffff;
    border: 1px solid transparent;
}}
QPushButton#btn-primary:hover {{
    background: {accent};
    opacity: 0.9;
}}
QPushButton#btn-default {{
    background: {panel};
    color: {text};
    border: 1px solid {border_strong};
}}
QPushButton#btn-default:hover {{
    background: {panel2};
}}
QPushButton#btn-ghost {{
    background: transparent;
    color: {text_dim};
    border: 1px solid transparent;
}}
QPushButton#btn-ghost:hover {{
    background: {panel3};
}}
QPushButton#btn-soft {{
    background: {accent_soft};
    color: {accent};
    border: 1px solid {accent_line};
}}
QPushButton#btn-danger {{
    background: {t["--bad-soft"]};
    color: {bad};
    border: 1px solid {_alpha(bad, 0.3)};
}}
QPushButton:disabled {{
    opacity: 0.45;
}}

/* ---------- Inputs ---------- */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background: {panel2};
    border: 1px solid {border_strong};
    border-radius: 6px;
    padding: 4px 10px;
    font-size: {fs_sm}px;
    color: {text};
    selection-background-color: {accent_soft};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {accent};
}}

/* ---------- ComboBox ---------- */
QComboBox {{
    background: {panel2};
    border: 1px solid {border_strong};
    border-radius: 6px;
    padding: 4px 10px;
    font-size: {fs_sm}px;
    color: {text};
}}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {panel};
    border: 1px solid {border_strong};
    selection-background-color: {accent_soft};
    color: {text};
}}

/* ---------- Table ---------- */
QTableWidget {{
    background: {panel};
    border: none;
    gridline-color: {border};
    font-size: {fs_sm}px;
}}
QTableWidget::item {{
    padding: 8px 12px;
    border-bottom: 1px solid {border};
}}
QTableWidget::item:selected {{
    background: {accent_soft};
    color: {text};
}}
QHeaderView::section {{
    background: {panel2};
    color: {text_mute};
    font-size: {fs_xs}px;
    font-weight: 700;
    letter-spacing: 0.05em;
    padding: 8px 12px;
    border: none;
    border-bottom: 1px solid {border};
    text-transform: uppercase;
}}

/* ---------- Slider ---------- */
QSlider::groove:horizontal {{
    height: 4px;
    background: {panel3};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {accent};
    border: none;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
QSlider::sub-page:horizontal {{
    background: {accent};
    border-radius: 2px;
}}

/* ---------- Label helpers ---------- */
#label-section {{
    color: {text_mute};
    font-size: {fs_xs}px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}}
#label-mute {{ color: {text_mute}; font-size: {fs_xs}px; }}
#label-dim  {{ color: {text_dim}; font-size: {fs_sm}px; }}

/* ---------- Nav items ---------- */
QPushButton#nav-item {{
    background: transparent;
    color: {text_dim};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: left;
    font-size: {fs}px;
    font-weight: 550;
}}
QPushButton#nav-item:hover {{
    background: {panel3};
}}
QPushButton#nav-item[active="true"] {{
    background: {accent_soft};
    color: {accent};
    border-color: {accent_line};
    font-weight: 700;
}}

/* ---------- Tab bar for segmented control ---------- */
QTabBar::tab {{
    background: transparent;
    color: {text_mute};
    border: none;
    padding: 5px 12px;
    border-radius: 4px;
    font-size: {fs_sm}px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background: {panel};
    color: {text};
}}
QTabWidget::pane {{ border: none; background: transparent; }}
QTabWidget::tab-bar {{ alignment: left; }}

/* ---- Expose raw color values as named props for Python access ---- */
"""


ACCENT_OPTIONS = [
    ("#1b8a5a", "Forest"),
    ("#2563eb", "Blue"),
    ("#7c3aed", "Violet"),
    ("#ea580c", "Orange"),
    ("#0d9488", "Teal"),
    ("#e11d48", "Rose"),
]
