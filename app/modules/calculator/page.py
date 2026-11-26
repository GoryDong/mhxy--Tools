"""工具箱：点卡成本 / 跑环收益 / 梦幻币换算 计算器"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QDoubleSpinBox,
    QSpinBox, QGroupBox, QFormLayout, QComboBox,
)


class CalculatorPage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        title = QLabel("工具箱 · 计算器")
        title.setObjectName("pageTitle")
        desc = QLabel("点卡成本、跑环收益、梦幻币换算等常用计算。")
        desc.setObjectName("pageDesc")
        layout.addWidget(title)
        layout.addWidget(desc)

        # ===== 点卡成本 =====
        gb = QGroupBox("点卡成本计算")
        form = QFormLayout(gb)
        self.sp_hours = QDoubleSpinBox(); self.sp_hours.setRange(0, 10000); self.sp_hours.setValue(1); self.sp_hours.setSuffix(" 小时")
        self.sp_rate = QDoubleSpinBox(); self.sp_rate.setRange(0.1, 100); self.sp_rate.setValue(6.0); self.sp_rate.setSuffix(" 点/小时")
        self.sp_price = QDoubleSpinBox(); self.sp_price.setRange(0, 99999); self.sp_price.setValue(1.2); self.sp_price.setDecimals(3); self.sp_price.setSuffix(" 万/点")
        btn1 = QPushButton("计算"); btn1.setObjectName("primaryBtn"); btn1.clicked.connect(self._calc_card)
        self.lbl_card = QLabel("—")
        form.addRow("游戏时长", self.sp_hours)
        form.addRow("点卡消耗", self.sp_rate)
        form.addRow("点卡单价", self.sp_price)
        form.addRow(btn1, self.lbl_card)
        layout.addWidget(gb)

        # ===== 跑环收益 =====
        gb2 = QGroupBox("跑环收益估算")
        form2 = QFormLayout(gb2)
        self.cmb_run = QComboBox(); self.cmb_run.addItems(["宠物环 100", "人物环 300"])
        self.sp_avg_cost = QDoubleSpinBox(); self.sp_avg_cost.setRange(0, 9999); self.sp_avg_cost.setValue(15); self.sp_avg_cost.setSuffix(" 万/环")
        self.sp_total_reward = QDoubleSpinBox(); self.sp_total_reward.setRange(0, 99999); self.sp_total_reward.setValue(2500); self.sp_total_reward.setSuffix(" 万")
        self.sp_run_hours = QDoubleSpinBox(); self.sp_run_hours.setRange(0.1, 999); self.sp_run_hours.setValue(5); self.sp_run_hours.setSuffix(" 小时")
        btn2 = QPushButton("计算"); btn2.setObjectName("primaryBtn"); btn2.clicked.connect(self._calc_run)
        self.lbl_run = QLabel("—")
        form2.addRow("跑环类型", self.cmb_run)
        form2.addRow("平均每环成本", self.sp_avg_cost)
        form2.addRow("奖励总估值", self.sp_total_reward)
        form2.addRow("预计用时", self.sp_run_hours)
        form2.addRow(btn2, self.lbl_run)
        layout.addWidget(gb2)

        # ===== 梦幻币换算 =====
        gb3 = QGroupBox("梦幻币换算")
        row3 = QHBoxLayout(gb3)
        self.sp_money = QDoubleSpinBox(); self.sp_money.setRange(0, 999999999); self.sp_money.setValue(10000); self.sp_money.setSuffix(" 万")
        btn3 = QPushButton("换算"); btn3.clicked.connect(self._calc_money)
        self.lbl_money = QLabel("—")
        row3.addWidget(QLabel("金额"))
        row3.addWidget(self.sp_money)
        row3.addWidget(btn3)
        row3.addWidget(self.lbl_money)
        row3.addStretch(1)
        layout.addWidget(gb3)
        layout.addStretch(1)

    def _calc_card(self):
        cost = self.sp_hours.value() * self.sp_rate.value() * self.sp_price.value()
        self.lbl_card.setText(f"点卡成本 ≈ <b style='color:#ffcf4d'>{cost:.1f} 万</b>")
        if self.status_cb:
            self.status_cb(f"点卡成本：{cost:.1f} 万")

    def _calc_run(self):
        n = 100 if self.cmb_run.currentIndex() == 0 else 300
        cost = n * self.sp_avg_cost.value()
        income = self.sp_total_reward.value()
        card = self.sp_run_hours.value() * 6 * self.sp_price.value()
        profit = income - cost - card
        roi = profit / cost * 100 if cost else 0
        per_hour = profit / self.sp_run_hours.value() if self.sp_run_hours.value() else 0
        color = "#7bd88f" if profit >= 0 else "#ff7b6b"
        self.lbl_run.setText(
            f"总成本 <b>{cost:.0f}</b> 万 + 点卡 <b>{card:.0f}</b> 万，"
            f"利润 <b style='color:{color}'>{profit:+.0f} 万</b>，"
            f"ROI <b>{roi:+.1f}%</b>，时薪 <b>{per_hour:+.1f} 万/h</b>")

    def _calc_money(self):
        v = self.sp_money.value()
        yi = v / 10000
        self.lbl_money.setText(f"= <b style='color:#ffcf4d'>{yi:.4f} 亿</b> 梦幻币")
