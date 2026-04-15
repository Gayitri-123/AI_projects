"""
Main entry point for Nokia Snake Game with Gesture Control
Combines the snake game with webcam gesture recognition
"""

from __future__ import annotations

import time
import threading
from dataclasses import dataclass
from typing import Optional

import cv2
import pygame

from gesture_controller import GestureController
from snake_game import SnakeGame


@dataclass
class GestureState:
    """Shared state updated by the webcam thread and read by the game loop."""
    direction: Optional[str] = None
    speed_boost: bool = False


class GameManager:
    def __init__(self) -> None:
        self.game = SnakeGame()
        self.gesture_controller = GestureController()

        self.cap: Optional[cv2.VideoCapture] = None
        self.running: bool = True
        self.gesture_thread: Optional[threading.Thread] = None

        self.state = GestureState()

    def initialize_camera(self, cam_index: int = 0, width: int = 640, height: int = 480) -> bool:
        self.cap = cv2.VideoCapture(cam_index)
        if not self.cap.isOpened():
            print("Error: Could not open webcam")
            self.cap = None
            return False

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        return True

    def gesture_detection_loop(self) -> None:
        assert self.cap is not None, "Camera must be initialized before starting gesture detection."
        window_name = "Nokia Snake - Gesture Control"

        while self.running:
            ok, frame = self.cap.read()
            if not ok or frame is None:
                time.sleep(0.01)
                continue

            frame = cv2.flip(frame, 1)  # mirror
            direction, pinch, annotated = self.gesture_controller.detect_gestures(frame)

            self.state.direction = direction
            self.state.speed_boost = bool(pinch)

            cv2.imshow(window_name, annotated)

            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                self.running = False
                break

            time.sleep(1.0 / 30.0)

        try:
            cv2.destroyWindow(window_name)
        except Exception:
            pass

    def start_gesture_thread(self) -> None:
        self.gesture_thread = threading.Thread(target=self.gesture_detection_loop, daemon=True)
        self.gesture_thread.start()

    def run(self) -> None:
        if not self.initialize_camera():
            print("Failed to initialize camera. Exiting...")
            return

        self.start_gesture_thread()

        print("Nokia Snake Game Started!")
        print("Controls:")
        print("- Move your hand up/down/left/right to control the snake")
        print("- Pinch thumb and index finger for speed boost")
        print("- Show 'UP' gesture when game over to restart")
        print("- Press ESC in game window to quit")
        print("- Press 'q' in gesture window to quit")

        last_update = time.time()

        while self.running:
            now = time.time()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.running = False

            if self.state.direction:
                self.game.change_direction(self.state.direction)
                if self.game.game_over:
                    self.game.handle_restart(self.state.direction)

            self.game.set_speed_boost(self.state.speed_boost)

            target_fps = int(self.game.get_current_speed()) or 1
            if (now - last_update) >= (1.0 / target_fps):
                self.game.update()
                last_update = now

            self.game.draw()
            self.game.clock.tick(60)

        self.cleanup()

    def cleanup(self) -> None:
        print("Cleaning up...")
        self.running = False

        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

        try:
            self.game.quit()
        except Exception:
            pass

        if self.gesture_thread and self.gesture_thread.is_alive():
            self.gesture_thread.join(timeout=1.0)

        print("Game closed successfully!")


def main() -> None:
    try:
        GameManager().run()
    except KeyboardInterrupt:
        print("\nGame interrupted by user")
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
