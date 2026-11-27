"""小鬼位置预测：象限规则 + 地图绘制

游戏机制：小鬼出现在接任务时坐标附近 ±50 坐标内。
象限规则（源自社区验证的经验规则）：
  - 普陀山 / 五庄观：固定第 3 象限（左下）
  - 其他地图按当前坐标距离地图边缘的距离排除象限
"""

from dataclasses import dataclass, field
import os
from PIL import Image, ImageDraw, ImageFont

from app.core.maps import MapInfo, game_to_pixel, box_pixel_radius


@dataclass
class Prediction:
    map_info: MapInfo | None = None
    x: int = 0
    y: int = 0
    quadrants: list = field(default_factory=list)   # 1右上 2左上 3左下 4右下
    confidence: str = ""


def predict(map_info: MapInfo, x: int, y: int) -> Prediction:
    """预测小鬼可能出现象限"""
    p = Prediction(map_info=map_info, x=x, y=y)
    if map_info.key in ("pts", "wzg"):
        p.quadrants = [3]
        p.confidence = "固定区域（普陀山/五庄观规则）"
        return p

    qs = [2, 1, 3, 4]
    if x > 150:
        _remove(qs, [2, 3])
    if x < 50:
        _remove(qs, [1, 4])
    if y > 150:
        _remove(qs, [3, 4])
    if y < 50:
        _remove(qs, [2, 1])
    p.quadrants = qs
    p.confidence = f"可信度：{100 // max(len(qs), 1)}%（{len(qs)} 个候选区域）"
    return p


def _remove(lst, values):
    for v in values:
        if v in lst:
            lst.remove(v)


QUADRANT_LABELS = {1: "右上", 2: "左上", 3: "左下", 4: "右下"}


def _load_font(size: int = 16):
    """中文字体：优先 Windows 系统字体，兼顾 macOS / Linux"""
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",     # 微软雅黑
        r"C:\Windows\Fonts\simhei.ttf",   # 黑体
        r"C:\Windows\Fonts\simsun.ttc",   # 宋体
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    for f in candidates:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    return ImageFont.load_default()


def draw_prediction(pred: Prediction, scale: float = 2.0) -> Image.Image:
    """在地图底图上绘制：当前坐标 + ±50 预测框 + 象限高亮"""
    m = pred.map_info
    base = Image.open(m.image_path).convert("RGBA")
    w, h = base.size
    canvas = Image.new("RGBA", (w + 80, h + 60), (24, 26, 32, 255))
    canvas.paste(base, (40, 10), base)

    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    cx, cy = game_to_pixel(m, w, h, pred.x, pred.y)
    cx += 40
    cy += 10
    rx, ry = box_pixel_radius(m, w, h, 50)

    # 象限高亮
    for q in pred.quadrants:
        if q == 1:
            box = (cx, cy - ry, cx + rx, cy)
        elif q == 2:
            box = (cx - rx, cy - ry, cx, cy)
        elif q == 3:
            box = (cx - rx, cy, cx + rx, cy + ry)
        else:
            box = (cx, cy, cx + rx, cy + ry)
        draw.rectangle(box, fill=(230, 70, 60, 80), outline=(230, 70, 60, 200), width=2)

    # 当前坐标框 + 十字
    draw.rectangle((cx - rx, cy - ry, cx + rx, cy + ry), outline=(255, 200, 60, 255), width=2)
    draw.line((cx - 8, cy, cx + 8, cy), fill=(255, 200, 60, 255), width=2)
    draw.line((cx, cy - 8, cx, cy + 8), fill=(255, 200, 60, 255), width=2)

    out = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(out)

    # 文本标注
    font = _load_font(16)
    label = f"{m.name}  ({pred.x}, {pred.y})   candidate: " + "/".join(QUADRANT_LABELS[q] for q in pred.quadrants)
    draw.text((42, h + 16), label, fill=(235, 235, 240, 255), font=font)

    if scale and scale != 1.0:
        out = out.resize((int(out.width * scale), int(out.height * scale)), Image.LANCZOS)
    return out
