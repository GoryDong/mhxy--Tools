# -*- coding: utf-8 -*-
"""收益记账存储：设置 + 历史记录，本地 JSON。"""

import json

from app.paths import DATA_DIR
from .models import ItemPrice, LedgerRecord, ServerSettings, now_iso, uid

SETTINGS_PATH = DATA_DIR / "ledger_settings.json"
RECORDS_PATH = DATA_DIR / "ledger_records.json"
ITEM_PRICES_PATH = DATA_DIR / "item_prices.json"


class LedgerStore:
    def __init__(self):
        self.settings = ServerSettings()
        self.records: list[LedgerRecord] = []
        self.load()

    def load(self):
        if SETTINGS_PATH.exists():
            try:
                self.settings = ServerSettings.from_dict(
                    json.loads(SETTINGS_PATH.read_text(encoding="utf-8")))
            except Exception:
                self.settings = ServerSettings()
        if RECORDS_PATH.exists():
            try:
                raw = json.loads(RECORDS_PATH.read_text(encoding="utf-8"))
                self.records = [LedgerRecord.from_dict(d) for d in raw.get("records", [])]
            except Exception:
                self.records = []

    def save_settings(self):
        SETTINGS_PATH.write_text(
            json.dumps(self.settings.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8")

    def save_records(self):
        RECORDS_PATH.write_text(
            json.dumps({"records": [r.to_dict() for r in self.records]},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")

    def add_record(self, record: LedgerRecord):
        self.records.insert(0, record)
        self.save_records()

    def delete_record(self, rid: str):
        self.records = [r for r in self.records if r.id != rid]
        self.save_records()


class ItemPriceStore:
    """物品单价表：本地 JSON，按名称检索并回填单价。"""

    def __init__(self):
        self.items: list[ItemPrice] = []
        self.load()

    def load(self):
        if ITEM_PRICES_PATH.exists():
            try:
                raw = json.loads(ITEM_PRICES_PATH.read_text(encoding="utf-8"))
                self.items = [ItemPrice.from_dict(d) for d in raw.get("items", [])]
            except Exception:
                self.items = []

    def save(self):
        ITEM_PRICES_PATH.write_text(
            json.dumps({"items": [i.to_dict() for i in self.items]},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")

    def find_by_name(self, name: str):
        """按名称精确匹配（忽略首尾空格、大小写）。"""
        key = (name or "").strip().lower()
        if not key:
            return None
        for item in self.items:
            if item.name.strip().lower() == key:
                return item
        return None

    def add_or_update(self, name: str, price: int, note: str = ""):
        name = (name or "").strip()
        if not name:
            return None
        existing = self.find_by_name(name)
        if existing:
            existing.price = max(int(price or 0), 0)
            if note.strip():
                existing.note = note.strip()
            existing.updated_at = now_iso()
        else:
            existing = ItemPrice(
                id=uid("price"),
                name=name,
                price=max(int(price or 0), 0),
                note=(note or "").strip(),
                updated_at=now_iso(),
            )
            self.items.append(existing)
        self.items.sort(key=lambda i: i.name.lower())
        self.save()
        return existing

    def delete(self, pid: str):
        self.items = [i for i in self.items if i.id != pid]
        self.save()

    def names(self):
        return [i.name for i in self.items]
