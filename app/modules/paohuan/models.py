"""跑环数据模型：宠环100环 / 人环300环"""

from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class RunRecord:
    index: int = 0                 # 环号 1..N
    item: str = ""                 # 交付物品名
    cost: float = 0.0              # 本环花费（万梦幻币）
    reward: str = ""               # 奖励物品名（每10环）
    reward_value: float = 0.0      # 奖励估值（万）
    note: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class RunSession:
    id: str = ""
    run_type: str = "宠物环"        # 宠物环 / 人物环
    total: int = 100               # 总环数
    start: str = ""
    end: str = ""
    records: list = field(default_factory=list)

    def add_record(self, rec: RunRecord):
        self.records = [r for r in self.records if r.index != rec.index]
        self.records.append(rec)
        self.records.sort(key=lambda r: r.index)

    @property
    def total_cost(self) -> float:
        return sum(r.cost for r in self.records)

    @property
    def total_income(self) -> float:
        return sum(r.reward_value for r in self.records)

    @property
    def profit(self) -> float:
        return self.total_income - self.total_cost

    @property
    def roi(self) -> float:
        return self.profit / self.total_cost * 100 if self.total_cost else 0.0

    @property
    def duration_hours(self) -> float:
        try:
            s = datetime.fromisoformat(self.start)
            e = datetime.fromisoformat(self.end) if self.end else datetime.now()
            return max((e - s).total_seconds() / 3600, 0)
        except Exception:
            return 0.0

    @property
    def per_hour(self) -> float:
        return self.profit / self.duration_hours if self.duration_hours > 0 else 0.0

    def to_dict(self):
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, d):
        records = [RunRecord.from_dict(r) for r in d.get("records", [])]
        return cls(id=d["id"], run_type=d.get("run_type", "宠物环"),
                   total=d.get("total", 100), start=d.get("start", ""),
                   end=d.get("end", ""), records=records)
