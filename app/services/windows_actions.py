"""تكامل Windows حقيقي: برامج، مجلدات، نوافذ، صوت، قفل/إيقاف/تشغيل.

كل عملية تكتشف نظام التشغيل وإن لم يتوفر Windows API على جهاز غير Windows
تفشل بشكل واضح وصادق بدل التحايل.
"""
import ctypes
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from app.core.errors import HardwareNotAvailableError, PermissionRequiredError
from app.core.logger import get_logger

log = get_logger("windows")
IS_WINDOWS = platform.system() == "Windows"

# مسارات معروفة للبرامج الشائعة على Windows
_APP_HINTS = {
    "chrome": [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"],
    "vscode": [os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe")],
    "notepad": [r"C:\Windows\System32\notepad.exe"],
}

_SPECIAL_FOLDERS = {
    "سطح المكتب": "desktop", "desktop": "desktop",
    "المستندات": "documents", "documents": "documents",
    "التحميلات": "downloads", "downloads": "downloads",
    "الصور": "pictures", "pictures": "pictures",
    "الفيديو": "videos", "videos": "videos",
    "الموسيقي": "music", "الموسيقى": "music", "music": "music",
}


def _require_windows(feature: str):
    if not IS_WINDOWS:
        raise PermissionRequiredError(
            f"{feature} يتطلب Windows - النظام الحالي: {platform.system()}")


def open_app(name: str) -> tuple:
    """يفتح تطبيقًا باسم أو alias من app_registry."""
    from app.core import db
    from app.services.command_engine import normalize_arabic
    key = normalize_arabic(name)
    for app in db.get_registered_apps():
        if normalize_arabic(app["name"]) == key or            any(normalize_arabic(a) == key for a in app["aliases"]):
            exe = app.get("executable_path")
            if exe and Path(exe).exists():
                subprocess.Popen([exe])
                return True, f"opened {app['name']}"
    # محاولة عبر which / start
    for cand in (key, key + ".exe"):
        path = shutil.which(cand)
        if path:
            subprocess.Popen([path])
            return True, f"opened {path}"
    for hint in _APP_HINTS.get(key, []):
        if Path(hint).exists():
            subprocess.Popen([hint])
            return True, f"opened {hint}"
    if IS_WINDOWS:
        try:  # start يبحث في قائمة Start والمسارات المسجلة
            subprocess.Popen(f'start "" "{key}"', shell=True)
            return True, f"start {key}"
        except Exception as e:
            return False, f"التطبيق غير موجود: {name} ({e})"
    return False, f"التطبيق غير موجود: {name}"


def open_folder(kind: str) -> tuple:
    path = Path.home() / _SPECIAL_FOLDERS.get(
        (kind or "").lower(), _SPECIAL_FOLDERS.get(kind, ""))
    if not str(path):
        # ربما قدّم المستخدم مسارًا مباشرًا
        p = Path(kind).expanduser()
        if p.exists():
            path = p
        else:
            return False, f"مجلد غير معروف: {kind}"
    os.startfile(path) if IS_WINDOWS else subprocess.Popen(["xdg-open", str(path)])
    return True, f"opened {path}"


def open_file_manager() -> tuple:
    return open_folder("explorer") if not IS_WINDOWS else         _ok(subprocess.Popen("explorer.exe"))


def open_task_manager() -> tuple:
    _require_windows("Task Manager")
    subprocess.Popen("taskmgr.exe")
    return True, "task manager opened"


def _ok(proc):
    return True, f"pid {proc.pid if hasattr(proc, 'pid') else 'ok'}"


def show_desktop() -> tuple:
    _require_windows("Show Desktop")
    ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0)      # Win down
    ctypes.windll.user32.keybd_event(0x44, 0, 0, 0)      # D down
    ctypes.windll.user32.keybd_event(0x44, 0, 2, 0)      # D up
    ctypes.windll.user32.keybd_event(0x5B, 0, 2, 0)      # Win up
    return True, "desktop shown"


def close_active_window() -> tuple:
    _require_windows("Close window")
    ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)  # Alt
    ctypes.windll.user32.keybd_event(0x73, 0, 0, 0)  # F4
    ctypes.windll.user32.keybd_event(0x73, 0, 2, 0)
    ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
    return True, "active window closed"


def _volume_com():
    if not IS_WINDOWS:
        raise PermissionRequiredError("التحكم بالصوت يتطلب Windows")
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices = AudioUtilities.GetSpeakers()
        return cast(devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None),
                    POINTER(IAudioEndpointVolume))
    except ImportError:
        raise PermissionRequiredError(
            "التحكم بالصوت يحتاج مكتبة pycaw - ثبتها: pip install pycaw comtypes")


def volume_up(step: float = 0.1) -> tuple:
    v = _volume_com()
    v.SetMasterVolumeLevelScalar(min(1.0, v.GetMasterVolumeLevelScalar() + step), None)
    return True, "volume up"


def volume_down(step: float = 0.1) -> tuple:
    v = _volume_com()
    v.SetMasterVolumeLevelScalar(max(0.0, v.GetMasterVolumeLevelScalar() - step), None)
    return True, "volume down"


def volume_mute() -> tuple:
    v = _volume_com()
    v.SetMute(not v.GetMute(), None)
    return True, "mute toggled"


def lock_windows() -> tuple:
    _require_windows("Lock")
    ctypes.windll.user32.LockWorkStation()
    return True, "workstation locked"


def shutdown() -> tuple:
    _require_windows("Shutdown (يتطلب غالبًا صلاحية Administrator)")
    r = subprocess.run('shutdown /s /t 60 /c "Khaled AI: stop in 60s"',
                       shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stderr.strip() or "shutdown scheduled (60s)"


def restart() -> tuple:
    _require_windows("Restart (يتطلب غالبًا صلاحية Administrator)")
    r = subprocess.run('shutdown /r /t 60 /c "Khaled AI: restart in 60s"',
                       shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stderr.strip() or "restart scheduled (60s)"
