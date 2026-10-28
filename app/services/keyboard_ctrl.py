"""كيبورد حقيقي: pyautogui للمفاتيح + حافظة Windows للنص العربي."""
import ctypes
import time

from app.core.errors import HardwareNotAvailableError
from app.core.logger import get_logger

log = get_logger("keyboard")

KEY_MAP = {
    "enter": "enter", "انتر": "enter",
    "esc": "escape", "escape": "escape",
    "backspace": "backspace", "رجوع": "backspace",
    "alt tab": None,  # خاص
}

_CTRL_C = [("ctrl", True), ("c", True), ("c", False), ("ctrl", False)]


def _import_pyautogui():
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        return pyautogui
    except ImportError as e:
        raise HardwareNotAvailableError("pyautogui غير مثبت: pip install pyautogui") from e


def press_key(key: str) -> tuple:
    pg = _import_pyautogui()
    k = KEY_MAP.get(key.lower())
    if k is None and key.lower() == "alt tab":
        pg.hotkey("alt", "tab")
        return True, "alt+tab"
    if not k:
        return False, f"مفتاح غير معروف: {key}"
    pg.press(k)
    return True, f"pressed {k}"


def hotkey(keys: str) -> tuple:
    """ctrl+c / ctrl+v / ctrl+x / ctrl+z / win / alt+tab"""
    pg = _import_pyautogui()
    combo = [k.strip() for k in keys.lower().replace("+", " ").split()]
    alias = {"ctrl": "ctrl", "control": "ctrl", "ويندوز": "win",
             "windows": "win", "alt": "alt", "shift": "shift"}
    combo = [alias.get(k, k) for k in combo]
    try:
        pg.hotkey(*combo)
        return True, f"hotkey {keys}"
    except Exception as e:
        return False, str(e)


def _set_clipboard_unicode(text: str) -> bool:
    """حافظة Windows Unicode حقيقية عبر ctypes (تعمل للعربية والإنجليزية)."""
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard(None)
    try:
        user32.EmptyClipboard()
        data = text.encode("utf-16-le") + b"\x00\x00"
        h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        p = kernel32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        kernel32.GlobalUnlock(h)
        if not user32.SetClipboardData(CF_UNICODETEXT, h):
            kernel32.GlobalFree(h)
            return False
        return True
    finally:
        user32.CloseClipboard()


def type_text(text: str) -> tuple:
    """يكتب نصًا حقيقيًا في النافذة النشطة - عربي أو إنجليزي."""
    pg = _import_pyautogui()
    if not text:
        return False, "نص فارغ"
    if text.isascii():
        pg.typewrite(text, interval=0.02)
        return True, f"typed {len(text)} chars"
    try:
        if not _set_clipboard_unicode(text):
            return False, "فشل وضع النص في الحافظة"
        pg.hotkey("ctrl", "v")
        time.sleep(0.05)
        return True, f"pasted {len(text)} chars (arabic via clipboard)"
    except Exception as e:
        return False, str(e)
