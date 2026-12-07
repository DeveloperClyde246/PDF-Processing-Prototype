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
