"""مدير ملفات حقيقي عبر pathlib - الحذف يتطلب تأكيدًا دائمًا."""
import shutil as _shutil
from pathlib import Path

from app.core.logger import get_logger
from app.services.windows_actions import _SPECIAL_FOLDERS

log = get_logger("files")

SENSITIVE_PARTS = ("system32", "windows", "program files", "appdata",
                   "$recycle.bin", ".git")


def resolve_folder(name: str) -> Path:
    """يحوّل اسم مجلد خاص (سطح المكتب...) أو مسار نصي إلى Path."""
    key = (name or "").strip().lower()
    special = {k.lower(): v for k, v in _SPECIAL_FOLDERS.items()}
    if key in special:
        return Path.home() / special[key]
    return Path(name).expanduser()


def _is_sensitive(path: Path) -> bool:
    parts = [p.lower() for p in path.parts]
    return any(s in parts for s in SENSITIVE_PARTS)


def search(query: str, folder: str = None, limit: int = 20) -> tuple:
    """بحث حقيقي بأسماء الملفات (غير حساس لحالة الأحرف)."""
    root = resolve_folder(folder) if folder else Path.home() / "Desktop"
    if not root.exists():
        return False, f"المجلد غير موجود: {root}"
    q = query.lower()
    found = []
    try:
        for p in root.rglob("*"):
            if q in p.name.lower():
                found.append(str(p))
                if len(found) >= limit:
                    break
    except PermissionError:
        return False, f"لا توجد صلاحية قراءة: {root}"
    return True, found or []


def open_path(target: str) -> tuple:
    import os, platform, subprocess
    p = Path(target).expanduser()
    if not p.exists():
        return False, f"غير موجود: {p}"
    if platform.system() == "Windows":
        os.startfile(p)
    else:
        subprocess.Popen(["xdg-open", str(p)])
    return True, f"opened {p}"


def read_text_file(target: str, max_bytes: int = 100_000) -> tuple:
    p = Path(target).expanduser()
    if not p.is_file():
        return False, f"ملف غير موجود: {p}"
    try:
        data = p.read_bytes()[:max_bytes]
        return True, data.decode("utf-8", errors="replace")
    except OSError as e:
        return False, f"تعذر القراءة: {e}"


def create_folder(name: str, parent: str = None) -> tuple:
    parent_p = resolve_folder(parent) if parent else Path.home() / "Desktop"
    p = parent_p / name
    if _is_sensitive(p):
        return False, "رفض أمني: مسار حساس"
    p.mkdir(parents=True, exist_ok=True)
    return True, f"created {p}"


def copy(src: str, dst: str) -> tuple:
    s, d = Path(src).expanduser(), Path(dst).expanduser()
    if not s.exists():
        return False, f"المصدر غير موجود: {s}"
    if _is_sensitive(d):
        return False, "رفض أمني: الوجهة حساسة"
    if s.is_dir():
        _shutil.copytree(s, d / s.name, dirs_exist_ok=True)
    else:
        d.mkdir(parents=True, exist_ok=True)
        _shutil.copy2(s, d / s.name if d.is_dir() else d)
    return True, f"copied {s.name}"


def move(src: str, dst: str) -> tuple:
    s, d = Path(src).expanduser(), Path(dst).expanduser()
    if not s.exists():
        return False, f"المصدر غير موجود: {s}"
    if _is_sensitive(s) or _is_sensitive(d):
        return False, "رفض أمني: مسار حساس"
    d.mkdir(parents=True, exist_ok=True)
    _shutil.move(str(s), str(d / s.name))
    return True, f"moved {s.name}"


def rename(src: str, new_name: str) -> tuple:
    s = Path(src).expanduser()
    if not s.exists():
        return False, f"غير موجود: {s}"
    target = s.with_name(new_name)
    if _is_sensitive(target):
        return False, "رفض أمني: اسم حساس"
    s.rename(target)
    return True, f"renamed to {new_name}"


def delete(target: str, confirmed: bool = False) -> tuple:
    """حذف حقيقي - لا ينفذ أبدًا دون confirmed=True (تأكيد مستخدم)."""
    if not confirmed:
        return False, "الحذف يتطلب تأكيدًا من المستخدم أولًا"
    p = Path(target).expanduser()
    if _is_sensitive(p):
        return False, "رفض أمني: مسار حساس لا يمكن حذفه"
    if not p.exists():
        return False, f"غير موجود: {p}"
    if p.is_dir():
        _shutil.rmtree(p)
    else:
        p.unlink()
    log.warning("Deleted: %s", p)
    return True, f"deleted {p.name}"


def list_dir(folder: str = None, limit: int = 50) -> tuple:
    p = resolve_folder(folder) if folder else Path.home() / "Desktop"
    if not p.is_dir():
        return False, f"ليس مجلدًا: {p}"
    items = sorted(x.name for x in p.iterdir())[:limit]
    return True, items
