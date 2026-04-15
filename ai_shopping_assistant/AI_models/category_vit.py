# ai_models/category_vit.py
from PIL import Image

# Optional model (works if transformers installed)
try:
    from transformers import ViTFeatureExtractor, ViTForImageClassification
    import torch

    class CategoryClassifier:
        def __init__(self):
            self.extractor = ViTFeatureExtractor.from_pretrained("google/vit-base-patch16-224")
            self.model = ViTForImageClassification.from_pretrained("google/vit-base-patch16-224")
            self.labels = ["shoes", "mobile", "dress", "watch", "bag", "electronics", "furniture", "toys"]

        def predict(self, img: Image.Image):
            inputs = self.extractor(images=img, return_tensors="pt")
            logits = self.model(**inputs).logits
            idx = torch.argmax(logits).item()
            return self.labels[idx]

except Exception:
    # fallback if transformers missing
    class CategoryClassifier:
        def __init__(self): pass
        def predict(self, img: Image.Image):
            return "unknown"
