"""ماوس Windows حقيقي عبر pyautogui مع Smoothing/DeadZone/Sensitivity/Cooldown."""
import time

from app.core.errors import HardwareNotAvailableError
from app.core.logger import get_logger

log = get_logger("mouse")


class MouseController:
    """متحكم ماوس فيزيائي - يحرك مؤشر Windows الحقيقي وليس واجهة."""

    def __init__(self, sensitivity: float = 1.5, dead_zone: int = 4,
                 cooldown: float = 0.008, smoothing: int = 6):
        self.sensitivity = sensitivity
        self.dead_zone = dead_zone
        self.cooldown = cooldown
        self.smoothing = max(1, smoothing)
        self._pg = None
        self._last_move = 0.0

    def _pyautogui(self):
        if self._pg is None:
            try:
                import pyautogui
                pyautogui.FAILSAFE = False
                self._pg = pyautogui
            except ImportError as e:
                raise HardwareNotAvailableError(
                    "pyautogui غير مثبت: pip install pyautogui") from e
        return self._pg

    def calibrate(self, sensitivity=None, dead_zone=None,
                  cooldown=None, smoothing=None):
        """معايرة حية من Dashboard."""
        if sensitivity is not None:
            self.sensitivity = float(sensitivity)
        if dead_zone is not None:
            self.dead_zone = int(dead_zone)
        if cooldown is not None:
            self.cooldown = float(cooldown)
        if smoothing is not None:
            self.smoothing = max(1, int(smoothing))
        return True, (f"sens={self.sensitivity} dz={self.dead_zone} "
                      f"cd={self.cooldown} sm={self.smoothing}")

    def move(self, dx: float, dy: float) -> bool:
        """حركة نسبية مع dead zone وتنعيم و cooldown."""
        if abs(dx) < self.dead_zone and abs(dy) < self.dead_zone:
            return False
        now = time.monotonic()
        if now - self._last_move < self.cooldown:
            return False
        pg = self._pyautogui()
        cx, cy = pg.position()
        tx = cx + dx * self.sensitivity
        ty = cy + dy * self.sensitivity
        steps = self.smoothing
        for i in range(1, steps + 1):
            pg.moveTo(cx + (tx - cx) * i / steps,
                      cy + (ty - cy) * i / steps, duration=0)
        self._last_move = time.monotonic()
        return True

    def click(self, button: str = "left") -> tuple:
        self._pyautogui().click(button=button)
        return True, f"{button} click"

    def double_click(self) -> tuple:
        self._pyautogui().doubleClick()
        return True, "double click"

    def down(self, button: str = "left") -> tuple:
        self._pyautogui().mouseDown(button=button)
        return True, f"{button} down"

    def up(self, button: str = "left") -> tuple:
        self._pyautogui().mouseUp(button=button)
        return True, f"{button} up"

    def drag(self, dx: float, dy: float, duration: float = 0.4) -> tuple:
        pg = self._pyautogui()
        pg.dragRel(dx * self.sensitivity, dy * self.sensitivity,
                   duration=duration, button="left")
        return True, "drag"

    def scroll(self, clicks: int) -> tuple:
        self._pyautogui().scroll(int(clicks))
        return True, f"scroll {clicks}"

    def position(self) -> tuple:
        return self._pyautogui().position()
