# Khaled AI Desktop Agent

مساعد Windows حقيقي يعمل بالصوت والكاميرا — مشروع المهندس **خالد سلمان** © 2026.

> الحالة الحالية: **Phase 1 — Core Foundation** (مكتمل و مختبر)
> المراحل التالية (Dashboard، الصوت، Computer Vision...) ستُضاف بالتتابع.

## التشغيل السريع (Windows)

```bat
setup_windows.bat    :: تثبيت المتطلبات (مرة واحدة)
run.bat              :: أو مباشرة:
python app.py
```

## التحقق من السلامة

```bat
python -m compileall .
python health_check.py
```

## ما الذي أنجزته Phase 1؟

| المكوّن | الوصف |
|---|---|
| `app.py` | نقطة التشغيل الرئيسية — تهيئة كاملة للنظام |
| `config.py` | إعدادات مركزية + قراءة `.env` (بدون Secrets في الكود) |
| `app/core/paths.py` | إنشاء تلقائي لكل المجلدات المطلوبة |
| `app/core/logger.py` | تسجيل موحد (ملف rotating + طرفية) في `logs/` |
| `app/core/db.py` | SQLite: settings, command_history, security_events, app_registry |
| `app/core/errors.py` | أخطاء مخصصة (`HardwareNotAvailableError`, `PermissionRequiredError`...) |
| `health_check.py` | فحص شامل: ملفات، مجلدات، DB، حزم |
| `setup_windows.bat` / `run.bat` | تشغيل بنقرة مزدوجة على Windows |

## بنية المشروع

```
KhaledAI/
├── app.py  config.py  requirements.txt  health_check.py
├── setup_windows.bat  run.bat  README.md  LICENSE  .env.example
├── app/core/        (paths, logger, db, errors)
├── data/            (قاعدة البيانات)
├── logs/            (السجلات - تُنشأ تلقائيًا)
├── screenshots/  recordings/  security_events/
├── assets/          (صورة المصمم khaled_salman.jpg + أصول أخرى)
├── tests/  docs/
```

## ملاحظات الأمان والخصوصية

- لا توجد أي مفاتيح API داخل الكود؛ كل شيء عبر `.env`.
- `.env` **لا يُضمَّن** في أي ملف ZIP.
- الحذف/الإيقاف/إعادة التشغيل ستحتاج تأكيدًا (Phase 14).
- الكاميرا والمايك لا يعملان إلا بصلاحيات Windows الصحيحة (Phase 22).


---

## الحالة النهائية: كل المراحل 1-23 مكتملة ✅

| المرحلة | المكوّن |
|---|---|
| 1 | الأساس: Config, Logging, SQLite, مجلدات تلقائية, health_check |
| 2 | Dashboard CustomTkinter: 4 تبويبات، كل زر وظيفي، زر المصمم (خالد سلمان © 2026) |
| 3-4 | صوت حقيقي: Wake Word خلفي "يا خالد"، رد فصيح، STT عربي/إنجليزي، TTS offline |
| 5 | محرك أوامر يفهم صياغات عربية متعددة + أوامر ماوس مطلقة ("حرك الماوس إلى 500 300") |
| 6 | Windows Integration: برامج، مجلدات، صوت، قفل/إيقاف/إعادة تشغيل |
| 7 | مدير ملفات: بحث/نسخ/نقل/حذف بتأكيد/حماية مسارات حساسة |
| 8-9 | كيبورد حقيقي (عربي عبر حافظة ctypes) + ماوس Windows حقيقي بمعايرة محفوظة |
| 10-11 | كاميرا MediaPipe (إيماءات كاملة، تحرير الجهاز) + لقطات وتسجيل شاشة REC |
| 12 | خدمات خلفية مستقلة بـ Threads/Queues/Events |
| 13 | AI Provider (OpenAI/Gemini - Intent فقط، لا تنفيذ مباشر) |
| 14-15 | مستويات أمان + Security Indicator Scanner (كشف بلا حذف) |
| 16 | Telegram اختياري صادق |
| 17-18 | SQLite + Privacy Center كامل |
| 19-20 | 16 اختبارًا ناجحًا + compileall نظيف |
| جديد 🎵 | ميزة الموسيقى: "شغل موسيقى" يشغل مقطوعة عشوائية من مجلد Music فعليًا |

## أوامر صوتية يفهمها (أمثلة)

- يا خالد ← افتح المتصفح / افتح VS Code / خذ لقطة شاشة
- ارفع الصوت / اكتم الصوت / اظهر سطح المكتب
- حرك الماوس إلى 500 300 / اضغط بالماوس
- اكتب مرحبا بالعالم / اضغط انتر / alt tab
- شغل موسيقى 🎵 / ابدأ تسجيل الشاشة / اوقف التسجيل
- ابحث عن ملف اسمه تقرير / انشئ مجلد جديد
- اطفئ الجهاز / اعد تشغيل الجهاز *(تتطلب تأكيدًا دائمًا)*

## صلاحيات Windows المطلوبة (Phase 22)

| الوظيفة | الصلاحية | كيف تمنحها |
|---|---|---|
| المايكروفون | إعدادات الخصوصية | Settings > Privacy > Microphone > ON |
| الكاميرا | إعدادات الخصوصية | Settings > Privacy > Camera > ON |
| إيقاف/إعادة تشغيل الجهاز | Administrator | زر يمين على run.bat > Run as administrator |
| التحكم بالصوت (pycaw) | لا صلاحية خاصة | pip install pycaw comtypes |
| جدار الحماية | إن استخدمت AI/Telegram | اسمح لـ python.exe |

## ملاحظات صدق تقنية

- **Wake Word**: العربية الفصحى Offline تحتاج نموذج Vosk Arabic (`pip install vosk` + تحميل النموذج).
  بدونه يعمل الاستماع المستمر السحابي تلقائيًا، والنظام يعلن ذلك بصدق.
- إن غاب المايكروفون أو الكاميرا: يعلن "Microphone/Camera Not Available" ولا يدّعي العكس.
- إن لم تضبط AI أو Telegram: يعمل النظام كاملًا بدونهما ويعلن "غير مهيأ".
- كشف HP جيل 11 وكرت 4GB يتم عبر WMI الحقيقي على جهازك، ويظهر في السجلات.


---

## الإصدار 1.1 — إضافات الخبير ✅

- 🔔 **محرك أتمتة**: "ذكرني بعد 10 دقائق..." — تذكيرات صوتية فصيحة في وقتها
- ⌨️ **Hotkey عالمي** Ctrl+Alt+K — توقظ المساعد من أي تطبيق
- 🗔 **System Tray** — يعمل بالخلفية بلا نافذة (pystray اختياري بصدق)
- 🗔 **مدير نوافذ**: "صغر كل النوافذ" / "ثبتها فوق" / snap يمين ويسار
- 📋 **مدير حافظة** بآخر 50 نسخة
- 🔌 **نظام Plugins** مع مثال جاهز (app/plugins/)
- 🚀 **إقلاع تلقائي مع Windows** (بموافقتك فقط — uninstall.bat يلغيه)
- 📦 **build.bat + KhaledAI.spec** — تحويل المشروع إلى exe قابل للبيع
