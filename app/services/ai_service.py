"""مزود AI مستقل - AI لا يُنفذ Windows مباشرة؛ يعطي Intent فقط للتحقق منه."""
import json
import urllib.request

import config
from app.core.logger import get_logger

log = get_logger("ai")

PROMPT = """حلل الأمر التالي وأعد JSON فقط بصيغة:
{"intent": "اسم النية", "params": {...}}
النوايا المتاحة: open_app, search_files, keyboard_type, screenshot,
volume_up, volume_down, show_desktop, unknown.
الأمر: """


def _ask_openai(text: str) -> str:
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps({"model": config.AI_MODEL or "gpt-4o-mini",
                         "messages": [{"role": "user", "content": PROMPT + text}],
                         "temperature": 0}).encode(),
        headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"]


def _ask_gemini(text: str) -> str:
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{config.AI_MODEL or 'gemini-1.5-flash'}:generateContent"
           f"?key={config.GEMINI_API_KEY}")
    req = urllib.request.Request(url, data=json.dumps(
        {"contents": [{"parts": [{"text": PROMPT + text}]}]}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read())
    return data["candidates"][0]["content"]["parts"][0]["text"]


def ai_to_intent(text: str):
    """يرجع Intent أو None - لا يُنفذ أي شيء أبدًا."""
    from app.services.command_engine import Intent, parse
    if not config.ai_configured():
        log.info("AI Not Configured - fallback to local parser")
        return None
    try:
        raw = (_ask_openai(text) if config.AI_PROVIDER == "openai"
               else _ask_gemini(text) if config.AI_PROVIDER == "gemini"
               else None)
        if raw is None:
            return None
        m = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        it = Intent(name=str(m.get("intent", "unknown")),
                    params=m.get("params") or {}, raw_text=text)
        from app.services.permission import classify
        it.level = classify(it.name)
        return it
    except Exception as e:
        log.error("AI error (%s) - fallback to local parser: %s",
                  config.AI_PROVIDER, e)
        return None
