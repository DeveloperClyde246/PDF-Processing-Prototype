from hashlib import sha256
from pathlib import Path

import streamlit as st

from commonforms_pdf import convert_with_commonforms, find_commonforms


STATE = "commonforms_pdf_result"

st.set_page_config(page_title="CommonForms FFDNet", layout="wide")
st.title("CommonForms FFDNet")
st.caption("Detect fields in a flat PDF locally and download an interactive PDF.")

executable = find_commonforms()
if executable is None:
    st.info("Install the CommonForms CLI in the separate environment below, or make it available on PATH.")
    st.code(
        "py install 3.12\n"
        "py -3.12 -m venv tmp/commonforms-venv\n"
        ".\\tmp\\commonforms-venv\\Scripts\\python.exe -m pip install commonforms",
        language="powershell",
    )
    st.stop()

uploaded = st.file_uploader("Upload the original flat PDF", type=["pdf"])
model = st.selectbox("Detection model", ["FFDNet-S", "FFDNet-L"])
st.caption("FFDNet-S runs faster on CPU. The first run downloads the selected model.")
if uploaded is None:
    st.session_state.pop(STATE, None)
    st.stop()

source = uploaded.getvalue()
request_key = (sha256(source).hexdigest(), model)
saved = st.session_state.get(STATE)
if saved and saved["key"] != request_key:
    st.session_state.pop(STATE)
    saved = None

if st.button("Detect fields and create fillable PDF", type="primary"):
    st.session_state.pop(STATE, None)
    saved = None
    with st.spinner(f"{model} is detecting form fields…", show_time=True):
        try:
            output, counts = convert_with_commonforms(source, executable, model)
        except (OSError, RuntimeError, ValueError) as exc:
            st.error(f"Conversion failed. {exc}")
        else:
            saved = {"key": request_key, "output": output, "counts": counts}
            st.session_state[STATE] = saved

if saved:
    counts = saved["counts"]
    if sum(counts):
        st.success(f"Created {sum(counts)} interactive fields across {len(counts)} pages.")
        st.download_button(
            "Download fillable PDF", saved["output"],
            file_name=f"{Path(uploaded.name).stem}-fillable.pdf", mime="application/pdf",
        )
        with st.expander("Fields by page"):
            st.table([{"Page": page, "Fields": count} for page, count in enumerate(counts, 1)])
    else:
        st.info("No fields were detected. Try the other detection model.")
