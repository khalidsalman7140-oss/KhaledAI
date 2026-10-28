"""نظام تسجيل موحد: ملف + طرفية، مع rotation لتجنب ملفات ضخمة."""
import logging
import sys
from logging.handlers import RotatingFileHandler

from .paths import LOGS_DIR, ensure_directories

_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_initialized = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """يهيئ التسجيل مرة واحدة فقط ويعيد الـ logger الرئيسي."""
    global _initialized
    root = logging.getLogger("khaled_ai")
    if _initialized:
        return root

    ensure_directories()
    root.setLevel(level)
    root.propagate = False

    formatter = logging.Formatter(_FORMAT)

    file_handler = RotatingFileHandler(
        LOGS_DIR / "khaled_ai.log",
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root.addHandler(console_handler)

    _initialized = True
    return root


def get_logger(name: str) -> logging.Logger:
    """يعيد logger فرعي تحت khaled_ai."""
    setup_logging()
    return logging.getLogger(f"khaled_ai.{name}")
