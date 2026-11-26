"""地图数据：地图尺寸(游戏坐标) + 底图(像素) 换算"""

from dataclasses import dataclass, field
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"


@dataclass
class MapInfo:
    key: str
    name: str
    width: int          # 游戏坐标宽度
    height: int         # 游戏坐标高度
    image: str = ""     # 底图文件名
    aliases: list = field(default_factory=list)

    @property
    def image_path(self) -> Path:
        return ASSETS_DIR / "maps" / self.image


MAPS = {
    m.key: m for m in [
        MapInfo("alg", "傲来国",   224, 150, "alg.png",  ["傲来国", "傲来", "来国", "傲", "来"]),
        MapInfo("bxg", "宝象国",   160, 120, "bxg.png",  ["宝象国", "宝象", "象国", "宝", "象"]),
        MapInfo("csc", "长寿村",   160, 210, "csc.png",  ["长寿村", "长寿", "寿村", "长", "寿"]),
        MapInfo("dtjw", "大唐境外", 640, 120, "dtjw.png", ["大唐境外", "大唐", "唐境外", "境外", "大", "唐", "境"]),
        MapInfo("jyc", "建邺城",   288, 144, "jyc.png",  ["建邺城", "建邺", "邺城", "建", "邺"]),
        MapInfo("jnyw", "江南野外", 160, 120, "jnyw.png", ["江南野外", "江南", "南野外", "野外", "江", "南", "野"]),
        MapInfo("nec", "女儿村",   130, 144, "nec.png",  ["女儿村", "女儿", "儿村", "儿"]),
        MapInfo("pts", "普陀山",   95,  72,  "pts.png",  ["普陀山", "普陀", "陀山", "普", "陀"]),
        MapInfo("wzg", "五庄观",   100, 75,  "wzg.png",  ["五庄观", "五庄", "庄观", "五", "庄"]),
        MapInfo("xlng", "西凉女国", 163, 124, "xlng.png", ["西凉女国", "西凉", "凉女国", "西", "凉", "女国"]),
        MapInfo("zzg", "朱紫国",   191, 120, "zzg.png",  ["朱紫国", "朱紫", "紫国", "朱", "紫"]),
    ]
}


def match_map(name: str) -> MapInfo | None:
    """通过 OCR 出来的文本匹配地图（模糊：包含别名即可）"""
    if not name:
        return None
    for m in MAPS.values():
        if m.name in name or any(a in name for a in m.aliases):
            return m
    return None


def game_to_pixel(map_info: MapInfo, img_w: int, img_h: int, x: float, y: float) -> tuple:
    """游戏坐标 -> 地图底图像素坐标（y 轴向上）"""
    px = x / map_info.width * img_w
    py = img_h - y / map_info.height * img_h
    return px, py


def box_pixel_radius(map_info: MapInfo, img_w: int, img_h: int, radius: float = 50) -> tuple:
    """±radius 游戏坐标在像素上的半径 (rx, ry)"""
    return radius / map_info.width * img_w, radius / map_info.height * img_h
