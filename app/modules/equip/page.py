"""装备页面：装备对比 + 打造 vs 买成品 成本比较"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QLineEdit, QGroupBox, QFormLayout,
    QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QScrollArea, QFrame,
)

from .calc import compare, total_score, forge_total, EQUIP_FIELDS


def _fmt(v):
    if isinstance(v, float):
        return f"{v:,.1f}"
    return f"{int(v):,}"


class _EquipPanel(QGroupBox):
    """单件装备面板。"""

    NUM_FIELDS = [
        ("level", "等级", 0, 160, 0),
        ("damage", "伤害", 0, 9999, 0),
        ("hit", "命中", 0, 9999, 0),
        ("defense", "防御", 0, 9999, 0),
        ("hp", "气血", 0, 9999, 0),
        ("mp", "魔法", 0, 9999, 0),
        ("str", "力量", -999, 999, 0),
        ("end", "耐力", -999, 999, 0),
        ("con", "体质", -999, 999, 0),
        ("mag", "法力", -999, 999, 0),
        ("agi", "敏捷", -999, 999, 0),
    ]

    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.spins = {}
        self._build()

    def _build(self):
        form = QFormLayout(self)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)

        for key, label, lo, hi, val in self.NUM_FIELDS:
            s = QSpinBox()
            s.setRange(lo, hi)
            s.setValue(val)
            s.setMinimumWidth(90)
            self.spins[key] = s
            form.addRow(label, s)

        self.sp_price = QDoubleSpinBox()
        self.sp_price.setRange(0, 999999)
        self.sp_price.setValue(0)
        self.sp_price.setDecimals(1)
        self.sp_price.setSuffix(" 万")
        self.sp_price.setMinimumWidth(90)
        form.addRow("参考价", self.sp_price)

        self.ed_skill = QLineEdit()
        self.ed_skill.setPlaceholderText("如：破血狂攻、弱点")
        self.ed_skill.setMinimumWidth(90)
        form.addRow("特技", self.ed_skill)

        self.ed_set = QLineEdit()
        self.ed_set.setPlaceholderText("如：逆鳞套、变身套")
        self.ed_set.setMinimumWidth(90)
        form.addRow("套装", self.ed_set)

    def collect(self):
        d = {k: v.value() for k, v in self.spins.items()}
        d["price"] = self.sp_price.value()
        d["skill"] = self.ed_skill.text().strip()
        d["set"] = self.ed_set.text().strip()
        return d


class EquipPage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self._build_ui()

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

    def _label(self, text, color="#c8ccd6", bold=False):
        l = QLabel(text)
        style = f"color:{color};"
        if bold:
            style += "font-weight:600;"
        l.setStyleSheet(style)
        l.setWordWrap(True)
        return l

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel("装备 · 对比与打造")
        title.setObjectName("pageTitle")
        desc = QLabel("左右各填一件装备进行属性对比；或用下方成本计算器，比较“买成品”与“自己打造”哪个更划算。")
        desc.setObjectName("pageDesc")
        layout.addWidget(title)
        layout.addWidget(desc)

        tabs = QTabWidget()
        tabs.addTab(self._scroll(self._build_compare_tab()), "装备对比")
        tabs.addTab(self._scroll(self._build_forge_tab()), "打造 vs 买成品")
        layout.addWidget(tabs, 1)

    # ---------- 装备对比 ----------
    def _build_compare_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        panels = QWidget()
        ph = QHBoxLayout(panels)
        ph.setContentsMargins(0, 0, 0, 0)
        ph.setSpacing(12)
        self.panel_a = _EquipPanel("装备 A")
        self.panel_b = _EquipPanel("装备 B")
        ph.addWidget(self.panel_a, 1)
        ph.addWidget(self.panel_b, 1)
        lay.addWidget(panels)

        row = QHBoxLayout()
        btn = QPushButton("对比")
        btn.setObjectName("primaryBtn")
        btn.clicked.connect(self._do_compare)
        row.addWidget(btn)
        self.lbl_score = self._label("总属性分 / 性价比：—", color="#8b90a0")
        row.addWidget(self.lbl_score, 1)
        lay.addLayout(row)

        self.table = self._mk_table(["属性", "装备 A", "装备 B", "差值 (B−A)", "更优"])
        lay.addWidget(self.table, 1)
        return w

    def _do_compare(self):
        a = self.panel_a.collect()
        b = self.panel_b.collect()
        rows = compare(a, b)
        self.table.setRowCount(len(rows))
        for r, (label, va, vb, diff) in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem(label))
            for c, v in ((1, va), (2, vb)):
                it = QTableWidgetItem(_fmt(v))
                it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, it)
            d_it = QTableWidgetItem(f"{diff:+,}")
            d_it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            d_it.setForeground(Qt.GlobalColor.green if diff > 0 else (Qt.GlobalColor.red if diff < 0 else Qt.GlobalColor.gray))
            self.table.setItem(r, 3, d_it)
            # 更优：价格越低越好，其余越高越好
            if diff == 0:
                win = "—"
            elif label == "参考价(万)":
                win = "A" if diff < 0 else "B"
            else:
                win = "B" if diff > 0 else "A"
            self.table.setItem(r, 4, QTableWidgetItem(win))

        sa, sb = total_score(a), total_score(b)
        pa, pb = float(a["price"] or 0), float(b["price"] or 0)
        cpa = sa / pa if pa > 0 else 0
        cpb = sb / pb if pb > 0 else 0
        self.lbl_score.setText(
            f"总属性分 A={sa:,.0f}，B={sb:,.0f}　|　"
            f"性价比(分/万) A={cpa:.1f}，B={cpb:.1f}"
        )
        if self.status_cb:
            self.status_cb("装备对比已更新")

    # ---------- 打造 vs 买成品 ----------
    def _build_forge_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        gb = QGroupBox("买成品 vs 自己打造")
        form = QFormLayout(gb)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)

        def dspin(lo, hi, val, suffix=" 万"):
            s = QDoubleSpinBox()
            s.setRange(lo, hi)
            s.setValue(val)
            s.setDecimals(1)
            s.setSuffix(suffix)
            s.setMinimumWidth(110)
            return s

        self.sp_done_price = dspin(0, 999999, 1000, " 万")
        self.sp_book = dspin(0, 999999, 200)
        self.sp_iron = dspin(0, 999999, 150)
        self.sp_stone_price = dspin(0, 999999, 10)
        self.sp_stone_count = QSpinBox(); self.sp_stone_count.setRange(0, 999); self.sp_stone_count.setValue(0); self.sp_stone_count.setSuffix(" 个"); self.sp_stone_count.setMinimumWidth(110)
        self.sp_identify = dspin(0, 999999, 0)
        self.sp_craft_fee = dspin(0, 999999, 0)
        self.sp_other = dspin(0, 999999, 0)

        form.addRow("成品市场价", self.sp_done_price)
        form.addRow("制造指南书", self.sp_book)
        form.addRow("百炼精铁", self.sp_iron)
        form.addRow("强化石单价", self.sp_stone_price)
        form.addRow("强化石数量", self.sp_stone_count)
        form.addRow("鉴定符", self.sp_identify)
        form.addRow("打造费用", self.sp_craft_fee)
        form.addRow("其他材料", self.sp_other)

        btn = QPushButton("计算")
        btn.setObjectName("primaryBtn")
        btn.clicked.connect(self._do_forge)
        self.lbl_forge = QLabel("—")
        form.addRow(btn, self.lbl_forge)
        lay.addWidget(gb)

        lay.addWidget(self._label(
            "说明：此处只比较“材料+手续”的直接成本，不含打造成功/属性好坏等运气因素，"
            "也未计入体力消耗与时间成本。请结合区服行情自行判断。", color="#8b90a0"))
        lay.addStretch(1)
        return w

    def _do_forge(self):
        done = self.sp_done_price.value()
        cost = forge_total({
            "book": self.sp_book.value(),
            "iron": self.sp_iron.value(),
            "stone_price": self.sp_stone_price.value(),
            "stone_count": self.sp_stone_count.value(),
            "identify": self.sp_identify.value(),
            "craft_fee": self.sp_craft_fee.value(),
            "other": self.sp_other.value(),
        })
        diff = done - cost
        if diff > 0:
            advise = f"自己打造更省，约省 <b style='color:#7bd88f'>{diff:,.1f} 万</b>"
        elif diff < 0:
            advise = f"买成品更划算，自己打造要多花 <b style='color:#ff7b6b'>{-diff:,.1f} 万</b>"
        else:
            advise = "两者成本相当"
        self.lbl_forge.setText(
            f"打造成本合计 <b>{cost:,.1f}</b> 万，成品价 <b>{done:,.1f}</b> 万 → {advise}"
        )
