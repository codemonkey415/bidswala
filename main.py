"""Entry point — create QApplication, load config, launch window."""
import sys
import os

# ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase

from config import Config
from ui.app import AppWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Bidswala")
    app.setOrganizationName("Bidswala")

    # Load Inter font if available, otherwise system UI
    for family in ["Inter", "Segoe UI", "SF Pro Display", "Helvetica Neue"]:
        font = QFont(family, 13)
        if font.exactMatch() or family in ["Segoe UI"]:
            app.setFont(font)
            break

    config = Config()
    window = AppWindow(config)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
