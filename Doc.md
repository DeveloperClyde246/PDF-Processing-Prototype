The code in **`PDF-Filling/colab`** uses a fixed pipeline: Qwen suggests where fields are, then PyMuPDF checks the PDF’s own text and shapes to determine where to write.

```text
Upload PDF + answers
        ↓
Render each PDF page as an image
        ↓
Qwen suggests field positions
        ↓
Validate Qwen’s JSON
        ↓
Find labels and drawn boxes in the PDF
        ↓
Write answers onto a copy
        ↓
Show PDF preview + placement report
```

### 1. Notebook: setup and input

[pdf_filling_colab.ipynb](C:/Users/DFS/vscode-repos/PDF-Processing-Prototype/PDF-Filling/colab/pdf_filling_colab.ipynb) is what you run in Google Colab. It:

1. Checks for a GPU and installs Ollama, PyMuPDF, and the Python Ollama client.
2. Starts Ollama and downloads `qwen3-vl:4b-instruct`.
3. Lets you upload a PDF and define `answers`.
4. Pulls the supporting Python code from GitHub.
5. Runs that code and displays the result.

One current detail: the notebook’s pull cell says `REPO_BRANCH = 'master'`, while its instructions mention `dev`. The branch in that cell needs to match the branch containing the code you want to run.

### 2. `colab_workflow.py`: ask Qwen for placements

[colab_workflow.py](C:/Users/DFS/vscode-repos/PDF-Processing-Prototype/PDF-Filling/colab/colab_workflow.py) controls the process.

First, it validates your answers. With typed input, you can tell it whether a value is text, an option, or a checkbox:

```python
answers = {
    "Nama Lengkap": {
        "type": "text",
        "value": "Jane Doe",
    },
    "Bertindak untuk": {
        "type": "option",
        "value": "Diri sendiri",
    },
}
```

Then it renders **each PDF page as an image** and sends that image and the answers to Qwen through Ollama. Qwen returns suggested positions in JSON. Its coordinates are normalized from `0` to `1000`, with the top-left as the origin.

The workflow rejects suggestions with unknown keys, invalid types, or invalid coordinates. When you explicitly provide a type, the workflow uses your type instead of relying on Qwen’s classification.

### 3. `pdf_geometry.py`: refine the positions

[pdf_geometry.py](C:/Users/DFS/vscode-repos/PDF-Processing-Prototype/PDF-Filling/colab/pdf_geometry.py) uses Qwen’s suggestion together with the PDF’s selectable text and drawn rectangles.

For example:

- **Text field:** find the label, then look for a drawn rectangle to its right.
- **Option:** find the group and selected option labels, then look for a checkbox to the left of the option.
- **Number with individual boxes:** find adjacent rectangles and write one character in each.
- **Date:** for a `DD/MM/YYYY` value, look for the supported eight-box arrangement.

These are heuristics. They worked for parts of your CIMB form, but a different layout or a scanned PDF may not expose the same text and shapes.

### 4. Preview, fill, and report

The workflow creates a preview with **red boxes** showing the refined positions. Then it opens the original PDF again and writes the answers onto a separate copy called `filled.pdf`. The red preview boxes aren’t included in that filled copy.

It also creates `placements.json`, containing:

- **`model_suggestions`** — Qwen’s validated initial positions.
- **`placements`** — positions after PDF geometry refinement.
- **`not_found`** — answer keys without a refined position.
- **`warnings`** — fields that were skipped or couldn’t be filled.

A field can appear in `placements` but still have a drawing warning, so check both the warnings and the completed PDF.

### 5. `create_colab_notebook.py`: notebook generator

[create_colab_notebook.py](C:/Users/DFS/vscode-repos/PDF-Processing-Prototype/PDF-Filling/colab/create_colab_notebook.py) generates the notebook file. It is **not executed as part of the normal Colab workflow**. Running it locally recreates—and overwrites—the notebook, so manual edits to the notebook could be lost.

The key distinction from `colab_agent` is that this `colab` version has a **predefined sequence**: Qwen suggests positions once per page, and your Python code decides how to refine and fill them.