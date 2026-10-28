"""مدير نوافذ حقيقي: تصغير الكل، تثبيت أعلى، snap يسار/يمين."""
import ctypes
import platform

from app.core.errors import PermissionRequiredError
from app.core.logger import get_logger

log = get_logger("winman")
_IS_WIN = platform.system() == "Windows"
SW_MINIMIZE, SW_RESTORE = 6, 9
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SWP_NOMOVE_NOSIZE = 0x0003


def _user32():
    if not _IS_WIN:
        raise PermissionRequiredError("مدير النوافذ يتطلب Windows")
    return ctypes.windll.user32


def _fg():
    return _user32().GetForegroundWindow()


def minimize_all() -> tuple:
    u = _user32()
    hwnd = u.FindWindowW("Shell_TrayWnd", None)
    u.SendMessageW(hwnd, 0x0111, 0x1A0200, 0)   # minimize all فعلي
    return True, "تم تصغير كل النوافذ"


def minimize_active() -> tuple:
    _user32().ShowWindow(_fg(), SW_MINIMIZE)
    return True, "تم تصغير النافذة النشطة"


def restore_active() -> tuple:
    _user32().ShowWindow(_fg(), SW_RESTORE)
    return True, "تم استعادة النافذة"


def always_on_top(enable: bool = True) -> tuple:
    u = _user32()
    u.SetWindowPos(_fg(), HWND_TOPMOST if enable else HWND_NOTOPMOST,
                   0, 0, 0, 0, SWP_NOMOVE_NOSIZE)
    return True, "تم التثبيت أعلى" if enable else "أُلغي التثبيت"


def snap_active(side: str) -> tuple:
    """side: 'left' أو 'right' - تثبيت النشطة لنصف الشاشة عبر Win+Left/Right."""
    import pyautogui
    key = "left" if side == "left" else "right"
    pyautogui.hotkey("win", key)
    return True, f"snap {key}"
