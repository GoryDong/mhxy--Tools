"""召唤兽页面：对比（左右并排）+ 计算器（元宵/真经/装备折合/官网跳转）"""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QComboBox, QGroupBox, QFormLayout,
    QCheckBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QScrollArea, QFrame,
)

from .calc import summon_stats, equip_to_points, yuanxiao_simulate, zhenjing_simulate


def _fmt(n):
    if isinstance(n, float):
        return f"{n:,.1f}"
    return f"{int(n):,}"


class _SummonPanel(QGroupBox):
    """单只召唤兽的配置面板。"""

    SKILLS = [
        ("xumi", "须弥"),
        ("jingtai", "净台"),
        ("xinxin", "欣欣向荣"),
        ("lingshan", "灵山"),
        ("zhutian", "诸天"),
    ]

    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.spins = {}
        self._build()

    def _spin(self, key, lo, hi, val, suffix=""):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        if suffix:
            s.setSuffix(suffix)
        s.setMinimumWidth(90)
        self.spins[key] = s
        return s

    def _dspin(self, key, lo, hi, val, step=0.001, decimals=3):
        s = QDoubleSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        s.setSingleStep(step)
        s.setDecimals(decimals)
        s.setMinimumWidth(90)
        self.spins[key] = s
        return s

    def _build(self):
        form = QFormLayout(self)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)

        form.addRow("等级", self._spin("level", 0, 180, 100, " 级"))
        form.addRow("成长", self._dspin("growth", 0.5, 1.5, 1.2))

        form.addRow("攻击资质", self._spin("z_gongji", 0, 2000, 1400))
        form.addRow("防御资质", self._spin("z_fangyu", 0, 2000, 1300))
        form.addRow("体力资质", self._spin("z_tili", 0, 6000, 4000))
        form.addRow("法力资质", self._spin("z_fali", 0, 4000, 2000))
        form.addRow("速度资质", self._spin("z_sudu", 0, 2000, 1200))

        form.addRow("力量", self._spin("t_liliang", 0, 3000, 500, " 点"))
        form.addRow("耐力", self._spin("t_naili", 0, 3000, 100, " 点"))
        form.addRow("体质", self._spin("t_tizhi", 0, 3000, 100, " 点"))
        form.addRow("法力", self._spin("t_fali", 0, 3000, 100, " 点"))
        form.addRow("敏捷", self._spin("t_minjie", 0, 3000, 100, " 点"))

        # 特殊技能
        self.skills = {}
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        for key, label in self.SKILLS:
            cb = QCheckBox(label)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            self.skills[key] = cb
            h.addWidget(cb)
        h.addStretch(1)
        form.addRow("特殊技能", row)

        form.addRow("装备·伤害", self._spin("eq_damage", 0, 9999, 0))
        form.addRow("装备·防御", self._spin("eq_defense", 0, 9999, 0))
        form.addRow("装备·气血", self._spin("eq_hp", 0, 9999, 0))
        form.addRow("装备·魔法", self._spin("eq_mp", 0, 9999, 0))
        form.addRow("装备·速度", self._spin("eq_speed", 0, 9999, 0))
        form.addRow("装备·灵力", self._spin("eq_lingli", 0, 9999, 0))

        form.addRow("内丹·伤害", self._spin("nd_dmg", 0, 9999, 0))
        form.addRow("内丹·防御", self._spin("nd_def", 0, 9999, 0))
        form.addRow("内丹·气血", self._spin("nd_hp", 0, 9999, 0))
        form.addRow("内丹·速度", self._spin("nd_speed", 0, 9999, 0))
        form.addRow("内丹·灵力", self._spin("nd_lingli", 0, 9999, 0))
        form.addRow("内丹·法伤", self._spin("nd_fashang", 0, 9999, 0))
        form.addRow("内丹·法防", self._spin("nd_mdef", 0, 9999, 0))
        form.addRow("内丹·减防", self._spin("nd_def_red", 0, 9999, 0))

    def collect(self):
        d = {k: v.value() for k, v in self.spins.items()}
        for key, cb in self.skills.items():
            d[key] = cb.isChecked()
        return d


