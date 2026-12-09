import hashlib
import json
from pathlib import Path

import pymupdf
import streamlit as st
from pypdf.errors import PyPdfError

from codex_pdf import render_page
from json_pdf_fill import fill_pdf_from_json


RESULT_KEY = "local_json_pdf_fill"
EXAMPLE = """{
  "Nama Lengkap": {"type": "text", "value": "Andi Pratama", "page": 1},
  "Bertindak untuk": {"type": "option", "value": "Diri sendiri", "page": 1},
  "Nama RO (Cabang/Business Unit)": {"type": "text", "value": "Rina Contoh", "page": 2}
}"""

st.set_page_config(page_title="JSON PDF Fill", layout="wide")
st.title("JSON PDF Fill")
st.caption("Fill an existing interactive PDF locally using JSON.")

uploaded_pdf = st.file_uploader("Upload a fillable PDF", type=["pdf"])
answers = st.text_area(
    "Answers as JSON", height=240, placeholder=EXAMPLE,
    help="Use the field label or internal PDF field name as the key. Page numbers start at 1.",
)
with st.expander("Example JSON"):
    st.code(EXAMPLE, language="json")

if uploaded_pdf is None:
    st.session_state.pop(RESULT_KEY, None)
    st.stop()

source = uploaded_pdf.getvalue()
inputs = (hashlib.sha256(source).hexdigest(), answers)
result = st.session_state.get(RESULT_KEY)
if result and result["inputs"] != inputs:
    st.session_state.pop(RESULT_KEY)
    result = None

if st.button("Fill PDF", type="primary"):
    st.session_state.pop(RESULT_KEY, None)
    result = None
    try:
        output, count, skipped = fill_pdf_from_json(source, json.loads(answers))
    except json.JSONDecodeError as exc:
        st.error(f"Invalid JSON on line {exc.lineno}, column {exc.colno}. {exc.msg}.")
    except (OSError, ValueError, PyPdfError) as exc:
        st.error(f"Could not fill the PDF. {exc}")
    else:
        result = {"inputs": inputs, "pdf": output, "count": count, "skipped": skipped}
        st.session_state[RESULT_KEY] = result

if result:
    if result["skipped"]:
        st.warning(f"{len(result['skipped'])} JSON entries were skipped.")
        st.dataframe(result["skipped"], hide_index=True)
    if result["pdf"]:
        st.success(f"Filled {result['count']} fields.")
        st.download_button(
            "Download filled PDF", result["pdf"],
            file_name=f"{Path(uploaded_pdf.name).stem}-filled.pdf", mime="application/pdf",
        )
        with pymupdf.open(stream=result["pdf"], filetype="pdf") as pdf:
            page_number = st.number_input("Preview page", min_value=1, max_value=pdf.page_count, step=1)
            st.image(render_page(pdf[page_number - 1]))
