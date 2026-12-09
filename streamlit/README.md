# PDF Label Extraction

## Convert a flat PDF with CommonForms FFDNet

Open **CommonForms FFDNet** under **PDF Filling**. Upload a flat PDF, choose a
model, and click **Detect fields and create fillable PDF**. Download the result
and open it in a PDF viewer to test the interactive fields.

On Windows, install the CLI from the repository root in a separate environment:

```powershell
py install 3.12
py -3.12 -m venv tmp/commonforms-venv
.\tmp\commonforms-venv\Scripts\python.exe -m pip install commonforms
```

The page also accepts a `commonforms` executable on PATH. Detection runs on CPU
and downloads the selected model on its first run.

## Fill an interactive PDF from JSON

Open **JSON PDF Fill** under **PDF Filling**. Upload an interactive PDF and
paste an object keyed by PDF field labels or internal field names. Each entry
specifies a `type`, a `value`, and a `page` number starting at 1. Use strings
for identifiers that contain leading zeros. The page reports entries it cannot
match and lets you download the filled PDF with its fields still editable.

## Review and reuse a flat PDF form

Open **Reviewed PDF Form** under **PDF Filling** and upload the original flat
PDF. Detect the fields with Codex or add fields manually. In **Review fields**,
select a field to edit its label, type, or dropdown options. Drag a box on the
PDF preview to move it, or drag its lower-right handle to resize it.
Use **Add a table row** to create separate fields for its writable columns or
leave the column headings blank to create one merged field. Segmented text
shows a guide for each character box in the review preview.
In **Enter answers**, save your values or generate a static filled PDF with
answers drawn onto the original pages. Edit answers in the app and export
again to revise the PDF.
For a signature field, type your name in **Enter answers**. The app saves it
with the other answers and prints it in the signature area as page content.

Download the reviewed JSON to keep the field definitions, stable IDs, and saved
answers. To resume later, upload the same original PDF and load that JSON.

Upload a PDF to identify visible form fields with Qwen. The app renders page 1,
including scanned pages, and lets you compare the detected fields with the source.
Review the output for omissions, transcription errors, and incorrectly grouped options.

## Run

With Ollama running, execute these commands from the repository root:

```powershell
ollama pull qwen3.5:9b
python -m pip install -r streamlit/requirements.txt
python -m streamlit run streamlit/app.py
```

Select **Qwen Label Extraction** in the sidebar. Use the model input to select
another installed vision-capable Qwen model.

The downloaded JSON contains the fields detected on page 1 with their page number,
printed label, type, and visible options. Unreadable or missing labels are `null`.
Fields without visible options have an empty `options` array.

## Codex

Install the Python requirements above, sign in with `codex login`, and launch
the same Streamlit app. Select **Codex Label Extraction** in the sidebar.
Codex uses its own sign-in and can run with Ollama stopped. The app looks for the
CLI on PATH or in the Windows Codex desktop installation.

The app sends Codex a rendered image and embedded text for each page, so it can
inspect printed entry areas and scanned forms. You can review fields by
page in the app and download one JSON file for the entire document. The local
CLI sends document content it inspects to the Codex service.

## Codex Fillable PDF

Select **Codex Fillable PDF** in the sidebar, upload a flat or scanned PDF, and
click **Convert with Codex**. Review the field outlines on each page and download
the fillable PDF. The app preserves the original pages and adds interactive text
fields, checkboxes, and digital signature fields. Printed selection marks become
independent checkboxes. Open the download in a PDF reader that supports forms.

## Grok

Install the Grok Build CLI, sign in with `grok login`, and select
**Grok Label Extraction** in the Streamlit sidebar. The app looks for `grok`
on PATH or in the Grok installation's `bin` directory. Grok uses its own
sign-in and receives the rendered image and embedded text for each page.
Review results by page and download the full document's fields as JSON.
