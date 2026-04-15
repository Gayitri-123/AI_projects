from flask import Flask, render_template, request, jsonify, send_file
import cv2
import numpy as np
import io
import base64

app = Flask(__name__)

# Load face detector (built into OpenCV)
FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

def pencil_sketch(gray, strength=75, blur_ksize=21, edge_boost=35):
    # Ensure odd blur kernel
    blur_ksize = max(3, int(blur_ksize))
    if blur_ksize % 2 == 0:
        blur_ksize += 1

    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (blur_ksize, blur_ksize), 0)

    # Dodge blend -> pencil-like
    sketch = cv2.divide(gray, 255 - blur, scale=256)

    # Edge emphasis
    if edge_boost > 0:
        t1 = max(0, int(50 - edge_boost * 0.3))
        t2 = min(255, int(150 + edge_boost * 0.8))
        edges = cv2.Canny(gray, t1, t2)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
        sketch = cv2.min(sketch, 255 - edges)

    # Strength (contrast)
    alpha = 0.6 + (strength / 100.0) * 0.8  # ~0.6..1.4
    sketch = cv2.convertScaleAbs(sketch, alpha=alpha, beta=0)
    return sketch

def face_only_sketch(bgr, strength=75, blur_ksize=21, edge_boost=35):
    """
    Detect face; sketch only the face region; keep rest original.
    If face not found, sketch whole frame.
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(80, 80))

    if len(faces) == 0:
        # sketch entire frame
        sketch = pencil_sketch(gray, strength, blur_ksize, edge_boost)
        return sketch

    # Pick largest face
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

    # Expand ROI a bit
    pad = int(0.18 * w)
    x0 = max(0, x - pad)
    y0 = max(0, y - pad)
    x1 = min(bgr.shape[1], x + w + pad)
    y1 = min(bgr.shape[0], y + h + pad)

    roi_gray = gray[y0:y1, x0:x1]
    roi_sketch = pencil_sketch(roi_gray, strength, blur_ksize, edge_boost)

    # Output is grayscale sketch frame (for "draw" look)
    out = gray.copy()
    out[y0:y1, x0:x1] = roi_sketch
    return out

@app.route("/")
def index():
    return render_template("camera.html")

@app.route("/sketch_frame", methods=["POST"])
def sketch_frame():
    """
    Expects JSON: { image: "data:image/jpeg;base64,....", strength, blur, edge, face }
    Returns PNG bytes.
    """
    data = request.get_json(silent=True) or {}
    img_data = data.get("image")
    if not img_data:
        return jsonify({"error": "No image field"}), 400

    # Strip "data:image/jpeg;base64,"
    if "," in img_data:
        img_data = img_data.split(",", 1)[1]

    try:
        jpg_bytes = base64.b64decode(img_data)
    except Exception:
        return jsonify({"error": "Invalid base64"}), 400

    npbuf = np.frombuffer(jpg_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(npbuf, cv2.IMREAD_COLOR)
    if bgr is None:
        return jsonify({"error": "Invalid image decode"}), 400

    strength = int(data.get("strength", 75))
    blur = int(data.get("blur", 21))
    edge = int(data.get("edge", 35))
    face = str(data.get("face", "1"))  # default ON

    if blur < 3:
        blur = 3
    if blur % 2 == 0:
        blur += 1

    if face == "1":
        out_gray = face_only_sketch(bgr, strength, blur, edge)
    else:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        out_gray = pencil_sketch(gray, strength, blur, edge)

    ok, png = cv2.imencode(".png", out_gray)
    if not ok:
        return jsonify({"error": "Encode failed"}), 500

    return send_file(io.BytesIO(png.tobytes()), mimetype="image/png")

if __name__ == "__main__":
    app.run(debug=True)