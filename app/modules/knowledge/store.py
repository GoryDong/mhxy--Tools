"""知识库存储与搜索引擎：内置数据 + 用户自定义条目，关键词加权检索"""

import json
import re

from app.paths import DATA_DIR, resource_root

BUILTIN_PATH = resource_root() / "data" / "knowledge.json"
SKILLS_PATH = resource_root() / "data" / "knowledge_skills.json"
CUSTOM_PATH = DATA_DIR / "knowledge_custom.json"


class Entry:
    __slots__ = ("cat", "title", "body", "custom")

    def __init__(self, cat, title, body, custom=False):
        self.cat = cat
        self.title = title
        self.body = body
        self.custom = custom


class KnowledgeStore:
    def __init__(self):
        self.entries: list[Entry] = []
        self.load()

    def load(self):
        self.entries = []
        for path in (BUILTIN_PATH, SKILLS_PATH):
            if not path.exists():
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))
            for d in raw.get("entries", []):
                self.entries.append(Entry(d["cat"], d["title"], d["body"]))
        if CUSTOM_PATH.exists():
            raw = json.loads(CUSTOM_PATH.read_text(encoding="utf-8"))
            for d in raw.get("entries", []):
                self.entries.append(Entry(d["cat"], d["title"], d["body"], custom=True))

    def save_custom(self):
        data = {"entries": [{"cat": e.cat, "title": e.title, "body": e.body}
                            for e in self.entries if e.custom]}
        CUSTOM_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, cat, title, body):
        self.entries.append(Entry(cat, title, body, custom=True))
        self.save_custom()

    def delete(self, title):
        before = len(self.entries)
        self.entries = [e for e in self.entries if not (e.custom and e.title == title)]
        self.save_custom()
        return len(self.entries) < before

    def categories(self):
        cats = []
        for e in self.entries:
            if e.cat not in cats:
                cats.append(e.cat)
        return cats

    @staticmethod
    def _tokens(q: str):
        # 中文按单字切 + 英文/数字按词切
        tokens = []
        for part in re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", q.lower()):
            tokens.append(part)
        return tokens

    def search(self, query: str, cat: str = "", limit: int = 100):
        """加权打分：标题命中 > 分类命中 > 正文命中；短标题加分"""
        tokens = self._tokens(query)
        results = []
        for e in self.entries:
            if cat and e.cat != cat:
                continue
            if not tokens:
                results.append((0, e))
                continue
            score = 0
            title_l, body_l, cat_l = e.title.lower(), e.body.lower(), e.cat.lower()
            for t in tokens:
                if t in title_l:
                    score += 10 + (2 if len(t) > 1 else 0)
                if t in cat_l:
                    score += 5
                cnt = body_l.count(t)
                if cnt:
                    score += min(cnt, 5) * 2
            if score > 0:
                score += max(0, 10 - len(e.title)) * 0.3  # 短标题更精准
                results.append((score, e))
        results.sort(key=lambda x: -x[0])
        return results[:limit]
