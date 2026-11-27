"""装备对比与打造成本计算核心（纯算术）。"""


# 用于对比的字段：(key, 显示名)
EQUIP_FIELDS = [
    ("level", "等级"),
    ("damage", "伤害"),
    ("hit", "命中"),
    ("defense", "防御"),
    ("hp", "气血"),
    ("mp", "魔法"),
    ("str", "力量"),
    ("end", "耐力"),
    ("con", "体质"),
    ("mag", "法力"),
    ("agi", "敏捷"),
    ("price", "参考价(万)"),
]

# 计入“总属性分”的字段（价格、等级不计入）
SCORE_FIELDS = ["damage", "hit", "defense", "hp", "mp", "str", "end", "con", "mag", "agi"]


def compare(a, b):
    """返回 [(显示名, A值, B值, 差值(B-A))]"""
    rows = []
    for key, label in EQUIP_FIELDS:
        va = float(a.get(key, 0) or 0)
        vb = float(b.get(key, 0) or 0)
        rows.append((label, va, vb, vb - va))
    return rows


def total_score(d):
    """总属性分：主要属性求和。"""
    return sum(float(d.get(k, 0) or 0) for k in SCORE_FIELDS)


def forge_total(d):
    """打造成本合计：书 + 铁 + 强化石×数量 + 鉴定符 + 打造费 + 其他。"""
    return (
        float(d.get("book", 0) or 0)
        + float(d.get("iron", 0) or 0)
        + float(d.get("stone_price", 0) or 0) * int(d.get("stone_count", 0) or 0)
        + float(d.get("identify", 0) or 0)
        + float(d.get("craft_fee", 0) or 0)
        + float(d.get("other", 0) or 0)
    )
