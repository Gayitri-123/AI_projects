import importlib

modules = ["cv2", "mediapipe", "pygame", "numpy"]

for m in modules:
    try:
        importlib.import_module(m)
        print(f"{m}: OK")
    except:
        print(f"{m}: ERROR")
