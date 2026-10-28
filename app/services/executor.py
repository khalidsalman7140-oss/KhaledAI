"""المنفذ المركزي: يربط النوايا بوظائف Windows/الملفات/الكيبورد/الماوس."""
from app.core.logger import get_logger
from app.services import (camera_service, file_manager, keyboard_ctrl,
                          screen_service, windows_actions)
from app.services.mouse_ctrl import MouseController

log = get_logger("executor")


class Executor:
    def __init__(self, on_confirm=None, on_emergency=None):
        self.mouse = MouseController()
        self.recorder = screen_service.ScreenRecorder()
        self.on_emergency = on_emergency
        # دالة تأكيد (من Dashboard) - تُحقن لاحقًا
        self.confirm = on_confirm
        self.custom_commands = {}   # أوامر الإضافات: name -> handler

    def register_command(self, name: str, handler):
        self.custom_commands[name] = handler

    def execute(self, intent) -> tuple:
        n, p = intent.name, intent.params
        if n in self.custom_commands:
            return self.custom_commands[n](intent)
        if n == "open_app" or n == "open_browser":
            return windows_actions.open_app(p.get("app", "chrome"))
        if n == "open_folder":
            return windows_actions.open_folder(p.get("folder", ""))
        if n == "open_file_manager":
            return windows_actions.open_file_manager()
        if n == "open_task_manager":
            return windows_actions.open_task_manager()
        if n == "screenshot":
            ok, msg = screen_service.take_screenshot()
            return ok, "لقطة الشاشة: " + msg
        if n == "start_screen_recording":
            return self.recorder.start_recording()
        if n == "stop_screen_recording":
            return self.recorder.stop_recording()
        if n == "volume_up":
            return windows_actions.volume_up()
        if n == "volume_down":
            return windows_actions.volume_down()
        if n == "volume_mute":
            return windows_actions.volume_mute()
        if n == "show_desktop":
            return windows_actions.show_desktop()
        if n == "close_window":
            return windows_actions.close_active_window()
        if n == "lock_windows":
            return windows_actions.lock_windows()
        if n == "shutdown":
            return windows_actions.shutdown()
        if n == "restart":
            return windows_actions.restart()
        if n == "search_files":
            ok, res = file_manager.search(p.get("query", ""),
                                          p.get("folder"))
            return ok, "\n".join(res[:10]) if isinstance(res, list) else res
        if n == "create_folder":
            return file_manager.create_folder(p.get("name", "جديد"))
        if n == "delete":
            return file_manager.delete(p.get("target", ""),
                                       confirmed=True)  # تأكيد تم بالفعل من المحرك
        if n == "copy":
            return file_manager.copy(p.get("src", ""), p.get("dst", ""))
        if n == "move":
            return file_manager.move(p.get("src", ""), p.get("dst", ""))
        if n == "rename":
            return file_manager.rename(p.get("src", ""), p.get("dst", ""))
        if n == "read_file":
            ok, res = file_manager.read_text_file(p.get("path", ""))
            return ok, res[:500] if ok else res
        if n == "list_files":
            ok, res = file_manager.list_dir(p.get("folder"))
            return ok, "\n".join(res) if ok else res
        if n == "keyboard_type":
            return keyboard_ctrl.type_text(p.get("text", ""))
        if n == "keyboard_key":
            k = p.get("key", "enter")
            if k in ("alt tab", "entab"):
                return keyboard_ctrl.hotkey("alt+tab")
            return keyboard_ctrl.press_key(k)
        if n == "emergency_stop":
            if self.on_emergency:
                self.on_emergency()
            return True, "تم إيقاف كل الخدمات"
        if n == "mouse_move":
            self.mouse._pyautogui().moveTo(int(p.get("x", 0)), int(p.get("y", 0)),
                                           duration=0.3)
            return True, f"mouse to {p.get('x')},{p.get('y')}"
        if n == "mouse_click":
            return self.mouse.click()
        if n == "play_music":
            import random
            from pathlib import Path as _P
            music_dir = _P.home() / "Music"
            exts = (".mp3", ".wav", ".m4a", ".flac", ".ogg")
            tracks = [f for f in music_dir.rglob("*")
                      if f.suffix.lower() in exts] if music_dir.exists() else []
            if not tracks:
                ok, msg = windows_actions.open_folder("music")
                return ok, "لا توجد مقاطع موسيقية - فتحت مجلد الموسيقى" if ok else msg
            track = random.choice(tracks)
            import platform as _pl, subprocess as _sp
            if _pl.system() == "Windows":
                os.startfile(track)
            else:
                _sp.Popen(["xdg-open", str(track)])
            return True, f"أستمتع بالموسيقى: {track.name}"
        if n == "remind":
            from app.services.scheduler import parse_schedule_text
            sch = getattr(self, "scheduler", None)
            if not sch:
                return False, "المجدول غير نشط"
            parsed = parse_schedule_text(p.get("raw", intent.raw_text))
            if not parsed:
                return False, "صيغة التذكير غير مفهومة - مثال: ذكرني بعد 10 دقائق"
            return sch.add_reminder(parsed["delay"], parsed["message"])
        if n == "minimize_all":
            from app.services import window_manager
            return window_manager.minimize_all()
        if n == "minimize_active":
            from app.services import window_manager
            return window_manager.minimize_active()
        if n == "always_on_top":
            from app.services import window_manager
            return window_manager.always_on_top(True)
        if n == "snap_left":
            from app.services import window_manager
            return window_manager.snap_active("left")
        if n == "snap_right":
            from app.services import window_manager
            return window_manager.snap_active("right")
        if n == "paste_clipboard":
            return keyboard_ctrl.hotkey("ctrl+v")
        if n == "camera_snapshot":
            return camera_service.snapshot()
        return False, f"نية غير منفذة بعد: {n}"
