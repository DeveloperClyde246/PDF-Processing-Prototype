"""Prepare placement suggestions for Streamlit review and fill approved boxes."""

from base64 import b64encode

import pymupdf

from pdf_geometry import draw_answer, refine_date_cells, refine_placement


def normalize_answers(raw):
    if not isinstance(raw, dict) or not raw:
        raise ValueError('answers must be a non-empty dictionary.')
    normalized = {}
    for key, entry in raw.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError('Each answer must have a non-empty string key.')
        if isinstance(entry, dict):
            if set(entry) != {'type', 'value'}:
                raise ValueError(f"{key}: expected exactly 'type' and 'value'.")
            kind, value = entry['type'], entry['value']
            if kind not in ('text', 'option', 'checkbox'):
                raise ValueError(f'{key}: type must be text, option, or checkbox.')
            if kind == 'checkbox' and not isinstance(value, bool):
                raise ValueError(f'{key}: checkbox value must be True or False.')
            if kind == 'option' and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f'{key}: option value must be a non-empty string.')
            if kind == 'text' and (isinstance(value, bool) or not isinstance(value, (str, int, float))):
                raise ValueError(f'{key}: text value must be a string or number.')
            normalized[key] = {'type': kind, 'value': value}
        elif isinstance(entry, bool):
            normalized[key] = {'type': 'checkbox', 'value': entry}
        elif isinstance(entry, (str, int, float)):
            # For flat strings, keep the old model-based type detection.
            normalized[key] = {'type': None, 'value': entry}
        else:
            raise ValueError(f'{key}: answer must be a scalar or a typed dictionary.')
    return normalized


def normalize_page_answers(raw, page_count):
    if not isinstance(raw, dict):
        return normalize_answers(raw)
    values, pages = {}, {}
    for label, entry in raw.items():
        if isinstance(entry, dict) and "page" in entry:
            page = entry["page"]
            if type(page) is not int or not 1 <= page <= page_count:
                raise ValueError(f"{label}: page must be an integer from 1 to {page_count}.")
            pages[label] = page
            entry = {key: value for key, value in entry.items() if key != "page"}
        values[label] = entry
    answers = normalize_answers(values)
    for label, page in pages.items():
        answers[label]["page"] = page
    return answers


def rect(page, box):
    r = page.rect
    return pymupdf.Rect(r.x0+box[0]*r.width/1000, r.y0+box[1]*r.height/1000,
                        r.x0+box[2]*r.width/1000, r.y0+box[3]*r.height/1000)

def valid(p, answers, page):
    if not isinstance(p, dict):
        return None
    k, t, b = p.get("key"), p.get("type", "text"), p.get("box")
    if not isinstance(k, str) or k not in answers or t not in ("text", "checkbox", "option"):
        return None
    if not isinstance(b, list) or len(b) != 4 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in b):
        return None
    if not (0 <= b[0] < b[2] <= 1000 and 0 <= b[1] < b[3] <= 1000):
        return None
    spec = answers[k]
    kind = spec["type"] or t
    placement = {"key": k, "type": kind, "box": b, "page": page}
    if kind == "option" and isinstance(spec["value"], str) and spec["value"].strip():
        placement["option_label"] = spec["value"].strip()
    return placement


def render_qwen_preview(source, suggestions):
    """Render page 1 with only the model's proposed boxes."""
    blue = (0.08, 0.35, 0.78)
    with pymupdf.open(stream=source, filetype="pdf") as doc:
        page = doc[0]
        for suggestion in suggestions:
            if suggestion["page"] != 1:
                continue
            box = rect(page, suggestion["box"])
            page.draw_rect(box * page.derotation_matrix, color=blue, width=1.5, dashes="[4 3] 0")
            label = pymupdf.Point(box.x0, max(8, box.y0 - 3))
            page.insert_text(label * page.derotation_matrix, suggestion["key"],
                             fontsize=8, color=blue, rotate=page.rotation)
        return page.get_pixmap(dpi=120, alpha=False).tobytes("png")


def build_review(doc, suggestions, answers):
    pages, refined = [], []
    for page in doc:
        image = page.get_pixmap(dpi=100, alpha=False)
        encoded = b64encode(image.tobytes("png")).decode("ascii")
        pages.append({"image": "data:image/png;base64," + encoded,
                      "ratio": image.width / image.height})
    for suggestion in suggestions:
        page = doc[suggestion["page"] - 1]
        spec = answers[suggestion["key"]]
        value = spec["value"]
        placement = None
        if spec["type"] is None and suggestion["type"] != "option" and isinstance(value, str) and value.strip():
            option = dict(suggestion, type="option", option_label=value.strip())
            placement, _ = refine_placement(page, option)
        if placement is None:
            placement, _ = refine_placement(page, suggestion)
        if placement is None:
            continue
        placement = refine_date_cells(page, placement, value)
        visible = (pymupdf.Rect(placement["rect"]) * page.rotation_matrix) & page.rect
        if visible.is_empty:
            continue
        dimensions = (page.rect.width, page.rect.height) * 2
        refined.append(dict(placement, box=[coordinate * 1000 / dimension
                                            for coordinate, dimension in zip(visible, dimensions)]))
    return pages, refined


def fill_pdf(source, edits, analysis):
    answers = analysis["answer_specs"]
    warnings = analysis["warnings"].copy()
    refined = {(p["page"], p["key"], p["type"], tuple(p["box"])): p for p in analysis["refined"]}
    approved = []
    with pymupdf.open(stream=source, filetype="pdf") as doc:
        for edit in edits:
            number = edit.get("page") if isinstance(edit, dict) else None
            placement = valid(edit, answers, number)
            if placement is None or type(number) is not int or not 1 <= number <= len(doc):
                raise ValueError("The review contains an invalid placement.")
            key, kind, box = placement["key"], placement["type"], placement["box"]
            value = answers[key]["value"]
            page = doc[number - 1]
            original = refined.get((number, key, kind, tuple(box)))
            if original is not None:
                placement = original
            else:
                area = rect(page, box) * page.derotation_matrix
                placement.update(rect=list(area), cells=[])
            approved.append(placement)
            if kind != "text" or placement["cells"]:
                warning = draw_answer(page, placement, value)
                if warning:
                    warnings.append(warning)
                continue
            area = pymupdf.Rect(placement["rect"])
            for size in (11, 10, 9, 8, 7, 6):
                if page.insert_textbox(area, str(value), fontsize=size, fontname="helv") >= 0:
                    break
            else:
                warnings.append(f"{key}: text did not fit in the approved box.")
        filled = doc.tobytes(garbage=3, deflate=True)
    found = {p["key"] for p in approved}
    report = {"placements": approved, "model_suggestions": analysis["suggestions"],
              "not_found": [key for key in answers if key not in found], "warnings": warnings}
    return filled, report
