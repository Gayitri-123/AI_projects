# ui_streamlit.py
import streamlit as st
import requests

st.title("🛍️ AI Shopping Assistant V3")

img_file = st.file_uploader("Upload product image", type=["jpg","jpeg","png"])
text_query = st.text_input("Optional text (brand/color/type)")
top_k = st.slider("Results", 3, 10, 5)

if img_file:
    st.image(img_file, caption="Query Image", use_container_width=True)

    files = {"file": img_file.getvalue()}
    params = {"top_k": top_k, "text": text_query if text_query else None}

    resp = requests.post("http://localhost:8000/search-by-image", files=files, params=params)

    if resp.status_code == 200:
        data = resp.json()
        if data:
            st.info(f"Detected Category: **{data[0]['guessed_category']}** | Color: **{data[0]['guessed_color']}**")

        for r in data:
            st.image(r["image_path"], width=210)
            st.write(f"**{r['name']}**  | Category: {r.get('category','-')}")
            st.write(f"Similarity score: {r['score']:.3f}")
            st.caption(r["explain"])

            st.write("**Price Comparison:**")
            for p in r["prices"]:
                st.write(f"- {p['store']}: ₹{p['price']}")

            st.success(f"Best Deal: {r['best_deal']['store']} ₹{r['best_deal']['price']}")
            st.markdown(f"[Open Product]({r['url']})")
            st.divider()
    else:
        st.error("Search failed")
