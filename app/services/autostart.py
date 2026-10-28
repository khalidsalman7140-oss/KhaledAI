"""إقلاع تلقائي مع Windows عبر مفتاح Run - اختياري وبموافقة صريحة فقط."""
import os
import sys

from app.core.logger import get_logger

log = get_logger("autostart")
_KEY_NAME = "KhaledAIAgent"


def enable_autostart() -> tuple:
    """يسجل Khaled AI في بدء تشغيل Windows. يتطلب موافقة المستخدم."""
    if sys.platform != "win32":
        return False, "يتطلب Windows"
    try:
        import winreg
        exe = os.path.join(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))), "run_silent.bat")
        if not os.path.exists(exe):
            return False, "run_silent.bat غير موجود"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, _KEY_NAME, 0, winreg.REG_SZ,
                              f'"{exe}"')
        log.info("Autostart enabled")
        return True, "سيبدأ Khaled AI تلقائيًا مع Windows"
    except PermissionError:
        return False, "صلاحية مرفوضة - شغّل كـ Administrator"
    except Exception as e:
        return False, str(e)


def disable_autostart() -> tuple:
    if sys.platform != "win32":
        return False, "يتطلب Windows"
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_SET_VALUE) as k:
            try:
                winreg.DeleteValue(k, _KEY_NAME)
            except FileNotFoundError:
                pass
        return True, "تم إيقاف الإقلاع التلقائي"
    except Exception as e:
        return False, str(e)


def is_autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            winreg.QueryValueEx(k, _KEY_NAME)
            return True
    except Exception:
        return False
