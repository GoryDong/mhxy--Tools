"""屏幕截图：mss 全平台支持，可截取指定区域"""

import numpy as np
from mss import mss
from PIL import Image


def capture_screen(region: tuple | None = None) -> Image.Image:
    """截屏。region = (left, top, width, height)，None 则全屏"""
    with mss() as sct:
        if region:
            left, top, width, height = region
            shot = sct.grab({"left": left, "top": top, "width": width, "height": height})
        else:
            shot = sct.grab(sct.monitors[1])
        return Image.frombytes("RGB", shot.size, shot.rgb)


def logical_to_physical_region(region: tuple, monitors: list) -> tuple:
    """Qt 逻辑坐标区域 -> 物理像素区域（Windows DPI 缩放 > 100% 时必须换算）

    monitors: [(log_x, log_y, log_w, log_h, dpr, phys_x, phys_y), ...]
    """
    left, top, w, h = region
    cx, cy = left + w / 2, top + h / 2
    for lx, ly, lw, lh, dpr, px, py in monitors:
        if lx <= cx <= lx + lw and ly <= cy <= ly + lh:
            pl = px + round((left - lx) * dpr)
            pt = py + round((top - ly) * dpr)
            return (pl, pt, max(1, round(w * dpr)), max(1, round(h * dpr)))
    return tuple(int(v) for v in region)


def pil_to_cv(image: Image.Image):
    """PIL RGB -> OpenCV BGR"""
    import cv2
    return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
