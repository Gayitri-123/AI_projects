# search.py
import numpy as np
import faiss
from PIL import Image
from models import load_clip
import torch
import clip

model, preprocess, device = load_clip()

def image_to_embedding(img: Image.Image):
    img_input = preprocess(img).unsqueeze(0).to(device)
    with torch.no_grad():
        emb = model.encode_image(img_input).float()
        emb /= emb.norm(dim=-1, keepdim=True)
    return emb.cpu().numpy().astype("float32")

def text_to_embedding(text: str):
    tokens = clip.tokenize([text]).to(device)
    with torch.no_grad():
        emb = model.encode_text(tokens).float()
        emb /= emb.norm(dim=-1, keepdim=True)
    return emb.cpu().numpy().astype("float32")

def load_indexes():
    img_index = faiss.read_index("index/faiss_image.index")
    txt_index = faiss.read_index("index/faiss_text.index")
    return img_index, txt_index

def search_image(img: Image.Image, top_k=40):
    img_index, _ = load_indexes()
    q = image_to_embedding(img)
    D, I = img_index.search(q, top_k)
    return I[0], D[0]

def search_text(text: str, top_k=40):
    _, txt_index = load_indexes()
    q = text_to_embedding(text)
    D, I = txt_index.search(q, top_k)
    return I[0], D[0]

def hybrid_search(img: Image.Image, text: str = None, top_k=10, w_img=0.7, w_txt=0.3):
    img_ids, img_scores = search_image(img, top_k=40)

    if not text:
        return img_ids[:top_k], img_scores[:top_k]

    txt_ids, txt_scores = search_text(text, top_k=40)

    merged_scores = {}

    for pid, s in zip(img_ids, img_scores):
        merged_scores[pid] = merged_scores.get(pid, 0) + w_img * float(s)

    for pid, s in zip(txt_ids, txt_scores):
        merged_scores[pid] = merged_scores.get(pid, 0) + w_txt * float(s)

    merged_sorted = sorted(merged_scores.items(), key=lambda x: x[1], reverse=True)
    final_ids = [x[0] for x in merged_sorted[:top_k]]
    final_scores = [x[1] for x in merged_sorted[:top_k]]
    return final_ids, final_scores
