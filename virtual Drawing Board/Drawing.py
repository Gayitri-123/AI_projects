import cv2
import numpy as np
import mediapipe as mp
import math
from collections import deque

# ----------------------------
# Virtual Drawing Board (Air Canvas)
# ----------------------------
# Controls:
#  - Index finger up only  -> draw
#  - Index + middle up     -> move (no draw)
#  - Pinch (thumb-index close) -> clear canvas
#  - Press 'q' to quit
# ----------------------------

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Canvas where we store drawings
canvas = None

# Store recent points for smoother drawing
points = deque(maxlen=512)

def dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def finger_is_up(lm, tip_id, pip_id):
    # For fingers (except thumb): finger is up if tip is above PIP (y smaller in image coords)
    return lm[tip_id][1] < lm[pip_id][1]

with mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
) as hands:

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.flip(frame, 1)  # mirror
        h, w = frame.shape[:2]

        if canvas is None:
            canvas = np.zeros_like(frame)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = hands.process(rgb)

        # UI header
        cv2.rectangle(frame, (0, 0), (w, 70), (30, 30, 30), -1)
        cv2.putText(frame, "Virtual Drawing Board | Index=Draw | Index+Middle=Move | Pinch=Clear | Q=Quit",
                    (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)

        drawing_mode = False
        move_mode = False
        pinch_clear = False

        if res.multi_hand_landmarks:
            hand_lms = res.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

            # Extract landmarks in pixel coords
            lm = []
            for id, p in enumerate(hand_lms.landmark):
                lm.append((int(p.x * w), int(p.y * h)))

            # Important landmark indexes (MediaPipe Hands)
            THUMB_TIP = 4
            INDEX_TIP = 8
            INDEX_PIP = 6
            MIDDLE_TIP = 12
            MIDDLE_PIP = 10

            index_up = finger_is_up(lm, INDEX_TIP, INDEX_PIP)
            middle_up = finger_is_up(lm, MIDDLE_TIP, MIDDLE_PIP)

            # Pinch detection (thumb tip close to index tip)
            pinch_distance = dist(lm[THUMB_TIP], lm[INDEX_TIP])
            if pinch_distance < 35:
                pinch_clear = True

            if pinch_clear:
                canvas[:] = 0
                points.clear()
                cv2.putText(frame, "Canvas Cleared!", (20, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

            # Modes
            if index_up and not middle_up:
                drawing_mode = True
            elif index_up and middle_up:
                move_mode = True
                points.append(None)  # break stroke
            else:
                points.append(None)  # break stroke

            # Cursor point
            cx, cy = lm[INDEX_TIP]
            cv2.circle(frame, (cx, cy), 10, (0, 255, 0) if drawing_mode else (255, 0, 0), -1)

            if drawing_mode and not pinch_clear:
                points.append((cx, cy))

        else:
            points.append(None)

        # Draw all strokes onto canvas
        prev = None
        for p in points:
            if p is None:
                prev = None
                continue
            if prev is None:
                prev = p
                continue
            cv2.line(canvas, prev, p, (0, 255, 0), 6)  # drawing color + thickness
            prev = p

        # Merge canvas with webcam frame
        gray = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray, 10, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)

        fg = cv2.bitwise_and(canvas, canvas, mask=mask)
        bg = cv2.bitwise_and(frame, frame, mask=mask_inv)
        out = cv2.add(bg, fg)

        cv2.imshow("Air Canvas", out)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
