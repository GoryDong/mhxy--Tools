"""跑环记账页面：逐环记录 + 盈亏汇总"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QLineEdit, QDoubleSpinBox, QTableWidget, QTableWidgetItem, QGroupBox,
    QMessageBox, QHeaderView, QFileDialog, QSpinBox,
)

from app.modules.paohuan.store import PaohuanStore
from app.modules.paohuan.models import RunRecord


class PaohuanPage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self.store = PaohuanStore()
        self._build_ui()
        self._refresh_sessions()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel("跑环记账")
        title.setObjectName("pageTitle")
        desc = QLabel("宠物环（100环）/ 人物环（300环）逐环记录成本与奖励，结算利润、ROI、时薪。数据保存在本地。")
        desc.setObjectName("pageDesc")
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)

        # ===== 会话操作 =====
        gb = QGroupBox("跑环会话")
        row = QHBoxLayout(gb)
        row.addWidget(QLabel("类型"))
        self.cmb_type = QComboBox()
        self.cmb_type.addItems(["宠物环", "人物环"])
        row.addWidget(self.cmb_type)
        btn_new = QPushButton("新建一轮")
        btn_new.setObjectName("primaryBtn")
        btn_new.clicked.connect(self._new_session)
        row.addWidget(btn_new)
        row.addWidget(QLabel("历史"))
        self.cmb_sessions = QComboBox()
        self.cmb_sessions.setMinimumWidth(220)
        self.cmb_sessions.currentIndexChanged.connect(self._load_current)
        row.addWidget(self.cmb_sessions)
        btn_del = QPushButton("删除")
        btn_del.clicked.connect(self._delete_session)
        row.addWidget(btn_del)
        btn_finish = QPushButton("结束结算")
        btn_finish.clicked.connect(self._finish_session)
        row.addWidget(btn_finish)
        row.addStretch(1)
        layout.addWidget(gb)

        # ===== 快速录入 =====
        gb2 = QGroupBox("逐环记录（环号 / 交付物品 / 花费万 / 奖励物品 / 奖励估值万）")
        row2 = QHBoxLayout(gb2)
        self.sp_index = QSpinBox()
        self.sp_index.setRange(1, 999)
        self.sp_index.setValue(1)
        row2.addWidget(self.sp_index)
        self.ed_item = QLineEdit()
        self.ed_item.setPlaceholderText("物品名，如 金柳露")
        row2.addWidget(self.ed_item, 1)
        self.sp_cost = QDoubleSpinBox()
        self.sp_cost.setRange(0, 99999)
        self.sp_cost.setDecimals(2)
        self.sp_cost.setSuffix(" 万")
        row2.addWidget(self.sp_cost)
        self.ed_reward = QLineEdit()
        self.ed_reward.setPlaceholderText("奖励（每10环），如 内丹")
        row2.addWidget(self.ed_reward, 1)
        self.sp_reward = QDoubleSpinBox()
        self.sp_reward.setRange(0, 99999)
        self.sp_reward.setDecimals(2)
        self.sp_reward.setSuffix(" 万")
        row2.addWidget(self.sp_reward)
        btn_add = QPushButton("记录本环")
        btn_add.setObjectName("primaryBtn")
        btn_add.clicked.connect(self._add_record)
        row2.addWidget(btn_add)
        layout.addWidget(gb2)

        # ===== 记录表格 =====
        self.tbl = QTableWidget(0, 5)
        self.tbl.setHorizontalHeaderLabels(["环号", "交付物品", "花费(万)", "奖励", "奖励估值(万)"])
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl.setAlternatingRowColors(True)
        layout.addWidget(self.tbl, 1)

        # ===== 汇总 + 导出 =====
        gb3 = QGroupBox("结算汇总")
        row3 = QHBoxLayout(gb3)
        self.lbl_summary = QLabel("暂无数据")
        self.lbl_summary.setStyleSheet("font-size:15px;color:#e6e8ee;")
        row3.addWidget(self.lbl_summary, 1)
        btn_export = QPushButton("导出 CSV")
        btn_export.clicked.connect(self._export_csv)
        row3.addWidget(btn_export)
        layout.addWidget(gb3)

    # ---------- 会话 ----------
    def _new_session(self):
        s = self.store.new_session(self.cmb_type.currentText())
        self._refresh_sessions(select_id=s.id)
        if self.status_cb:
            self.status_cb(f"新建 {s.run_type}（{s.total}环）")

    def _delete_session(self):
        s = self._current()
        if not s:
            return
        if QMessageBox.question(self, "确认", f"删除这轮 {s.run_type} 记录？") == QMessageBox.StandardButton.Yes:
            self.store.delete_session(s.id)
            self._refresh_sessions()

    def _finish_session(self):
        from datetime import datetime
        s = self._current()
        if not s:
            return
        s.end = datetime.now().isoformat(timespec="seconds")
        self.store.save()
        self._load_current()
        if self.status_cb:
            self.status_cb(f"已结算：{s.profit:+.1f} 万")

    def _current(self):
        idx = self.cmb_sessions.currentIndex()
        if 0 <= idx < len(self.store.sessions):
            return self.store.sessions[idx]
        return None

    def _refresh_sessions(self, select_id=None):
        self.cmb_sessions.blockSignals(True)
        self.cmb_sessions.clear()
        for s in self.store.sessions:
            label = f"{s.run_type} {s.id} ({len(s.records)}/{s.total}环)"
            self.cmb_sessions.addItem(label, s.id)
        self.cmb_sessions.blockSignals(False)
        if select_id:
            i = self.cmb_sessions.findData(select_id)
            if i >= 0:
                self.cmb_sessions.setCurrentIndex(i)
        self._load_current()

    def _load_current(self):
        s = self._current()
        self.tbl.setRowCount(0)
        if not s:
            self.lbl_summary.setText("暂无数据")
            return
        self.sp_index.setMaximum(s.total)
        for r in s.records:
            self._append_row(r)
        self._update_summary(s)

    # ---------- 记录 ----------
    def _add_record(self):
        s = self._current()
        if not s:
            QMessageBox.information(self, "提示", "请先新建一轮跑环")
            return
        rec = RunRecord(index=self.sp_index.value(),
                        item=self.ed_item.text().strip(),
                        cost=self.sp_cost.value(),
                        reward=self.ed_reward.text().strip(),
                        reward_value=self.sp_reward.value())
        s.add_record(rec)
        self.store.save()
        self._refresh_sessions(select_id=s.id)
        # 自动跳下一环
        if rec.index < s.total:
            self.sp_index.setValue(rec.index + 1)
        self.ed_item.clear()
        self.ed_reward.clear()
        self.sp_cost.setValue(0)
        self.sp_reward.setValue(0)
        if self.status_cb:
            self.status_cb(f"记录第 {rec.index} 环")

    def _append_row(self, r: RunRecord):
        i = self.tbl.rowCount()
        self.tbl.insertRow(i)
        self.tbl.setItem(i, 0, QTableWidgetItem(str(r.index)))
        self.tbl.setItem(i, 1, QTableWidgetItem(r.item))
        self.tbl.setItem(i, 2, QTableWidgetItem(f"{r.cost:.2f}"))
        self.tbl.setItem(i, 3, QTableWidgetItem(r.reward))
        self.tbl.setItem(i, 4, QTableWidgetItem(f"{r.reward_value:.2f}"))

    def _update_summary(self, s):
        txt = (f"已记 <b style='color:#ffcf4d'>{len(s.records)}</b>/{s.total} 环　"
               f"成本 <b style='color:#ff7b6b'>{s.total_cost:.1f}</b> 万　"
               f"收入 <b style='color:#7bd88f'>{s.total_income:.1f}</b> 万　"
               f"利润 <b style='color:{'#7bd88f' if s.profit >= 0 else '#ff7b6b'}'>{s.profit:+.1f}</b> 万　"
               f"ROI <b>{s.roi:+.1f}%</b>　"
               f"时薪 <b>{s.per_hour:+.1f}</b> 万/h")
        self.lbl_summary.setText(txt)

    def _export_csv(self):
        s = self._current()
        if not s or not s.records:
            QMessageBox.information(self, "提示", "没有可导出的记录")
            return
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", f"跑环_{s.id}.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig") as f:
            f.write("环号,交付物品,花费(万),奖励,奖励估值(万)\n")
            for r in s.records:
                f.write(f"{r.index},{r.item},{r.cost},{r.reward},{r.reward_value}\n")
        if self.status_cb:
            self.status_cb(f"已导出：{path}")
