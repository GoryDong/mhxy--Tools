"""经验计算页面：综合计算器（多条目组合）+ 官网数据对照表"""

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QComboBox, QGroupBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView,
)

from .data import ExpCalcData
from .calc import (
    ItemResult, person_exp, skill_cost_multi, qianyuan_cost, qianneng_cost,
    xiulian_cost, life_skill_cost,
)


def _fmt(n):
    """千分位格式化"""
    return f"{int(n):,}"


def _fmt_cn(n):
    """转为中文习惯单位（万/亿），保留 1 位小数"""
    n = int(n)
    if n >= 100000000:
        return f"{n / 100000000:.2f} 亿"
    if n >= 10000:
        return f"{n / 10000:.1f} 万"
    return f"{n}"


class _CalcItem(QWidget):
    """单条计算项目：类型 + 动态输入 + 小计 + 删除"""

    changed = Signal()
    remove_requested = Signal(QWidget)

    TYPES = [
        ("person", "人物升级"),
        ("skill", "师门技能"),
        ("qianyuan", "乾元丹"),
        ("qianneng", "潜能果"),
        ("xiulian", "人物修炼"),
        ("life", "帮派技能"),
    ]

    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.data = data
        self._build()

    def _build(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.cmb_type = QComboBox()
        for key, label in self.TYPES:
            self.cmb_type.addItem(label, key)
        self.cmb_type.setFixedWidth(110)
        self.cmb_type.currentIndexChanged.connect(self._on_type_changed)
        lay.addWidget(self.cmb_type)

        self.input_box = QWidget()
        self.input_lay = QHBoxLayout(self.input_box)
        self.input_lay.setContentsMargins(0, 0, 0, 0)
        self.input_lay.setSpacing(6)
        lay.addWidget(self.input_box, 1)

        self.lbl_sub = QLabel("—")
        self.lbl_sub.setMinimumWidth(150)
        self.lbl_sub.setStyleSheet("color:#ffcf4d;font-weight:600;")
        lay.addWidget(self.lbl_sub)

        self.btn_del = QPushButton("✕")
        self.btn_del.setFixedWidth(28)
        self.btn_del.setToolTip("删除此项")
        self.btn_del.clicked.connect(lambda: self.remove_requested.emit(self))
        lay.addWidget(self.btn_del)

        self._on_type_changed()

    # ---------- 动态输入区 ----------
    def _clear_inputs(self):
        while self.input_lay.count():
            item = self.input_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _arrow(self):
        a = QLabel("→")
        a.setAlignment(Qt.AlignmentFlag.AlignCenter)
        a.setFixedWidth(16)
        return a

    def _spin(self, lo, hi, val):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        s.setMinimumWidth(72)
        s.valueChanged.connect(lambda *_: self.changed.emit())
        return s

    def _lbl(self, text):
        l = QLabel(text)
        l.setStyleSheet("color:#8b90a0;")
        return l

    def _on_type_changed(self):
        key = self.cmb_type.currentData()
        self._clear_inputs()
        if key == "person":
            self.sp_a = self._spin(0, self.data.person_max, 40)
            self.sp_b = self._spin(0, self.data.person_max, 70)
            self.input_lay.addWidget(self._lbl("当前"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("级"))
        elif key == "skill":
            self.sp_a = self._spin(0, self.data.skill_max, 0)
            self.sp_b = self._spin(0, self.data.skill_max, 70)
            self.sp_n = self._spin(1, 99, 2)
            self.input_lay.addWidget(self._lbl("当前"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("级 · 数量"))
            self.input_lay.addWidget(self.sp_n)
        elif key == "qianyuan":
            self.sp_a = self._spin(0, self.data.qianyuan_max, 0)
            self.sp_b = self._spin(0, self.data.qianyuan_max, 1)
            self.input_lay.addWidget(self._lbl("已开"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("颗"))
        elif key == "qianneng":
            self.sp_a = self._spin(0, self.data.qianneng_max, 0)
            self.sp_b = self._spin(0, self.data.qianneng_max, 1)
            self.input_lay.addWidget(self._lbl("已吃"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("个"))
        elif key == "xiulian":
            self.cmb_sub = QComboBox()
            for k, name in self.data.xiulian_types():
                self.cmb_sub.addItem(name, k)
            self.cmb_sub.setFixedWidth(100)
            self.cmb_sub.currentIndexChanged.connect(self._on_xiulian_type_changed)
            self.sp_a = self._spin(0, 25, 0)
            self.sp_b = self._spin(0, 25, 25)
            self.input_lay.addWidget(self.cmb_sub)
            self.input_lay.addWidget(self._lbl("当前"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("级"))
            self._on_xiulian_type_changed()
        elif key == "life":
            self.cmb_sub = QComboBox()
            for sid, name in self.data.life_skill_items():
                self.cmb_sub.addItem(f"{name}({self.data.life_skills[sid]['max']})", sid)
            self.cmb_sub.setFixedWidth(130)
            self.cmb_sub.currentIndexChanged.connect(self._on_life_type_changed)
            self.sp_a = self._spin(0, 160, 0)
            self.sp_b = self._spin(0, 160, 0)
            self.input_lay.addWidget(self.cmb_sub)
            self.input_lay.addWidget(self._lbl("当前"))
            self.input_lay.addWidget(self.sp_a)
            self.input_lay.addWidget(self._arrow())
            self.input_lay.addWidget(self.sp_b)
            self.input_lay.addWidget(self._lbl("级"))
            self._on_life_type_changed()
        self.input_lay.addStretch(1)
        self.changed.emit()

    def _on_xiulian_type_changed(self):
        k = self.cmb_sub.currentData()
        mx = self.data.xiulian[str(k)]["max"]
        self.sp_a.setRange(0, mx)
        self.sp_b.setRange(0, mx)
        if self.sp_a.value() > mx:
            self.sp_a.setValue(0)
        if self.sp_b.value() > mx:
            self.sp_b.setValue(mx)

    def _on_life_type_changed(self):
        sid = self.cmb_sub.currentData()
        mx = self.data.life_skills[str(sid)]["max"]
        self.sp_a.setRange(0, mx)
        self.sp_b.setRange(0, mx)
        if self.sp_b.value() == 0:
            self.sp_b.setValue(mx)
        if self.sp_b.value() > mx:
            self.sp_b.setValue(mx)
        if self.sp_a.value() > mx:
            self.sp_a.setValue(0)

    # ---------- 计算 ----------
    def compute(self):
        key = self.cmb_type.currentData()
        if key == "person":
            e = person_exp(self.data, self.sp_a.value(), self.sp_b.value())
            if e <= 0:
                return None
            return ItemResult("person", "人物升级", exp=e,
                              note=f"{self.sp_a.value()}→{self.sp_b.value()}级")
        if key == "skill":
            e, m = skill_cost_multi(self.data, self.sp_a.value(), self.sp_b.value(),
                                    self.sp_n.value())
            if e <= 0 and m <= 0:
                return None
            return ItemResult("skill", "师门技能", exp=e, money=m,
                              note=f"{self.sp_n.value()}个 · {self.sp_a.value()}→{self.sp_b.value()}级")
        if key == "qianyuan":
            e, m = qianyuan_cost(self.data, self.sp_a.value(), self.sp_b.value())
            if e <= 0 and m <= 0:
                return None
            return ItemResult("qianyuan", "乾元丹", exp=e, money=m,
                              note=f"{self.sp_a.value()}→{self.sp_b.value()}颗")
        if key == "qianneng":
            e = qianneng_cost(self.data, self.sp_a.value(), self.sp_b.value())
            if e <= 0:
                return None
            return ItemResult("qianneng", "潜能果", exp=e,
                              note=f"{self.sp_a.value()}→{self.sp_b.value()}个")
        if key == "xiulian":
            k = self.cmb_sub.currentData()
            name = self.data.xiulian[str(k)]["name"]
            r = xiulian_cost(self.data, k, self.sp_a.value(), self.sp_b.value())
            if r["exp"] <= 0 and r["money"] <= 0:
                return None
            extra = f"帮贡需{r['need_bg']} · 资财{_fmt(r['zc'])}"
            return ItemResult("xiulian", "人物修炼", exp=r["exp"], money=r["money"],
                              note=f"{name} {self.sp_a.value()}→{self.sp_b.value()}级",
                              extra=extra)
        if key == "life":
            sid = self.cmb_sub.currentData()
            name = self.data.life_skills[str(sid)]["name"]
            r = life_skill_cost(self.data, sid, self.sp_a.value(), self.sp_b.value())
            if r["exp"] <= 0 and r["money"] <= 0:
                return None
            extra = f"帮贡需{r['req_bg']} · 消耗{r['bg']}"
            return ItemResult("life", "帮派技能", exp=r["exp"], money=r["money"],
                              note=f"{name} {self.sp_a.value()}→{self.sp_b.value()}级",
                              extra=extra)
        return None


class ExpCalcPage(QWidget):
    MAX_ITEMS = 9

    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self.data = ExpCalcData()
        self.items = []
        self._build_ui()
        self._add_item()
        self._recalc()

    # ---------- UI ----------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("经验计算 · 综合计算器")
        title.setObjectName("pageTitle")
        desc = QLabel(
            "整合官网「人物升级 / 师门技能 / 乾元丹 / 潜能果 / 人物修炼 / 帮派技能」数据，"
            "可添加多条项目一次算出总经验、总金钱。数据来源：梦幻西游官网工具箱（xyq.163.com/tools）。")
        desc.setObjectName("pageDesc")
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)

        # ===== 综合计算器 =====
        gb = QGroupBox("综合计算器")
        gl = QVBoxLayout(gb)
        gl.setContentsMargins(14, 18, 14, 12)
        gl.setSpacing(8)

        # 条目区：直接平铺，随条目数量自动撑高，不再使用滚动条
        container = QWidget()
        self._items_container = container
        self.items_lay = QVBoxLayout(container)
        self.items_lay.setContentsMargins(0, 0, 4, 0)
        self.items_lay.setSpacing(6)
        self.items_lay.addStretch(1)
        gl.addWidget(container)

        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("＋ 添加项目")
        self.btn_add.setObjectName("primaryBtn")
        self.btn_add.clicked.connect(self._add_item)
        btn_clear = QPushButton("清空")
        btn_clear.clicked.connect(self._clear_items)
        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(btn_clear)
        btn_row.addStretch(1)
        gl.addLayout(btn_row)

        self.lbl_total_exp = QLabel("总经验：—")
        self.lbl_total_money = QLabel("总金钱：—")
        for w in (self.lbl_total_exp, self.lbl_total_money):
            w.setStyleSheet("font-size:15px;font-weight:700;color:#ffcf4d;")
        sumrow = QHBoxLayout()
        sumrow.addWidget(self.lbl_total_exp)
        sumrow.addSpacing(24)
        sumrow.addWidget(self.lbl_total_money)
        sumrow.addStretch(1)
        gl.addLayout(sumrow)

        layout.addWidget(gb)

        # 明细表
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["项目", "明细", "经验", "金钱", "附加要求"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setMinimumHeight(110)
        layout.addWidget(self.table, 1)

        # 数据对照表
        tabs = QTabWidget()
        tabs.addTab(self._person_table(), "人物升级经验表")
        tabs.addTab(self._skill_table(), "师门技能表")
        tabs.addTab(self._qianyuan_table(), "乾元丹表")
        tabs.addTab(self._qianneng_table(), "潜能果表")
        tabs.addTab(self._xiulian_table(), "人物修炼表")
        tabs.addTab(self._life_table(), "帮派技能表")
        layout.addWidget(tabs, 2)

    # ---------- 条目管理 ----------
    def _add_item(self):
        if len(self.items) >= self.MAX_ITEMS:
            if self.status_cb:
                self.status_cb(f"综合计算器最多支持 {self.MAX_ITEMS} 个项目")
            return
        item = _CalcItem(self.data)
        item.changed.connect(self._recalc)
        item.remove_requested.connect(self._remove_item)
        self.items_lay.insertWidget(self.items_lay.count() - 1, item)
        self.items.append(item)
        self._recalc()

    def _remove_item(self, widget):
        if len(self.items) <= 1:
            return
        if widget in self.items:
            self.items.remove(widget)
        self.items_lay.removeWidget(widget)
        widget.deleteLater()
        self._recalc()

    def _clear_items(self):
        while len(self.items) > 1:
            self._remove_item(self.items[-1])
        first = self.items[0]
        first.cmb_type.setCurrentIndex(0)
        self._recalc()

    # ---------- 计算 ----------
    def _recalc(self):
        results = []
        for item in self.items:
            r = item.compute()
            if r:
                results.append(r)
            item.lbl_sub.setText(self._sub_text(r))

        total_exp = sum(i.exp for i in results)
        total_money = sum(i.money for i in results)
        self.lbl_total_exp.setText(f"总经验：{_fmt(total_exp)}（{_fmt_cn(total_exp)}）")
        self.lbl_total_money.setText(f"总金钱：{_fmt(total_money)}（{_fmt_cn(total_money)}）")

        self.table.setRowCount(len(results))
        for r, it in enumerate(results):
            self.table.setItem(r, 0, QTableWidgetItem(it.label))
            self.table.setItem(r, 1, QTableWidgetItem(it.note))
            self._num_item(r, 2, it.exp)
            self._num_item(r, 3, it.money)
            self.table.setItem(r, 4, QTableWidgetItem(it.extra))

        if self.status_cb:
            self.status_cb(
                f"综合计算：{len(results)} 项，总经验 {_fmt_cn(total_exp)}，总金钱 {_fmt_cn(total_money)}")

        # 布局尚未完成重算，延迟到事件循环后再测量，确保拿到最新最小宽度
        QTimer.singleShot(0, self._sync_scroll_width)

    def _sync_scroll_width(self):
        """按条目最小宽度动态设置容器最小宽，避免窗口过窄时压缩条目控件"""
        min_w = max((it.minimumSizeHint().width() for it in self.items), default=0)
        self._items_container.setMinimumWidth(min_w)

    @staticmethod
    def _sub_text(item):
        if not item:
            return "—"
        e = _fmt_cn(item.exp)
        if item.money:
            return f"{e} / {_fmt_cn(item.money)}"
        return e

    def _num_item(self, r, c, v):
        item = QTableWidgetItem(_fmt(v) if v else "0")
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(r, c, item)

    # ---------- 对照表 ----------
    def _mk_table(self, headers):
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return t

    def _person_table(self):
        t = self._mk_table(["等级", "升到下一级所需经验", "累计(0→该级)"])
        acc = 0
        rows = []
        for lv in range(0, self.data.person_max):
            v = self.data.person_exp[lv] or 0
            acc += v
            rows.append((lv, v, acc))
        self._fill(t, rows)
        return t

    def _skill_table(self):
        t = self._mk_table(["等级", "升到下一级经验", "升到下一级金钱"])
        rows = []
        for lv in range(0, self.data.skill_max):
            v = self.data.skill[lv] or {"exp": 0, "money": 0}
            rows.append((lv, v["exp"], v["money"]))
        self._fill(t, rows)
        return t

    def _qianyuan_table(self):
        t = self._mk_table(["第几颗", "所需经验", "所需金钱"])
        rows = [(i, self.data.qianyuan[i]["exp"], self.data.qianyuan[i]["money"])
                for i in range(1, self.data.qianyuan_max + 1)]
        self._fill(t, rows)
        return t

    def _qianneng_table(self):
        t = self._mk_table(["第几个", "所需经验", "累计经验"])
        acc = 0
        rows = []
        for i in range(1, self.data.qianneng_max + 1):
            v = self.data.qianneng[i]["exp"]
            acc += v
            rows.append((i, v, acc))
        self._fill(t, rows)
        return t

    def _xiulian_table(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        row = QHBoxLayout()
        row.addWidget(QLabel("修炼类型"))
        cmb = QComboBox()
        for k, name in self.data.xiulian_types():
            cmb.addItem(name, k)
        row.addWidget(cmb)
        row.addStretch(1)
        lay.addLayout(row)
        t = self._mk_table(["等级", "所需经验", "所需金钱", "角色等级要求", "帮贡要求", "消耗资财"])
        lay.addWidget(t)
        cmb.currentIndexChanged.connect(lambda: self._fill_xiulian(t, cmb.currentData()))
        self._fill_xiulian(t, cmb.currentData())
        return w

    def _fill_xiulian(self, t, k):
        info = self.data.xiulian[str(k)]
        rows = [(i, v["exp"], v["money"], v["min_role_grade"], v["need_bg"], v["zc"])
                for i, v in enumerate(info["levels"])]
        self._fill(t, rows)

    def _life_table(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        row = QHBoxLayout()
        row.addWidget(QLabel("帮派技能"))
        cmb = QComboBox()
        for sid, name in self.data.life_skill_items():
            cmb.addItem(f"{name}({self.data.life_skills[sid]['max']})", sid)
        row.addWidget(cmb)
        row.addStretch(1)
        lay.addLayout(row)
        t = self._mk_table(["等级", "所需经验", "所需金钱", "帮贡要求", "消耗帮贡"])
        lay.addWidget(t)
        cmb.currentIndexChanged.connect(lambda: self._fill_life(t, cmb.currentData()))
        self._fill_life(t, cmb.currentData())
        return w

    def _fill_life(self, t, sid):
        info = self.data.life_skills[str(sid)]
        rows = [(i, v["exp"], v["money"], v["req_bg"], v["bg"])
                for i, v in enumerate(info["levels"])]
        self._fill(t, rows)

    @staticmethod
    def _fill(table, rows):
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                if isinstance(v, (int, float)):
                    txt = _fmt(v)
                    item = QTableWidgetItem(txt)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                else:
                    item = QTableWidgetItem(str(v))
                table.setItem(r, c, item)
