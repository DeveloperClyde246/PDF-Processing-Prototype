import httpx
import ollama

from codex_pdf import render_page
from fillable_pdf import PagePlacements, placement_prompt
from reviewed_form import review_placements


DEFAULT_MODEL = "qwen3.5:9b"
CONTEXT_TOKENS = 16_384


def request_placements(client, model, page, dpi=180):
    response = client.chat(
        model=model,
        messages=[{"role": "user", "content": placement_prompt(page), "images": [render_page(page, dpi)]}],
        format=PagePlacements.model_json_schema(),
        think=False,
        options={"temperature": 0, "num_ctx": CONTEXT_TOKENS, "num_predict": 8192},
    )
    if response.done_reason == "length":
        raise ValueError("Qwen reached its output limit before completing the page.")
    placements = PagePlacements.model_validate_json(response.message.content or "")
    usage = {}
    if response.prompt_eval_count is not None:
        usage["input_tokens"] = response.prompt_eval_count
    if response.eval_count is not None:
        usage["output_tokens"] = response.eval_count
    if len(usage) == 2:
        usage["total_tokens"] = usage["input_tokens"] + usage["output_tokens"]
    return placements, usage


def discover_fields_with_qwen(pdf, model):
    client = ollama.Client(timeout=3600)
    fields = []
    usage_by_page = []
    skipped = []
    for page in pdf:
        page_number = page.number + 1
        try:
            try:
                placements, usage = request_placements(client, model, page)
            except ollama.ResponseError as exc:
                if exc.status_code != 500 or "wsarecv" not in str(exc).lower():
                    raise
                placements, usage = request_placements(client, model, page, dpi=110)
            fields.extend(review_placements(page, placements, skipped=skipped))
            usage_by_page.append(usage)
        except ConnectionError as exc:
            raise ValueError(f"Page {page_number}. Start Ollama and try again.") from exc
        except httpx.TimeoutException as exc:
            raise ValueError(f"Page {page_number}. Ollama timed out.") from exc
        except (httpx.HTTPError, ollama.ResponseError, OSError, RuntimeError, ValueError) as exc:
            raise ValueError(f"Page {page_number}. {exc}") from exc
    return fields, usage_by_page, skipped
