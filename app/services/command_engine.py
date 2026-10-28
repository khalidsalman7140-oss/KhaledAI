"""محرك الأوامر: Voice -> STT -> Parser -> Intent -> Permission -> Action -> Result.

يفهم اختلاف الصياغة العربية والإنجليزية، ويطبيع النص العربي قبل المطابقة.
"""
import queue
import re
import unicodedata
from dataclasses import dataclass, field

from app.core import db
from app.core.logger import get_logger
from app.services.permission import Level, classify

log = get_logger("commands")


def normalize_arabic(text: str) -> str:
    """إزالة التشكيل وتطبيع الأحرف العربية للمطابقة المرنة."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = (text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
                .replace("ى", "ي").replace("ة", "ه")
                .replace("ؤ", "و").replace("ئ", "ي"))
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass
class Intent:
    name: str
    params: dict = field(default_factory=dict)
    raw_text: str = ""
    level: Level = Level.SAFE


# كل نمط: (اسم intent, regex على النص المطبع, أسماء المجموعات)
_PATTERNS = [
    ("open_app", r"^(افتح|شغل|ابدا|حاضر افتح)\s+(.+)$", ["app"]),
    ("open_browser", r"(افتح|شغل)\s+(المتصفح|الانترنت|كروم|chrome|browser)", []),
    ("open_folder", r"^(افتح|اعرض)\s+(سطح المكتب|التحميلات|المستندات|الصور|الفيديو|الموسيقي|الموسيقى)", ["folder"]),
    ("open_file_manager", r"(مدير الملفات|الملفات|فایل|file explorer|explorer)", []),
    ("open_task_manager", r"(مدير المهام|task manager)", []),
    ("screenshot", r"(لقطه شاشه|خذ.*صور|screenshot|اسكرين)", []),
    ("start_screen_recording", r"(ابدا|شغل|سجل)\s+(تسجيل|تسجيل الشاشه|شاشه)", []),
    ("stop_screen_recording", r"(اوقف|ايقاف|وقف)\s+.*(تسجيل|تسجيل الشاشه)", []),
    ("volume_up", r"(ارفع|زود|علي)\s+(الصوت|الصوتيه)", []),
    ("volume_down", r"(اخفض|قلل|نقص)\s+(الصوت|الصوتيه)", []),
    ("volume_mute", r"(اكتم|اسكت|قطع)\s+(الصوت|الصوتيه)|(mute|صامت)", []),
    ("show_desktop", r"(اظهر|اعرض)\s+سطح المكتب|desktop", []),
    ("close_window", r"(اغلق|اقفل)\s+(النافذه|البرنامج|الشاشه)|close window", []),
    ("lock_windows", r"(اقفل|اغلق)\s+(الجهاز|الكمبيوتر|النوافذ)|(lock)", []),
    ("shutdown", r"(اطفي|اغلق|وقف)\s+(الجهاز|الكمبيوتر)|(shutdown)", []),
    ("restart", r"(اعد تشغيل|ريستارت|restart)\s*(الجهاز|الكمبيوتر)?", []),
    ("search_files", r"(ابحث|دور|لاقي)\s+(?:عن\s+)?(.+)", ["query"]),
    ("create_folder", r"(انشئ|اعمل|سوي)\s+(مجلد|فولدر)\s*(\S+)?", ["name"]),
    ("delete", r"(احذف|امسح)\s+(.+)", ["target"]),
    ("rename", r"(اعد تسميه|غير اسم)\s+(.+?)\s+(الي|الى)\s+(.+)$", ["src", "dst"]),
    ("mouse_move", r"(?:حرك|انقل)\s+الماوس\s+(?:الي|الى)\s+(\d+)\s+(\d+)", ["x", "y"]),
    ("mouse_click", r"(?:اضغط|دوس)\s+بالماوس|click", []),
    ("play_music", r"(?:شغل|عجب|حط)\s+(?:موسيقي|موسيقى|اغاني|اغنيه|اناشيد|music|song)|موسيقي", []),
    ("copy", r"(انسخ|كوبي)\s+(.+?)\s+(الي|الى)\s+(.+)$", ["src", "dst"]),
    ("move", r"(انقل|حرك)\s+(.+?)\s+(الي|الى)\s+(.+)$", ["src", "dst"]),
    ("read_file", r"(اقرا|اقرأ|راني)\s+(ملف|الملف)?\s*(.+)", ["path"]),
    ("list_files", r"(عرض|اعرض|القايمه)\s+(الملفات|المجلدات)|list files", []),
    ("keyboard_type", r"(اكتب|اطبع)\s+(.+)", ["text"]),
    ("keyboard_key", r"(اضغط|دوس)\s+(enter|esc|escape|backspace|alt tab|entab|انتر|رجوع)", ["key"]),
    ("remind", r"(?:ذكرني|ذكيره|فكرني)", []),
    ("minimize_all", r"(?:صغر|صغار|اخفض)\s+كل\s+(?:النوافذ|الشاشات)|minimize all", []),
    ("minimize_active", r"(?:صغر|طي)\s+(?:النافذه|الشاشه)", []),
    ("always_on_top", r"(?:ثبت|خليك).*?(?:فوق|اعلي)", []),
    ("snap_left", r"(?:ثبت|حط).*?(?:يسار)", []),
    ("snap_right", r"(?:ثبت|حط).*?(?:يمين)", []),
    ("paste_clipboard", r"(?:الصق|الصاق)", []),
    ("emergency_stop", r"(ايقاف طارئ|وقف كل شي|stop everything)", []),
    ("unknown", r".*", []),
]


def parse(text: str) -> Intent:
    """يحلل النص الخام إلى Intent - يفهم صياغات عربية متعددة."""
    raw = (text or "").strip()
    norm = normalize_arabic(raw)
    for name, pattern, groups in _PATTERNS:
        m = re.search(pattern, norm)
        if m:
            params = {}
            g = list(m.groups())
            # تجاهlue group "افتح" الأول للأنماط التي تبدأ بفعل
            if g and g[0] in ("افتح", "شغل", "ابدا", "اعرض", "اظهر",
                              "ارفع", "اخفض", "اكتم", "اوقف", "اغلق",
                              "اقفل", "اطفئ", "اضغط", "دوس", "انشئ",
                              "اعمل", "سوي", "احذف", "امسح", "زود",
                              "علي", "قلل", "نقص", "اسكت", "قطع",
                              "ابحث", "دور", "لاقي", "اقرا", "اكتب",
                              "اطبع", "انقل", "حرك", "سجل"):
                g = g[1:]
            for i, key in enumerate(groups):
                if i < len(g) and g[i]:
                    params[key] = g[i].strip()
            it = Intent(name=name, params=params, raw_text=raw)
            it.level = classify(name)
            return it
    return Intent(name="unknown", raw_text=raw, level=Level.CONFIRM)


class CommandEngine:
    """يستهلك أوامر من Queue، يتحقق من الأذونات، ينفذ، يسجل النتيجة."""

    def __init__(self, executor, confirm_callback=None):
        """executor: دالة (intent)->(ok, detail). confirm_callback: دالة (intent)->bool."""
        self.queue: "queue.Queue[Intent]" = queue.Queue()
        self.executor = executor
        self.confirm_callback = confirm_callback or (lambda it: False)
        self._stop = False
        self.last_command = ""

    def submit(self, intent: Intent):
        self.queue.put(intent)

    def handle_one(self, intent: Intent) -> tuple:
        """ينفذ أمرًا واحدًا مع كامل مسار الأمان. يعيد (ok, message)."""
        self.last_command = intent.raw_text
        if intent.level is Level.BLOCKED:
            db.log_command("engine", intent.raw_text, intent.name, "denied",
                           "BLOCKED by security policy")
            return False, "هذا الأمر محظور لأسباب أمنية"
        if intent.level is Level.AUTHENTICATE:
            db.log_command("engine", intent.raw_text, intent.name, "denied",
                           "authentication required")
            return False, "هذا الأمر يحتاج توثيقًا"
        if intent.level is Level.CONFIRM:
            allowed = False
            try:
                allowed = bool(self.confirm_callback(intent))
            except Exception as e:
                log.error("Confirm callback error: %s", e)
            if not allowed:
                db.log_command("engine", intent.raw_text, intent.name,
                               "denied", "user declined")
                return False, "تم إلغاء الأمر - لم يتم التأكيد"
        try:
            ok, detail = self.executor(intent)
        except Exception as e:
            log.exception("Execution failed: %s", e)
            db.log_command("engine", intent.raw_text, intent.name, "failed", str(e))
            return False, f"فشل التنفيذ: {e}"
        db.log_command("engine", intent.raw_text, intent.name,
                       "success" if ok else "failed", detail)
        return ok, detail

    def run_loop(self):
        """حلقة مستمرة للخدمة الخلفية."""
        log.info("Command engine loop started")
        while not self._stop:
            try:
                intent = self.queue.get(timeout=0.5)
            except queue.Empty:
                continue
            self.handle_one(intent)
        log.info("Command engine loop stopped")

    def stop(self):
        self._stop = True
