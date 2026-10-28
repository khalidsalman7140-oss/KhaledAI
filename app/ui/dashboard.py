"""Dashboard CustomTkinter حقيقية - كل زر يقود وظيفة حقيقية، لا أزرار شكلية."""
import threading
import tkinter as tk
from tkinter import messagebox

from app.core import db, privacy
from app.core.logger import get_logger
from app.services.permission import Level
from app.services.service_base import ServiceState

log = get_logger("ui")

try:
    import customtkinter as ctk
    HAS_CTK = True
except ImportError:
    HAS_CTK = False

STATES_AR = {"STOPPED": "متوقف", "STARTING": "يبدأ", "RUNNING": "يعمل",
             "ERROR": "خطأ", "IDLE": "خامل", "ON": "مفعّل", "OFF": "معطّل",
             "REC": "● يسجل", "NOT CONFIGURED": "غير مهيأ"}


class Dashboard:
    """واجهة التحكم والإعدادات - تفتح من app.py وتعمل مع الخدمات الخلفية."""

    def __init__(self, services: dict):
        """services: dict من app.py يحوي كل الخدمات والوظائف."""
        if not HAS_CTK:
            raise RuntimeError(
                "customtkinter غير مثبت - ثبّته: pip install customtkinter")
        self.svcs = services
        self.executor = services["executor"]
        self.engine = services["engine"]

        ctk.set_appearance_mode(db.get_setting("theme", "dark"))
        ctk.set_default_color_theme("blue")
        self.root = ctk.CTk()
        self.root.title("Khaled AI - Khaled Salman © 2026")
        self.root.geometry("980x640")

        self._build()
        self._tick()

    # ---------- بناء الواجهة ----------
    def _build(self):
        top = ctk.CTkFrame(self.root)
        top.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(top, text="KHALED AI", font=("Segoe UI", 26, "bold")
                     ).pack(side="left", padx=10)
        self.lbl_status = ctk.CTkLabel(top, text="النظام: يعمل",
                                       font=("Segoe UI", 14))
        self.lbl_status.pack(side="left", padx=20)
        self.btn_emergency = ctk.CTkButton(
            top, text="⛔ إيقاف طارئ", fg_color="#b00020",
            hover_color="#ff1744", command=self.emergency_stop)
        self.btn_emergency.pack(side="right", padx=10)

        tabs = ctk.CTkTabview(self.root)
        tabs.pack(fill="both", expand=True, padx=10, pady=5)
        self.tab_main = tabs.add("الرئيسية")
        self.tab_priv = tabs.add("الخصوصية")
        self.tab_log = tabs.add("السجلات")
        self.tab_set = tabs.add("الإعدادات")
        tabs.set("الرئيسية")

        self._build_main(self.tab_main)
        self._build_privacy(self.tab_priv)
        self._build_logs(self.tab_log)
        self._build_settings(self.tab_set)

    def _status_row(self, parent, name: str, key: str, row: int):
        ctk.CTkLabel(parent, text=name, font=("Segoe UI", 14)
                     ).grid(row=row, column=0, sticky="w", padx=12, pady=4)
        lbl = ctk.CTkLabel(parent, text="—", font=("Segoe UI", 14, "bold"))
        lbl.grid(row=row, column=1, sticky="w", padx=12)
        self.status_labels[key] = lbl
        return lbl

    def _build_main(self, tab):
        self.status_labels = {}
        grid = ctk.CTkFrame(tab)
        grid.pack(fill="x", padx=8, pady=8)
        for col in range(4):
            grid.columnconfigure(col, weight=1)

        items = [("الميكروفون", "microphone"), ("الكاميرا", "camera"),
                 ("الصوت TTS", "voice"), ("التحكم باليد", "hand"),
                 ("الماوس", "mouse"), ("الإنترنت", "internet"),
                 ("الذكاء الاصطناعي", "ai"), ("تيليجرام", "telegram"),
                 ("تسجيل الشاشة", "recording"), ("الأمان", "security")]
        for i, (name, key) in enumerate(items):
            self._status_row(grid, name, key, i % 5)
            if i >= 5:
                self._status_row(grid, name, key, i % 5)
        # إعادة ترتيب صحيح: عمودان
        for widget in grid.winfo_children():
            widget.grid_forget()
        for i, (name, key) in enumerate(items):
            r, c = i % 5, (i // 5) * 2
            ctk.CTkLabel(grid, text=name, font=("Segoe UI", 14)
                         ).grid(row=r, column=c, sticky="w", padx=12, pady=4)
            lbl = ctk.CTkLabel(grid, text="—", font=("Segoe UI", 14, "bold"))
            lbl.grid(row=r, column=c + 1, sticky="w", padx=8)
            self.status_labels[key] = lbl

        ctk.CTkLabel(tab, text="آخر أمر:", font=("Segoe UI", 13)
                     ).pack(anchor="w", padx=14)
        self.lbl_last = ctk.CTkLabel(tab, text="—", font=("Segoe UI", 13))
        self.lbl_last.pack(anchor="w", padx=24)

        btns = ctk.CTkFrame(tab)
        btns.pack(fill="x", padx=8, pady=10)
        ctk.CTkButton(btns, text="🎤 بدء الاستماع",
                      command=lambda: self.start_service("voice")
                      ).pack(side="left", padx=5)
        ctk.CTkButton(btns, text="✋ التحكم باليد",
                      command=self.toggle_hand
                      ).pack(side="left", padx=5)
        ctk.CTkButton(btns, text="📸 لقطة شاشة",
                      command=self.do_screenshot
                      ).pack(side="left", padx=5)
        self.btn_rec = ctk.CTkButton(btns, text="⏺ تسجيل الشاشة",
                                     command=self.toggle_recording)
        self.btn_rec.pack(side="left", padx=5)
        ctk.CTkButton(btns, text="🛡️ فحص أمني",
                      command=self.run_security_scan
                      ).pack(side="left", padx=5)
        ctk.CTkButton(btns, text="📷 لقطة كاميرا",
                      command=self.do_camera_snapshot
                      ).pack(side="left", padx=5)
        ctk.CTkButton(btns, text="👤 المصمم",
                      command=self.show_designer
                      ).pack(side="right", padx=5)

        self.entry_cmd = ctk.CTkEntry(tab, placeholder_text="أمر نصي... مثال: افتح المتصفح")
        self.entry_cmd.pack(fill="x", padx=14, pady=6)
        self.entry_cmd.bind("<Return>", self.run_typed_command)

    def _build_privacy(self, tab):
        import config
        self.privacy_vars = {}
        frame = ctk.CTkScrollableFrame(tab)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        names = {"microphone": "الميكروفون", "camera": "الكاميرا",
                 "screen_recording": "تسجيل الشاشة", "screenshots": "لقطات الشاشة",
                 "logging": "السجلات", "telegram": "تيليجرام",
                 "ai_cloud": "AI السحابي", "memory": "الذاكرة/السجل"}
        status = privacy.get_status()
        for i, (key, label) in enumerate(names.items()):
            var = tk.BooleanVar(value=bool(status.get(key, True)))
            self.privacy_vars[key] = var
            ctk.CTkCheckBox(frame, text=label, variable=var,
                            command=lambda k=key, v=var:
                            privacy.set_enabled(k, v.get())
                            ).grid(row=i, column=0, sticky="w", padx=8, pady=4)
            ctk.CTkButton(frame, text="مسح البيانات", width=110,
                          command=lambda k=key: self.clear_privacy(k)
                          ).grid(row=i, column=1, padx=6)
            ctk.CTkButton(frame, text="فتح المجلد", width=110,
                          command=lambda k=key: self.open_privacy_folder(k)
                          ).grid(row=i, column=2, padx=6)

    def _build_logs(self, tab):
        self.log_box = ctk.CTkTextbox(tab, font=("Consolas", 12))
        self.log_box.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_settings(self, tab):
        import config as cfg
        frame = ctk.CTkFrame(tab)
        frame.pack(fill="x", padx=8, pady=8)
        ctk.CTkLabel(frame, text="حساسية الماوس").grid(row=0, column=0, padx=8, pady=6)
        self.sens = ctk.CTkSlider(frame, from_=0.5, to=5.0,
                                  command=lambda v: self.executor.mouse.calibrate(
                                      sensitivity=v))
        self.sens.set(self.executor.mouse.sensitivity)
        self.sens.grid(row=0, column=1, padx=8)
        ctk.CTkLabel(frame, text="Dead Zone").grid(row=1, column=0, padx=8)
        self.dz = ctk.CTkSlider(frame, from_=0, to=30,
                                command=lambda v: self.executor.mouse.calibrate(
                                    dead_zone=v))
        self.dz.set(self.executor.mouse.dead_zone)
        self.dz.grid(row=1, column=1, padx=8)
        ctk.CTkLabel(frame, text="التنعيم").grid(row=2, column=0, padx=8)
        self.sm = ctk.CTkSlider(frame, from_=1, to=20,
                                command=lambda v: self.executor.mouse.calibrate(
                                    smoothing=v))
        self.sm.set(self.executor.mouse.smoothing)
        self.sm.grid(row=2, column=1, padx=8)

        ctk.CTkButton(frame, text="حفظ ومعايرة",
                      command=self.save_calibration).grid(row=3, column=0, pady=10)
        self.lbl_calib = ctk.CTkLabel(frame, text="")
        self.lbl_calib.grid(row=3, column=1)

        ctk.CTkLabel(tab, text=(
            f"AI: {'مهيأ - ' + cfg.AI_PROVIDER if cfg.ai_configured() else 'غير مهيأ (اختياري)'}\n"
            f"Telegram: {'مهيأ' if cfg.telegram_configured() else 'غير مهيأ (اختياري)'}\n"
            "المفاتيح تُحفظ في .env فقط ولا تُخزن أبدًا في قاعدة البيانات."),
            justify="left").pack(anchor="w", padx=14, pady=10)

    # ---------- أحداث ----------
    def run_typed_command(self, _evt=None):
        text = self.entry_cmd.get().strip()
        if not text:
            return
        self.entry_cmd.delete(0, "end")
        from app.services.command_engine import parse
        self.engine.submit(parse(text))

    def do_screenshot(self):
        threading.Thread(target=lambda: self.engine.submit(
            __import__("app.services.command_engine", fromlist=["parse"])
            .parse("خذ لقطة شاشة")), daemon=True).start()

    def do_camera_snapshot(self):
        threading.Thread(target=lambda: self.engine.submit(
            __import__("app.services.command_engine", fromlist=["parse"])
            .parse("لقطة كاميرا") if False else
            __import__("app.services.command_engine", fromlist=["Intent"])
            .Intent("camera_snapshot", {}, "لقطة كاميرا")), daemon=True).start()

    def toggle_recording(self):
        from app.services.command_engine import parse
        rec = self.executor.recorder
        self.engine.submit(parse(
            "اوقف تسجيل الشاشة" if rec.is_recording else "ابدأ تسجيل الشاشة"))

    def toggle_hand(self):
        svc = self.svcs.get("hand")
        if svc and svc.get_state() == ServiceState.RUNNING:
            svc.stop()
            log.info("Hand control stopped by user")
        else:
            self.svcs["start_hand"]()

    def start_service(self, key):
        fn = self.svcs.get(f"start_{key}")
        if fn:
            fn()

    def run_security_scan(self):
        def work():
            from app.services.security_scanner import run_scan
            res = run_scan()
            msg = f"الفحص: {res['status']} - {len(res['findings'])} مؤشر"
            self.log_box.insert("end", f"🛡️ {msg}\n")
            from app.services import telegram_service
            if res["status"] in ("warning", "critical"):
                telegram_service.send_security_alert(res["status"], msg)
        threading.Thread(target=work, daemon=True).start()

    def clear_privacy(self, channel):
        ok, msg = privacy.clear_channel(channel)
        messagebox.showinfo("الخصوصية", msg if ok else f"تعذر: {msg}")

    def open_privacy_folder(self, channel):
        ok, msg = privacy.open_folder_for(channel)
        if not ok:
            messagebox.showwarning("الخصوصية", msg)

    def save_calibration(self):
        ok, msg = self.executor.mouse.calibrate()
        db.set_setting("mouse_calibration", {
            "sensitivity": self.executor.mouse.sensitivity,
            "dead_zone": self.executor.mouse.dead_zone,
            "smoothing": self.executor.mouse.smoothing,
            "cooldown": self.executor.mouse.cooldown})
        self.lbl_calib.configure(text=msg)

    def show_designer(self):
        win = ctk.CTkToplevel(self.root)
        win.title("المصمم - Khaled Salman")
        win.geometry("420x560")
        from PIL import Image
        img = Image.open(str(__import__("pathlib").Path(__file__).resolve()
                            .parent.parent.parent / "assets" / "khaled_salman.jpg"))
        img = img.resize((380, 380))
        ctk.CTkLabel(win, text="", image=ctk.CTkImage(img, size=(380, 380))
                     ).pack(pady=14)
        ctk.CTkLabel(win, text="المهندس خالد سلمان",
                     font=("Segoe UI", 20, "bold")).pack()
        ctk.CTkLabel(win, text="© 2026 Khaled Salman - جميع الحقوق محفوظة",
                     font=("Segoe UI", 12)).pack(pady=4)

    def ask_confirm(self, intent) -> bool:
        """نافذة تأكيد حقيقية للأوامر الخطرة (حذف/إيقاف/إعادة تشغيل...)."""
        msg = f"الأمر: {intent.raw_text or intent.name}\nالمستوى الأمني: {intent.level.value}\n\nهل تؤكد التنفيذ؟"
        return bool(messagebox.askyesno("تأكيد الأمر", msg))

    def emergency_stop(self):
        if messagebox.askyesno("إيقاف طارئ", "إيقاف كل خدمات Khaled AI؟"):
            self.svcs["emergency"]()

    # ---------- تحديث حي ----------
    def _tick(self):
        import config as cfg
        voice = self.svcs.get("voice")
        hand = self.svcs.get("hand")
        rec = self.executor.recorder
        def st(svc):
            return STATES_AR.get(svc.get_state().value, "—") if svc else "—"
        vals = {
            "microphone": ("يعمل" if voice and voice.microphone_ok else
                           "غير متاح") if voice else "—",
            "camera": st(hand),
            "voice": ("يعمل" if self.svcs["tts"].available() else "غير متاح"),
            "hand": st(hand),
            "mouse": "جاهز",
            "internet": "—",
            "ai": cfg.AI_PROVIDER if cfg.ai_configured() else "غير مهيأ",
            "telegram": "مهيأ" if cfg.telegram_configured() else "غير مهيأ",
            "recording": STATES_AR["REC"] if rec.is_recording else "متوقف",
            "security": "جاهز",
        }
        for k, v in vals.items():
            if k in self.status_labels:
                self.status_labels[k].configure(text=v)
        self.lbl_last.configure(text=self.engine.last_command or "—")
        if rec.is_recording:
            self.btn_rec.configure(text="⏹ إيقاف التسجيل", fg_color="#b00020")
        else:
            self.btn_rec.configure(text="⏺ تسجيل الشاشة", fg_color=("#3B8ED0",))
        self.root.after(500, self._tick)

    def run(self):
        self.root.mainloop()
