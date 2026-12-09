import hashlib
from pathlib import Path

import pymupdf
import streamlit as st

from codex_pdf import render_page
from fillable_pdf import convert_to_fillable_pdf
from token_usage import show_token_usage


RESULT_KEY = "codex_fillable_pdf"

st.set_page_config(page_title="Codex Fillable PDF", layout="wide")
st.title("Codex Fillable PDF")
st.caption("Convert a flat or scanned PDF into a form you can fill in a PDF reader.")

uploaded_pdf = st.file_uploader("Upload a flat PDF", type=["pdf"])
if uploaded_pdf is None:
    st.session_state.pop(RESULT_KEY, None)
    st.stop()

source = uploaded_pdf.getvalue()
source_id = hashlib.sha256(source).hexdigest()
result = st.session_state.get(RESULT_KEY)
if result and result["source_id"] != source_id:
    st.session_state.pop(RESULT_KEY)
    result = None

if st.button("Convert with Codex", type="primary"):
    st.session_state.pop(RESULT_KEY, None)
    result = None
    with st.spinner("Codex is locating entry areas on each page…", show_time=True):
        try:
            output, field_counts, usage_by_page = convert_to_fillable_pdf(source)
        except (OSError, RuntimeError, ValueError) as exc:
            st.error(f"Conversion failed. {exc}")
        else:
            result = {
                "source_id": source_id,
                "pdf": output,
                "field_counts": field_counts,
                "usage_by_page": usage_by_page,
            }
            st.session_state[RESULT_KEY] = result

if result:
    counts = result["field_counts"]
    st.success(f"Added {sum(counts)} fillable fields across {sum(count > 0 for count in counts)} pages.")
    show_token_usage(
        result.get("usage_by_page", []),
        "Codex did not report token usage for this conversion.",
    )
    st.download_button(
        "Download fillable PDF",
        result["pdf"],
        file_name=f"{Path(uploaded_pdf.name).stem}-fillable.pdf",
        mime="application/pdf",
    )
    page_number = st.number_input(
        "Preview page", min_value=1, max_value=len(counts), step=1, key=f"fillable-preview-{source_id}"
    )
    st.caption(f"Page {page_number} · {counts[page_number - 1]} fields. Outlines mark field locations in this preview.")
    with pymupdf.open(stream=result["pdf"], filetype="pdf") as preview:
        page = preview[page_number - 1]
        for widget in page.widgets():
            page.draw_rect(widget.rect, color=(0.05, 0.4, 0.85), width=0.8)
        st.image(render_page(page))
