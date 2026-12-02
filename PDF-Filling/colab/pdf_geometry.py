"""Refine model-suggested rows using selectable labels and PDF rectangle geometry."""
import pymupdf
import re


def refine_placement(page, placement):
    """Match a model-suggested row to a selectable label and drawn PDF field."""
    key = placement['key'].strip()
    label_text = placement.get('option_label', key).strip()
    labels = page.search_for(label_text)
    if not labels:
        return None, f"{key}: label not found in selectable PDF text; skipped."
    box = placement['box']
    # Convert the model's normalized row midpoint into page coordinates.
    row_y = (box[1] + box[3]) * page.rect.height / 2000 + page.rect.y0
    if placement['type'] == 'option':
        groups = page.search_for(key)
        # Options can appear below the group label or on the same line.
        pairs = [(group, option) for group in groups for option in labels
                 if (-3 <= option.y0 - group.y1 <= 45 or
                     (abs((option.y0 + option.y1 - group.y0 - group.y1) / 2) <= 6
                      and option.x0 > group.x1))]
        if not pairs:
            return None, f"{key}: selected option not found near its group label; skipped."
        group, label = min(pairs, key=lambda pair: (abs((pair[0].y0 + pair[0].y1) / 2 - row_y),
                                                    abs(pair[1].y0 - pair[0].y1)))
    else:
        label = min(labels, key=lambda r: abs((r.y0 + r.y1) / 2 - row_y))
        if abs((label.y0 + label.y1) / 2 - row_y) > max(30, label.height * 3):
            return None, f"{key}: model row and matching label are too far apart; skipped."

    if placement['type'] in ('checkbox', 'option'):
        # This heuristic expects a small drawn checkbox immediately left of its label.
        boxes = []
        for drawing in page.get_drawings():
            for item in drawing['items']:
                if item[0] != 're':
                    continue
                r = pymupdf.Rect(item[1])
                if (4 <= r.width <= 18 and 4 <= r.height <= 18 and
                    0 <= label.x0 - r.x1 <= 15 and
                    r.y0 - 2 <= (label.y0 + label.y1) / 2 <= r.y1 + 2):
                    boxes.append(r)
        if not boxes:
            return None, f"{key}: no checkbox found immediately to the left of the label; skipped."
        chosen = min(boxes, key=lambda r: label.x0 - r.x1)
        refined = dict(placement)
        refined['rect'] = list(chosen)
        refined['cells'] = []
        return refined, None

    # Deduplicate repeated stroke/fill rectangles in exported PDFs.
    unique = {}
    for drawing in page.get_drawings():
        for item in drawing['items']:
            if item[0] != 're':
                continue
            r = pymupdf.Rect(item[1])
            if r.x0 < label.x1 - 1 or r.width < 5 or not (5 <= r.height <= 40):
                continue
            if not (r.y0 - 3 <= (label.y0 + label.y1) / 2 <= r.y1 + 3):
                continue
            unique[tuple(round(v, 1) for v in r)] = r
    candidates = sorted(unique.values(), key=lambda r: r.x0)
    if not candidates:
        return None, f"{key}: no drawn answer rectangle found beside the label; skipped."

    # Adjacent similarly sized rectangles represent one character per box.
    first = candidates[0]
    cells = [first]
    for candidate in candidates[1:]:
        previous = cells[-1]
        if (abs(candidate.x0 - previous.x1) <= 2 and
            abs(candidate.y0 - first.y0) <= 2 and abs(candidate.height - first.height) <= 2 and
            abs(candidate.width - first.width) <= max(2, first.width * 0.2) and
            first.width <= first.height * 2):
            cells.append(candidate)
        else:
            break
    refined = dict(placement)
    refined['rect'] = list(first if len(cells) == 1 else first | cells[-1])
    refined['cells'] = [list(r) for r in cells] if len(cells) >= 3 else []
    return refined, None


def refine_date_cells(page, placement, value):
    """Use eight individual boxes only for a DD/MM/YYYY value and matching geometry."""
    if placement['type'] != 'text' or not re.fullmatch(r'\d{2}/\d{2}/\d{4}', str(value)):
        return placement
    field = pymupdf.Rect(placement['rect'])
    unique = {}
    for drawing in page.get_drawings():
        for item in drawing['items']:
            if item[0] != 're':
                continue
            r = pymupdf.Rect(item[1])
            if (field.x0 - 1 <= r.x0 <= field.x0 + 160 and 5 <= r.width <= 18 and
                abs(r.y0 - field.y0) <= 2 and abs(r.height - field.height) <= 2):
                unique[tuple(round(v, 1) for v in r)] = r
    cells = sorted(unique.values(), key=lambda r: r.x0)[:8]
    if len(cells) != 8:
        return placement
    gaps = [cells[i + 1].x0 - cells[i].x1 for i in range(7)]
    if not all(abs(gaps[i]) <= 2 for i in (0, 2, 4, 5, 6)) or not all(2 < gaps[i] < 25 for i in (1, 3)):
        return placement
    result = dict(placement)
    result['rect'] = list(cells[0] | cells[-1])
    result['cells'] = [list(r) for r in cells]
    result['date_digits'] = True
    return result


def draw_answer(page, placement, value):
    """Draw an answer at the refined position; return a warning when it cannot fit."""
    key = placement['key']
    if placement['type'] == 'option' or placement['type'] == 'checkbox':
        r = pymupdf.Rect(placement['rect'])
        if placement['type'] == 'option' or value is True or str(value).strip().lower() in ('true', 'yes', '1', 'ya'):
            page.draw_line(r.tl, r.br, width=1)
            page.draw_line(r.tr, r.bl, width=1)
        return None
    text = str(value)
    if placement.get('date_digits'):
        text = text.replace('/', '')
    if placement['cells']:
        cells = placement['cells']
        if len(text) > len(cells):
            return f"{key}: {len(text)} characters exceed {len(cells)} boxes; skipped."
        for character, coords in zip(text, cells):
            r = pymupdf.Rect(coords)
            size = min(10, r.height * 0.7, r.width * 0.7)
            width = pymupdf.get_text_length(character, fontname='helv', fontsize=size)
            page.insert_text((r.x0 + (r.width-width)/2, r.y0 + r.height*0.73), character, fontsize=size, fontname='helv')
        return None
    r = pymupdf.Rect(placement['rect'])
    for size in (10, 9, 8, 7, 6):
        if pymupdf.get_text_length(text, fontname='helv', fontsize=size) <= r.width - 4 and size <= r.height * 0.8:
            page.insert_text((r.x0 + 2, r.y0 + (r.height + size * 0.7) / 2), text, fontsize=size, fontname='helv')
            return None
    return f"{key}: answer did not fit in the field; skipped."
