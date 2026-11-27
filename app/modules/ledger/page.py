# -*- coding: utf-8 -*-
"""收益记账页面：本次收益 + 历史 + 统计 + 服务器设置。"""

from PySide6.QtCore import Qt, QDate, QStringListModel
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QDoubleSpinBox, QSpinBox, QTableWidget, QTableWidgetItem, QGroupBox,
    QMessageBox, QHeaderView, QTabWidget, QComboBox, QDateEdit,
    QAbstractItemView, QTextBrowser, QGridLayout, QFormLayout,
    QScrollArea, QFrame, QCompleter,
)

from .store import LedgerStore, ItemPriceStore
from .models import (
    LedgerItem, CustomEntry, LedgerRecord, ServerSettings, summarize, uid, now_iso,
)


def _fmt_int(v):
    return f"{int(v):,}"


def _fmt_coin(v, signed=False):
    text = f"{int(v):+,}" if signed else f"{int(v):,}"
    wan = abs(int(v)) >= 10000
    if wan:
        return f"{text}（{v/10000:,.2f} 万）"
    return text


def _fmt_rmb(v):
    return f"{v:+,.2f} 元"


class LedgerPage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self.store = LedgerStore()
        self.price_store = ItemPriceStore()
        self.default_tags = ["五开", "抓鬼", "副本", "神器", "周末活动", "封妖", "门派闯关"]
        self.all_tags = set(self.default_tags)
        for r in self.store.records:
            self.all_tags.update(r.tags)
        self._build_ui()
        self._load_settings_ui()
        self._refresh_item_prices()
        self._refresh_tags()
        self._refresh_records()
        self._refresh_stats()
        self._update_summary()

    # ---------- UI ----------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel("收益记账")
        title.setObjectName("pageTitle")
        desc = QLabel("吸收 xyq-profit-ledger 的记账思路：记录本次产出物品、点卡成本与其他收支，自动换算游戏币与人民币净收益，并做历史统计。数据保存在本地。")
        desc.setObjectName("pageDesc")
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)

        tabs = QTabWidget()
        tabs.addTab(self._build_record_tab(), "本次收益")
        tabs.addTab(self._build_history_tab(), "历史记录")
        tabs.addTab(self._build_price_tab(), "物品价格")
        tabs.addTab(self._build_stats_tab(), "统计")
        tabs.addTab(self._build_settings_tab(), "设置")
        layout.addWidget(tabs, 1)

    def _build_record_tab(self):
        w = QWidget()
        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        scroll.viewport().setStyleSheet("background: transparent;")

        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        # 基本信息
        gb = QGroupBox("基本信息")
        form = QGridLayout(gb)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(10)
        form.setColumnStretch(0, 0)
        form.setColumnStretch(1, 3)
        form.setColumnStretch(2, 0)
        form.setColumnStretch(3, 2)

        self.ed_title = QLineEdit()
        self.ed_title.setPlaceholderText("如 晚上四小时抓鬼")
        self.ed_title.setMinimumWidth(200)
        form.addWidget(QLabel("记录名称"), 0, 0)
        form.addWidget(self.ed_title, 0, 1)

        form.addWidget(QLabel("日期"), 0, 2)
        self.date_edit = QDateEdit()
        self.date_edit.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setMinimumWidth(140)
        form.addWidget(self.date_edit, 0, 3)

        form.addWidget(QLabel("在线时长"), 1, 0)
        self.sp_hours = QDoubleSpinBox()
        self.sp_hours.setRange(0, 240)
        self.sp_hours.setDecimals(1)
        self.sp_hours.setValue(4.0)
        self.sp_hours.setSuffix(" 小时")
        self.sp_hours.setMinimumWidth(120)
        form.addWidget(self.sp_hours, 1, 1)

        form.addWidget(QLabel("角色数量"), 1, 2)
        self.sp_chars = QSpinBox()
        self.sp_chars.setRange(1, 10)
        self.sp_chars.setValue(5)
        self.sp_chars.setMinimumWidth(90)
        form.addWidget(self.sp_chars, 1, 3)

        form.addWidget(QLabel("活动标签"), 2, 0)
        self.cmb_tag = QComboBox()
        self.cmb_tag.setEditable(True)
        self.cmb_tag.setMinimumWidth(180)
        form.addWidget(self.cmb_tag, 2, 1, 1, 2)
        self.btn_add_tag = QPushButton("加入标签")
        self.btn_add_tag.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_add_tag.clicked.connect(self._add_tag)
        form.addWidget(self.btn_add_tag, 2, 3)
        lay.addWidget(gb)

        # 物品产出
        gb2 = QGroupBox("物品产出（数量按团队本次总产出填写；选择已存物品会自动填单价）")
        grid2 = QGridLayout(gb2)
        grid2.setHorizontalSpacing(8)
        grid2.setVerticalSpacing(8)
        grid2.setColumnStretch(0, 0)
        grid2.setColumnStretch(1, 1)
        grid2.setColumnStretch(2, 0)
        grid2.setColumnStretch(3, 0)
        grid2.setColumnStretch(4, 0)
        grid2.setColumnStretch(5, 0)

        grid2.addWidget(QLabel("物品名"), 0, 0)
        self.ed_item = QComboBox()
        self.ed_item.setEditable(True)
        self.ed_item.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.ed_item.setMinimumWidth(240)
        self.ed_item.lineEdit().setPlaceholderText("物品名，如 超级金柳露")
        self.item_completer = QCompleter(self)
        self.item_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.item_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.item_completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.ed_item.setCompleter(self.item_completer)
        self.ed_item.currentTextChanged.connect(self._auto_fill_price)
        self.ed_item.lineEdit().editingFinished.connect(self._fill_price_from_current)
        grid2.addWidget(self.ed_item, 0, 1, 1, 5)

        grid2.addWidget(QLabel("数量"), 1, 0)
        self.sp_qty = QSpinBox()
        self.sp_qty.setRange(0, 999999)
        self.sp_qty.setMinimumWidth(100)
        self.sp_qty.setMaximumWidth(140)
        grid2.addWidget(self.sp_qty, 1, 1)

        grid2.addWidget(QLabel("单价"), 1, 2)
        self.sp_price = QSpinBox()
        self.sp_price.setRange(0, 2000000000)
        self.sp_price.setSingleStep(10000)
        self.sp_price.setGroupSeparatorShown(True)
        self.sp_price.setMinimumWidth(130)
        self.sp_price.setMaximumWidth(190)
        grid2.addWidget(self.sp_price, 1, 3)

        self.btn_add_item = QPushButton("添加产物")
        self.btn_add_item.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_add_item.setObjectName("primaryBtn")
        self.btn_add_item.clicked.connect(self._add_item)
        grid2.addWidget(self.btn_add_item, 1, 4)

        self.btn_save_price = QPushButton("存价格")
        self.btn_save_price.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_save_price.clicked.connect(self._save_item_price)
        grid2.addWidget(self.btn_save_price, 1, 5)
        lay.addWidget(gb2)

        self.tbl_items = QTableWidget(0, 4)
        self.tbl_items.setHorizontalHeaderLabels(["物品", "数量", "单价", "小计"])
        hi = self.tbl_items.horizontalHeader()
        hi.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c in (1, 2, 3):
            hi.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_items.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_items.setAlternatingRowColors(True)
        self.tbl_items.setMinimumHeight(150)
        self.tbl_items.setMaximumHeight(300)
        lay.addWidget(self.tbl_items)
        btn_del_item = QPushButton("删除选中产物")
        btn_del_item.clicked.connect(lambda: self._del_selected(self.tbl_items))
        lay.addWidget(btn_del_item, 0, Qt.AlignmentFlag.AlignRight)

        # 其他收支
        gb3 = QGroupBox("其他收支（团队总额：收入正、支出负）")
        row2 = QHBoxLayout(gb3)
        row2.setSpacing(8)
        self.ed_custom_name = QLineEdit()
        self.ed_custom_name.setPlaceholderText("名称，如 现金 / 打符 / 珍珠")
        self.ed_custom_name.setMinimumWidth(220)
        row2.addWidget(self.ed_custom_name, 1)
        row2.addWidget(QLabel("金额"))
        self.sp_custom = QSpinBox()
        self.sp_custom.setRange(-2000000000, 2000000000)
        self.sp_custom.setSingleStep(10000)
        self.sp_custom.setGroupSeparatorShown(True)
        self.sp_custom.setMinimumWidth(130)
        self.sp_custom.setMaximumWidth(180)
        row2.addWidget(self.sp_custom)
        self.btn_add_custom = QPushButton("添加收支")
        self.btn_add_custom.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_add_custom.setObjectName("primaryBtn")
        self.btn_add_custom.clicked.connect(self._add_custom)
        row2.addWidget(self.btn_add_custom)
        lay.addWidget(gb3)

        self.tbl_custom = QTableWidget(0, 3)
        self.tbl_custom.setHorizontalHeaderLabels(["类型", "名称", "金额"])
        hc = self.tbl_custom.horizontalHeader()
        hc.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hc.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hc.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_custom.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_custom.setAlternatingRowColors(True)
        self.tbl_custom.setMinimumHeight(130)
        self.tbl_custom.setMaximumHeight(260)
        lay.addWidget(self.tbl_custom)
        btn_del_custom = QPushButton("删除选中收支")
        btn_del_custom.setStyleSheet("color: #ffcf4d; background: #22242b;")
        btn_del_custom.clicked.connect(lambda: self._del_selected(self.tbl_custom))
        lay.addWidget(btn_del_custom, 0, Qt.AlignmentFlag.AlignRight)

        # 汇总
        self.lbl_summary = QLabel("")
        self.lbl_summary.setStyleSheet("font-size:15px;color:#e6e8ee;")
        self.lbl_summary.setWordWrap(True)
        lay.addWidget(self.lbl_summary)

        row3 = QHBoxLayout()
        self.btn_save = QPushButton("保存本次记录")
        self.btn_save.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_save.setObjectName("primaryBtn")
        self.btn_save.clicked.connect(self._save_record)
        row3.addWidget(self.btn_save)
        self.btn_clear = QPushButton("清空本次")
        self.btn_clear.setStyleSheet("color: #ffcf4d; background: #22242b;")
        self.btn_clear.clicked.connect(self._clear_session)
        row3.addWidget(self.btn_clear)
        row3.addStretch(1)
        lay.addLayout(row3)

        scroll.setWidget(body)
        outer.addWidget(scroll)
        return w

    def _build_history_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)
        row = QHBoxLayout()
        self.ed_filter = QLineEdit()
        self.ed_filter.setPlaceholderText("搜索：标题 / 物品 / 标签")
        self.ed_filter.textChanged.connect(self._refresh_records)
        row.addWidget(self.ed_filter, 1)
        row.addWidget(QLabel("标签"))
        self.cmb_filter_tag = QComboBox()
        self.cmb_filter_tag.addItem("全部标签", "")
        self.cmb_filter_tag.currentIndexChanged.connect(self._refresh_records)
        row.addWidget(self.cmb_filter_tag)
        lay.addLayout(row)

        self.tbl_history = QTableWidget(0, 7)
        self.tbl_history.setHorizontalHeaderLabels(
            ["日期", "标题", "标签", "时长", "角色", "游戏币净收益", "人民币"])
        hh = self.tbl_history.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for c in (3, 4, 5, 6):
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_history.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_history.setAlternatingRowColors(True)
        self.tbl_history.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_history.itemSelectionChanged.connect(self._show_record_detail)
        lay.addWidget(self.tbl_history, 1)

        row2 = QHBoxLayout()
        self.btn_del_record = QPushButton("删除选中记录")
        self.btn_del_record.clicked.connect(self._delete_record)
        row2.addWidget(self.btn_del_record)
        row2.addStretch(1)
        lay.addLayout(row2)

        self.detail = QTextBrowser()
        self.detail.setMaximumHeight(180)
        lay.addWidget(self.detail)
        return w

    def _build_price_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)
        tip = QLabel("维护物品单价表：在「本次收益」选择已存物品名时，会自动回填单价；也可在此处直接新增、编辑或删除。")
        tip.setObjectName("pageDesc")
        tip.setWordWrap(True)
        lay.addWidget(tip)

        gb = QGroupBox("新增 / 编辑物品价格")
        form = QGridLayout(gb)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)
        form.setColumnStretch(0, 0)
        form.setColumnStretch(1, 1)
        form.setColumnStretch(2, 0)
        form.setColumnStretch(3, 0)
        form.setColumnStretch(4, 0)
        form.setColumnStretch(5, 0)
        form.addWidget(QLabel("物品名"), 0, 0)
        self.ped_name = QLineEdit()
        self.ped_name.setPlaceholderText("如 超级金柳露")
        self.ped_name.setMinimumWidth(220)
        form.addWidget(self.ped_name, 0, 1)
        form.addWidget(QLabel("单价"), 0, 2)
        self.psp_price = QSpinBox()
        self.psp_price.setRange(0, 2000000000)
        self.psp_price.setSingleStep(10000)
        self.psp_price.setGroupSeparatorShown(True)
        self.psp_price.setMinimumWidth(130)
        form.addWidget(self.psp_price, 0, 3)
        self.btn_add_price = QPushButton("保存价格")
        self.btn_add_price.setObjectName("primaryBtn")
        self.btn_add_price.clicked.connect(self._add_price)
        form.addWidget(self.btn_add_price, 0, 4)
        self.btn_del_price = QPushButton("删除选中")
        self.btn_del_price.clicked.connect(self._del_price)
        form.addWidget(self.btn_del_price, 0, 5)
        lay.addWidget(gb)

        self.tbl_prices = QTableWidget(0, 4)
        self.tbl_prices.setHorizontalHeaderLabels(["物品", "单价", "更新时间", "备注"])
        hp = self.tbl_prices.horizontalHeader()
        hp.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hp.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hp.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hp.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl_prices.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_prices.setAlternatingRowColors(True)
        self.tbl_prices.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_prices.cellDoubleClicked.connect(self._load_price_into_inputs)
        lay.addWidget(self.tbl_prices, 1)
        return w

    def _build_stats_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)
        row = QHBoxLayout()
        row.addWidget(QLabel("时间范围"))
        self.cmb_preset = QComboBox()
        self.cmb_preset.addItems(["全部", "今天", "近7天", "本月"])
        self.cmb_preset.currentIndexChanged.connect(self._refresh_stats)
        row.addWidget(self.cmb_preset)
        row.addWidget(QLabel("活动标签"))
        self.cmb_stat_tag = QComboBox()
        self.cmb_stat_tag.addItem("全部标签", "")
        self.cmb_stat_tag.currentIndexChanged.connect(self._refresh_stats)
        row.addWidget(self.cmb_stat_tag)
        row.addStretch(1)
        lay.addLayout(row)

        self.lbl_stats = QLabel("")
        self.lbl_stats.setStyleSheet("font-size:15px;color:#e6e8ee;line-height:2;")
        self.lbl_stats.setWordWrap(True)
        lay.addWidget(self.lbl_stats, 1)
        return w

    def _build_settings_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)
        gb = QGroupBox("服务器与兑换设置")
        form = QFormLayout(gb)
        self.ed_area = QLineEdit()
        self.ed_area.setPlaceholderText("如 无与伦比")
        form.addRow("大区", self.ed_area)
        self.ed_server = QLineEdit()
        self.ed_server.setPlaceholderText("如 兰亭序")
        form.addRow("服务器", self.ed_server)
        self.sp_pointcard = QSpinBox()
        self.sp_pointcard.setRange(0, 2000000000)
        self.sp_pointcard.setSingleStep(10000)
        form.addRow("点卡价格（每点游戏币）", self.sp_pointcard)
        self.sp_gamecoin = QSpinBox()
        self.sp_gamecoin.setRange(1, 2000000000)
        self.sp_gamecoin.setSingleStep(1000000)
        form.addRow("游戏币兑换数量", self.sp_gamecoin)
        self.sp_rmb = QDoubleSpinBox()
        self.sp_rmb.setRange(0, 1000000)
        self.sp_rmb.setDecimals(2)
        form.addRow("对应人民币（元）", self.sp_rmb)
        lay.addWidget(gb)
        self.btn_save_settings = QPushButton("保存设置")
        self.btn_save_settings.setObjectName("primaryBtn")
        self.btn_save_settings.clicked.connect(self._save_settings)
        lay.addWidget(self.btn_save_settings, 0, Qt.AlignmentFlag.AlignLeft)
        note = QLabel("说明：点卡只填每点价格（1 点 = 10 分钟，每角色每小时消耗 6 点）。"
                      "游戏币兑换例如 30000000 游戏币 = 225 元。")
        note.setStyleSheet("color:#8b90a0;")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch(1)
        return w

    # ---------- 物品价格 ----------
    def _refresh_item_prices(self):
        names = self.price_store.names()
        self.item_completer.setModel(QStringListModel(names, self))
        self.ed_item.blockSignals(True)
        self.ed_item.clear()
        self.ed_item.addItems(names)
        self.ed_item.setCurrentIndex(-1)
        self.ed_item.lineEdit().setPlaceholderText("物品名，如 超级金柳露")
        self.ed_item.blockSignals(False)
        self._refresh_price_table()

    def _refresh_price_table(self):
        self.tbl_prices.setRowCount(0)
        for item in self.price_store.items:
            r = self.tbl_prices.rowCount()
            self.tbl_prices.insertRow(r)
            name_item = QTableWidgetItem(item.name)
            price_item = QTableWidgetItem(f"{item.price:,}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            time_text = item.updated_at[:16].replace("T", " ") if item.updated_at else "—"
            time_item = QTableWidgetItem(time_text)
            note_item = QTableWidgetItem(item.note or "—")
            self.tbl_prices.setItem(r, 0, name_item)
            self.tbl_prices.setItem(r, 1, price_item)
            self.tbl_prices.setItem(r, 2, time_item)
            self.tbl_prices.setItem(r, 3, note_item)
            self.tbl_prices.item(r, 0).setData(Qt.ItemDataRole.UserRole, item.id)

    def _selected_price(self):
        row = self.tbl_prices.currentRow()
        if 0 <= row < self.tbl_prices.rowCount():
            pid = self.tbl_prices.item(row, 0).data(Qt.ItemDataRole.UserRole)
            for item in self.price_store.items:
                if item.id == pid:
                    return item
        return None

    def _auto_fill_price(self, text):
        name = (text or "").strip()
        if not name:
            return
        found = self.price_store.find_by_name(name)
        if found and found.price > 0:
            self.sp_price.setValue(found.price)

    def _fill_price_from_current(self):
        self._auto_fill_price(self.ed_item.currentText())

    def _save_item_price(self):
        name = self.ed_item.currentText().strip()
        price = self.sp_price.value()
        if not name:
            QMessageBox.information(self, "提示", "请先填写物品名")
            return
        if price <= 0:
            QMessageBox.information(self, "提示", "请填写大于 0 的单价")
            return
        self.price_store.add_or_update(name, price)
        self._refresh_item_prices()
        self.ed_item.setCurrentText(name)
        if self.status_cb:
            self.status_cb(f"已保存价格：{name} = {_fmt_int(price)}")

    def _add_price(self):
        name = self.ped_name.text().strip()
        price = self.psp_price.value()
        if not name:
            QMessageBox.information(self, "提示", "请填写物品名")
            return
        if price <= 0:
            QMessageBox.information(self, "提示", "请填写大于 0 的单价")
            return
        self.price_store.add_or_update(name, price)
        self.ped_name.clear()
        self.psp_price.setValue(0)
        self._refresh_item_prices()
        if self.status_cb:
            self.status_cb(f"已保存价格：{name} = {_fmt_int(price)}")

    def _del_price(self):
        item = self._selected_price()
        if not item:
            QMessageBox.information(self, "提示", "请先选择一行")
            return
        if QMessageBox.question(self, "确认", f"删除「{item.name}」的价格记录？") == QMessageBox.StandardButton.Yes:
            self.price_store.delete(item.id)
            self._refresh_item_prices()
            if self.status_cb:
                self.status_cb(f"已删除价格：{item.name}")

    def _load_price_into_inputs(self, row, _col):
        pid = self.tbl_prices.item(row, 0).data(Qt.ItemDataRole.UserRole)
        for item in self.price_store.items:
            if item.id == pid:
                self.ped_name.setText(item.name)
                self.psp_price.setValue(item.price)
                return

    # ---------- 设置 ----------
    def _load_settings_ui(self):
        s = self.store.settings
        self.ed_area.setText(s.area)
        self.ed_server.setText(s.server)
        self.sp_pointcard.setValue(s.point_card_price)
        self.sp_gamecoin.setValue(s.game_coin or 30000000)
        self.sp_rmb.setValue(s.rmb or 225.0)

    def _save_settings(self):
        s = self.store.settings
        s.area = self.ed_area.text().strip()
        s.server = self.ed_server.text().strip()
        s.point_card_price = self.sp_pointcard.value()
        s.game_coin = self.sp_gamecoin.value()
        s.rmb = self.sp_rmb.value()
        self.store.save_settings()
        self._update_summary()
        if self.status_cb:
            self.status_cb(f"已保存服务器设置：{s.area}/{s.server}")

    # ---------- 标签 ----------
    def _refresh_tags(self):
        tags = sorted(self.all_tags)
        for cmb in (self.cmb_tag, self.cmb_filter_tag, self.cmb_stat_tag):
            cur = cmb.currentText()
            cmb.blockSignals(True)
            cmb.clear()
            if cmb in (self.cmb_filter_tag, self.cmb_stat_tag):
                cmb.addItem("全部标签", "")
            for t in tags:
                cmb.addItem(t, t)
            cmb.blockSignals(False)
        self.cmb_tag.setCurrentText("")

    def _add_tag(self):
        tag = self.cmb_tag.currentText().strip()
        if tag:
            self.all_tags.add(tag)
            self._refresh_tags()
            self.cmb_tag.setCurrentText(tag)

    # ---------- 本次收益 ----------
    def _add_item(self):
        name = self.ed_item.currentText().strip()
        if not name:
            QMessageBox.information(self, "提示", "请填写物品名")
            return
        self.tbl_items.insertRow(self.tbl_items.rowCount())
        r = self.tbl_items.rowCount() - 1
        vals = [name, str(self.sp_qty.value()), str(self.sp_price.value()),
                str(self.sp_qty.value() * self.sp_price.value())]
        for c, v in enumerate(vals):
            item = QTableWidgetItem(v)
            if c in (1, 2, 3):
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tbl_items.setItem(r, c, item)
        self.ed_item.setCurrentText("")
        self.sp_qty.setValue(0)
        self.sp_price.setValue(0)
        self._update_summary()

    def _add_custom(self):
        name = self.ed_custom_name.text().strip() or "未命名收支"
        amount = self.sp_custom.value()
        self.tbl_custom.insertRow(self.tbl_custom.rowCount())
        r = self.tbl_custom.rowCount() - 1
        is_expense = amount < 0
        type_item = QTableWidgetItem("支出" if is_expense else "收入")
        type_item.setForeground(QBrush(QColor("#ff7b6b" if is_expense else "#7bd88f")))
        type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tbl_custom.setItem(r, 0, type_item)
        self.tbl_custom.setItem(r, 1, QTableWidgetItem(name))
        item = QTableWidgetItem(f"{amount:+,}")
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.tbl_custom.setItem(r, 2, item)
        self.ed_custom_name.clear()
        self.sp_custom.setValue(0)
        self._update_summary()

    @staticmethod
    def _del_selected(table):
        row = table.currentRow()
        if 0 <= row < table.rowCount():
            table.removeRow(row)

    def _session_items(self):
        items = []
        for r in range(self.tbl_items.rowCount()):
            name = self.tbl_items.item(r, 0).text() if self.tbl_items.item(r, 0) else ""
            try:
                qty = int(self.tbl_items.item(r, 1).text())
            except Exception:
                qty = 0
            try:
                price = int(self.tbl_items.item(r, 2).text())
            except Exception:
                price = 0
            items.append(LedgerItem(name=name, quantity=qty, unit_price=price))
        return items

    def _session_custom(self):
        entries = []
        for r in range(self.tbl_custom.rowCount()):
            name = self.tbl_custom.item(r, 1).text() if self.tbl_custom.item(r, 1) else ""
            raw = self.tbl_custom.item(r, 2).text() if self.tbl_custom.item(r, 2) else "0"
            try:
                amount = int(raw.replace(",", "").replace("+", ""))
            except Exception:
                amount = 0
            entries.append(CustomEntry(name=name, amount=amount))
        return entries

    def _current_summary(self):
        items = self._session_items()
        custom = self._session_custom()
        return summarize(items, custom, self.sp_hours.value(), self.sp_chars.value(),
                         self.store.settings), items, custom

    def _update_summary(self):
        s, items, custom = self._current_summary()
        pos = "#7bd88f" if s["net_game_coin"] >= 0 else "#ff7b6b"
        self.lbl_summary.setText(
            f"物品收益 <b style='color:#7bd88f'>{_fmt_coin(s['item_income'])}</b>　"
            f"其他收入 <b>{_fmt_coin(s['custom_income'])}</b>　"
            f"其他支出 <b style='color:#ff7b6b'>{_fmt_coin(s['custom_expense'])}</b>　"
            f"点卡成本 <b style='color:#ff7b6b'>{_fmt_coin(s['point_card_cost'])}</b><br>"
            f"游戏币净收益 <b style='color:{pos}'>{_fmt_coin(s['net_game_coin'], signed=True)}</b>　"
            f"人民币收益 <b style='color:{pos}'>{_fmt_rmb(s['net_rmb'])}</b>　"
            f"团队时薪 <b>{_fmt_coin(s['team_per_hour'])}</b>　"
            f"角色时薪 <b>{_fmt_coin(s['char_per_hour'])}</b>")

    def _save_record(self):
        if not self.store.settings.valid():
            QMessageBox.information(self, "提示", "请先到「设置」填写大区、服务器、点卡价格和兑换比例")
            return
        title = self.ed_title.text().strip() or f"{self.date_edit.date().toString('yyyy-MM-dd')} 收益"
        s, items, custom = self._current_summary()
        rec = LedgerRecord(
            id=uid("record"),
            title=title,
            date=self.date_edit.date().toString("yyyy-MM-dd"),
            online_hours=self.sp_hours.value(),
            character_count=self.sp_chars.value(),
            tags=[t for t in [self.cmb_tag.currentText().strip()] if t],
            items=items,
            custom_entries=custom,
            settings_snapshot=self.store.settings.to_dict(),
            summary=s,
            created_at=now_iso(),
        )
        self.store.add_record(rec)
        for t in rec.tags:
            self.all_tags.add(t)
        self._refresh_tags()
        self._refresh_records()
        self._refresh_stats()
        self._clear_session()
        if self.status_cb:
            self.status_cb(f"已保存「{title}」：净收益 {_fmt_coin(s['net_game_coin'], signed=True)}")

    def _clear_session(self):
        self.ed_title.clear()
        self.date_edit.setDate(QDate.currentDate())
        self.sp_hours.setValue(4.0)
        self.sp_chars.setValue(5)
        self.cmb_tag.setCurrentText("")
        self.ed_item.setCurrentText("")
        self.sp_qty.setValue(0)
        self.sp_price.setValue(0)
        self.tbl_items.setRowCount(0)
        self.tbl_custom.setRowCount(0)
        self._update_summary()

    # ---------- 历史 ----------
    def _filtered_records(self):
        kw = self.ed_filter.text().strip().lower()
        tag = self.cmb_filter_tag.currentData() or ""
        out = []
        for r in self.store.records:
            if tag and tag not in r.tags:
                continue
            if kw:
                hay = (r.title + " " + " ".join(r.tags) + " " +
                       " ".join(i.name for i in r.items)).lower()
                if kw not in hay:
                    continue
            out.append(r)
        return out

    def _refresh_records(self):
        self.tbl_history.setRowCount(0)
        for rec in self._filtered_records():
            r = self.tbl_history.rowCount()
            self.tbl_history.insertRow(r)
            s = rec.summary
            cells = [
                rec.date,
                rec.title,
                " / ".join(rec.tags) or "—",
                f"{rec.online_hours:g}",
                str(rec.character_count),
                f"{int(s.get('net_game_coin', 0)):,}",
                f"{s.get('net_rmb', 0.0):+,.2f}",
            ]
            for c, v in enumerate(cells):
                item = QTableWidgetItem(v)
                if c in (3, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tbl_history.setItem(r, c, item)
            self.tbl_history.item(r, 0).setData(Qt.ItemDataRole.UserRole, rec.id)
        self._show_record_detail()

    def _selected_record(self):
        row = self.tbl_history.currentRow()
        if 0 <= row < self.tbl_history.rowCount():
            rid = self.tbl_history.item(row, 0).data(Qt.ItemDataRole.UserRole)
            for rec in self.store.records:
                if rec.id == rid:
                    return rec
        return None

    def _show_record_detail(self):
        rec = self._selected_record()
        if not rec:
            self.detail.setHtml("<p style='color:#666b78'>选择一条记录查看明细</p>")
            return
        s = rec.summary
        items = "<br>".join(
            f"· {i.name} × {i.quantity}　单价 {_fmt_int(i.unit_price)}　小计 {_fmt_int(i.total)}"
            for i in rec.items) or "· 无产物"
        custom = "<br>".join(
            (f"· {e.name}　<span style='color:#7bd88f'>收入 {_fmt_coin(e.amount)}</span>"
             if e.amount >= 0 else
             f"· {e.name}　<span style='color:#ff7b6b'>支出 {_fmt_coin(-e.amount)}</span>")
            for e in rec.custom_entries) or "· 无其他收支"
        snap = rec.settings_snapshot
        self.detail.setHtml(f"""
        <div style='font-family:"Microsoft YaHei";color:#c8ccd6;font-size:13px;line-height:1.7;'>
          <b style='color:#ffcf4d'>{rec.title}</b>　
          <span style='color:#8b90a0'>{rec.date}　{snap.get('area','')}/{snap.get('server','')}　
          {rec.online_hours:g} 小时 / {rec.character_count} 角色</span><br>
          <b>物品产出：</b><br>{items}<br>
          <b>其他收支：</b><br>{custom}<br>
          <b>结算：</b> 物品 {_fmt_coin(s.get('item_income',0))} +
          其他 {_fmt_coin(s.get('custom_income',0)-s.get('custom_expense',0), signed=True)} −
          点卡 {_fmt_coin(s.get('point_card_cost',0))} =
          <b>{_fmt_coin(s.get('net_game_coin',0), signed=True)}</b>（{_fmt_rmb(s.get('net_rmb',0.0))}）
        </div>""")

    def _delete_record(self):
        rec = self._selected_record()
        if not rec:
            QMessageBox.information(self, "提示", "请先选择一条记录")
            return
        if QMessageBox.question(self, "确认", f"删除「{rec.title}」？") == QMessageBox.StandardButton.Yes:
            self.store.delete_record(rec.id)
            self._refresh_records()
            self._refresh_stats()
            if self.status_cb:
                self.status_cb(f"已删除：{rec.title}")

    # ---------- 统计 ----------
    def _refresh_stats(self):
        preset = self.cmb_preset.currentText()
        tag = self.cmb_stat_tag.currentData() or ""
        today = QDate.currentDate()
        records = self.store.records
        if preset == "今天":
            records = [r for r in records if r.date == today.toString("yyyy-MM-dd")]
        elif preset == "近7天":
            start = today.addDays(-6)
            records = [r for r in records if start.toString("yyyy-MM-dd") <= r.date <= today.toString("yyyy-MM-dd")]
        elif preset == "本月":
            prefix = today.toString("yyyy-MM") + "-"
            records = [r for r in records if r.date.startswith(prefix)]
        if tag:
            records = [r for r in records if tag in r.tags]

        if not records:
            self.lbl_stats.setText("<span style='color:#666b78'>暂无符合条件的历史记录</span>")
            return
        n = len(records)
        total_hours = sum(r.online_hours for r in records)
        char_hours = sum(r.online_hours * max(r.character_count, 1) for r in records)
        item_income = sum(int(r.summary.get("item_income", 0)) for r in records)
        custom_income = sum(int(r.summary.get("custom_income", 0)) for r in records)
        custom_expense = sum(int(r.summary.get("custom_expense", 0)) for r in records)
        point_cost = sum(int(r.summary.get("point_card_cost", 0)) for r in records)
        net = sum(int(r.summary.get("net_game_coin", 0)) for r in records)
        rmb = sum(float(r.summary.get("net_rmb", 0.0)) for r in records)
        team_hour = round(net / total_hours) if total_hours > 0 else 0
        char_hour = round(net / char_hours) if char_hours > 0 else 0
        pos = "#7bd88f" if net >= 0 else "#ff7b6b"
        self.lbl_stats.setText(
            f"记录 <b style='color:#ffcf4d'>{n}</b> 笔　"
            f"总在线 <b>{total_hours:g}</b> 小时　"
            f"总角色时 <b>{char_hours:g}</b><br>"
            f"总物品收益 <b>{_fmt_coin(item_income)}</b>　"
            f"其他收入 <b>{_fmt_coin(custom_income)}</b>　"
            f"其他支出 <b style='color:#ff7b6b'>{_fmt_coin(custom_expense)}</b>　"
            f"总点卡成本 <b style='color:#ff7b6b'>{_fmt_coin(point_cost)}</b><br>"
            f"总游戏币净收益 <b style='color:{pos}'>{_fmt_coin(net, signed=True)}</b>　"
            f"总人民币 <b style='color:{pos}'>{_fmt_rmb(rmb)}</b><br>"
            f"团队时薪 <b>{_fmt_coin(team_hour)}</b>　"
            f"角色时薪 <b>{_fmt_coin(char_hour)}</b>")
