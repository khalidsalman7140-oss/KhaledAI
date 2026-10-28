"""اختبارات حقيقية للنواة: تطبيع عربي، محرك الأوامر، أذونات، ملفات، ماسح أمني."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.command_engine import normalize_arabic, parse
from app.services.permission import Level, classify
from app.services import file_manager, responses
from app.core import db

def setUpModule():
    db.init_db()


class TestArabic(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_arabic("  يَا خَالِد  "), "يا خالد")
        self.assertEqual(normalize_arabic("إفتح"), "افتح")
        self.assertEqual(normalize_arabic("المتصفح"), "المتصفح")

    def test_parse_open_browser_variants(self):
        for txt in ["افتح المتصفح", "شغل كروم", "حاضر افتح المتصفح"]:
            it = parse(txt)
            self.assertIn(it.name, ("open_app", "open_browser"), txt)
            self.assertEqual(it.level, Level.SAFE)

    def test_parse_security_levels(self):
        self.assertEqual(parse("احذف ملف.pdf").level, Level.CONFIRM)
        self.assertEqual(parse("اطفئ الجهاز").level, Level.CONFIRM)
        self.assertEqual(parse("خذ لقطة شاشة").level, Level.SAFE)
        self.assertEqual(parse("حرك الماوس الي 100 200").name, "mouse_move")
        mv = parse("حرك الماوس الي 100 200")
        self.assertEqual((mv.params["x"], mv.params["y"]), ("100", "200"))

    def test_parse_keyboard_and_typing(self):
        it = parse("اكتب مرحبا بالعالم")
        self.assertEqual(it.name, "keyboard_type")
        self.assertEqual(it.params["text"], "مرحبا بالعالم")
        self.assertEqual(parse("اضغط انتر").name, "keyboard_key")

    def test_parse_shutdown_confirm(self):
        self.assertEqual(parse("اطفئ الجهاز").name, "shutdown")
        self.assertEqual(parse("اعد تشغيل الجهاز").name, "restart")
        self.assertEqual(parse("اقفل الجهاز").name, "lock_windows")

    def test_blocked(self):
        it = parse("نفذ سكربت مجهول")
        self.assertNotEqual(it.level, Level.SAFE)


class TestPermissions(unittest.TestCase):
    def test_known_and_default(self):
        self.assertEqual(classify("screenshot"), Level.SAFE)
        self.assertEqual(classify("delete"), Level.CONFIRM)
        self.assertEqual(classify("format_disk"), Level.BLOCKED)
        self.assertEqual(classify("never_seen_intent"), Level.CONFIRM)


class TestFusha(unittest.TestCase):
    def test_replies(self):
        self.assertIn("المتصفح", responses.fusha_reply("open_browser", True))
        self.assertIn("عذرًا", responses.fusha_reply("unknown", False))
        self.assertIn("يا سيدي", responses.fusha_wake())


class TestFileManager(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="khaled_test_"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_create_search_rename_delete(self):
        ok, _ = file_manager.create_folder("docs", str(self.tmp))
        self.assertTrue(ok)
        f = self.tmp / "docs" / "report.txt"
        f.write_text("hello khaled", encoding="utf-8")
        ok, found = file_manager.search("report", str(self.tmp))
        self.assertTrue(ok)
        self.assertTrue(any("report.txt" in x for x in found))
        ok, _ = file_manager.rename(str(f), "report2.txt")
        self.assertTrue((self.tmp / "docs" / "report2.txt").exists())
        # الحذف بدون تأكيد مرفوض
        ok, msg = file_manager.delete(str(self.tmp / "docs" / "report2.txt"))
        self.assertFalse(ok)
        # مع تأكيد ينفذ
        ok, _ = file_manager.delete(str(self.tmp / "docs" / "report2.txt"),
                                    confirmed=True)
        self.assertTrue(ok)

    def test_sensitive_protected(self):
        ok, msg = file_manager.delete("C:/Windows/System32/x.dll",
                                      confirmed=True)
        self.assertFalse(ok)
        self.assertIn("حساس", msg)

    def test_read_missing(self):
        ok, msg = file_manager.read_text_file(str(self.tmp / "nope.txt"))
        self.assertFalse(ok)


class TestDatabase(unittest.TestCase):
    def test_roundtrip(self):
        db.set_setting("test_key", {"a": 1})
        self.assertEqual(db.get_setting("test_key"), {"a": 1})
        rid = db.log_command("test", "افتح المتصفح", "open_app", "success")
        self.assertIsInstance(rid, int)
        db.add_security_event("info", "test", "unit test event")
        evs = db.get_security_events(5)
        self.assertTrue(any(e["message"] == "unit test event" for e in evs))


class TestSecurityScanner(unittest.TestCase):
    def test_detects_double_extension(self):
        from app.services import security_scanner as sc
        tmp = Path(tempfile.mkdtemp(prefix="khaled_scan_"))
        (tmp / "invoice.pdf.exe").write_text("MZ")
        (tmp / "notes.txt").write_text("hi")
        events = []
        sc._scan_dir(tmp, {"double_extensions": 0}, events)
        self.assertEqual(len([e for e in events
                              if e[1] == "double_extension"]), 1)
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


class TestEngineFlow(unittest.TestCase):
    def test_confirm_required(self):
        from app.services.command_engine import CommandEngine
        eng = CommandEngine(lambda it: (True, "done"),
                            confirm_callback=lambda it: False)
        ok, msg = eng.handle_one(parse("اطفئ الجهاز"))
        self.assertFalse(ok)  # رُفض لأن المستخدم لم يؤكد

    def test_confirm_accepted(self):
        from app.services.command_engine import CommandEngine
        eng = CommandEngine(lambda it: (True, "done"),
                            confirm_callback=lambda it: True)
        ok, _ = eng.handle_one(parse("خذ لقطة شاشة"))
        self.assertTrue(ok)

    def test_blocked_denied(self):
        from app.services.command_engine import CommandEngine
        eng = CommandEngine(lambda it: (True, "x"))
        it = parse("anything")
        it.name = "format_disk"
        it.level = Level.BLOCKED
        ok, _ = eng.handle_one(it)
        self.assertFalse(ok)




class TestNewFeatures(unittest.TestCase):
    def test_scheduler_reminder_parse(self):
        from app.services.scheduler import parse_schedule_text
        r = parse_schedule_text("ذكرني بعد 10 دقائق ان اغلق الجهاز")
        self.assertIsNotNone(r)
        self.assertEqual(r["delay"], 600)
        r2 = parse_schedule_text("remind me in 5 minutes")
        self.assertIsNotNone(r2)

    def test_scheduler_fire(self):
        from app.services.scheduler import Scheduler
        fired = []
        sch = Scheduler(on_reminder=lambda m: fired.append(m))
        sch.add_reminder(0, "تجربة")
        import threading, time
        th = threading.Thread(target=sch.run, daemon=True)
        th.start()
        time.sleep(1.2)
        sch.stop()
        self.assertIn("تجربة", fired)

    def test_new_intents(self):
        self.assertEqual(parse("ذكرني بعد 5 دقائق").name, "remind")
        self.assertEqual(parse("صغر كل النوافذ").name, "minimize_all")
        self.assertEqual(parse("ثبت النافذة فوق").name, "always_on_top")
        self.assertEqual(parse("الصق").name, "paste_clipboard")
        self.assertEqual(parse("ثبتها بالنص اليمين").name, "snap_right")

    def test_custom_plugin_command(self):
        from app.services.executor import Executor
        ex = Executor()
        ex.register_command("tell_time", lambda it: (True, "12:00"))
        from app.services.command_engine import Intent
        ok, msg = ex.execute(Intent("tell_time"))
        self.assertTrue(ok)

    def test_autostart_api(self):
        from app.services import autostart
        self.assertIsInstance(autostart.is_autostart_enabled(), bool)


if __name__ == "__main__":
    unittest.main(verbosity=2)