class SummonPage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self._build_ui()

    # ---------- 通用 ----------
    def _label(self, text, color="#c8ccd6", bold=False):
        l = QLabel(text)
        style = f"color:{color};"
        if bold:
            style += "font-weight:600;"
        l.setStyleSheet(style)
        l.setWordWrap(True)
        return l

    def _mk_table(self, headers):
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t.setAlternatingRowColors(True)
        return t

    def _scroll(self, w):
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.Shape.NoFrame)
        sa.setWidget(w)
        return sa

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("召唤兽 · 模拟对比")
        title.setObjectName("pageTitle")
        desc = QLabel(
            "按社区公开公式模拟召唤兽最终属性（估算值，非官方数据）。"
            "左侧/右侧各填一只，即可并排对比；计算器支持元宵、真经、装备属性折合。"
        )
        desc.setObjectName("pageDesc")
        layout.addWidget(title)
        layout.addWidget(desc)

        tabs = QTabWidget()
        tabs.addTab(self._scroll(self._build_compare_tab()), "属性对比")
        tabs.addTab(self._scroll(self._build_calc_tab()), "计算器")
        layout.addWidget(tabs, 1)

    # ---------- Tab1：对比 ----------
    def _build_compare_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        panels = QWidget()
        ph = QHBoxLayout(panels)
        ph.setContentsMargins(0, 0, 0, 0)
        ph.setSpacing(12)
        self.panel_a = _SummonPanel("召唤兽 A")
        self.panel_b = _SummonPanel("召唤兽 B")
        ph.addWidget(self.panel_a, 1)
        ph.addWidget(self.panel_b, 1)
        lay.addWidget(panels)

        row = QHBoxLayout()
        btn = QPushButton("计算并对比")
        btn.setObjectName("primaryBtn")
        btn.clicked.connect(self._do_compare)
        row.addWidget(btn)
        self.lbl_pts = self._label("装备等效属性点：—", color="#8b90a0")
        row.addWidget(self.lbl_pts, 1)
        lay.addLayout(row)

        self.cmp_table = self._mk_table(["属性", "召唤兽 A", "召唤兽 B", "差值 (B−A)"])
        lay.addWidget(self.cmp_table, 1)
        return w

    def _do_compare(self):
        a = summon_stats(self.panel_a.collect())
        b = summon_stats(self.panel_b.collect())
        keys = list(a.keys())
        self.cmp_table.setRowCount(len(keys))
        for r, k in enumerate(keys):
            va, vb = a[k], b[k]
            diff = vb - va
            self.cmp_table.setItem(r, 0, QTableWidgetItem(k))
            for c, v in ((1, va), (2, vb)):
                it = QTableWidgetItem(_fmt(v))
                it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.cmp_table.setItem(r, c, it)
            d_it = QTableWidgetItem(f"{diff:+,}")
            d_it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            d_it.setForeground(Qt.GlobalColor.green if diff > 0 else (Qt.GlobalColor.red if diff < 0 else Qt.GlobalColor.gray))
            self.cmp_table.setItem(r, 3, d_it)

        pa = self.panel_a.collect()
        pb = self.panel_b.collect()
        pta = equip_to_points(pa["growth"], pa["z_sudu"], pa["eq_damage"], pa["eq_defense"],
                              pa["eq_hp"], pa["eq_mp"], pa["eq_speed"])
        ptb = equip_to_points(pb["growth"], pb["z_sudu"], pb["eq_damage"], pb["eq_defense"],
                              pb["eq_hp"], pb["eq_mp"], pb["eq_speed"])
        self.lbl_pts.setText(
            "装备等效属性点  A：" + "、".join(f"{k}{v:.1f}" for k, v in pta.items())
            + "　|　B：" + "、".join(f"{k}{v:.1f}" for k, v in ptb.items())
        )
        if self.status_cb:
            self.status_cb("召唤兽对比已更新")

    # ---------- Tab2：计算器 ----------
    def _build_calc_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        # 元宵资质模拟
        gb1 = QGroupBox("元宵资质模拟")
        f1 = QFormLayout(gb1)
        self.cmb_yx = QComboBox()
        self.cmb_yx.addItems(["攻击资质", "防御资质", "速度资质", "体力资质"])
        self.sp_yx_cur = QSpinBox(); self.sp_yx_cur.setRange(0, 6000); self.sp_yx_cur.setValue(1400)
        self.sp_yx_n = QSpinBox(); self.sp_yx_n.setRange(0, 100); self.sp_yx_n.setValue(5); self.sp_yx_n.setSuffix(" 个")
        btn_yx = QPushButton("计算"); btn_yx.setObjectName("primaryBtn"); btn_yx.clicked.connect(self._calc_yuanxiao)
        self.lbl_yx = QLabel("—")
        f1.addRow("资质类型", self.cmb_yx)
        f1.addRow("当前资质", self.sp_yx_cur)
        f1.addRow("吃元宵个数", self.sp_yx_n)
        f1.addRow(btn_yx, self.lbl_yx)
        lay.addWidget(gb1)

        # 真经成长模拟
        gb2 = QGroupBox("炼兽真经成长模拟")
        f2 = QFormLayout(gb2)
        self.sp_zj_cur = QDoubleSpinBox(); self.sp_zj_cur.setRange(1.0, 1.3); self.sp_zj_cur.setValue(1.2)
        self.sp_zj_cur.setSingleStep(0.001); self.sp_zj_cur.setDecimals(3)
        self.sp_zj_n = QSpinBox(); self.sp_zj_n.setRange(0, 100); self.sp_zj_n.setValue(5); self.sp_zj_n.setSuffix(" 本")
        btn_zj = QPushButton("计算"); btn_zj.setObjectName("primaryBtn"); btn_zj.clicked.connect(self._calc_zhenjing)
        self.lbl_zj = QLabel("—")
        f2.addRow("当前成长", self.sp_zj_cur)
        f2.addRow("吃真经本数", self.sp_zj_n)
        f2.addRow(btn_zj, self.lbl_zj)
        lay.addWidget(gb2)

        # 装备属性折合
        gb3 = QGroupBox("装备属性折合属性点")
        f3 = QFormLayout(gb3)
        self.sp_eq_growth = QDoubleSpinBox(); self.sp_eq_growth.setRange(0.5, 1.5); self.sp_eq_growth.setValue(1.2)
        self.sp_eq_growth.setSingleStep(0.001); self.sp_eq_growth.setDecimals(3)
        self.sp_eq_speed = QSpinBox(); self.sp_eq_speed.setRange(0, 2000); self.sp_eq_speed.setValue(1200)
        self.sp_eq_dmg = QSpinBox(); self.sp_eq_dmg.setRange(0, 9999); self.sp_eq_dmg.setValue(0)
        self.sp_eq_def = QSpinBox(); self.sp_eq_def.setRange(0, 9999); self.sp_eq_def.setValue(0)
        self.sp_eq_hp = QSpinBox(); self.sp_eq_hp.setRange(0, 9999); self.sp_eq_hp.setValue(0)
        self.sp_eq_mp = QSpinBox(); self.sp_eq_mp.setRange(0, 9999); self.sp_eq_mp.setValue(0)
        self.sp_eq_spd = QSpinBox(); self.sp_eq_spd.setRange(0, 9999); self.sp_eq_spd.setValue(0)
        btn_eq = QPushButton("折合"); btn_eq.setObjectName("primaryBtn"); btn_eq.clicked.connect(self._calc_equip)
        self.lbl_eq = QLabel("—")
        f3.addRow("成长", self.sp_eq_growth)
        f3.addRow("速度资质", self.sp_eq_speed)
        f3.addRow("装备·伤害", self.sp_eq_dmg)
        f3.addRow("装备·防御", self.sp_eq_def)
        f3.addRow("装备·气血", self.sp_eq_hp)
        f3.addRow("装备·魔法", self.sp_eq_mp)
        f3.addRow("装备·速度", self.sp_eq_spd)
        f3.addRow(btn_eq, self.lbl_eq)
        lay.addWidget(gb3)

        # 升级经验：跳转官网，不搬运数据
        gb4 = QGroupBox("召唤兽升级经验")
        v4 = QVBoxLayout(gb4)
        v4.addWidget(self._label(
            "为避免搬运官网数据，本工具不内置召唤兽升级经验表。"
            "可在下方跳转官网工具箱，自行输入等级区间查询。", color="#8b90a0"))
        btn_link = QPushButton("前往官网工具箱查询")
        btn_link.clicked.connect(self._open_official)
        v4.addWidget(btn_link)
        lay.addWidget(gb4)

        lay.addStretch(1)
        return w

    def _calc_yuanxiao(self):
        idx = self.cmb_yx.currentIndex()
        kind = "tili" if idx == 3 else "attack"
        cur = self.sp_yx_cur.value()
        n = self.sp_yx_n.value()
        final = yuanxiao_simulate(cur, kind, n)
        self.lbl_yx.setText(
            f"{cur} → <b style='color:#ffcf4d'>{final}</b>（共提升 {final - cur}）"
        )

    def _calc_zhenjing(self):
        cur = self.sp_zj_cur.value()
        n = self.sp_zj_n.value()
        final = zhenjing_simulate(cur, n)
        self.lbl_zj.setText(
            f"{cur:.3f} → <b style='color:#ffcf4d'>{final:.3f}</b>（共提升 {final - cur:+.3f}）"
        )

    def _calc_equip(self):
        pts = equip_to_points(
            self.sp_eq_growth.value(), self.sp_eq_speed.value(),
            self.sp_eq_dmg.value(), self.sp_eq_def.value(),
            self.sp_eq_hp.value(), self.sp_eq_mp.value(), self.sp_eq_spd.value(),
        )
        self.lbl_eq.setText("　".join(f"{k} <b style='color:#ffcf4d'>{v:.1f}</b>" for k, v in pts.items()))

    def _open_official(self):
        QDesktopServices.openUrl(QUrl("https://xyq.163.com/tools/"))
