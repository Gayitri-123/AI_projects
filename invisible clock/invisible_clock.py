import cv2
import numpy as np
import time

CAM_INDEX = 0
CAPTURE_BG_SECONDS = 3
BG_AVG_FRAMES = 60  # more frames = more stable background

# --- Navy Blue ranges (tune if needed) ---
# Tip: Blue hue typically ~90-140, but navy depends on light.
LOWER_BLUE = np.array([90, 60, 30])
UPPER_BLUE = np.array([140, 255, 255])

# Optional: ignore very dark pixels that cause false positives (shadows)
MIN_VALUE = 25

def capture_background(cap, seconds=3, avg_frames=60):
    """
    Captures a stable background by averaging multiple frames.
    """
    print(f"[INFO] Capturing background in {seconds}s... move out of frame.")
    time.sleep(1)

    start = time.time()
    frames = []
    while time.time() - start < seconds:
        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)

        cv2.putText(frame, "Capturing background... MOVE OUT!", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        cv2.imshow("Background Capture", frame)

        frames.append(frame.astype(np.float32))
        if len(frames) > avg_frames:
            frames.pop(0)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cv2.destroyWindow("Background Capture")

    if not frames:
        raise RuntimeError("Background capture failed.")

    bg = np.mean(frames, axis=0).astype(np.uint8)
    return bg

def build_mask(hsv):
    """
    Build a clean mask for the cloak color using morphology + smoothing.
    """
    # Basic color threshold
    mask = cv2.inRange(hsv, LOWER_BLUE, UPPER_BLUE)

    # Remove shadow/very dark pixels (optional but helpful)
    v = hsv[:, :, 2]
    mask[v < MIN_VALUE] = 0

    kernel = np.ones((5, 5), np.uint8)

    # Remove noise
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)

    # Close small holes inside cloak region
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

    # Expand cloak area slightly (better coverage)
    mask = cv2.dilate(mask, kernel, iterations=1)

    # Smooth mask edges to avoid harsh cut
    mask_blur = cv2.GaussianBlur(mask, (9, 9), 0)

    return mask, mask_blur

def alpha_blend(fg, bg, alpha_mask):
    """
    alpha_mask: 0..255. 255 means full bg, 0 means full fg
    """
    alpha = alpha_mask.astype(np.float32) / 255.0
    alpha = cv2.merge([alpha, alpha, alpha])

    out = (fg.astype(np.float32) * (1 - alpha) + bg.astype(np.float32) * alpha)
    return out.astype(np.uint8)

def main():
    cap = cv2.VideoCapture(CAM_INDEX)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam. Try CAM_INDEX=1 or check permissions.")

    bg = capture_background(cap, CAPTURE_BG_SECONDS, BG_AVG_FRAMES)
    show_debug = True

    print("[INFO] Ready!")
    print("Controls: [b] recapture background | [m] toggle mask debug | [q] quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        mask, mask_blur = build_mask(hsv)
        inv_mask = cv2.bitwise_not(mask)

        # Classic replacement (sharp)
        cloak_from_bg = cv2.bitwise_and(bg, bg, mask=mask)
        non_cloak = cv2.bitwise_and(frame, frame, mask=inv_mask)
        sharp_final = cv2.add(non_cloak, cloak_from_bg)

        # Smooth blend version (more “perfect”)
        final = alpha_blend(frame, bg, mask_blur)

        if show_debug:
            cv2.imshow("Mask (binary)", mask)
            cv2.imshow("Mask (soft)", mask_blur)

        cv2.imshow("Invisibility Cloak (Perfect)", final)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('b'):
            bg = capture_background(cap, CAPTURE_BG_SECONDS, BG_AVG_FRAMES)
        elif key == ord('m'):
            show_debug = not show_debug
            if not show_debug:
                cv2.destroyWindow("Mask (binary)")
                cv2.destroyWindow("Mask (soft)")

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
