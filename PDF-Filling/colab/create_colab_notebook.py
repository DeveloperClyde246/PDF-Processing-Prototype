"""Generate the starter Colab notebook; changes to the notebook are not merged."""
import json
from pathlib import Path

cells = []

def markdown(text):
    cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': text.splitlines(keepends=True)})

def code(text):
    cells.append({'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': text.splitlines(keepends=True)})

markdown('''# PDF filling with Qwen on Colab

Select **Runtime → Change runtime type → T4 GPU** (or another available GPU), then run the cells in order. The free GPU is subject to availability and session limits. This notebook uses temporary runtime storage; setup and uploads must be repeated after a reset. Use sample data and review all placements. The model can return incorrect coordinates.
''')
code('''!nvidia-smi
''')
markdown('''If the command above fails or shows no GPU, select a GPU runtime before continuing. A GPU can improve speed but does not guarantee correct placement.

## Install and start Ollama
The installation downloads and runs Ollama's official Linux installation script in this temporary Colab runtime.
''')
code('''!apt-get update -qq && apt-get install -y -qq zstd
!curl -fsSL https://ollama.com/install.sh | sh
%pip install -q pymupdf ollama
''')
code('''import subprocess, time, urllib.request

try:
    urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2)
    print("Ollama is already running")
except Exception:
    log = open("/tmp/ollama.log", "a")
    server = subprocess.Popen(["ollama", "serve"], stdout=log, stderr=log, start_new_session=True)
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2)
            print("Ollama is ready")
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError("Ollama did not start. Inspect /tmp/ollama.log")

subprocess.run(["ollama", "pull", "qwen3-vl:4b-instruct"], check=True)
''')
markdown('''## Upload a PDF and enter answers
Use descriptive field labels as keys and sample values. Boolean values can be used for checkboxes.
''')
code('''from google.colab import files
uploaded = files.upload()
pdf_names = [name for name in uploaded if name.lower().endswith('.pdf')]
if len(pdf_names) != 1:
    raise ValueError("Upload exactly one PDF.")
pdf_bytes = uploaded[pdf_names[0]]
answers = {
    "Bertindak untuk": "Diri sendiri",
}
print("PDF:", pdf_names[0], "| Answer keys:", list(answers))
''')
markdown('''## Get the latest prototype code
Run this cell after code changes have been pushed to the GitHub `dev` branch. The repository must be accessible to the Colab runtime. This executes code from that branch, so only use a repository and branch you trust.
''')
code('''import subprocess
from pathlib import Path

REPO_URL = 'https://github.com/DeveloperClyde246/PDF-Processing-Prototype.git'
REPO_BRANCH = 'dev'
REPO_DIR = Path('/content/PDF-Processing-Prototype')
if not REPO_DIR.exists():
    subprocess.run(['git', 'clone', '--single-branch', '--branch', REPO_BRANCH, REPO_URL, str(REPO_DIR)], check=True)
else:
    subprocess.run(['git', '-C', str(REPO_DIR), 'pull', '--ff-only', 'origin', REPO_BRANCH], check=True)
print('Repository commit:')
subprocess.run(['git', '-C', str(REPO_DIR), 'log', '-1', '--oneline'], check=True)
''')
markdown('''## Analyze and fill
The printed Ollama processor listing shows whether the model was loaded on the GPU. Red boxes show geometry-refined placements. The model's box is normalized from 0–1000; refined rectangles use PDF points. Both use a top-left origin. Review each placement: the model and geometry matching can be wrong. Fields without matching selectable labels and drawn rectangles are skipped.
''')
code('''from pathlib import Path
geometry_path = REPO_DIR / 'PDF-Filling' / 'colab' / 'pdf_geometry.py'
exec(compile(geometry_path.read_text(encoding='utf-8'), str(geometry_path), 'exec'))
workflow_path = REPO_DIR / 'PDF-Filling' / 'colab' / 'colab_workflow.py'
exec(compile(workflow_path.read_text(encoding='utf-8'), str(workflow_path), 'exec'))
''')
markdown('''## View results
The filled PDF is rendered as page images below, followed by the placement JSON.
''')
code('''from IPython.display import display, Image, JSON

with pymupdf.open('filled.pdf') as filled_doc:
    for page_number, page in enumerate(filled_doc, 1):
        print(f'Filled PDF — page {page_number}')
        display(Image(data=page.get_pixmap(dpi=120, alpha=False).tobytes('png')))

print('Placement JSON:')
display(JSON(report, expanded=True))
''')

# Regenerating overwrites the notebook, including any manual edits to its cells.
notebook = {'cells': cells, 'metadata': {'colab': {'name': 'PDF Filling Prototype'}, 'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'accelerator': 'GPU'}, 'nbformat': 4, 'nbformat_minor': 5}
path = Path(__file__).with_name('pdf_filling_colab.ipynb')
path.write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Created {path}')
