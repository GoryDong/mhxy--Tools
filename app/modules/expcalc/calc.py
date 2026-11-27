"""经验计算核心：单项与组合计算"""


class ItemResult:
    __slots__ = ("key", "label", "exp", "money", "note", "extra")

    def __init__(self, key, label, exp=0, money=0, note="", extra=""):
        self.key = key
        self.label = label
        self.exp = exp
        self.money = money
        self.note = note
        self.extra = extra


class CombinedResult:
    __slots__ = ("items", "total_exp", "total_money")

    def __init__(self, items, total_exp, total_money):
        self.items = items
        self.total_exp = total_exp
        self.total_money = total_money


def person_exp(data, cur, target):
    """人物从 cur 级升到 target 级所需经验"""
    cur, target = int(cur), int(target)
    if not (0 <= cur < target <= data.person_max):
        return 0
    return sum(v for v in data.person_exp[cur:target] if v is not None)


def skill_cost(data, cur, target):
    """单个师门技能从 cur 级升到 target 级的 (经验, 金钱)"""
    cur, target = int(cur), int(target)
    exp = money = 0
    if 0 <= cur < target <= data.skill_max:
        for v in data.skill[cur:target]:
            if v:
                exp += v["exp"]
                money += v["money"]
    return exp, money


def skill_cost_multi(data, cur, target, count):
    """count 个师门技能从 cur 级升到 target 级"""
    e, m = skill_cost(data, cur, target)
    n = max(0, int(count))
    return e * n, m * n


def qianyuan_cost(data, have, want):
    """从已开 have 颗到开 want 颗乾元丹的 (经验, 金钱)"""
    have, want = int(have), int(want)
    exp = money = 0
    if 0 <= have < want <= data.qianyuan_max:
        for v in data.qianyuan[have + 1:want + 1]:
            exp += v["exp"]
            money += v["money"]
    return exp, money


def qianneng_cost(data, have, want):
    """从已吃 have 个到吃 want 个潜能果所需经验"""
    have, want = int(have), int(want)
    if 0 <= have < want <= data.qianneng_max:
        return sum(v["exp"] for v in data.qianneng[have + 1:want + 1])
    return 0


def xiulian_cost(data, xiulian_type, cur, target):
    """人物修炼：返回 dict(exp, money, need_bg, zc)"""
    cur, target = int(cur), int(target)
    info = data.xiulian.get(str(xiulian_type))
    res = {"exp": 0, "money": 0, "need_bg": 0, "zc": 0}
    if not info:
        return res
    if 0 <= cur < target <= info["max"]:
        for v in info["levels"][cur:target]:
            res["exp"] += v["exp"]
            res["money"] += v["money"]
            res["need_bg"] = max(res["need_bg"], v["need_bg"])
            res["zc"] += v["zc"]
    return res


def life_skill_cost(data, skill_id, cur, target):
    """帮派技能：返回 dict(exp, money, req_bg, bg)"""
    cur, target = int(cur), int(target)
    info = data.life_skills.get(str(skill_id))
    res = {"exp": 0, "money": 0, "req_bg": 0, "bg": 0}
    if not info:
        return res
    if 0 <= cur < target <= info["max"]:
        for v in info["levels"][cur:target]:
            res["exp"] += v["exp"]
            res["money"] += v["money"]
            res["req_bg"] = max(res["req_bg"], v["req_bg"])
            res["bg"] += v["bg"]
    return res


def combined(data, person_cur, person_target, skill_cur, skill_target, skill_count,
             qy_have, qy_want, qn_have, qn_want):
    """组合计算：人物升级 + 师门技能×N + 乾元丹 + 潜能果（向后兼容的便捷入口）"""
    items = []

    e = person_exp(data, person_cur, person_target)
    if e > 0:
        items.append(ItemResult("person", "人物升级", exp=e,
                                note=f"{int(person_cur)}→{int(person_target)}级"))

    e, m = skill_cost_multi(data, skill_cur, skill_target, skill_count)
    if e > 0 or m > 0:
        items.append(ItemResult("skill", "师门技能", exp=e, money=m,
                                note=f"{int(skill_count)}个 · {int(skill_cur)}→{int(skill_target)}级"))

    e, m = qianyuan_cost(data, qy_have, qy_want)
    if e > 0 or m > 0:
        items.append(ItemResult("qianyuan", "乾元丹", exp=e, money=m,
                                note=f"{int(qy_have)}→{int(qy_want)}颗"))

    e = qianneng_cost(data, qn_have, qn_want)
    if e > 0:
        items.append(ItemResult("qianneng", "潜能果", exp=e,
                                note=f"{int(qn_have)}→{int(qn_want)}个"))

    total_exp = sum(i.exp for i in items)
    total_money = sum(i.money for i in items)
    return CombinedResult(items, total_exp, total_money)
