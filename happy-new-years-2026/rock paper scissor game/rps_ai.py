import cv2
import time
import random
import numpy as np
import mediapipe as mp
from collections import deque, defaultdict

# ----------------------------
# 1) Hand tracking setup
# ----------------------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# ----------------------------
# 2) Gesture classification helpers
# ----------------------------
def finger_is_up(lm, tip_id, pip_id):
    # Returns True if tip is above PIP in image coordinates (y smaller => higher)
    return lm[tip_id].y < lm[pip_id].y

def classify_rps(hand_landmarks):
    """
    Classify Rock / Paper / Scissors using simple finger states.
    Works best with palm facing camera.
    """
    lm = hand_landmarks.landmark

    # Tips & PIPs (MediaPipe IDs)
    # thumb: tip(4), ip(3)
    # index: tip(8), pip(6)
    # middle: tip(12), pip(10)
    # ring: tip(16), pip(14)
    # pinky: tip(20), pip(18)

    index_up = finger_is_up(lm, 8, 6)
    middle_up = finger_is_up(lm, 12, 10)
    ring_up = finger_is_up(lm, 16, 14)
    pinky_up = finger_is_up(lm, 20, 18)

    # Thumb is tricky (sideways). We'll ignore thumb for simplicity.
    fingers_up = [index_up, middle_up, ring_up, pinky_up]
    count = sum(fingers_up)

    # Heuristic mapping:
    # Rock: 0 or 1 fingers up
    # Paper: 4 fingers up
    # Scissors: index + middle up, others down (count == 2 and index & middle)
    if count <= 1:
        return "rock"
    if count == 4:
        return "paper"
    if count == 2 and index_up and middle_up and (not ring_up) and (not pinky_up):
        return "scissors"

    # Unknown gesture
    return None

# ----------------------------
# 3) AI Opponent (Learns your pattern)
# ----------------------------
MOVES = ["rock", "paper", "scissors"]

def beats(move):
    # returns move that beats the given move
    if move == "rock":
        return "paper"
    if move == "paper":
        return "scissors"
    if move == "scissors":
        return "rock"

def winner(player, ai):
    if player == ai:
        return "tie"
    if (player == "rock" and ai == "scissors") or \
       (player == "paper" and ai == "rock") or \
       (player == "scissors" and ai == "paper"):
        return "player"
    return "ai"

class SimplePatternAI:
    """
    Markov-ish model:
    Looks at your last move and counts what you usually play next.
    Then picks the move that beats the predicted next move.
    """
    def __init__(self):
        self.transitions = defaultdict(lambda: defaultdict(int))
        self.history = deque(maxlen=50)

    def update(self, move):
        if len(self.history) > 0:
            prev = self.history[-1]
            self.transitions[prev][move] += 1
        self.history.append(move)

    def predict_next(self):
        if len(self.history) == 0:
            return random.choice(MOVES)

        last = self.history[-1]
        next_counts = self.transitions[last]
        if not next_counts:
            return random.choice(MOVES)

        predicted = max(next_counts, key=lambda k: next_counts[k])
        return predicted

    def choose_move(self):
        predicted_player = self.predict_next()
        # AI plays the move that beats predicted player move
        return beats(predicted_player)

# ----------------------------
# 4) UI Helpers
# ----------------------------
def draw_panel(img, x, y, w, h, alpha=0.35):
    overlay = img.copy()
    cv2.rectangle(overlay, (x, y), (x+w, y+h), (0, 0, 0), -1)
    cv2.addWeighted(overlay, alpha, img, 1-alpha, 0, img)

def put_text(img, text, x, y, scale=0.8, thickness=2):
    cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), thickness, cv2.LINE_AA)

# ----------------------------
# 5) Main loop
# ----------------------------
def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

    ai = SimplePatternAI()

    player_score = 0
    ai_score = 0
    ties = 0

    round_active = False
    round_start = 0
    countdown_seconds = 3
    locked_player_move = None
    locked_ai_move = None
    round_result = None

    last_seen_move = None
    stable_count = 0
    STABLE_FRAMES = 8  # require gesture stable for N frames

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as hands:

        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = hands.process(rgb)

            detected_move = None
            if res.multi_hand_landmarks:
                hand_lms = res.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)
                detected_move = classify_rps(hand_lms)

            # Gesture stabilization (avoid flicker)
            if detected_move == last_seen_move and detected_move is not None:
                stable_count += 1
            else:
                stable_count = 0
                last_seen_move = detected_move

            stable_move = detected_move if stable_count >= STABLE_FRAMES else None

            # Start round on key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break

            if key == ord('r') and not round_active:
                round_active = True
                round_start = time.time()
                locked_player_move = None
                locked_ai_move = None
                round_result = None

            # Round logic
            if round_active:
                elapsed = time.time() - round_start
                remaining = countdown_seconds - int(elapsed)

                # Lock moves at the end of countdown
                if elapsed >= countdown_seconds and locked_player_move is None:
                    # If no stable move, random fallback (or you can mark as invalid)
                    locked_player_move = stable_move if stable_move else "rock"
                    locked_ai_move = ai.choose_move()
                    round_result = winner(locked_player_move, locked_ai_move)

                    # Update AI model with player's move
                    ai.update(locked_player_move)

                    # Update scores
                    if round_result == "player":
                        player_score += 1
                    elif round_result == "ai":
                        ai_score += 1
                    else:
                        ties += 1

                # End round after showing result briefly
                if elapsed >= countdown_seconds + 2.0:
                    round_active = False

            # ---------------- UI overlay ----------------
            draw_panel(frame, 15, 15, 360, 150)
            put_text(frame, "Rock-Paper-Scissors vs AI", 25, 45, 0.7, 2)
            put_text(frame, f"Score  You: {player_score}   AI: {ai_score}   Ties: {ties}", 25, 80, 0.65, 2)

            if stable_move:
                put_text(frame, f"Your move (stable): {stable_move}", 25, 115, 0.65, 2)
            else:
                put_text(frame, f"Your move: {detected_move if detected_move else '...'}", 25, 115, 0.65, 2)

            put_text(frame, "Press 'R' to play a round | 'Q' to quit", 25, 145, 0.55, 1)

            # Round status
            if round_active:
                elapsed = time.time() - round_start
                if elapsed < countdown_seconds:
                    remaining = countdown_seconds - int(elapsed)
                    cv2.putText(frame, f"SHOOT IN: {remaining}", (w//2 - 140, 60),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 255, 255), 3, cv2.LINE_AA)
                else:
                    # Show result
                    draw_panel(frame, w//2 - 220, 90, 440, 170)
                    put_text(frame, f"You: {locked_player_move}", w//2 - 200, 140, 1.0, 3)
                    put_text(frame, f"AI : {locked_ai_move}", w//2 - 200, 180, 1.0, 3)
                    put_text(frame, f"Result: {round_result.upper()}", w//2 - 200, 230, 1.0, 3)

            cv2.imshow("RPS vs AI (MediaPipe)", frame)

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
