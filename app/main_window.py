"""主窗口：侧边导航 + 内容区 + 状态栏 + 全局快捷键"""

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, QLabel,
    QPushButton, QStackedWidget, QStatusBar,
)

from app.modules.xiaogui.page import XiaoguiPage
from app.modules.paohuan.page import PaohuanPage
from app.modules.calculator.page import CalculatorPage
from app.modules.knowledge.page import KnowledgePage
from app.modules.expcalc.page import ExpCalcPage
from app.modules.ledger.page import LedgerPage
from app.modules.summon.page import SummonPage
from app.modules.equip.page import EquipPage
from app import __version__

NAV_ITEMS = [
    ("🗺  小鬼预测", XiaoguiPage),
    ("📒  跑环记账", PaohuanPage),
    ("💰  收益记账", LedgerPage),
    ("🧮  工具箱", CalculatorPage),
    ("🔍  知识库", KnowledgePage),
    ("📈  经验计算", ExpCalcPage),
    ("🐉  召唤兽", SummonPage),
    ("⚔️  装备", EquipPage),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"梦幻西游工具箱 v{__version__}")
        self.resize(1150, 760)
        self.setMinimumSize(QSize(960, 640))
        # 状态栏先建好，避免页面初始化时回调 status_cb 报错
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("就绪")
        self._build_ui()
        self._setup_hotkey()

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 侧边栏
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        sv = QVBoxLayout(sidebar)
        sv.setContentsMargins(0, 18, 0, 10)
        sv.setSpacing(4)
        logo = QLabel("梦幻工具箱")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("font-size:19px;font-weight:800;color:#ffcf4d;padding:0 0 6px 0;")
        ver = QLabel(f"v{__version__} · 本地运行")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet("color:#666b78;font-size:11px;padding-bottom:18px;")
        sv.addWidget(logo)
        sv.addWidget(ver)

        self.nav_btns = []
        self.stack = QStackedWidget()
        for text, page_cls in NAV_ITEMS:
            btn = QPushButton(text)
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            page = page_cls(self._status)
            self.stack.addWidget(page)
            btn.clicked.connect(lambda checked, idx=len(self.nav_btns): self._switch(idx))
            sv.addWidget(btn)
            self.nav_btns.append(btn)
        sv.addStretch(1)
        tip = QLabel("小技巧：小鬼预测\n支持 Ctrl+A 快捷键")
        tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tip.setStyleSheet("color:#555a66;font-size:11px;padding:10px;")
        sv.addWidget(tip)
        layout.addWidget(sidebar)

        # 内容区
        content = QFrame()
        content.setObjectName("content")
        cv = QVBoxLayout(content)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.addWidget(self.stack)
        layout.addWidget(content, 1)

        self._switch(0)

    def _switch(self, idx):
        for i, b in enumerate(self.nav_btns):
            b.setChecked(i == idx)
        self.stack.setCurrentIndex(idx)

    def _status(self, msg):
        self.status.showMessage(msg)

    def _setup_hotkey(self):
        """全局快捷键 Ctrl+A（keyboard 库在后台线程回调，经信号转发保证线程安全）"""
        self._hotkey = None
        try:
            import keyboard
            xg = self.stack.widget(0)
            keyboard.add_hotkey("ctrl+a", xg.ocrRequested.emit, suppress=False)
            self._hotkey = "ctrl+a"
        except Exception:
            self.status.showMessage("快捷键注册失败（不影响手动使用）")

    def closeEvent(self, event):
        if self._hotkey:
            try:
                import keyboard
                keyboard.remove_hotkey(self._hotkey)
            except Exception:
                pass
        super().closeEvent(event)
