"""System Tray: أيقونة بجانب الساعة مع قائمة تحكم - يعمل بلا نافذة."""
from app.core.logger import get_logger
from app.core.paths import ASSETS_DIR
from app.services.service_base import Service, ServiceState

log = get_logger("tray")


class TrayService(Service):
    """يختفي بصدق إن لم تُثبت pystray - لا يدّعي العمل."""

    def __init__(self, on_show_dashboard, on_toggle_voice, on_quit):
        super().__init__("tray")
        self.on_show_dashboard = on_show_dashboard
        self.on_toggle_voice = on_toggle_voice
        self.on_quit = on_quit

    def run(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            self.set_state(ServiceState.ERROR,
                           "pystray not installed - tray disabled")
            log.warning("pip install pystray لتفعيل أيقونة النظام")
            return
        self.set_state(ServiceState.RUNNING)

        icon_path = ASSETS_DIR / "icon.png"
        if icon_path.exists():
            img = Image.open(str(icon_path))
        else:
            img = Image.new("RGB", (64, 64), "#1a1a2e")
            d = ImageDraw.Draw(img)
            d.ellipse((8, 8, 56, 56), fill="#00d4ff")

        menu = pystray.Menu(
            pystray.MenuItem("فتح لوحة التحكم", lambda: self.on_show_dashboard()),
            pystray.MenuItem("تفعيل/إيقاف الاستماع", lambda: self.on_toggle_voice()),
            pystray.MenuItem("خروج", lambda: self.on_quit()))
        icon = pystray.Icon("KhaledAI", img, "Khaled AI - Khaled Salman", menu)
        self._icon = icon
        log.info("Tray icon active")
        icon.run()
        self.set_state(ServiceState.STOPPED)

    def stop(self):
        super().stop()
        try:
            self._icon.stop()
        except Exception:
            pass
