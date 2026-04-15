import cv2
import time
import math
import mediapipe as mp
from collections import deque

# ----------------------------
# Hand Gesture Authentication (Gesture PIN)
# ----------------------------
# Gestures supported: OPEN, FIST, ONE, TWO, OK
# Password = a sequence of gestures
# ----------------------------

PASSWORD = ["OPEN", "FIST", "TWO", "OK"]   # change this to your preferred PIN
HOLD_SECONDS = 0.6                         # gesture must be stable for this duration
TIMEOUT_SECONDS = 12                        # reset if user takes too long

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

def dist(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def finger_up(lm, tip, pip):
    # finger up if tip higher than PIP (y smaller in image coords)
    return lm[tip][1] < lm[pip][1]

def thumb_up(lm):
    # simple thumb heuristic: thumb tip is left/right of IP depending on hand.
    # works decently when palm faces camera. We'll not rely heavily on this.
    return True

def classify_gesture(lm):
    """
    lm: list of 21 (x,y) points in pixels
    returns gesture label among: OPEN, FIST, ONE, TWO, OK, UNKNOWN
    """
    THUMB_TIP = 4
    INDEX_TIP, INDEX_PIP = 8, 6
    MIDDLE_TIP, MIDDLE_PIP = 12, 10
    RING_TIP, RING_PIP = 16, 14
    PINKY_TIP, PINKY_PIP = 20, 18

    index = finger_up(lm, INDEX_TIP, INDEX_PIP)
    middle = finger_up(lm, MIDDLE_TIP, MIDDLE_PIP)
    ring = finger_up(lm, RING_TIP, RING_PIP)
    pinky = finger_up(lm, PINKY_TIP, PINKY_PIP)

    fingers_up = [index, middle, ring, pinky]
    up_count = sum(fingers_up)

    # OK sign: thumb tip close to index tip AND other fingers somewhat up
    ok_close = dist(lm[THUMB_TIP], lm[INDEX_TIP]) < 35

    if ok_close and (middle or ring or pinky):
        return "OK"

    # FIST: all fingers down (index/middle/ring/pinky)
    if up_count == 0:
        return "FIST"

    # ONE: index only
    if index and not middle and not ring and not pinky:
        return "ONE"

    # TWO: index + middle only
    if index and middle and not ring and not pinky:
        return "TWO"

    # OPEN: all four fingers up (thumb not required)
    if up_count == 4:
        return "OPEN"

    return "UNKNOWN"


def draw_progress_bar(frame, x, y, w, h, progress, label=""):
    cv2.rectangle(frame, (x, y), (x+w, y+h), (200, 200, 200), 2)
    fill = int(w * max(0.0, min(1.0, progress)))
    cv2.rectangle(frame, (x, y), (x+fill, y+h), (0, 255, 0), -1)
    if label:
        cv2.putText(frame, label, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    # auth state
    step = 0
    start_time = None
    stable_label = None
    stable_since = None
    last_step_time = time.time()

    # smoother label history
    label_hist = deque(maxlen=10)

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    ) as hands:

        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = hands.process(rgb)

            now = time.time()

            # Timeout reset
            if (now - last_step_time) > TIMEOUT_SECONDS:
                step = 0
                stable_label = None
                stable_since = None
                label_hist.clear()

            # UI header
            cv2.rectangle(frame, (0, 0), (w, 90), (25, 25, 25), -1)
            cv2.putText(frame, "Hand Gesture Authentication (Gesture PIN)",
                        (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255,255,255), 2)

            cv2.putText(frame, f"PASSWORD: {'  ->  '.join(PASSWORD)}",
                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (180,180,180), 2)

            current_label = "NO HAND"

            if res.multi_hand_landmarks:
                hand_lms = res.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

                # landmarks to pixels
                lm = [(int(p.x*w), int(p.y*h)) for p in hand_lms.landmark]

                current_label = classify_gesture(lm)
                label_hist.append(current_label)

                # Majority vote for stability
                voted = max(set(label_hist), key=label_hist.count)

                # Stability check
                if voted != stable_label:
                    stable_label = voted
                    stable_since = now

                stable_for = now - (stable_since or now)
                progress = min(1.0, stable_for / HOLD_SECONDS)

                # Draw stability progress
                draw_progress_bar(frame, 20, 110, 360, 18, progress,
                                  label=f"Hold gesture: {stable_label}")

                # Step guidance
                expected = PASSWORD[step] if step < len(PASSWORD) else None
                cv2.putText(frame, f"STEP {step+1}/{len(PASSWORD)}  Expected: {expected}",
                            (20, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)

                cv2.putText(frame, f"Detected: {current_label}",
                            (20, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

                # Advance if stable and correct
                if expected and stable_label == expected and progress >= 1.0 and stable_label != "UNKNOWN":
                    step += 1
                    last_step_time = now
                    stable_label = None
                    stable_since = None
                    label_hist.clear()

                    if step == len(PASSWORD):
                        cv2.putText(frame, "ACCESS GRANTED ✅",
                                    (20, 280), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0,255,0), 3)
                        cv2.imshow("Gesture Auth", frame)
                        cv2.waitKey(1200)
                        # reset for next attempt
                        step = 0
                        last_step_time = time.time()

            else:
                # show reset hint
                cv2.putText(frame, "Show your hand to start",
                            (20, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200,200,200), 2)

            # Footer hints
            cv2.putText(frame, "Keys: R=Reset  |  Q=Quit",
                        (20, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)

            cv2.imshow("Gesture Auth", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            if key == ord('r'):
                step = 0
                stable_label = None
                stable_since = None
                label_hist.clear()
                last_step_time = time.time()

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
