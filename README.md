# PDF Processing Prototype

The local Streamlit app is in `streamlit/`. Its sidebar includes PDF filling, label extraction, and flat-to-fillable PDF conversion. See the [Streamlit guide](streamlit/README.md) for label extraction and conversion. The Google Colab notebook and its supporting code are in `PDF-Filling/colab/`. The notebook pulls its code from GitHub, so changes must be pushed to the branch selected in the notebook before they can be used there.

Streamlit + Ollama Qwen3.5 + PyMuPDF. Upload a PDF and provide answers as JSON. Analyze page 1, review the blue Qwen suggestions and red refined boxes, then approve the placements and fill the PDF.

From the repository root with Ollama running:

    ollama pull qwen3.5:9b
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r streamlit/requirements.txt
    python -m streamlit run streamlit/app.py

Use descriptive answer keys and boolean values for checkboxes. In Review, move, resize, relink, add, or remove boxes. Click an uncovered blue suggestion to use it as a placement. Check every placement and the downloaded PDF because the model can misplace or omit fields. Text that cannot fit is reported. Password-protected files and signatures are not supported. PyMuPDF is available under AGPL or commercial terms.

You can mix flat answers with explicit field types:

```json
{
  "Nama Lengkap": {"type": "text", "value": "Jane Doe"},
  "Bertindak untuk": {"type": "option", "value": "Diri sendiri"},
  "Setuju": {"type": "checkbox", "value": true}
}
```

Performance settings let you lower rendering DPI. Ollama requests have no timeout, so CPU inference may take minutes or wait indefinitely. Lower DPI can reduce accuracy. The model output limit scales with the number of answers, from 512 to 4096 tokens.
