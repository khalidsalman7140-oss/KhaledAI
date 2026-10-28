"""ردود عربية فصحى راقية لكل نية - يتكلم المساعد بها ويرد فعليًا على كل أمر."""
from app.services.command_engine import normalize_arabic

_REPLIES_OK = {
    "open_app": "حاضرٌ سيدي خالد، قد فتحتُ {detail} في الحال.",
    "open_browser": "تمام، فتحتُ المتصفحَ لك يا سيدي.",
    "open_folder": "قد فتحتُ المجلدَ المطلوب.",
    "open_file_manager": "فتحتُ مديرَ الملفات.",
    "open_task_manager": "إليك مديرَ المهام يا سيدي.",
    "screenshot": "التقطتُ لقطةَ الشاشةِ وحفظتُها في مجلد اللقطات.",
    "start_screen_recording": "بدأتُ تسجيلَ الشاشةِ الآن، وسأُعلمُك عند انتهائه.",
    "stop_screen_recording": "أوقفتُ التسجيلَ وحفظتُ المقطع.",
    "volume_up": "رفعتُ مستوى الصوت.",
    "volume_down": "خفضتُ مستوى الصوت.",
    "volume_mute": "كتمتُ الصوت.",
    "show_desktop": "أظهرتُ سطحَ المكتب.",
    "close_window": "أغلقتُ النافذةَ النشطة.",
    "lock_windows": "سأقفلُ الجهازَ الآن، إلى اللقاء يا سيدي.",
    "shutdown": "سيتم إيقافُ تشغيلِ الجهازِ خلال دقيقة، احفظْ عملَك.",
    "restart": "سيتم إعادةُ تشغيلِ الجهازِ خلال دقيقة.",
    "search_files": "إليك نتائجَ البحث.",
    "create_folder": "أنشأتُ المجلدَ بنجاح.",
    "copy": "نقلتُ النسخةَ إلى وجهتها.",
    "move": "نقلتُ العنصرَ إلى وجهته.",
    "rename": "أعدتُ تسميةَ العنصر.",
    "delete": "حذفتُ العنصرَ بعد تأكيدِك.",
    "read_file": "إليك محتوى الملف.",
    "list_files": "إليك محتوياتُ المجلد.",
    "keyboard_type": "كتبتُ النصَّ في النافذةِ النشطة.",
    "keyboard_key": "نفذتُ ضغطةَ المفتاح.",
    "camera_snapshot": "التقطتُ صورةً من الكاميرا.",
    "play_music": "شغلتُ لك موسيقى رائعة يا سيدي، استمتع.",
    "remind": "حاضر، سأذكّرك في الموعد.",
    "minimize_all": "صغّرتُ كل النوافذ.",
    "always_on_top": "ثبّتُ النافذةَ أعلى الكل.",
    "snap_left": "ثبّتُ النافذةَ في النصف الأيسر.",
    "snap_right": "ثبّتُ النافذةَ في النصف الأيمن.",
    "unknown": "عذرًا يا سيدي، لم أفهمْ طلبَك تمامًا، هل يمكنك إعادةُ الصياغة؟",
}

_REPLIES_FAIL = {
    "volume_up": "تعذر التحكم بالصوت؛ يتطلب الأمر نظامَ Windows ومكتبة pycaw.",
    "shutdown": "تعذر إيقاف التشغيل؛ قد تحتاج صلاحيةَ المسؤول Administrator.",
    "restart": "تعذرت إعادة التشغيل؛ قد تحتاج صلاحيةَ المسؤول Administrator.",
    "camera_snapshot": "الكاميرا غير متاحة؛ تحقق من توصيلها ومن صلاحيتها في إعدادات Windows.",
    "search_files": "لم أجد شيئًا يطابق بحثَك.",
}


def fusha_reply(intent_name: str, ok: bool, detail: str = "") -> str:
    """رد فصيح حقيقي على كل أمر - نجاحًا كان أم فشلًا."""
    if ok:
        base = _REPLIES_OK.get(intent_name)
        if base:
            return base.format(detail=detail)
        return f"تمّ يا سيدي خالد. {detail}".strip()
    base = _REPLIES_FAIL.get(intent_name)
    if base:
        return base
    return f"عذرًا يا سيدي، تعذر تنفيذُ الطلب. {detail}".strip()


def fusha_greeting() -> str:
    return "أهلًا بك يا سيدي خالد، نظامُ خالد للذكاء الاصطناعي في خدمتك."


def fusha_wake() -> str:
    return "تفضل يا سيدي خالد، كيف يمكنني خدمتُك؟"
