import cv2
import time
import numpy as np
from collections import deque

import mediapipe as mp
from linux_spotify_controller import SpotifyLinuxController


# ---------------- Hand Detector ---------------- #

class HandDetector:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6
        )
        self.drawer = mp.solutions.drawing_utils

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        landmarks = None

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            self.drawer.draw_landmarks(
                frame, hand, self.mp_hands.HAND_CONNECTIONS
            )
            landmarks = [(lm.x, lm.y) for lm in hand.landmark]

        return frame, landmarks


# ---------------- Gesture Recognition ---------------- #

class GestureRecognizer:
    def __init__(self):
        self.centers = deque(maxlen=6)
        self.last_action = {}
        self.cooldown = 1.0

    def cooldown_ok(self, key):
        t = time.time()
        if t - self.last_action.get(key, 0) > self.cooldown:
            self.last_action[key] = t
            return True
        return False

    def fingers_up(self, lm):
        tips = [8, 12, 16, 20]
        return sum(lm[t][1] < lm[t - 2][1] for t in tips)

    def recognize(self, lm, w, h):
        if lm is None:
            return None, None

        cx = int(np.mean([p[0] for p in lm]) * w)
        cy = int(np.mean([p[1] for p in lm]) * h)
        self.centers.append((cx, cy, time.time()))

        fingers = self.fingers_up(lm)

        # ✊ Fist → Play / Pause
        if fingers == 0:
            return "play_pause", None

        # ✌️ Two Fingers → Volume
        if fingers == 2:
            vol = int((1 - lm[8][1]) * 100)
            return "volume", max(0, min(100, vol))

        # 👉 / 👈 Swipe
        if len(self.centers) >= 2:
            x0, _, t0 = self.centers[0]
            x1, _, t1 = self.centers[-1]
            vx = (x1 - x0) / max(0.01, t1 - t0)
            if abs(vx) > 400:
                return ("next" if vx > 0 else "previous"), None

        return None, None


# ---------------- Main ---------------- #

def main():
    cap = cv2.VideoCapture(0)
    detector = HandDetector()
    recognizer = GestureRecognizer()
    spotify = SpotifyLinuxController()

    print("🎵 AirSwipe Gesture Music Controller (Linux)")
    print("✊ Play/Pause | 👉 Next | 👈 Previous | ✌️ Volume")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        frame, lm = detector.detect(frame)
        gesture, value = recognizer.recognize(lm, w, h)

        if gesture == "play_pause" and recognizer.cooldown_ok("pp"):
            spotify.play_pause()

        elif gesture == "next" and recognizer.cooldown_ok("next"):
            spotify.next()

        elif gesture == "previous" and recognizer.cooldown_ok("prev"):
            spotify.previous()

        elif gesture == "volume":
            spotify.set_volume(value)

        track = spotify.current_track()
        if track:
            cv2.putText(
                frame, track, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
            )

        cv2.imshow("AirSwipe Music Controller", frame)
        if cv2.waitKey(1) & 0xFF in (27, ord("q")):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
