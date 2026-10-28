"""الإعدادات المركزية لـ Khaled AI Desktop Agent.

كل قيمة يمكن تجاوزها من ملف .env (انظر .env.example).
لا تضع أي Secrets داخل هذا الملف.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

APP_NAME = "Khaled AI"
APP_VERSION = "0.1.0"
OWNER_NAME = "Khaled Salman"
COPYRIGHT = "© 2026 Khaled Salman"

# ---------- Wake word / Voice ----------
WAKE_WORD = os.getenv("WAKE_WORD", "يا خالد")
VOICE_LANGUAGE = os.getenv("VOICE_LANGUAGE", "ar-SA")
SUPPORTED_LANGUAGES = ["ar-SA", "ar-EG", "en-US"]

# ---------- AI (اختياري - المرحلة 13) ----------
AI_PROVIDER = os.getenv("AI_PROVIDER", "none")  # none / openai / gemini / openrouter
AI_MODEL = os.getenv("AI_MODEL", "")
# المفاتيح تُقرأ من البيئة فقط - لا تُخزن في الكود أو القاعدة
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

def ai_configured() -> bool:
    """هل تم إعداد مزود AI فعليًا؟"""
    if AI_PROVIDER == "openai":
        return bool(OPENAI_API_KEY)
    if AI_PROVIDER == "gemini":
        return bool(GEMINI_API_KEY)
    if AI_PROVIDER == "openrouter":
        return bool(OPENROUTER_API_KEY)
    return False

# ---------- Telegram (اختياري - المرحلة 16) ----------
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def telegram_configured() -> bool:
    return bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)

# ---------- Privacy toggles (المرحلة 18) ----------
PRIVACY_DEFAULTS = {
    "microphone": True,
    "camera": True,
    "screen_recording": True,
    "screenshots": True,
    "logging": True,
    "telegram": True,
    "ai_cloud": False,
    "memory": True,
}
