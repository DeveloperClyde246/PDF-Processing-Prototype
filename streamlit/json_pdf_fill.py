from collections import Counter, defaultdict
from io import BytesIO
import re

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, StreamObject

from colab_workflow import normalize_page_answers


def normalized(text):
    return " ".join(re.findall(r"\w+", str(text).casefold()))


def index_widgets(pdf, fields):
    names = {field.indirect_reference: name for name, field in fields.items()}
    by_page, by_field = [], defaultdict(list)
    for page in pdf.pages:
        page_widgets = defaultdict(list)
        annotations = page.get("/Annots")
        for reference in annotations.get_object() if annotations is not None else ():
            widget = reference.get_object()
            if widget.get("/Subtype") != "/Widget":
                continue
            name = names.get(reference, names.get(widget.get("/Parent")))
            if name is not None:
                page_widgets[name].append(widget)
                by_field[name].append(widget)
        by_page.append(page_widgets)
    return by_page, by_field


def button_appearances(widget):
    normal = widget.get("/AP", DictionaryObject()).get_object().get("/N")
    if normal is not None:
        normal = normal.get_object()
    if isinstance(normal, DictionaryObject) and not isinstance(normal, StreamObject):
        return normal
    return {}


def candidate_values(label, answer, page_widgets, fields):
    key = normalized(label)
    kind, value = answer["type"], answer["value"]
    choice = normalized(value)
    matches = {}
    caption_matches = {}
    for name, widgets in page_widgets.items():
        field = fields[name].indirect_reference.get_object()
        titles = {normalized(title) for title in (name, field.get("/T", ""), field.get("/TU", "")) if title}
        same_field = key in titles
        flags = field.get("/Ff", 0)
        if flags & 1:
            continue
        field_type = field.get("/FT")
        if field_type == "/Tx" and kind in (None, "text") and same_field:
            matches[name] = str(value)
        elif field_type == "/Ch" and kind == "option" and same_field:
            options = field.get("/Opt")
            for option in options.get_object() if options is not None else ():
                export, display = option if isinstance(option, ArrayObject) else (option, option)
                if choice in {normalized(export), normalized(display)}:
                    matches.setdefault(name, set()).add(str(export))
        elif field_type == "/Btn" and not flags & (1 << 16):
            states = {state for widget in widgets for state in button_appearances(widget) if state != "/Off"}
            if kind == "checkbox" and same_field and not flags & (1 << 15):
                matches[name] = states if value else {"/Off"}
            elif kind == "option":
                if same_field:
                    matching_states = {state for state in states if normalized(state) == choice}
                    if matching_states:
                        matches[name] = matching_states
                elif len(states) == 1:
                    if f"{key} {choice}" in titles or f"{choice} {key}" in titles:
                        matches[name] = states
                    elif choice in titles:
                        caption_matches[name] = states
    return [(name, value) for name, values in (matches or caption_matches).items()
            for value in (values if isinstance(values, set) else (values,))]


def fill_pdf_from_json(source, raw_answers):
    reader = PdfReader(BytesIO(source))
    if reader.is_encrypted:
        raise ValueError("Upload an unencrypted PDF.")
    fields = reader.get_fields() or {}
    if not fields:
        raise ValueError("Upload a PDF with interactive AcroForm fields.")
    if any(field.get("/FT") == "/Sig" and field.get("/V") for field in fields.values()):
        raise ValueError("This PDF contains a digital signature. Upload an unsigned copy.")

    answers = normalize_page_answers(raw_answers, len(reader.pages))
    by_page, _ = index_widgets(reader, fields)
    plan, skipped = [], []
    for label, answer in answers.items():
        page_number = answer.get("page")
        if page_number is None:
            raise ValueError(f"{label}: provide the page number.")
        matches = candidate_values(label, answer, by_page[page_number - 1], fields)
        entry = f"Page {page_number}, {label}"
        if len(matches) != 1:
            reason = "Multiple matches" if matches else "No compatible field or choice found"
            skipped.append({"entry": entry, "reason": reason})
        else:
            name, value = matches[0]
            plan.append((name, value, entry))

    counts = Counter(name for name, _, _ in plan)
    updates = {}
    for name, value, entry in plan:
        if counts[name] == 1:
            updates[name] = value
        else:
            skipped.append({"entry": entry, "reason": "Multiple answers target the same field"})

    if not updates:
        return None, 0, skipped

    writer = PdfWriter(clone_from=reader)
    writer_fields = writer.get_fields()
    _, writer_widgets = index_widgets(writer, writer_fields)
    text_values = {}
    for name, value in updates.items():
        field = writer_fields[name].indirect_reference.get_object()
        if field.get("/FT") != "/Btn":
            text_values[name] = value
            continue
        field[NameObject("/V")] = NameObject(value)
        for widget in writer_widgets[name]:
            appearances = button_appearances(widget)
            state = value if value in appearances else "/Off"
            widget[NameObject("/AS")] = NameObject(state)
            if widget is not field:
                widget.pop("/V", None)

    if text_values:
        writer.update_page_form_field_values(None, text_values, auto_regenerate=False)

    output = BytesIO()
    writer.write(output)
    result = PdfReader(output)
    result_fields = result.get_fields()
    _, result_widgets = index_widgets(result, result_fields)
    for name, original_field in fields.items():
        field = result_fields.get(name)
        if name not in updates:
            if field is None or field.get("/V") != original_field.get("/V"):
                raise ValueError(f"An unrelated form field changed: {name}.")
            continue
        value = updates[name]
        widgets = result_widgets[name]
        if field is None or field.get("/V") != value or not widgets:
            raise ValueError(f"Could not verify the saved value for {name}.")
        for widget in widgets:
            normal = widget.get("/AP", DictionaryObject()).get_object().get("/N")
            if normal is not None:
                normal = normal.get_object()
            if field.get("/FT") == "/Btn":
                appearances = button_appearances(widget)
                expected_state = value if value in appearances else "/Off"
                state = widget.get("/AS")
                if state != expected_state or state not in appearances:
                    raise ValueError(f"Could not verify the saved button appearance for {name}.")
            elif (widget.get("/V", field.get("/V")) != value
                  or not isinstance(normal, StreamObject) or not normal.get_data()):
                raise ValueError(f"Could not verify the saved field value and appearance for {name}.")
    return output.getvalue(), len(updates), skipped
