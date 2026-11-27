"""梦幻西游工具箱 入口"""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from app.main_window import MainWindow
from app.paths import resource_root
from app.ui import DARK_QSS


def main():
    if sys.platform == "win32":
        # 任务栏图标正确分组 / 通知归属
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mhxy.toolbox")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    app.setApplicationName("梦幻西游工具箱")
    icon = resource_root() / "assets" / "icon.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
