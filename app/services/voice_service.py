"""الصوت الحقيقي: Wake Word خلفي (لا يحتاج ضغط زر) + STT عربي/إنجليزي + TTS.

IDLE -> ينتظر "يا خالد" -> يرد صوتيًا -> يستمع للأمر -> يمرره للمحرك -> "تم" -> IDLE.

ملاحظة صدق تقنية: Wake Word العربي الحقيقي Offline يحتاج نموذج Vosk Arabic.
إن توفر نموذج Vosk يُستخدم، وإلا نستخدم التعرف السحابي بالاستماع المستمر
(حل عملي صادق - موثق في README) مع كشف صادق عند غياب المايكروفون.
"""
import threading
import time

import config
from app.core.errors import HardwareNotAvailableError
from app.core.logger import get_logger
from app.services.command_engine import normalize_arabic
from app.services.service_base import Service, ServiceState

log = get_logger("voice")


class TTSEngine:
    """صوت حقيقي offline عبر pyttsx3 - يعمل دون إنترنت."""

    def __init__(self):
        self._engine = None
        self._lock = threading.Lock()

    def _get(self):
        if self._engine is None:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", 150)
        return self._engine

    def available(self) -> bool:
        try:
            self._get()
            return True
        except Exception as e:
            log.warning("TTS not available: %s", e)
            return False

    def speak(self, text: str):
        with self._lock:
            try:
                self._get().say(text)
                self._get().runAndWait()
            except Exception as e:
                log.error("TTS failed: %s", e)


class VoiceService(Service):
    """خدمة صوت خلفية: Wake Word -> أمر -> رد صوتي. لا تجمّد الواجهة."""

    def __init__(self, command_queue, tts: TTSEngine, on_emergency=None):
        super().__init__("voice")
        self.queue = command_queue
        self.tts = tts
        self.on_emergency = on_emergency
        self.wake_word = normalize_arabic(config.WAKE_WORD)
        self.microphone_ok = None
        self.idle = True

    def _speak(self, text):
        threading.Thread(target=self.tts.speak, args=(text,),
                         daemon=True).start()

    def run(self):
        self.set_state(ServiceState.RUNNING)
        try:
            import speech_recognition as sr
        except ImportError:
            self.set_state(ServiceState.ERROR, "SpeechRecognition not installed")
            log.error("pip install SpeechRecognition pyttsx3 PyAudio")
            return

        r = sr.Recognizer()
        r.energy_threshold = 300
        r.dynamic_energy_threshold = True
        try:
            mic = sr.Microphone()
            with mic as source:
                r.adjust_for_ambient_noise(source, duration=1)
            self.microphone_ok = True
        except (OSError, AttributeError) as e:
            self.microphone_ok = False
            self.set_state(ServiceState.ERROR,
                           "Microphone Not Available - تحقق من صلاحية المايكروفون في إعدادات Windows")
            log.warning("Microphone Not Available: %s", e)
            db_event = ("info", "voice", "Microphone Not Available")
            from app.core import db
            db.add_security_event(*db_event)
            return

        log.info("Voice IDLE - listening for wake word '%s'", config.WAKE_WORD)
        with mic as source:
            while not self.stop_event.is_set():
                try:
                    audio = r.listen(source, timeout=1, phrase_time_limit=5)
                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    log.error("Listen error: %s", e)
                    time.sleep(0.5)
                    continue

                text = self._recognize(r, audio)
                if not text:
                    continue
                norm = normalize_arabic(text)

                if self.idle:
                    if self.wake_word in norm:
                        self.idle = False
                        from app.services.responses import fusha_wake
                        self._speak(fusha_wake())
                        log.info("Wake word detected -> ACTIVE")
                else:
                    from app.services.command_engine import parse
                    from app.services.ai_service import ai_to_intent
                    intent = ai_to_intent(text) or parse(text)
                    if intent.name == "emergency_stop":
                        self._speak("تم إيقاف كل شيء")
                        if self.on_emergency:
                            self.on_emergency()
                        self.idle = True
                        continue
                    self.queue.put(intent)
                    from app.services.responses import fusha_reply
                    self._speak(fusha_reply(intent.name, True))
                    self.idle = True
                    log.info("Command queued: %s (%s)", intent.name, text)

        self.set_state(ServiceState.STOPPED)

    def _recognize(self, r, audio) -> str:
        """STT: محرك سحابي (يتطلب إنترنت) ثم Vosk offline إن توفر."""
        try:
            return r.recognize_google(audio, language=config.VOICE_LANGUAGE)
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            pass  # انقطاع الإنترنت - جرب offline
        try:
            return r.recognize_vosk(audio, language="ar")
        except Exception as e:
            log.debug("Offline STT unavailable: %s", e)
            return ""
