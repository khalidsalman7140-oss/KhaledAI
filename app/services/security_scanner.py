"""Security Indicator Scanner - مؤشرات أمنية فقط، ليس Antivirus ولا يحذف شيئًا."""
import os
import platform
from datetime import datetime, timedelta
from pathlib import Path

from app.core import db
from app.core.logger import get_logger

log = get_logger("security")

EXECUTABLE_EXTS = {".exe", ".bat", ".cmd", ".msi", ".scr", ".ps1", ".vbs", ".js"}
DOUBLE_EXT_RE = __import__("re").compile(
    r"^[^.]+\.(pdf|jpg|jpeg|png|docx?|xlsx?|txt)\." +
    r"(exe|bat|cmd|msi|scr|vbs|js|ps1)$", __import__("re").IGNORECASE)
HOSTS_BAD = ("malware", "cvh.", "c2.", "bot.", "panel.", "gate.")


def _scan_dir(root: Path, checks: dict, events: list, max_files: int = 5000):
    count = 0
    try:
        for p in root.rglob("*"):
            count += 1
            if count > max_files:
                checks["note"] = f"stopped at {max_files} files in {root.name}"
                break
            if not p.is_file():
                continue
            name = p.name.lower()
            if DOUBLE_EXT_RE.match(name):
                checks["double_extensions"] += 1
                events.append(("warning", "double_extension",
                               f"ملف بامتداد مزدوج: {p.name}", str(p)))
            if p.suffix.lower() in EXECUTABLE_EXTS:
                checks[f"executables_in_{root.name}"] =                     checks.get(f"executables_in_{root.name}", 0) + 1
                if datetime.now() - datetime.fromtimestamp(p.stat().st_mtime) < timedelta(days=7):
                    checks["new_executables_7d"] =                         checks.get("new_executables_7d", 0) + 1
                    events.append(("warning", "new_executable",
                                   f"تنفيذي جديد (7 أيام): {p.name}", str(p)))
    except PermissionError:
        checks["note"] = f"no read permission: {root}"


def _scan_startup(events: list) -> int:
    found = 0
    if platform.system() != "Windows":
        return 0
    try:
        import winreg
        for hive, path in [
            (winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE,
             r"Software\Microsoft\Windows\CurrentVersion\Run")]:
            try:
                with winreg.OpenKey(hive, path) as k:
                    i = 0
                    while True:
                        try:
                            name, val, _ = winreg.EnumValue(k, i)
                            i += 1
                            found += 1
                            if any(b in str(val).lower() for b in ("temp", "appdata", "downloads")):
                                events.append(("warning", "startup_entry",
                                               f"عنصر بدء مشبوه: {name} -> {val}", None))
                        except OSError:
                            break
            except OSError:
                pass
    except ImportError:
        pass
    return found


def _scan_hosts(events: list) -> int:
    hosts = Path(r"C:\Windows\System32\drivers\etc\hosts") if         platform.system() == "Windows" else Path("/etc/hosts")
    if not hosts.exists():
        return -1
    try:
        lines = hosts.read_text(encoding="utf-8", errors="replace").splitlines()
    except PermissionError:
        events.append(("info", "hosts", "لا يمكن قراءة hosts بدون Administrator", str(hosts)))
        return -1
    suspicious = [ln for ln in lines
                  if ln.strip() and not ln.strip().startswith("#")
                  and any(b in ln.lower() for b in HOSTS_BAD)]
    for ln in suspicious:
        events.append(("critical", "hosts_indicator",
                       f"مؤشر مشبوه في hosts: {ln.strip()[:80]}", str(hosts)))
    return len(lines)


def run_scan() -> dict:
    """فحص كامل - يكتشف ويُبلغ فقط، لا يحذف أو يعدّل أي شيء."""
    checks = {"double_extensions": 0, "new_executables_7d": 0}
    events: list = []

    home = Path.home()
    for d in ("Downloads", "Desktop"):
        p = home / d
        if p.exists():
            _scan_dir(p, checks, events)

    checks["startup_entries"] = _scan_startup(events)
    checks["hosts_lines"] = _scan_hosts(events)

    severity = "info"
    if any(e[0] == "critical" for e in events):
        severity = "critical"
    elif any(e[0] == "warning" for e in events):
        severity = "warning"

    for sev, cat, msg, path in events:
        db.add_security_event(sev, cat, msg, path)

    log.info("Scan complete: %s findings", len(events))
    return {"status": severity, "checks": checks, "findings":
            [{"severity": s, "category": c, "message": m, "path": p}
             for s, c, m, p in events]}
