from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

import pymupdf
from pydantic import ValidationError


def render_page(page: pymupdf.Page, dpi: int = 180) -> bytes:
    scale = min(dpi / 72, 2400 / max(page.rect.width, page.rect.height))
    return page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes("png")


@contextmanager
def job_workspace(job_root):
    # Inherit the repository ACLs so the CLI sandbox can access the job.
    root = job_root.resolve()
    workspace = root / f"job-{uuid4().hex}"
    workspace.mkdir(parents=True)
    try:
        yield workspace
    finally:
        if workspace.resolve().parent == root:
            shutil.rmtree(workspace)


JOB_ROOT = Path(__file__).resolve().parents[1] / "tmp" / "codex-label-extraction"


def find_codex():
    executable = shutil.which("codex")
    if executable:
        return executable
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        bundled_bin = Path(local_app_data) / "OpenAI" / "Codex" / "bin"
        newest = max(bundled_bin.glob("*/codex.exe"), key=lambda path: path.stat().st_mtime, default=None)
        if newest is not None:
            return str(newest)
    raise ValueError("Install the Codex CLI or add it to PATH, then run `codex login`.")


def inspect_page_with_codex(executable, page, prompt, result_model):
    with job_workspace(JOB_ROOT) as workspace:
        image = workspace / "page.png"
        image.write_bytes(render_page(page, dpi=240))
        schema = workspace / "schema.json"
        schema.write_text(json.dumps(result_model.model_json_schema()), encoding="utf-8")
        output = workspace / "fields.json"
        try:
            completed = subprocess.run(
                [executable, "--ask-for-approval", "never", "exec", "--sandbox", "read-only",
                 "--cd", str(workspace), "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
                 "--color", "never", "--json", "--image", str(image), "--output-schema", str(schema),
                 "--output-last-message", str(output), "-"],
                cwd=workspace, input=prompt, encoding="utf-8", errors="replace",
                capture_output=True, timeout=600,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("The Codex extraction exceeded 10 minutes.") from exc
        if completed.returncode:
            diagnostic = completed.stderr.lower()
            if any(marker in diagnostic for marker in ("not logged in", "unauthorized", "401")):
                raise ValueError("Sign in using `codex login` and retry.")
            if any(marker in diagnostic for marker in ("usage limit", "rate limit", "429")):
                raise ValueError("Codex reached a usage or rate limit. Try again when it resets.")
            if "failed to initialize" in diagnostic and "access is denied" in diagnostic:
                raise ValueError("Windows denied Codex access to its local runtime. Launch Streamlit from your regular PowerShell session.")
            raise ValueError(f"Codex exited with code {completed.returncode}. Check `codex login status`.")
        if not output.is_file():
            raise ValueError("Codex completed without returning an extraction result.")
        try:
            fields = result_model.model_validate_json(output.read_bytes())
            return fields, read_turn_usage(completed.stdout)
        except ValidationError as exc:
            raise ValueError("Codex returned invalid field JSON.") from exc


def read_turn_usage(events):
    for line in reversed(events.splitlines()):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("type") == "turn.completed":
            usage = event.get("usage") or {}
            if type(usage.get("input_tokens")) is int and type(usage.get("output_tokens")) is int:
                return {**usage, "total_tokens": usage["input_tokens"] + usage["output_tokens"]}
    return {}
