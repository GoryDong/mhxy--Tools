"""小鬼预测页面：截图识别 / 手动输入 → 地图绘制预测区域"""

import numpy as np
from PIL import Image
from PySide6.QtCore import Qt, QRect, QTimer, Signal
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QComboBox, QCheckBox, QGroupBox, QMessageBox, QScrollArea,
)

from app.core import TaskbarRecognizer, capture_screen, MAPS, match_map
from app.modules.xiaogui import predict, draw_prediction
from app.utils import CONFIG


class RegionSelectWidget(QWidget):
    """全屏半透明遮罩，拖拽选择截图区域"""

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowOpacity(0.35)
        self._origin = None
        self._rubber = None
        self.region = None

    def start(self):
        screen = self.screen().availableGeometry()
        self.setGeometry(screen)
        self.showFullScreen()
        self.activateWindow()
        self.setFocus()

    def mousePressEvent(self, e):
        self._origin = e.position().toPoint()
        self._rubber = QRect(self._origin, self._origin)
        self.update()

    def mouseMoveEvent(self, e):
        if self._origin:
            self._rubber = QRect(self._origin, e.position().toPoint()).normalized()
            self.update()

    def mouseReleaseEvent(self, e):
        if self._rubber and self._rubber.width() > 10 and self._rubber.height() > 5:
            self.region = (self._rubber.x(), self._rubber.y(), self._rubber.width(), self._rubber.height())
        self.close()

    def keyPressEvent(self, e):
        """Esc 取消框选"""
        if e.key() == Qt.Key.Key_Escape:
            self.region = None
            self.close()

    def paintEvent(self, e):
        if self._rubber:
            from PySide6.QtGui import QPainter, QColor
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(20, 20, 30, 80))
            p.setPen(QColor(255, 207, 77))
            p.drawRect(self._rubber)


