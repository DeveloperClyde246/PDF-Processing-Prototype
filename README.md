# PDF Processing Prototype

The local Streamlit application is in `PDF-Filling/streamlit/`. The separate Google Colab notebook and its supporting code are in `PDF-Filling/colab/`. The Colab notebook pulls its code from GitHub, so changes must be pushed to the branch selected in the notebook before they can be used there.

Streamlit + Ollama Qwen3-VL + PyMuPDF. Upload a PDF and provide answers as JSON; review AI-suggested boxes and download the filled PDF.

From the repository root with Ollama running and qwen3-vl:4b-instruct downloaded:

    .\.venv\Scripts\Activate.ps1
    python -m pip install -r PDF-Filling/streamlit/requirements.txt
    streamlit run PDF-Filling/streamlit/app.py

Use descriptive answer keys and boolean values for checkboxes. Suggested boxes use normalized 0-1000 coordinates from the top left, with one-based page numbers. Check every placement and the downloaded PDF; the model can misplace or omit fields. Text that cannot fit is reported. Password-protected files and signatures are not supported. PyMuPDF is available under AGPL or commercial terms.

Performance settings let you lower rendering DPI. Ollama requests have no timeout, so CPU inference may take minutes or wait indefinitely. Lower DPI can reduce accuracy. Model output is capped at 512 tokens per page.
