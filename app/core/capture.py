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


def pil_to_cv(image: Image.Image):
    """PIL RGB -> OpenCV BGR"""
    import cv2
    return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
