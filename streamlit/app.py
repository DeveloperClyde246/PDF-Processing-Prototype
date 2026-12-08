import streamlit as st


navigation = st.navigation({
    "PDF Filling": [
        st.Page("pages/0_Qwen_Fill.py", title="Qwen PDF Fill", default=True),
        st.Page("pages/1_Gemini_PDF_Fill.py", title="Gemini PDF Fill"),
        st.Page("pages/2_Managed_Agent_PDF_Fill.py", title="Managed Agent PDF Fill"),
        st.Page("pages/3_Codex_PDF_Fill.py", title="Codex PDF Fill"),
        st.Page("pages/4_Grok_Build_PDF_Fill.py", title="Grok Build PDF Fill"),
    ],
    "PDF Label Extraction": [
        st.Page("pages/0_Qwen_Label_Extraction.py", title="Qwen Label Extraction"),
        st.Page("pages/1_Codex_Label_Extraction.py", title="Codex Label Extraction"),
        st.Page("pages/2_Grok_Label_Extraction.py", title="Grok Label Extraction"),
        st.Page("pages/3_Codex_Fillable_PDF.py", title="Codex Fillable PDF"),
    ],
})
navigation.run()
