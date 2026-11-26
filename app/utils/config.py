"""应用配置：JSON 持久化（截图区域、色盲模式、快捷键等）"""

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parents[2] / "data" / "config.json"

DEFAULTS = {
    "capture_region": None,       # [left, top, width, height]
    "colorblind": False,
    "xiaogui_scale": 2.0,
    "paohuan_price": {},          # 物品价格表（万/个）
    "paohuan_reward": {},         # 奖励价格表
}


class Config:
    def __init__(self):
        self.path = CONFIG_PATH
        self.data = dict(DEFAULTS)
        self.load()

    def load(self):
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
            except Exception:
                pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(self, key, default=None):
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key, value, save=True):
        self.data[key] = value
        if save:
            self.save()


CONFIG = Config()
