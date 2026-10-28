"""Telegram اختياري - إن لم يُهيأ فلا يدّعي الإرسال أبدًا."""
import json
import urllib.parse
import urllib.request

import config
from app.core.logger import get_logger

log = get_logger("telegram")
_API = "https://api.telegram.org/bot{token}/{method}"


def _post(method: str, data: dict, timeout: int = 10) -> tuple:
    if not config.telegram_configured():
        return False, "Telegram Not Configured - اضبط TELEGRAM_BOT_TOKEN و TELEGRAM_CHAT_ID في .env"
    url = _API.format(token=config.TELEGRAM_BOT_TOKEN, method=method)
    body = urllib.parse.urlencode(data).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(
                url, data=body), timeout=timeout) as r:
            resp = json.loads(r.read())
        if resp.get("ok"):
            return True, "sent"
        return False, f"Telegram API error: {resp.get('description')}"
    except Exception as e:
        log.error("Telegram send failed: %s", e)
        return False, f"Telegram error: {e}"


def send_message(text: str) -> tuple:
    return _post("sendMessage", {"chat_id": config.TELEGRAM_CHAT_ID,
                                 "text": text[:4000]})


def send_photo(photo_path: str, caption: str = "") -> tuple:
    """إرسال صورة عبر multipart - يفشل بصدق إن تعذر."""
    import os
    if not os.path.isfile(photo_path):
        return False, f"ملف الصورة غير موجود: {photo_path}"
    if not config.telegram_configured():
        return False, "Telegram Not Configured"
    try:
        import mimetypes
        boundary = "----KhaledAIBoundary"
        with open(photo_path, "rb") as f:
            filedata = f.read()
        ctype = mimetypes.guess_type(photo_path)[0] or "image/jpeg"
        payload = (
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="chat_id"\r\n\r\n{config.TELEGRAM_CHAT_ID}\r\n'
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="caption"\r\n\r\n{caption}\r\n'
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="photo"; filename="{os.path.basename(photo_path)}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n"
        ).encode() + filedata + f"\r\n--{boundary}--\r\n".encode()
        url = _API.format(token=config.TELEGRAM_BOT_TOKEN, method="sendPhoto")
        req = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            resp = json.loads(r.read())
        return (bool(resp.get("ok")), "sent" if resp.get("ok")
                else f"Telegram error: {resp.get('description')}")
    except Exception as e:
        log.error("Telegram photo failed: %s", e)
        return False, f"Telegram error: {e}"


def send_security_alert(severity: str, message: str) -> tuple:
    return send_message(f"🛡️ Khaled AI Security [{severity.upper()}]\n{message}\n"
                        f"⏰ {__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S}")
