import hashlib
import json
from pathlib import Path
from time import perf_counter

import pymupdf
import streamlit as st

from extraction import DEFAULT_MODEL, extract_first_page, render_page


st.set_page_config(page_title="PDF Label Extraction", layout="wide")
st.title("PDF Label Extraction")
st.caption("Use Qwen through Ollama to extract field labels, types, and choices from page 1.")

uploaded_pdf = st.file_uploader("Upload a PDF", type=["pdf"])
model = st.text_input("Ollama model", DEFAULT_MODEL).strip()

if uploaded_pdf is None:
    st.session_state.pop("extraction", None)
    st.stop()

source = uploaded_pdf.getvalue()
request_key = (hashlib.sha256(source).hexdigest(), model, "runner-retry")
saved = st.session_state.get("extraction")
if saved and saved["key"] != request_key:
    st.session_state.pop("extraction")
    saved = None

if st.button("Extract fields", type="primary", disabled=not model):
    with st.spinner("Analyzing page 1…", show_time=True):
        started_at = perf_counter()
        try:
            result, dpi = extract_first_page(source, model)
        except (ValueError, RuntimeError) as exc:
            st.error(f"Extraction failed. {exc}")
        else:
            saved = {
                "key": request_key,
                "result": result,
                "dpi": dpi,
                "elapsed_seconds": perf_counter() - started_at,
            }
            st.session_state["extraction"] = saved

if saved:
    result = saved["result"]
    st.caption(f"Extraction took {saved['elapsed_seconds']:.1f} seconds.")
    if saved["dpi"] == 110:
        st.info("Ollama disconnected on the first attempt. Extraction succeeded on retry at 110 DPI.")
    st.download_button(
        "Download JSON",
        json.dumps(result, indent=2, ensure_ascii=False),
        file_name=f"{Path(uploaded_pdf.name).stem}-labels.json",
        mime="application/json",
    )
    preview, output = st.columns(2)
    with preview:
        st.subheader("Page 1 preview")
        with pymupdf.open(stream=source, filetype="pdf") as pdf:
            st.image(render_page(pdf[0], saved["dpi"]))
    with output:
        st.subheader("Page 1 fields")
        if not result["fields"]:
            st.info("Qwen found no fields on this page.")
        st.json(result)
