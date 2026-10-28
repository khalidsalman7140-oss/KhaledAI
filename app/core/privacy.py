"""مركز الخصوصية: تفعيل/تعطيل/مسح/حذف لكل قناة بيانات - لا كلمات مرور ولا مفاتيح أبدًا."""
import shutil
from pathlib import Path

import config
from app.core import db
from app.core.paths import (LOGS_DIR, SCREENSHOTS_DIR, RECORDINGS_DIR,
                            SECURITY_EVENTS_DIR, DATA_DIR)


def get_status() -> dict:
    """حالة كل قناة بيانات."""
    return {k: db.get_setting(f"privacy_{k}", v)
            for k, v in config.PRIVACY_DEFAULTS.items()}


def set_enabled(channel: str, enabled: bool):
    if channel not in config.PRIVACY_DEFAULTS:
        raise KeyError(f"قناة غير معروفة: {channel}")
    db.set_setting(f"privacy_{channel}", bool(enabled))


def is_enabled(channel: str) -> bool:
    return bool(db.get_setting(f"privacy_{channel}",
                               config.PRIVACY_DEFAULTS.get(channel, False)))


def _clear_dir(d: Path, keep: tuple = ()) -> int:
    """يمسح محتوى مجلد - لا يحذف المجلد نفسه. يعيد عدد العناصر."""
    n = 0
    if not d.exists():
        return 0
    for p in d.iterdir():
        if p.name in keep:
            continue
        try:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            n += 1
        except OSError:
            pass
    return n


def clear_channel(channel: str) -> tuple:
    """مسح بيانات قناة واحدة."""
    if channel == "logs":
        n = _clear_dir(LOGS_DIR, keep=("khaled_ai.log",))
        return True, f"تم مسح {n} ملف سجل"
    if channel == "screenshots":
        return True, f"تم مسح {_clear_dir(SCREENSHOTS_DIR)} لقطة"
    if channel == "recordings":
        return True, f"تم مسح {_clear_dir(RECORDINGS_DIR)} تسجيل"
    if channel == "security_events":
        from app.core.db import get_conn
        with get_conn() as conn:
            cur = conn.execute("DELETE FROM security_events")
            n = cur.rowcount
        return True, f"تم مسح {n} حدث أمني"
    if channel == "memory":
        for key in ("settings",):  # نحافظ على settings - نمسح التاريخ فقط
            pass
        from app.core.db import get_conn
        with get_conn() as conn:
            cur = conn.execute("DELETE FROM command_history")
            n = cur.rowcount
        return True, f"تم مسح {n} سجل أمر"
    return False, f"لا يوجد مسح مباشر لقناة: {channel}"


def open_folder_for(channel: str) -> tuple:
    """فتح مجلد قناة في مستكشف Windows."""
    import platform, subprocess, os
    mapping = {"logs": LOGS_DIR, "screenshots": SCREENSHOTS_DIR,
               "recordings": RECORDINGS_DIR,
               "security_events": SECURITY_EVENTS_DIR, "memory": DATA_DIR}
    d = mapping.get(channel)
    if not d or not d.exists():
        return False, "المجلد غير موجود"
    if platform.system() == "Windows":
        os.startfile(d)
    else:
        subprocess.Popen(["xdg-open", str(d)])
    return True, str(d)
