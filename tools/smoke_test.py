"""无窗口冒烟测试：初始化 QApplication + 主窗口 + 各页面，验证 Windows 适配后能正常启动"""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.ui import DARK_QSS


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    win = MainWindow()
    win.show()

    # 逐页切换 + 手动预测一次，验证核心链路
    results = []
    for i in range(win.stack.count()):
        win._switch(i)
        results.append(f"page{i} ok")

    xg = win.stack.widget(0)
    xg.cmb_map.setCurrentIndex(0)
    xg.ed_x.setText("100")
    xg.ed_y.setText("50")
    xg._run_manual()
    results.append("manual predict ok")

    QTimer.singleShot(300, app.quit)
    app.exec()
    print("; ".join(results))
    print("SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
