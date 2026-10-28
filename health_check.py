#!/usr/bin/env python3
"""فحص صحة النظام: يتحقق من البنية والإعدادات وقاعدة البيانات والحزم.

التشغيل: python health_check.py
الخروج: 0 = سليم، 1 = توجد مشاكل.
"""
import importlib
import logging
import os
import sqlite3
import sys

logging.getLogger("khaled_ai").setLevel(logging.WARNING)

REQUIRED_PACKAGES = {
    "customtkinter": "UI (Phase 2)",
    "cv2":           "Camera + CV (Phase 10)",
    "mediapipe":     "Hand tracking (Phase 10)",
    "pyautogui":     "Mouse/Keyboard (Phase 8-9)",
    "pynput":        "Keyboard/Mouse hooks",
    "speech_recognition": "STT (Phase 4)",
    "pyttsx3":       "TTS (Phase 4)",
    "PIL":           "Image handling (Phase 11)",
    "mss":           "Screenshot (Phase 11)",
    "dotenv":        "Environment config",
}

REQUIRED_FILES = [
    "app.py", "config.py", "requirements.txt",
    ".env.example", "README.md", "LICENSE",
    "setup_windows.bat", "run.bat", "health_check.py",
]
REQUIRED_DIRS = ["app", "data", "logs", "screenshots", "recordings",
                 "security_events", "assets", "tests", "docs"]

problems = []
warnings = []
ok_items = []


def check(label, condition, problem_msg, warning=False):
    if condition:
        ok_items.append(label)
    elif warning:
        warnings.append(f"{label}: {problem_msg}")
    else:
        problems.append(f"{label}: {problem_msg}")


print("=" * 60)
print("KHALED AI - HEALTH CHECK")
print("=" * 60)

# 1) Python version
check("Python >= 3.10", sys.version_info >= (3, 10),
      f"Python {sys.version_info.major}.{sys.version_info.minor} detected")

# 2) الملفات والمجلدات
for f in REQUIRED_FILES:
    check(f"file {f}", os.path.isfile(f), "missing")
for d in REQUIRED_DIRS:
    check(f"dir {d}", os.path.isdir(d), "missing")

# 3) المجلدات تُنشأ تلقائيًا إن لزم
try:
    from app.core.paths import ensure_directories, DB_PATH
    ensure_directories()
    ok_items.append("auto directory creation")
except Exception as e:
    problems.append(f"directory creation failed: {e}")
    DB_PATH = None

# 4) قاعدة البيانات
if DB_PATH is not None:
    try:
        from app.core.db import init_db, get_setting, set_setting, log_command
        init_db()
        logging.getLogger("khaled_ai").setLevel(logging.WARNING)
        set_setting("health_check", "ok")
        assert get_setting("health_check") == "ok"
        rid = log_command("health_check", "self test", "health_check",
                          "success", "db read/write verified")
        conn = sqlite3.connect(DB_PATH)
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        conn.close()
        needed = {"settings", "command_history",
                  "security_events", "app_registry"}
        check("database tables", needed.issubset(tables),
              f"missing tables: {needed - tables}")
        conn2 = sqlite3.connect(DB_PATH)
        conn2.execute("DELETE FROM command_history WHERE id = ?", (rid,))
        conn2.commit(); conn2.close()
    except Exception as e:
        problems.append(f"database error: {e}")

# 5) الحزم المطلوبة
print("\n--- Packages ---")
for pkg, purpose in REQUIRED_PACKAGES.items():
    try:
        mod = importlib.import_module(pkg)
        ver = getattr(mod, "__version__", "installed")
        print(f"  [OK]   {pkg:20s} ({purpose}) - {ver}")
    except ImportError:
        print(f"  [MISS] {pkg:20s} ({purpose}) - run: pip install -r requirements.txt")

# 6) ملف البيئة
if os.path.isfile(".env"):
    print("\n[INFO] .env found - private config active (not included in zip)")
else:
    print("\n[INFO] .env not found - copy .env.example to .env if needed")

print("\n--- Summary ---")
for item in ok_items:
    print(f"  [OK]   {item}")
for wmsg in warnings:
    print(f"  [WARN] {wmsg}")
for p in problems:
    print(f"  [FAIL] {p}")

print()
if problems:
    print(f"RESULT: FAILED ({len(problems)} problem(s))")
    sys.exit(1)
print("RESULT: HEALTHY" + (f" ({len(warnings)} warning(s))" if warnings else ""))
sys.exit(0)
