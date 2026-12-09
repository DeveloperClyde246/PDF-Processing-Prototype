from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import pymupdf

from fillable_pdf import open_flat_pdf


def find_commonforms():
    environment = Path(__file__).resolve().parents[1] / "tmp" / "commonforms-venv"
    for relative_path in ("Scripts/commonforms.exe", "bin/commonforms"):
        executable = environment / relative_path
        if executable.is_file():
            return str(executable)
    return shutil.which("commonforms")


def convert_with_commonforms(source, executable, model):
    with open_flat_pdf(source) as pdf:
        page_count = len(pdf)

    with TemporaryDirectory(prefix="commonforms-") as directory:
        input_pdf = Path(directory) / "input.pdf"
        output_pdf = Path(directory) / "fillable.pdf"
        input_pdf.write_bytes(source)
        try:
            result = subprocess.run(
                [executable, str(input_pdf), str(output_pdf), "--model", model, "--device", "cpu"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("CommonForms took longer than 15 minutes. Try FFDNet-S.") from exc
        if result.returncode:
            details = (result.stderr.strip() or result.stdout.strip())[-1500:]
            raise RuntimeError(details or f"CommonForms exited with code {result.returncode}.")
        if not output_pdf.is_file():
            raise RuntimeError("CommonForms did not produce a PDF.")
        output = output_pdf.read_bytes()

    with pymupdf.open(stream=output, filetype="pdf") as pdf:
        if len(pdf) != page_count:
            raise ValueError("The generated PDF has a different page count from the source.")
        counts = [sum(1 for _ in page.widgets()) for page in pdf]
    return output, counts
