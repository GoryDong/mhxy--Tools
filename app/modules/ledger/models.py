# -*- coding: utf-8 -*-
"""收益记账数据模型与计算规则

计算规则与 xyq-profit-ledger 对齐：
- 物品收益 = Σ(数量 × 单价)，不再乘角色数；
- 点卡成本 = 点卡每点价格 × 6 × 在线小时 × 角色数（1 点 = 10 分钟）；
- 自定义收支为团队总额，正为收入、负为支出，不再乘角色数；
- 游戏币净收益 = 物品收益 + 自定义收支净额 − 点卡成本；
- 人民币收益 = 游戏币净收益 ÷ game_coin × rmb。
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
import uuid

POINTS_PER_CHARACTER_HOUR = 6


def to_int(v, fallback=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return fallback


def to_float(v, fallback=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return fallback


def clamp_min_int(v, lo=0):
    return max(to_int(v, lo), lo)


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def uid(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


@dataclass
class LedgerItem:
    name: str = ""
    quantity: int = 0
    unit_price: int = 0
    category: str = ""

    @property
    def total(self):
        return max(to_int(self.quantity), 0) * max(to_int(self.unit_price), 0)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            name=str(d.get("name", "")),
            quantity=clamp_min_int(d.get("quantity"), 0),
            unit_price=clamp_min_int(d.get("unit_price"), 0),
            category=str(d.get("category", "")),
        )


@dataclass
class CustomEntry:
    name: str = ""
    amount: int = 0  # 正收入、负支出

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(name=str(d.get("name", "")), amount=to_int(d.get("amount"), 0))


@dataclass
class ItemPrice:
    """物品单价记录（吸收 zkeyoung/menghuan-tool 的物品价格记录思路）。"""
    id: str = ""
    name: str = ""
    price: int = 0
    note: str = ""
    updated_at: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=str(d.get("id", "")),
            name=str(d.get("name", "")),
            price=clamp_min_int(d.get("price"), 0),
            note=str(d.get("note", "")),
            updated_at=str(d.get("updated_at", "")),
        )


@dataclass
class ServerSettings:
    area: str = ""
    server: str = ""
    point_card_price: int = 0   # 每点游戏币
    game_coin: int = 0          # 兑换游戏币数量
    rmb: float = 0.0            # 对应人民币

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            area=str(d.get("area", "")),
            server=str(d.get("server", "")),
            point_card_price=clamp_min_int(d.get("point_card_price"), 0),
            game_coin=clamp_min_int(d.get("game_coin"), 0),
            rmb=max(to_float(d.get("rmb"), 0.0), 0.0),
        )

    def valid(self):
        return (bool(self.area.strip()) and bool(self.server.strip())
                and self.point_card_price >= 0 and self.game_coin > 0 and self.rmb > 0)


def summarize(items, custom_entries, online_hours, character_count, settings: ServerSettings):
    item_income = sum(i.total for i in items)
    custom_income = sum(max(e.amount, 0) for e in custom_entries)
    custom_expense = sum(max(-e.amount, 0) for e in custom_entries)
    custom_net = custom_income - custom_expense

    hours = max(to_float(online_hours, 0.0), 0.0)
    chars = clamp_min_int(character_count, 1)
    point_card_cost = round(settings.point_card_price * POINTS_PER_CHARACTER_HOUR * hours * chars)

    net_game_coin = item_income + custom_net - point_card_cost
    net_rmb = 0.0
    if settings.game_coin > 0:
        net_rmb = round(net_game_coin / settings.game_coin * settings.rmb, 2)

    team_per_hour = round(net_game_coin / hours) if hours > 0 else 0
    char_per_hour = round(net_game_coin / hours / chars) if hours > 0 else 0

    return {
        "item_income": item_income,
        "custom_income": custom_income,
        "custom_expense": custom_expense,
        "point_card_cost": point_card_cost,
        "net_game_coin": net_game_coin,
        "net_rmb": net_rmb,
        "team_per_hour": team_per_hour,
        "char_per_hour": char_per_hour,
    }


@dataclass
class LedgerRecord:
    id: str = ""
    title: str = ""
    date: str = ""
    online_hours: float = 0.0
    character_count: int = 1
    tags: list = field(default_factory=list)
    items: list = field(default_factory=list)
    custom_entries: list = field(default_factory=list)
    settings_snapshot: dict = field(default_factory=dict)
    summary: dict = field(default_factory=dict)
    created_at: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            id=str(d.get("id", "")),
            title=str(d.get("title", "")),
            date=str(d.get("date", "")),
            online_hours=to_float(d.get("online_hours"), 0.0),
            character_count=clamp_min_int(d.get("character_count"), 1),
            tags=[str(t) for t in d.get("tags", [])],
            items=[LedgerItem.from_dict(i) for i in d.get("items", [])],
            custom_entries=[CustomEntry.from_dict(e) for e in d.get("custom_entries", [])],
            settings_snapshot=dict(d.get("settings_snapshot", {})),
            summary=dict(d.get("summary", {})),
            created_at=str(d.get("created_at", "")),
        )
