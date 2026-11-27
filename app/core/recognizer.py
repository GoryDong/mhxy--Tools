"""任务栏识别：HSV 抠字 + 金字塔多尺度模板匹配（无需重型 OCR 依赖）

识别流程：
  1. 截图转 HSV，按文字颜色阈值二值化（普通模式黄色 / 色盲模式红色）
  2. 模板匹配 11 张地图名，找到地图名位置
  3. 地图名右侧/下方一行内匹配数字 0-9 与分隔符，按 x 排序拼出 X/Y 坐标

前置条件（游戏内设置）：
  - 字体选择「宋体」
  - 任务栏非大字体模式
"""

from dataclasses import dataclass

import cv2
import numpy as np

from app.paths import ASSETS_DIR
from .maps import MAPS, match_map

TEMPLATES_DIR = ASSETS_DIR / "templates"

# 多尺度缩放档位（适配不同分辨率/DPI）
DEFAULT_SCALES = [9.5, 9.0, 8.5, 8.0, 7.5, 7.0, 6.5, 6.0, 5.5, 5.0, 4.5, 4.0]
MATCH_THRESHOLD = 0.8


@dataclass
class RecognizeResult:
    map_key: str = ""
    map_name: str = ""
    x: int = 0
    y: int = 0
    ok: bool = False
    message: str = ""


class TaskbarRecognizer:
    def __init__(self, scales=None):
        self.scales = scales or DEFAULT_SCALES
        self._templates = self._load_templates()

    @staticmethod
    def _load_templates():
        """用 np.fromfile + imdecode 读取，兼容 Windows 中文用户名路径"""
        templates = {}
        for p in TEMPLATES_DIR.glob("*.png"):
            data = np.fromfile(str(p), dtype=np.uint8)
            img = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
            if img is not None:
                templates[p.stem] = img
        return templates

    @staticmethod
    def extract_text_mask(bgr_image, colorblind: bool = False):
        """HSV 阈值提取任务栏文字"""
        hsv = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
        if colorblind:  # 红色文字（游戏色盲模式）
            mask = cv2.inRange(hsv, np.array([170, 100, 100]), np.array([180, 255, 255]))
        else:           # 黄绿色文字（普通模式）
            mask = cv2.inRange(hsv, np.array([25, 35, 150]), np.array([35, 255, 255]))
        return mask

    def _match(self, image, template):
        """金字塔多尺度模板匹配，返回去重后的 [(x, y, w, h, score)]"""
        results = []
        seen = []
        for scale in self.scales:
            resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            if resized.shape[0] < template.shape[0] or resized.shape[1] < template.shape[1]:
                continue
            result = cv2.matchTemplate(resized, template, cv2.TM_CCOEFF_NORMED)
            for loc in zip(*np.where(result >= MATCH_THRESHOLD)[::-1]):
                ox, oy = int(loc[0] / scale), int(loc[1] / scale)
                if any(abs(ox - sx) < 5 and abs(oy - sy) < 5 for sx, sy in seen):
                    continue
                seen.append((ox, oy))
                results.append((ox, oy, template.shape[1], template.shape[0], float(result[loc[1], loc[0]])))
        return results

    def recognize(self, pil_image, colorblind: bool = False) -> RecognizeResult:
        bgr = cv2.cvtColor(np.asarray(pil_image.convert("RGB")), cv2.COLOR_RGB2BGR)
        mask = self.extract_text_mask(bgr, colorblind)

        # 1. 匹配地图名
        map_name = ""
        map_box = None
        for m in MAPS.values():
            tpl = self._templates.get(m.key)
            if tpl is None:
                continue
            hits = self._match(mask, tpl)
            if hits:
                x, y, w, h, _ = hits[0]
                map_name = m.name
                map_box = (x, y, w, h)
                break
        if map_box is None:
            return RecognizeResult(message="未识别到地图名，请检查截图范围/游戏字体是否为宋体")

        info = match_map(map_name)
        if info is None:
            return RecognizeResult(message=f"未收录地图：{map_name}")

        # 2. 地图名所在行右侧区域匹配数字
        mx, my, mw, mh = map_box
        row = mask[max(0, my - 4):my + mh * 2, mx:]
        digits = []
        for ch in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "dh"]:
            tpl = self._templates.get(ch)
            if tpl is None:
                continue
            hits = self._match(row, tpl)
            for (hx, hy, hw, hh, _score) in hits:
                if hy <= mh + 4:  # 与地图名同一行
                    digits.append((mx + hx, ch))

        digits.sort(key=lambda d: d[0])
        xs, ys = [], []
        target = xs
        for _x, ch in digits:
            if ch == "dh":
                target = ys
                continue
            target.append(ch)
        try:
            x, y = int("".join(xs)), int("".join(ys))
        except ValueError:
            return RecognizeResult(map_key=info.key, map_name=info.name,
                                   message="坐标数字识别失败，请检查截图范围")
        return RecognizeResult(map_key=info.key, map_name=info.name, x=x, y=y, ok=True,
                               message="识别成功")
