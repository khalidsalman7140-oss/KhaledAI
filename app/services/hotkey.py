"""Hotkey عالمي Ctrl+Alt+K يوقظ الاستماع من أي تطبيق - pynput حقيقي."""
from app.core.logger import get_logger
from app.services.service_base import Service, ServiceState

log = get_logger("hotkey")


class HotkeyService(Service):
    def __init__(self, on_trigger):
        super().__init__("hotkey")
        self.on_trigger = on_trigger   # () -> يفتح دورة استماع فورية

    def run(self):
        try:
            from pynput import keyboard
        except ImportError:
            self.set_state(ServiceState.ERROR, "pynput not installed")
            log.error("pip install pynput")
            return
        self.set_state(ServiceState.RUNNING)
        combo = {keyboard.Key.ctrl, keyboard.Key.alt, keyboard.KeyCode.from_char("k")}
        pressed = set()

        def on_press(key):
            if key in combo:
                pressed.add(key)
            if combo.issubset(pressed):
                log.info("Hotkey Ctrl+Alt+K -> wake")
                try:
                    self.on_trigger()
                except Exception as e:
                    log.error("hotkey trigger: %s", e)
                pressed.clear()

        def on_release(key):
            pressed.discard(key)

        with keyboard.Listener(on_press=on_press, on_release=on_release) as lis:
            while not self.stop_event.is_set() and lis.is_alive():
                self.stop_event.wait(0.3)
        self.set_state(ServiceState.STOPPED)
