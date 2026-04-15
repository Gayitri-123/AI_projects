# build_index.py
import os
import numpy as np
import pandas as pd
from PIL import Image
import faiss
from tqdm import tqdm
from search import image_to_embedding, text_to_embedding

DATA_CSV = "data/products.csv"

def build():
    df = pd.read_csv(DATA_CSV)

    img_vecs, txt_vecs = [], []

    for _, row in tqdm(df.iterrows(), total=len(df), desc="Embedding products"):
        img = Image.open(row["image_path"]).convert("RGB")
        img_vecs.append(image_to_embedding(img)[0])

        text = f"{row['name']} {row.get('category','')}"
        txt_vecs.append(text_to_embedding(text)[0])

    img_vecs = np.vstack(img_vecs).astype("float32")
    txt_vecs = np.vstack(txt_vecs).astype("float32")

    os.makedirs("index", exist_ok=True)
    np.save("index/image_embeddings.npy", img_vecs)
    np.save("index/text_embeddings.npy", txt_vecs)

    dim = img_vecs.shape[1]
    img_index = faiss.IndexFlatIP(dim)
    txt_index = faiss.IndexFlatIP(dim)

    img_index.add(img_vecs)
    txt_index.add(txt_vecs)

    faiss.write_index(img_index, "index/faiss_image.index")
    faiss.write_index(txt_index, "index/faiss_text.index")

    print("✅ Index build complete")

if __name__ == "__main__":
    build()
