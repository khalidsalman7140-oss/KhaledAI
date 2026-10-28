#!/usr/bin/env python3
"""Khaled AI Desktop Agent - نقطة التشغيل الرئيسية الكاملة.

المالك: Khaled Salman (© 2026)
التشغيل:  python app.py          (واجهة + خدمات خلفية)
          python app.py --check  (فحص سريع بدون واجهة - للاختبار)
"""
import sys
import threading
import time
import traceback

import config
from app.core import db
from app.core.errors import KhaledAIError
from app.core.logger import get_logger, setup_logging
from app.core.paths import ensure_directories, PROJECT_ROOT
from app.services.command_engine import CommandEngine
from app.services.executor import Executor
from app.services.service_base import ServiceState

log = get_logger("main")

_services = {}          # كل الخدمات الحية
_engine = None
_recorder = None
_tts = None
_dashboard = None
_stop_all = threading.Event()


def bootstrap() -> bool:
    try:
        created = ensure_directories()
        setup_logging()
        log.info("=" * 55)
        log.info("Khaled AI Desktop Agent v1.0 - Khaled Salman © 2026")
        if created:
            log.info("Created directories: %s", ", ".join(created))
        db.init_db()
        if db.get_setting("first_run") is None:
            db.set_setting("first_run", True)
            db.add_security_event("info", "system", "First run completed")
        for name, exe, aliases in [
                ("chrome", None, ["كروم", "المتصفح", "browser"]),
                ("vscode", None, ["كود", "vs code"]),
                ("explorer", None, ["مدير الملفات", "file explorer"])]:
            db.register_app(name, exe, aliases)
        from app.services.system_info import log_profile
        log_profile()
        log.info("Bootstrap OK")
        return True
    except Exception:
        print("[FATAL] bootstrap failed:")
        traceback.print_exc()
        return False


def _confirm_callback(intent) -> bool:
    """تأكيد المستخدم للأوامر CONFIRM - عبر Dashboard إن كانت مفتوحة."""
    if _dashboard is not None:
        return _dashboard.ask_confirm(intent)
    # بدون واجهة: لا تنفذ أوامر الخطر أبدًا تلقائيًا
    log.warning("CONFIRM required but no UI: auto-declined (%s)", intent.name)
    return False


def _on_emergency():
    log.warning("EMERGENCY STOP activated")
    emergency_stop()


def emergency_stop():
    """إيقاف كل الخدمات فورًا وتحرير كل الأجهزة."""
    _stop_all.set()
    for key in ("voice", "hand", "engine_thread", "scheduler",
                "hotkey", "clipboard", "tray"):
        svc = _services.get(key)
        if svc:
            try:
                if hasattr(svc, "stop"):
                    svc.stop()
            except Exception as e:
                log.error("stop %s: %s", key, e)
    if _recorder and _recorder.is_recording:
        _recorder.stop_recording()
    if _engine:
        _engine.stop()
    db.add_security_event("critical", "system", "Emergency stop executed")
    log.warning("All services stopped - devices released")


