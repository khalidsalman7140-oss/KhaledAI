"""محرك مهام مجدولة: تذكيرات نسبية ("بعد 10 دقائق") ومهام دورية - خيط مستقل."""
import re
import threading
import time
from datetime import datetime, timedelta

from app.core import db
from app.core.logger import get_logger
from app.services.command_engine import normalize_arabic, parse
from app.services.service_base import Service, ServiceState

log = get_logger("scheduler")

_UNIT_SECONDS = {"ثانيه": 1, "ثواني": 1, "دقيقه": 60, "دقايق": 60,
                 "ساعه": 3600, "ساعات": 3600, "يوم": 86400, "ايام": 86400}
_UNIT_EN = {"second": 1, "seconds": 1, "minute": 60, "minutes": 60,
            "hour": 3600, "hours": 3600, "day": 86400, "days": 86400}


def parse_reminder(text: str):
    """'ذكرني بعد 10 دقائق ان اغلق الكمبيوتر' -> (seconds, message) أو None."""
    raw_l = (text or "").lower()
    norm = normalize_arabic(text)
    m = re.search(r"(?:بعد|خلال)\s+(\d+)\s+([\w\u0621-\u064a]+)", norm)
    if not m:
        m = re.search(r"(\d+)\s+([\w\u0621-\u064a]+)\s+(?:من|بعد)?\s*الان", norm)
    if not m:
        m = re.search(r"\b(?:in|after)\s+(\d+)\s+(\w+)", raw_l)
    if not m:
        return None
    n, unit = int(m.group(1)), m.group(2)
    secs = _UNIT_SECONDS.get(unit) or _UNIT_EN.get(unit)
    if not secs:
        return None
    message = norm
    return n * secs, message


def parse_schedule_text(text: str):
    """يفهم: تذكير / مهمة مجدولة -> dict أو None."""
    raw_l = (text or "").lower()
    norm = normalize_arabic(text)
    if "ذكرني" in norm or "ذكيره" in norm or "remind me" in raw_l:
        pr = parse_reminder(norm)
        if pr:
            return {"type": "reminder", "delay": pr[0], "message": pr[1]}
    return None


class Scheduler(Service):
    """ينفذ المهام في وقتها بدقة ثانية، ويمرر أوامر التذكير للمحرك."""

    def __init__(self, on_reminder=None, command_queue=None):
        super().__init__("scheduler")
        self.on_reminder = on_reminder          # (message) -> None يعلن صوتيًا
        self.command_queue = command_queue
        self._jobs: list = []                   # [{run_at, message, kind}]
        self._lock = threading.Lock()

    def add_reminder(self, delay_seconds: int, message: str) -> tuple:
        run_at = time.time() + delay_seconds
        with self._lock:
            self._jobs.append({"run_at": run_at, "message": message,
                               "kind": "reminder"})
        log.info("Reminder set in %ss: %s", delay_seconds, message)
        return True, f"سأذكّرك بعد {delay_seconds // 60 or delay_seconds} " \
                     f"{'دقيقة' if delay_seconds >= 60 else 'ثانية'}"

    def list_jobs(self) -> list:
        with self._lock:
            return sorted(self._jobs, key=lambda j: j["run_at"])

    def run(self):
        self.set_state(ServiceState.RUNNING)
        while not self.stop_event.is_set():
            now = time.time()
            due = []
            with self._lock:
                for j in self._jobs:
                    if j["run_at"] <= now:
                        due.append(j)
                self._jobs = [j for j in self._jobs if j not in due]
            for j in due:
                self._fire(j)
            time.sleep(0.5)
        self.set_state(ServiceState.STOPPED)

    def _fire(self, job):
        log.info("Firing job: %s", job["message"])
        db.add_security_event("info", "scheduler",
                              f"job fired: {job['message'][:100]}")
        if self.on_reminder:
            try:
                self.on_reminder(job["message"])
            except Exception as e:
                log.error("reminder callback: %s", e)
