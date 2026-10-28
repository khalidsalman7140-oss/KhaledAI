"""أخطاء مخصصة للمشروع - تُستخدم في كل المراحل القادمة."""


class KhaledAIError(Exception):
    """الخطأ الأساسي لكل أخطاء المشروع."""


class ConfigError(KhaledAIError):
    """فشل في تحميل الإعدادات أو ملف البيئة."""


class DatabaseError(KhaledAIError):
    """فشل في قاعدة البيانات."""


class HardwareNotAvailableError(KhaledAIError):
    """جهاز غير متوفر (Microphone / Camera)."""


class PermissionRequiredError(KhaledAIError):
    """العملية تحتاج صلاحية Windows أو Administrator."""
