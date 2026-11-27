# -*- coding: utf-8 -*-
"""一次性脚本：把 tmp/xyq-skills 的 SKILL.md 转成 data/knowledge_skills.json

每个 SKILL.md 按标题拆成多条知识条目，分类使用中文名映射，
便于 KnowledgeStore 搜索与分类筛选。可重复运行覆盖生成。
"""

import json
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "tmp" / "xyq-skills"
OUT_PATH = ROOT / "data" / "knowledge_skills.json"

CAT_MAP = {
    "mhxy-game-intro": "游戏介绍",
    "mhxy-system": "系统",
    "mhxy-activity": "活动",
    "mhxy-task": "任务",
    "mhxy-battle": "战斗",
    "mhxy-pet": "召唤兽",
    "mhxy-equipment": "装备",
    "mhxy-skills": "技能",
    "mhxy-gem-price": "宝石价格",
    "mhxy-weapon-eval": "武器评估",
    "mhxy-common-info": "常用信息",
    "mhxy-tools": "辅助工具",
    "mhxy-return": "老玩家回流",
    "mhxy-knowledge": "知识",
}

H_RE = re.compile(r"^(#{1,4})\s+(.*)$")
HR_RE = re.compile(r"^[-*_]{3,}\s*$")


def strip_frontmatter(text: str):
    text = text.lstrip("\ufeff")
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            block = text[3:end]
            text = text[end + 4:]
            for line in block.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip("\"'")
    return meta, text.strip()


def parse_skill(text: str, cat: str, skill_name: str):
    entries = []
    lines = text.splitlines()
    cur_h2 = ""
    cur_h3 = ""
    buf = []

    def flush():
        nonlocal buf
        body = "\n".join(buf).strip()
        buf = []
        if not body:
            return
        if cur_h3:
            title = f"{skill_name}·{cur_h2}·{cur_h3}"
        elif cur_h2:
            title = f"{skill_name}·{cur_h2}"
        else:
            title = f"{skill_name}·概述"
        entries.append({"cat": cat, "title": title, "body": body})

    for line in lines:
        m = H_RE.match(line)
        if m:
            level = len(m.group(1))
            heading = m.group(2).strip()
            if level == 1:
                flush()
                cur_h2 = cur_h3 = ""
                continue
            if level == 2:
                flush()
                cur_h2 = heading
                cur_h3 = ""
                continue
            if level >= 3:
                flush()
                cur_h3 = heading
                continue
        if HR_RE.match(line.strip()):
            continue
        buf.append(line)
    flush()
    return entries


def main():
    all_entries = []
    for skill_dir in sorted(SKILLS_DIR.glob("mhxy-*")):
        md = skill_dir / "SKILL.md"
        if not md.exists():
            continue
        key = skill_dir.name
        cat = CAT_MAP.get(key, key)
        meta, body = strip_frontmatter(md.read_text(encoding="utf-8"))
        skill_name = cat  # 用中文分类作为显示名，标题前缀更简洁
        entries = parse_skill(body, cat, skill_name)
        # 在开头补一条概述（含 frontmatter 描述）
        desc = meta.get("description", "").strip()
        if desc:
            entries.insert(0, {"cat": cat, "title": f"{skill_name}·说明", "body": desc})
        all_entries.extend(entries)

    data = {"entries": all_entries}
    OUT_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成 {OUT_PATH}：{len(all_entries)} 条")
    from collections import Counter
    for cat, n in Counter(e["cat"] for e in all_entries).most_common():
        print(f"  {cat}: {n}")


if __name__ == "__main__":
    main()