class XiaoguiPage(QWidget):
    ocrRequested = Signal()   # keyboard 库后台线程 -> GUI 线程安全转发

    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self._pixmap = None
        self.recognizer = TaskbarRecognizer()
        self._build_ui()
        self.ocrRequested.connect(self._run_ocr)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        title = QLabel("小鬼位置预测")
        title.setObjectName("pageTitle")
        desc = QLabel("截图识别任务栏（地图名 + 坐标）或手动输入，在地图上标出小鬼可能出现区域。"
                      "游戏内请将字体设为「宋体」且任务栏非大字体。")
        desc.setObjectName("pageDesc")
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)

        # ===== 识别设置 =====
        gb = QGroupBox("识别")
        v = QVBoxLayout(gb)
        row1 = QHBoxLayout()
        self.cb_colorblind = QCheckBox("色盲模式（对应游戏设置）")
        self.cb_colorblind.setChecked(bool(CONFIG.get("colorblind")))
        self.cb_colorblind.toggled.connect(lambda s: CONFIG.set("colorblind", s))
        self.btn_region = QPushButton("框选截图范围")
        self.btn_region.clicked.connect(self._select_region)
        self.btn_ocr = QPushButton("截图识别 (Ctrl+A)")
        self.btn_ocr.setObjectName("primaryBtn")
        self.btn_ocr.clicked.connect(self._run_ocr)
        self.lbl_region = QLabel("未设置截图范围")
        row1.addWidget(self.cb_colorblind)
        row1.addStretch(1)
        row1.addWidget(self.btn_region)
        row1.addWidget(self.btn_ocr)
        v.addLayout(row1)
        v.addWidget(self.lbl_region)
        layout.addWidget(gb)

        # ===== 手动输入 =====
        gb2 = QGroupBox("手动输入")
        v2 = QHBoxLayout(gb2)
        v2.addWidget(QLabel("地图"))
        self.cmb_map = QComboBox()
        for m in MAPS.values():
            self.cmb_map.addItem(m.name, m.key)
        self.cmb_map.setCurrentText("傲来国")
        v2.addWidget(self.cmb_map)
        v2.addWidget(QLabel("X"))
        self.ed_x = QLineEdit()
        self.ed_x.setFixedWidth(80)
        self.ed_x.setValidator(__import__("PySide6.QtGui", fromlist=["QIntValidator"]).QIntValidator(0, 9999))
        v2.addWidget(self.ed_x)
        v2.addWidget(QLabel("Y"))
        self.ed_y = QLineEdit()
        self.ed_y.setFixedWidth(80)
        self.ed_y.setValidator(__import__("PySide6.QtGui", fromlist=["QIntValidator"]).QIntValidator(0, 9999))
        v2.addWidget(self.ed_y)
        btn_manual = QPushButton("手动预测")
        btn_manual.clicked.connect(self._run_manual)
        v2.addWidget(btn_manual)
        v2.addStretch(1)
        self.lbl_conf = QLabel("")
        v2.addWidget(self.lbl_conf)
        layout.addWidget(gb2)

        # ===== 地图结果 =====
        gb3 = QGroupBox("预测结果")
        v3 = QVBoxLayout(gb3)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        self.lbl_map = QLabel("识别或手动输入后在此显示地图")
        self.lbl_map.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_map.setMinimumHeight(300)
        self.lbl_map.setStyleSheet("background:#1d1f25;border-radius:6px;color:#666b78;")
        scroll.setWidget(self.lbl_map)
        v3.addWidget(scroll)
        layout.addWidget(gb3)
        layout.addStretch(1)

        region = CONFIG.get("capture_region")
        if region:
            self.lbl_region.setText(f"截图范围：({region[0]}, {region[1]}) {region[2]}×{region[3]}")

    def _select_region(self):
        self._selector = RegionSelectWidget()
        self._selector.start()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_region)
        self._timer.start(150)

    def _check_region(self):
        sel = getattr(self, "_selector", None)
        if sel is None:
            self._timer.stop()
            return
        if not sel.isVisible():
            self._timer.stop()
            region = sel.region
            sel.deleteLater()
            self._selector = None
            if not region:
                if self.status_cb:
                    self.status_cb("已取消框选")
                return
            region = self._to_physical(region)  # Windows DPI 缩放 > 100% 时必须换算
            CONFIG.set("capture_region", list(region))
            self.lbl_region.setText(f"截图范围：({region[0]}, {region[1]}) {region[2]}×{region[3]}")
            if self.status_cb:
                self.status_cb("截图范围已保存（已按屏幕缩放换算为物理像素）")

    def _screen_monitors(self):
        """收集每个屏幕的逻辑几何 / DPR / mss 物理原点，用于 DPI 换算"""
        from mss import mss
        with mss() as sct:
            phys = [dict(m) for m in sct.monitors[1:]]
        info, used = [], set()
        for scr in QApplication.screens():
            g = scr.geometry()
            dpr = scr.devicePixelRatio() or 1.0
            best_i, best_score = None, None
            for i, m in enumerate(phys):
                if i in used:
                    continue
                score = abs(m["width"] - g.width() * dpr) + abs(m["height"] - g.height() * dpr)
                if best_score is None or score < best_score:
                    best_i, best_score = i, score
            if best_i is None and phys:
                best_i = min(range(len(phys)),
                             key=lambda i: abs(phys[i]["width"] - g.width() * dpr))
            if best_i is None:
                continue
            used.add(best_i)
            m = phys[best_i]
            info.append((g.x(), g.y(), g.width(), g.height(), dpr, m["left"], m["top"]))
        return info

    def _to_physical(self, region):
        from app.core.capture import logical_to_physical_region
        try:
            return logical_to_physical_region(tuple(region), self._screen_monitors())
        except Exception:
            return tuple(int(v) for v in region)

    def _run_ocr(self):
        region = CONFIG.get("capture_region")
        if not region:
            QMessageBox.warning(self, "提示", "请先框选截图范围（覆盖任务栏地图名与坐标一行）")
            return
        try:
            img = capture_screen(region)
        except Exception as e:
            QMessageBox.critical(self, "截图失败", str(e))
            return
        result = self.recognizer.recognize(img, colorblind=self.cb_colorblind.isChecked())
        if not result.ok:
            self.lbl_conf.setText(result.message)
            self.status_cb(result.message) if self.status_cb else None
            return
        m = match_map(result.map_name)
        self._show(m, result.x, result.y)

    def _run_manual(self):
        m = MAPS.get(self.cmb_map.currentData())
        x, y = self.ed_x.text().strip(), self.ed_y.text().strip()
        if not m or not x or not y:
            QMessageBox.warning(self, "提示", "请输入完整的地图与坐标")
            return
        self._show(m, int(x), int(y))

    def _show(self, m, x, y):
        pred = predict(m, x, y)
        img = draw_prediction(pred, float(CONFIG.get("xiaogui_scale", 2.0)))
        self._pixmap = self._pil_to_pixmap(img)
        self.lbl_map.setPixmap(self._pixmap)
        self.lbl_map.setMinimumSize(0, 0)
        self.cmb_map.setCurrentText(m.name)
        self.ed_x.setText(str(x))
        self.ed_y.setText(str(y))
        self.lbl_conf.setText(pred.confidence)
        if self.status_cb:
            self.status_cb(f"预测完成：{m.name} ({x},{y}) {pred.confidence}")

    @staticmethod
    def _pil_to_pixmap(img: Image.Image) -> QPixmap:
        img = img.convert("RGB")
        data = np.asarray(img).tobytes()
        qimg = QImage(data, img.width, img.height, img.width * 3, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg)
