"""路径解析：开发态用项目目录；打包后资源走 _MEIPASS、用户数据走 %APPDATA%"""

import os
import sys
from pathlib import Path


def resource_root() -> Path:
    """只读资源根目录（assets、内置知识库等随程序分发的文件）"""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", "")) if getattr(sys, "_MEIPASS", "") \
            else Path(sys.executable).parent
    return Path(__file__).resolve().parents[1]


def user_data_dir() -> Path:
    """可写用户数据目录（配置、跑环记录、自定义知识条目）"""
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        d = base / "mhxy-toolbox"
    else:
        d = resource_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


ASSETS_DIR = resource_root() / "assets"
DATA_DIR = user_data_dir()
