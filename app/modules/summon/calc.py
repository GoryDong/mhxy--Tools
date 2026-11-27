"""召唤兽属性计算核心。

公式来源：社区公开推导的游戏机制公式（参考开源项目 mhxy_bb_equ_smlt，MIT 许可），
此处为独立的 Python 实现。计算结果为模拟估算值，不代表官方精确数据。
"""


def trunc(x):
    """向下取整（非负数）"""
    return int(x)


def yuanxiao_bonus(current, kind="attack"):
    """单个元宵可提升的资质。

    kind: "attack"(攻击/防御/速度) 或 "tili"(体力)
    """
    current = int(current)
    if kind == "tili":
        if current < 3500:
            return 70
        if current < 4000:
            return 45
        if current < 4500:
            return 30
        return 20
    if current < 1200:
        return 30
    if current < 1300:
        return 22
    if current < 1450:
        return 10
    return 5


def zhenjing_bonus(current):
    """单个炼兽真经可提升的成长（封顶 1.3）。"""
    c = float(current)
    if c < 1.257:
        return 0.005
    if c < 1.270:
        return 0.004
    if c < 1.282:
        return 0.003
    if c < 1.295:
        return 0.002
    return 0.001


def yuanxiao_simulate(current, kind, count):
    """连续吃 count 个元宵后的资质（收益随档位递减）。"""
    cur = int(current)
    for _ in range(max(0, int(count))):
        b = yuanxiao_bonus(cur, kind)
        if b <= 0:
            break
        cur += b
    return cur


def zhenjing_simulate(current, count):
    """连续吃 count 个炼兽真经后的成长（封顶 1.3）。"""
    cur = float(current)
    for _ in range(max(0, int(count))):
        if cur >= 1.3:
            break
        cur = min(1.3, round(cur + zhenjing_bonus(cur), 4))
    return cur


def equip_to_points(growth, speed_qual, damage=0, defense=0, hp=0, mp=0, speed=0):
    """把装备上的基础属性折合成等效属性点。"""
    growth = float(growth)
    speed_qual = float(speed_qual)
    return {
        "力量": damage / growth if growth > 0 else 0.0,
        "耐力": defense / (growth * 4 / 3) if growth > 0 else 0.0,
        "体质": hp / (growth * 6) if growth > 0 else 0.0,
        "法力": mp / (growth * 3) if growth > 0 else 0.0,
        "敏捷": speed / (speed_qual / 1000) if speed_qual > 0 else 0.0,
    }


def summon_stats(d):
    """根据配置计算召唤兽最终面板属性（模拟估算）。

    d 为 dict，字段：
    level, growth,
    z_gongji, z_fangyu, z_tili, z_fali, z_sudu,   # 五项资质
    t_liliang, t_naili, t_tizhi, t_fali, t_minjie, # 五项属性点
    nd_dmg, nd_def, nd_hp, nd_speed, nd_lingli, nd_fashang, nd_mdef, nd_def_red,  # 内丹
    eq_damage, eq_defense, eq_hp, eq_mp, eq_speed, eq_lingli,                     # 装备
    xumi, jingtai, xinxin, lingshan, zhutian                                        # 特殊技能
    """
    level = int(d["level"])
    growth = float(d["growth"])
    z_gongji, z_fangyu, z_tili, z_fali, z_sudu = (
        int(d["z_gongji"]), int(d["z_fangyu"]), int(d["z_tili"]),
        int(d["z_fali"]), int(d["z_sudu"]),
    )
    t_liliang, t_naili, t_tizhi, t_fali, t_minjie = (
        int(d["t_liliang"]), int(d["t_naili"]), int(d["t_tizhi"]),
        int(d["t_fali"]), int(d["t_minjie"]),
    )
    nd_dmg = int(d.get("nd_dmg", 0))
    nd_def = int(d.get("nd_def", 0))
    nd_hp = int(d.get("nd_hp", 0))
    nd_speed = int(d.get("nd_speed", 0))
    nd_lingli = int(d.get("nd_lingli", 0))
    nd_fashang = int(d.get("nd_fashang", 0))
    nd_mdef = int(d.get("nd_mdef", 0))
    nd_def_red = int(d.get("nd_def_red", 0))
    eq_damage = int(d.get("eq_damage", 0))
    eq_defense = int(d.get("eq_defense", 0))
    eq_hp = int(d.get("eq_hp", 0))
    eq_mp = int(d.get("eq_mp", 0))
    eq_speed = int(d.get("eq_speed", 0))
    eq_lingli = int(d.get("eq_lingli", 0))
    xumi = bool(d.get("xumi", False))
    jingtai = bool(d.get("jingtai", False))
    xinxin = bool(d.get("xinxin", False))
    lingshan = bool(d.get("lingshan", False))
    zhutian = bool(d.get("zhutian", False))

    # 攻击
    atk_a = trunc(trunc(level * z_gongji / 500) * trunc(700 + growth * 500) / 1000)
    atk_b = trunc(t_liliang * growth * 0.75)
    total_dmg_raw = atk_a + atk_b + nd_dmg + eq_damage
    attack = trunc(total_dmg_raw * 4 / 3)
    if zhutian:
        attack += trunc(t_liliang * growth * 0.2)

    # 防御
    defense = (
        trunc(trunc(level * z_fangyu / 500 * 7 / 8) * trunc(700 + growth * 500) / 1000)
        + trunc(t_naili * growth * 1.33) + eq_defense + nd_def - nd_def_red
    )
    if zhutian:
        defense -= trunc(t_liliang * 0.2)

    # 气血
    hp_base = trunc(level * z_tili / 1000) + trunc(t_tizhi * growth * 6) + nd_hp + eq_hp
    if jingtai:
        hp_base += trunc(t_tizhi * growth * 2)
    hp = trunc(hp_base * 1.4) if xinxin else hp_base

    # 魔法
    mp = trunc(level * z_fali / 500) + trunc(t_fali * growth * 3) + eq_mp

    # 速度
    speed = trunc(t_minjie * z_sudu / 1000) + nd_speed + eq_speed

    # 灵力 / 法伤 / 法防
    lingli = (
        trunc(level * (5000 + 3 * z_fali) / 10000)
        + trunc(t_tizhi * 0.3) + trunc(t_fali * 0.7)
        + trunc(t_liliang * 0.4) + trunc(t_naili * 0.2)
        + eq_lingli + nd_lingli
    )
    fashang = lingli + nd_fashang
    if xumi:
        fashang += trunc(t_fali * 0.4)
    fafang = lingli + nd_mdef
    if lingshan:
        fafang += trunc(t_fali * growth)

    return {
        "气血": hp,
        "魔法": mp,
        "攻击": attack,
        "防御": defense,
        "速度": speed,
        "灵力": lingli,
        "法伤": fashang,
        "法防": fafang,
    }
