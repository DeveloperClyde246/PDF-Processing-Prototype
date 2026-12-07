# PDF Label Extraction

Upload a PDF to identify visible form fields with Qwen. The app renders page 1,
including scanned pages, and lets you compare the detected fields with the source.
Review the output for omissions, transcription errors, and incorrectly grouped options.

## Run

With Ollama running, execute these commands from the repository root:

```powershell
ollama pull qwen3.5:9b
python -m pip install -r PDF-Label-Extraction/requirements.txt
python -m streamlit run PDF-Label-Extraction/app.py
```

Use the model input to select another installed vision-capable Qwen model.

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

## Grok

Install the Grok Build CLI, sign in with `grok login`, and select
**Grok Label Extraction** in the Streamlit sidebar. The app looks for `grok`
on PATH or in the Grok installation's `bin` directory. Grok uses its own
sign-in and receives the rendered image and embedded text for each page.
Review results by page and download the full document's fields as JSON.
