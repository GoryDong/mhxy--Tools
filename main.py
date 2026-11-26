"""梦幻西游工具箱 入口"""

import sys
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
from app.ui import DARK_QSS


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    app.setApplicationName("梦幻西游工具箱")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
