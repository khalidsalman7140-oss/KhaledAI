"""كاميرا حقيقية: OpenCV + MediaPipe - تُفتح عند الطلب وتُحرَّر بالكامل عند STOP."""
import time
from datetime import datetime
from pathlib import Path

from app.core.logger import get_logger
from app.core.paths import SCREENSHOTS_DIR
from app.services.service_base import Service, ServiceState

log = get_logger("camera")


def snapshot() -> tuple:
    """لقطة كاميرا لحظية تُغلق بعدها فورًا (لا تبقي الكاميرا مفتوحة)."""
    try:
        import cv2
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return False, "Camera Not Available - لا توجد كاميرا أو مرفوضة الصلاحية"
        time.sleep(0.4)  # استقرار التعرض
        ok, frame = cap.read()
        cap.release()
        if not ok:
            return False, "فشل قراءة إطار من الكاميرا"
        name = f"cam_{datetime.now():%Y%m%d_%H%M%S}.jpg"
        out = SCREENSHOTS_DIR / name
        cv2.imwrite(str(out), frame)
        return True, str(out)
    except Exception as e:
        log.error("Camera snapshot failed: %s", e)
        return False, f"Camera error: {e}"


class HandControlService(Service):
    """تتبع يد MediaPipe -> تحكم ماوس Windows حقيقي.

    الإيماءات:
      تحريك السبابة (النقطة 8)      = تحريك الماوس (مع deadzone/sensitivity)
      ضم الإبهام(4)+السبابة(8)      = Click
      استمرار الضم                  = Mouse Down
      الإفلات                        = Mouse Up
      سرعة Y لليد                    = Scroll
      راحة مفتوحة (جميع الأصابع)     = Pause مؤقت للتحكم
    """

    def __init__(self, mouse):
        super().__init__("hand_control")
        self.mouse = mouse
        self.camera_available = None
        self._paused = False

    def stop(self):
        super().stop()
        self.camera_available = False

    def run(self):
        try:
            import cv2
            import mediapipe as mp
        except ImportError as e:
            self.set_state(ServiceState.ERROR, f"missing package: {e}")
            log.error("Hand control needs opencv-python and mediapipe: %s", e)
            return

        self.set_state(ServiceState.RUNNING)
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self.camera_available = False
            self.set_state(ServiceState.ERROR, "Camera Not Available")
            log.warning("Camera Not Available - STOP CAMERA لن يغير شيئًا")
            return
        self.camera_available = True

        hands = mp.solutions.hands.Hands(
            max_num_hands=1, min_detection_confidence=0.6,
            min_tracking_confidence=0.5)
        prev_y = None
        prev_time = time.monotonic()
        pinch_held = False
        log.info("Hand control active - SHOW PALM pauses, PINCH clicks")

        try:
            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.02)
                    continue
                h, w = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res = hands.process(rgb)

                if res.multi_hand_landmarks:
                    lm = res.multi_hand_landmarks[0].landmark

                    def pt(i):
                        return int(lm[i].x * w), int(lm[i].y * h)

                    # Open palm = إبهام بعيد عن الخنصر -> Pause
                    thumb = pt(4); pinky = pt(17)
                    palm_open = ((thumb[0]-pinky[0])**2 +
                                 (thumb[1]-pinky[1])**2) ** 0.5 > 0.28 * w
                    self._paused = palm_open

                    if not self._paused:
                        # تحريك بالسبابة مع deadzone داخلي للثبات
                        fx, fy = pt(8)
                        cx, cy = pt(5)  # قاعدة السبابة كمرجع
                        self.mouse.move(fx - cx, fy - cy)

                        # ضم إبهام + سبابة
                        tx, ty = pt(4)
                        pinch = ((fx-tx)**2 + (fy-ty)**2) ** 0.5
                        now = time.monotonic()
                        if pinch < 0.05 * w:
                            if not pinch_held:
                                self.mouse.click()
                                pinch_held = True
                            else:
                                self.mouse.down()   # استمرار الضم = drag
                        else:
                            if pinch_held:
                                self.mouse.up()
                                pinch_held = False

                        # Scroll بسرعة اليد الرأسية
                        if prev_y is not None and now - prev_time > 0.12:
                            vel = lm[8].y - prev_y
                            if abs(vel) > 0.03:
                                self.mouse.scroll(-int(vel * 30))
                        prev_y = lm[8].y
                        prev_time = now

                cv2.imshow("Khaled AI - Hand Control (Q to quit)", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
        finally:
            cap.release()
            hands.close()
            cv2.destroyAllWindows()
            self.camera_available = False
            self.set_state(ServiceState.STOPPED)
            log.info("Camera released - device freed")
