"""قاعدة موحدة لكل خدمات الخلفية - Threads مستقلة لا تجمّد النظام."""
import threading
from enum import Enum

from app.core.logger import get_logger


class ServiceState(Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    ERROR = "ERROR"


class Service(threading.Thread):
    """Thread خدمة بقفل حالة وسجل أخطاء - إن تعطلت لا تسقط غيرها."""

    def __init__(self, name: str):
        super().__init__(daemon=True, name=name)
        self.log = get_logger(f"svc.{name}")
        self.stop_event = threading.Event()
        self.state = ServiceState.STOPPED
        self.last_error = ""
        self._state_lock = threading.Lock()

    def set_state(self, state: ServiceState, error: str = ""):
        with self._state_lock:
            self.state = state
            self.last_error = error

    def get_state(self) -> ServiceState:
        with self._state_lock:
            return self.state

    def stop(self):
        self.stop_event.set()

    def run(self):  # يُ overriding في الخدمات
        raise NotImplementedError
