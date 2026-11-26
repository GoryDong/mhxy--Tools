"""跑环数据存储：本地 JSON"""

import json
from datetime import datetime
from pathlib import Path
from .models import RunSession

DATA_PATH = Path(__file__).resolve().parents[3] / "data" / "paohuan.json"


class PaohuanStore:
    def __init__(self):
        self.path = DATA_PATH
        self.sessions: list[RunSession] = []
        self.load()

    def load(self):
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self.sessions = [RunSession.from_dict(d) for d in raw.get("sessions", [])]
            except Exception:
                self.sessions = []

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps({"sessions": [s.to_dict() for s in self.sessions]},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")

    def new_session(self, run_type: str = "宠物环") -> RunSession:
        total = 100 if run_type == "宠物环" else 300
        sid = datetime.now().strftime("%Y%m%d%H%M%S")
        s = RunSession(id=sid, run_type=run_type, total=total,
                       start=datetime.now().isoformat(timespec="seconds"))
        self.sessions.insert(0, s)
        self.save()
        return s

    def delete_session(self, sid: str):
        self.sessions = [s for s in self.sessions if s.id != sid]
        self.save()