def start_services():
    """تشغيل الخدمات الخلفية المستقلة - تعطل واحدة لا تسقط البقية."""
    global _engine, _recorder, _tts
    executor = Executor(on_confirm=_confirm_callback, on_emergency=_on_emergency)
    _recorder = executor.recorder
    _services["executor"] = executor

    _engine = CommandEngine(executor.execute, confirm_callback=_confirm_callback)
    _services["engine"] = _engine

    def engine_loop():
        _engine.run_loop()
    et = threading.Thread(target=engine_loop, daemon=True, name="engine")
    et.start()
    _services["engine_thread"] = et

    # TTS
    from app.services.voice_service import TTSEngine
    _tts = TTSEngine()
    _services["tts"] = _tts
    log.info("TTS: %s", "available" if _tts.available() else "NOT available")

    # الصوت الخلفي (Wake Word) - يفشل بصدق إن غاب المايك
    from app.services.voice_service import VoiceService
    voice = VoiceService(_engine.queue, _tts, on_emergency=_on_emergency)
    voice.start()
    _services["voice"] = voice
    log.info("Voice service: %s", voice.get_state().value)

    # المجدول - يعلن التذكيرات صوتيًا عبر TTS
    from app.services.scheduler import Scheduler
    def _on_reminder(message):
        from app.services.responses import fusha_reply
        if _tts and _tts.available():
            _tts.speak(f"تذكير يا سيدي خالد: {message}")
        db.add_security_event("info", "reminder", message[:200])
    scheduler = Scheduler(on_reminder=_on_reminder)
    scheduler.start()
    _services["scheduler"] = scheduler
    executor.scheduler = scheduler

    # Hotkey عالمي Ctrl+Alt+K
    from app.services.hotkey import HotkeyService
    def _hotkey_wake():
        v = _services.get("voice")
        if v and v.get_state().value == "RUNNING":
            v.idle = False
            if _tts:
                from app.services.responses import fusha_wake
                _tts.speak(fusha_wake())
    hk = HotkeyService(_hotkey_wake)
    hk.start()
    _services["hotkey"] = hk

    # مدير الحافظة
    from app.services.clipboard_mgr import ClipboardManager
    clip = ClipboardManager()
    clip.start()
    _services["clipboard"] = clip

    # تحميل الإضافات
    from app.services.plugin_loader import PluginAPI, load_plugins
    api = PluginAPI(executor.register_command, db.get_setting,
                    db.set_setting, log)
    loaded = load_plugins(api)
    log.info("Plugins loaded: %s", loaded or "none")

    # System Tray
    from app.services.tray import TrayService
    tray = TrayService(
        on_show_dashboard=lambda: None,
        on_toggle_voice=_hotkey_wake,
        on_quit=_on_emergency)
    tray.start()
    _services["tray"] = tray

    # استعادة معايرة الماوس المحفوظة
    cal = db.get_setting("mouse_calibration")
    if cal:
        executor.mouse.calibrate(**{k: cal[k] for k in
                                    ("sensitivity", "dead_zone", "smoothing")
                                    if k in cal})
    return executor


def start_hand_control():
    """تشغيل التحكم باليد عند الطلب فقط - ويحرر الكاميرا عند الإيقاف."""
    if _services.get("hand") and        _services["hand"].get_state() == ServiceState.RUNNING:
        log.info("Hand control already running")
        return
    from app.services.camera_service import HandControlService
    svc = HandControlService(_services["executor"].mouse)
    svc.start()
    _services["hand"] = svc
    log.info("Hand control requested")


def run_dashboard(executor):
    global _dashboard
    try:
        import app.ui.dashboard as dash
        services = {
            "executor": executor, "engine": _engine, "tts": _tts,
            "voice": _services.get("voice"), "hand": _services.get("hand"),
            "start_voice": lambda: None,
            "start_hand": start_hand_control,
            "emergency": emergency_stop,
        }
        ui = dash.Dashboard(services)
        _dashboard = ui
        log.info("Dashboard opened")
        ui.run()
    except Exception as e:
        log.error("Dashboard unavailable (%s) - headless mode", e)
        headless_loop()


def headless_loop():
    """وضع بلا واجهة: يبقى عاملًا ويستقبل الأوامر من Queue فقط."""
    log.info("Headless mode - services running. Ctrl+C to exit.")
    try:
        while not _stop_all.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass


def main() -> int:
    if not bootstrap():
        return 1
    executor = start_services()

    if "--check" in sys.argv:
        time.sleep(2)  # إثبات عمل الخدمات
        log.info("CHECK MODE OK - engine=%s voice=%s",
                 _engine is not None,
                 _services.get("voice") and
                 _services["voice"].get_state().value)
        emergency_stop()
        return 0

    try:
        run_dashboard(executor)
    except KeyboardInterrupt:
        pass
    finally:
        emergency_stop()
        print("Khaled AI stopped. © 2026 Khaled Salman")
    return 0


if __name__ == "__main__":
    sys.exit(main())
