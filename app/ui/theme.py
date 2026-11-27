"""暗色主题 QSS"""

DARK_QSS = """
* {
    font-family: "Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    font-size: 13px;
}
QMainWindow, QWidget#root { background: #17181d; }

QFrame#sidebar { background: #1e2026; border-right: 1px solid #2a2d35; }
QPushButton#navBtn {
    background: transparent; color: #9aa0ad; border: none;
    text-align: left; padding: 14px 18px; font-size: 14px;
}
QPushButton#navBtn:hover { background: #262933; color: #e6e8ee; }
QPushButton#navBtn:checked { background: #2b3140; color: #ffcf4d; border-left: 3px solid #ffcf4d; }

QFrame#content { background: #17181d; }
QLabel#pageTitle { font-size: 20px; font-weight: 700; color: #e6e8ee; padding: 4px 0 12px 0; }
QLabel#pageDesc  { color: #8b90a0; font-size: 12px; padding-bottom: 12px; }

QLabel, QCheckBox, QRadioButton { color: #c8ccd6; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: #22242b; color: #e6e8ee; border: 1px solid #343743;
    border-radius: 6px; padding: 6px 10px; selection-background-color: #ffcf4d;
    selection-color: #17181d;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: #ffcf4d; }
QComboBox QAbstractItemView { background: #22242b; color: #e6e8ee; selection-background-color: #2b3140; }

QPushButton {
    background: #2b3140; color: #e6e8ee; border: none; border-radius: 6px;
    padding: 8px 16px; font-weight: 600;
}
QPushButton:hover { background: #343b4d; }
QPushButton:pressed { background: #232837; }
QPushButton:disabled { background: #23242b; color: #666b78; }
QPushButton#primaryBtn { background: #ffcf4d; color: #201a05; }
QPushButton#primaryBtn:hover { background: #ffd970; }
QPushButton#primaryBtn:pressed { background: #e8b93c; }

QTableWidget {
    background: #1d1f25; alternate-background-color: #20232a;
    gridline-color: #2a2d35; border: 1px solid #2a2d35; border-radius: 6px;
    color: #c8ccd6; selection-background-color: #2b3140;
}
QHeaderView::section {
    background: #23262e; color: #9aa0ad; border: none; border-right: 1px solid #2a2d35;
    padding: 8px 6px; font-weight: 600;
}
QTableCornerButton::section { background: #23262e; border: none; }

QTextEdit, QPlainTextEdit {
    background: #1d1f25; color: #c8ccd6; border: 1px solid #343743; border-radius: 6px;
}

QGroupBox {
    color: #ffcf4d; border: 1px solid #2a2d35; border-radius: 8px;
    margin-top: 14px; padding-top: 10px; font-weight: 600;
}
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }

QStatusBar { background: #1e2026; color: #8b90a0; }
QTabWidget::pane { border: 1px solid #2a2d35; border-radius: 6px; background: #17181d; }
QTabBar::tab {
    background: #22242b; color: #9aa0ad; padding: 8px 18px;
    border-top-left-radius: 6px; border-top-right-radius: 6px;
}
QTabBar::tab:selected { background: #2b3140; color: #ffcf4d; }

QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #343743; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; }
QScrollBar::handle:horizontal { background: #343743; border-radius: 5px; min-width: 30px; }

QMessageBox { background: #1e2026; }
"""
