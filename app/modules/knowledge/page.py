"""知识库搜索页面：关键词搜索 + 分类过滤 + 详情 + 自定义条目"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QTextBrowser, QComboBox, QInputDialog,
    QMessageBox, QSplitter,
)
from PySide6.QtGui import QTextCursor

from .store import KnowledgeStore


class KnowledgePage(QWidget):
    def __init__(self, status_cb=None):
        super().__init__()
        self.status_cb = status_cb
        self.store = KnowledgeStore()
        self._last_query = ""
        self._build_ui()
        self._search()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel("知识库搜索")
        title.setObjectName("pageTitle")
        desc = QLabel("本地梦幻知识库：门派、任务、装备、召唤兽、系统知识。支持关键词搜索、分类筛选与自定义条目。")
        desc.setObjectName("pageDesc")
        desc.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(desc)

        # 搜索栏
        row = QHBoxLayout()
        self.ed_search = QLineEdit()
        self.ed_search.setPlaceholderText("搜索：如 抓鬼 / 宠环 / 须弥 / 破血 / 点卡…")
        self.ed_search.textChanged.connect(self._debounce_search)
        self.ed_search.returnPressed.connect(self._search)
        row.addWidget(self.ed_search, 1)
        self.cmb_cat = QComboBox()
        self.cmb_cat.addItem("全部分类", "")
        row.addWidget(self.cmb_cat)
        self.cmb_cat.currentIndexChanged.connect(self._search)
        btn_add = QPushButton("添加条目")
        btn_add.clicked.connect(self._add_entry)
        row.addWidget(btn_add)
        btn_del = QPushButton("删除自定义")
        btn_del.clicked.connect(self._del_entry)
        row.addWidget(btn_del)
        layout.addLayout(row)

        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("color:#8b90a0;")
        layout.addWidget(self.lbl_count)

        # 结果 + 详情
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.list = QListWidget()
        self.list.setMinimumWidth(320)
        self.list.itemClicked.connect(self._show_detail)
        splitter.addWidget(self.list)

        self.detail = QTextBrowser()
        self.detail.setOpenExternalLinks(False)
        splitter.addWidget(self.detail)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)

        self._refresh_cats()

    def _refresh_cats(self):
        self.cmb_cat.blockSignals(True)
        cur = self.cmb_cat.currentData() or ""
        self.cmb_cat.clear()
        self.cmb_cat.addItem("全部分类", "")
        for c in self.store.categories():
            self.cmb_cat.addItem(c, c)
        i = self.cmb_cat.findData(cur)
        if i >= 0:
            self.cmb_cat.setCurrentIndex(i)
        self.cmb_cat.blockSignals(False)

    def _debounce_search(self):
        from PySide6.QtCore import QTimer
        if not hasattr(self, "_timer"):
            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.timeout.connect(self._search)
        self._timer.start(300)

    def _search(self):
        q = self.ed_search.text().strip()
        cat = self.cmb_cat.currentData() or ""
        self._last_query = q
        results = self.store.search(q, cat)
        self.list.clear()
        for score, e in results:
            tag = "✎ " if e.custom else ""
            item = QListWidgetItem(f"{tag}[{e.cat}] {e.title}")
            item.setData(Qt.ItemDataRole.UserRole, e)
            self.list.addItem(item)
        if results:
            self.list.setCurrentRow(0)
            self._show_detail(self.list.item(0))
        else:
            self.detail.setHtml("<p style='color:#666b78'>没有匹配结果，换个关键词试试</p>")
        n = len(results)
        self.lbl_count.setText(f"{n} 条结果" + (f"　关键词：{q}" if q else ""))
        if self.status_cb and q:
            self.status_cb(f"搜索「{q}」：{n} 条结果")

    def _show_detail(self, item):
        e = item.data(Qt.ItemDataRole.UserRole)
        if not e:
            return
        q = self._last_query
        title_html = self._highlight(e.title, q)
        body_html = self._highlight(e.body, q).replace("\n", "<br>")
        custom_tag = "<span style='color:#8b90a0'>（自定义条目）</span>" if e.custom else ""
        self.detail.setHtml(f"""
        <div style='font-family:"Microsoft YaHei";color:#c8ccd6;'>
          <h2 style='color:#ffcf4d;margin:4px 0;'>{title_html}</h2>
          <p style='color:#8b90a0;margin:2px 0 14px 0;'>分类：{e.cat} {custom_tag}</p>
          <p style='line-height:1.8;font-size:14px;'>{body_html}</p>
        </div>""")
        # 滚动到顶部
        cursor = self.detail.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.detail.setTextCursor(cursor)

    @staticmethod
    def _highlight(text, query):
        if not query:
            return text
        import re
        tokens = [t for t in re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", query) if len(t) >= 1]
        out = text
        for t in set(tokens):
            out = re.sub(re.escape(t),
                         lambda m: f"<b style='background:#3d3413;color:#ffd970'>{m.group(0)}</b>",
                         out, flags=re.IGNORECASE)
        return out

    def _add_entry(self):
        cats = self.store.categories()
        cat, ok = QInputDialog.getItem(self, "添加条目", "分类：", cats if cats else ["知识"], 0, True)
        if not ok:
            return
        title, ok = QInputDialog.getText(self, "添加条目", "标题：")
        if not ok or not title.strip():
            return
        body, ok = QInputDialog.getMultiLineText(self, "添加条目", "内容：")
        if not ok or not body.strip():
            return
        self.store.add(cat.strip() or "知识", title.strip(), body.strip())
        self._refresh_cats()
        self._search()
        if self.status_cb:
            self.status_cb(f"已添加条目：{title}")

    def _del_entry(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先选择一个自定义条目")
            return
        e = item.data(Qt.ItemDataRole.UserRole)
        if not e.custom:
            QMessageBox.information(self, "提示", "只能删除自定义条目（✎ 标记）")
            return
        if self.store.delete(e.title):
            self._search()
            if self.status_cb:
                self.status_cb(f"已删除：{e.title}")
