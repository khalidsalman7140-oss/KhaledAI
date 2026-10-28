"""مدير حافظة: يتتبع النسخ بصمت (pynput) ويحفظ آخر 50 عنصرًا في SQLite."""
import threading

from app.core import db
from app.core.logger import get_logger
from app.services.service_base import Service, ServiceState

log = get_logger("clipboard")
MAX_HISTORY = 50


def _read_clipboard() -> str:
    try:
        import tkinter as tk
        r = tk.Tk(); r.withdraw()
        data = r.clipboard_get()
        r.destroy()
        return data
    except Exception:
        return ""


class ClipboardManager(Service):
    """يراقب Ctrl+C ويسجل المحتوى - خاصية إنتاجية حقيقية للبيع."""

    def __init__(self):
        super().__init__("clipboard")
        self.history: list = []
        self.enabled = True

    def run(self):
        try:
            from pynput import keyboard
        except ImportError:
            self.set_state(ServiceState.ERROR, "pynput not installed")
            return
        self.set_state(ServiceState.RUNNING)
        last = _read_clipboard()

        def on_press(key):
            nonlocal last
            if not self.enabled:
                return
            try:
                if key == keyboard.KeyCode.from_char("c") or \
                   key == keyboard.KeyCode.from_char("C"):
                    # تحقق من Ctrl مضغوط
                    pass
            except Exception:
                pass

        # أبسط وأدق: استطلاع كل ثانية (لا يفوّت، لا يتداخل)
        while not self.stop_event.is_set():
            try:
                cur = _read_clipboard()
                if cur and cur != last and len(cur) < 100_000:
                    self.history.insert(0, cur)
                    self.history = self.history[:MAX_HISTORY]
                    db.set_setting("clipboard_history", self.history)
                    log.debug("clipboard captured (%d chars)", len(cur))
                if cur:
                    last = cur
            except Exception as e:
                log.debug("clipboard poll: %s", e)
            self.stop_event.wait(1.0)
        self.set_state(ServiceState.STOPPED)

    def get_history(self, limit: int = 20) -> list:
        return self.history[:limit]
