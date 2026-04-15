"""
Gesture Recognition Module for Nokia Snake Game
Handles hand tracking and gesture detection using MediaPipe (v0.10+)
"""

from __future__ import annotations

import cv2
import numpy as np
from typing import Tuple, Optional

import mediapipe as mp

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_face_detection = mp.solutions.face_detection


class GestureController:
    def __init__(self):
        # Hands
        self.hands_module = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Face detection (optional visual)
        self.face_module = mp_face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=0.5
        )

        self.previous_position = None
        self.gesture_threshold = 0.05
        self.current_direction = None
        self.gesture_cooldown = 0
        self.max_cooldown = 10

    def detect_gestures(self, frame: np.ndarray) -> Tuple[Optional[str], bool, np.ndarray]:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        hand_results = self.hands_module.process(rgb_frame)
        face_results = self.face_module.process(rgb_frame)

        annotated_frame = frame.copy()
        is_pinching = False

        # Face box
        if face_results.detections:
            for detection in face_results.detections:
                mp_drawing.draw_detection(annotated_frame, detection)

        # Hand landmarks
        if hand_results.multi_hand_landmarks:
            for hand_landmarks in hand_results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    annotated_frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2),
                )

                wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
                current_pos = np.array([wrist.x, wrist.y])

                if self.previous_position is not None and self.gesture_cooldown <= 0:
                    movement = current_pos - self.previous_position
                    if np.linalg.norm(movement) > self.gesture_threshold:
                        if abs(movement[0]) > abs(movement[1]):
                            direction = "RIGHT" if movement[0] > 0 else "LEFT"
                        else:
                            direction = "DOWN" if movement[1] > 0 else "UP"

                        if direction != self.current_direction:
                            self.current_direction = direction
                            self.gesture_cooldown = self.max_cooldown

                thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
                index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]

                distance = np.linalg.norm(
                    np.array([thumb_tip.x, thumb_tip.y]) - np.array([index_tip.x, index_tip.y])
                )
                is_pinching = distance < 0.05

                if is_pinching:
                    cv2.putText(
                        annotated_frame, "SPEED BOOST!", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2
                    )

                self.previous_position = current_pos

        if self.gesture_cooldown > 0:
            self.gesture_cooldown -= 1

        if self.current_direction:
            cv2.putText(
                annotated_frame, f"Direction: {self.current_direction}",
                (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2
            )

        return self.current_direction, is_pinching, annotated_frame

    def reset_gesture_state(self):
        self.previous_position = None
        self.current_direction = None
        self.gesture_cooldown = 0
