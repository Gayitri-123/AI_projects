# ai_models/color_detector.py
from PIL import Image
import numpy as np
from sklearn.cluster import KMeans

def detect_color(img: Image.Image, k=3):
    img = img.resize((80, 80))
    arr = np.array(img).reshape(-1, 3)

    km = KMeans(n_clusters=k, n_init="auto").fit(arr)
    dominant = km.cluster_centers_[0].astype(int)
    r, g, b = dominant

    if r > 150 and g < 80 and b < 80:
        return "red"
    if r < 80 and g < 80 and b > 120:
        return "blue"
    if r < 60 and g < 60 and b < 60:
        return "black"
    if r > 180 and g > 180 and b > 180:
        return "white"
    return "mixed"
