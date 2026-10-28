"""مستويات الأمان لكل أمر - لا تنفيذ مباشر للعمليات الخطرة (Phase 14)."""
from enum import Enum


class Level(Enum):
    SAFE = "SAFE"                    # تنفذ فورًا
    CONFIRM = "CONFIRM"              # يحتاج تأكيد المستخدم
    AUTHENTICATE = "AUTHENTICATE"    # يحتاج هوية/كلمة مرور
    BLOCKED = "BLOCKED"              # ممنوع تمامًا


# تصنيف كل Intent بالمستوى الأمني
_INTENT_LEVELS = {
    # SAFE
    "open_app": Level.SAFE, "open_folder": Level.SAFE,
    "show_desktop": Level.SAFE, "volume_up": Level.SAFE,
    "volume_down": Level.SAFE, "volume_mute": Level.SAFE,
    "screenshot": Level.SAFE, "search_files": Level.SAFE,
    "read_file": Level.SAFE, "create_folder": Level.SAFE,
    "keyboard_type": Level.SAFE, "keyboard_key": Level.SAFE,
    "mouse_move": Level.SAFE, "mouse_click": Level.SAFE,
    "play_music": Level.SAFE, "remind": Level.SAFE,
    "minimize_all": Level.SAFE, "minimize_active": Level.SAFE,
    "always_on_top": Level.SAFE, "snap_left": Level.SAFE,
    "snap_right": Level.SAFE, "paste_clipboard": Level.SAFE,
    "start_screen_recording": Level.SAFE,
    "list_files": Level.SAFE, "open_file": Level.SAFE,
    # CONFIRM
    "copy": Level.CONFIRM, "move": Level.CONFIRM, "rename": Level.CONFIRM,
    "delete": Level.CONFIRM, "stop_screen_recording": Level.CONFIRM,
    "lock_windows": Level.CONFIRM, "shutdown": Level.CONFIRM,
    "restart": Level.CONFIRM, "close_window": Level.CONFIRM,
    "mouse_move": Level.SAFE, "mouse_click": Level.SAFE,
    "play_music": Level.SAFE, "remind": Level.SAFE,
    "minimize_all": Level.SAFE, "minimize_active": Level.SAFE,
    "always_on_top": Level.SAFE, "snap_left": Level.SAFE,
    "snap_right": Level.SAFE, "paste_clipboard": Level.SAFE,
    "camera_snapshot": Level.SAFE,
    # BLOCKED - لا يمر أبدًا
    "format_disk": Level.BLOCKED, "delete_system": Level.BLOCKED,
    "run_unknown_script": Level.BLOCKED,
}


def classify(intent_name: str) -> Level:
    """يعيد مستوى الأمان للأمر. غير المعروف = CONFIRM حذر."""
    return _INTENT_LEVELS.get(intent_name, Level.CONFIRM)
