"""经验计算数据：加载官网权威数据表 data/expcalc.json"""

import json

from app.paths import resource_root

DATA_PATH = resource_root() / "data" / "expcalc.json"


class ExpCalcData:
    def __init__(self):
        self.meta = {}
        self.person_exp = []   # index=当前等级，值=升到下一级所需经验（0..174）
        self.skill = []        # index=当前等级，{"exp","money"} 升到下一级（0..179）
        self.qianyuan = []     # index=已开数量，{"exp","money"} 开第 index 颗
        self.qianneng = []     # index=已吃数量，{"exp"} 吃第 index 个（0..200）
        self.xiulian = {}      # {type: {"name","max","levels":[{"exp","money","need_bg","zc","min_role_grade"}]}}
        self.life_skills = {}  # {skill_id: {"name","max","levels":[{"exp","money","req_bg","bg"}]}}
        self.load()

    def load(self):
        raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        self.meta = raw.get("meta", {})
        self.person_exp = raw.get("person_exp", [])
        self.skill = raw.get("skill", [])
        self.qianyuan = raw.get("qianyuan", [])
        self.qianneng = raw.get("qianneng", [])
        self.xiulian = raw.get("xiulian", {})
        self.life_skills = raw.get("life_skills", {})

    # 数据可用范围
    @property
    def person_max(self):
        return len(self.person_exp)

    @property
    def skill_max(self):
        return len(self.skill)

    @property
    def qianyuan_max(self):
        return len(self.qianyuan) - 1

    @property
    def qianneng_max(self):
        return len(self.qianneng) - 1

    def xiulian_types(self):
        """[(type_key, name)]，按官网顺序"""
        return [(k, v["name"]) for k, v in self.xiulian.items()]

    def life_skill_items(self):
        """[(skill_id, name)]，按 skill_id 升序"""
        return sorted([(k, v["name"]) for k, v in self.life_skills.items()],
                      key=lambda x: int(x[0]))
