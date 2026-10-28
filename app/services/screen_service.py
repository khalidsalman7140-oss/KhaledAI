"""لقطات وتسجيل شاشة حقيقي: mss + cv2.VideoWriter، بحالة REC صريحة."""
import threading
import time
from datetime import datetime
from pathlib import Path

from app.core.logger import get_logger
from app.core.paths import SCREENSHOTS_DIR, RECORDINGS_DIR
from app.services.service_base import Service, ServiceState

log = get_logger("screen")


def _get_mss():
    try:
        import mss
        return mss.mss()
    except ImportError as e:
        raise RuntimeError("mss غير مثبت: pip install mss") from e


def take_screenshot() -> tuple:
    """لقطة شاشة PNG حقيقية تُحفظ في screenshots/."""
    try:
        import mss.tools
        sct = _get_mss()
        name = f"shot_{datetime.now():%Y%m%d_%H%M%S}.png"
        out = SCREENSHOTS_DIR / name
        sct.shot(output=str(out))
        return True, str(out)
    except Exception as e:
        log.error("Screenshot failed: %s", e)
        return False, str(e)


class ScreenRecorder(Service):
    """تسجيل شاشة في خيط مستقل - يبدأ ويتوقف فقط بطلب صريح."""

    def __init__(self, fps: int = 10):
        super().__init__("screen_recorder")
        self.fps = fps
        self.output: Path | None = None
        self._writer = None
        self.is_recording = False

    def start_recording(self) -> tuple:
        if self.is_recording:
            return False, "التسجيل يعمل بالفعل"
        self.output = RECORDINGS_DIR / f"rec_{datetime.now():%Y%m%d_%H%M%S}.mp4"
        self.is_recording = True
        self.stop_event.clear()
        self.set_state(ServiceState.RUNNING)
        if not self.is_alive():
            self.start()
        return True, f"REC -> {self.output.name}"

    def stop_recording(self) -> tuple:
        if not self.is_recording:
            return False, "لا يوجد تسجيل نشط"
        self.is_recording = False
        self.stop_event.set()
        return True, f"saved {self.output.name if self.output else ''}"

    def run(self):
        try:
            import cv2
            import numpy as np
            sct = _get_mss()
            monitor = sct.monitors[1]
            w = monitor["width"] // 2 * 2
            h = monitor["height"] // 2 * 2
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            self._writer = cv2.VideoWriter(str(self.output), fourcc,
                                           self.fps, (w, h))
            delay = 1.0 / self.fps
            log.info("Recording started: %s", self.output)
            while not self.stop_event.is_set():
                t0 = time.monotonic()
                shot = sct.grab(monitor)
                import numpy as _np
                frame = _np.array(shot)[:, :, :3]
                frame = cv2.resize(frame, (w, h))
                frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                self._writer.write(frame)
                dt = time.monotonic() - t0
                if dt < delay:
                    time.sleep(delay - dt)
            self._writer.release()
            log.info("Recording saved: %s", self.output)
            self.set_state(ServiceState.STOPPED)
        except Exception as e:
            log.exception("Recorder error: %s", e)
            self.set_state(ServiceState.ERROR, str(e))
            self.is_recording = False
