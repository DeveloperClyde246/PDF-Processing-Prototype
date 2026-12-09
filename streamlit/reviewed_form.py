from hashlib import sha256
from typing import Annotated, Literal
from uuid import uuid4

import pymupdf
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from codex_pdf import find_codex, inspect_page_with_codex
from fillable_pdf import (
    FieldPlacement, PagePlacements, open_flat_pdf,
    placement_prompt, widget_rect,
)
from json_pdf_fill import normalized


LocalId = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32}$")]


class FormOption(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: LocalId
    label: str


class ReviewedField(FieldPlacement):
    id: LocalId
    page: int
    label: str
    kind: Literal["text", "multiline", "segmented", "checkbox", "choice", "signature"]
    options: list[FormOption]

    @model_validator(mode="after")
    def check_settings(self):
        if not self.label.strip():
            raise ValueError("Enter a field label.")
        if self.kind == "segmented" and (self.character_count is None or self.character_count < 2):
            raise ValueError("A segmented field needs at least two character boxes.")
        if self.kind == "choice":
            labels = [normalized(option.label) for option in self.options]
            if not labels or "" in labels or len(set(labels)) != len(labels):
                raise ValueError("Enter distinct, nonblank dropdown options.")
            if len({option.id for option in self.options}) != len(self.options):
                raise ValueError("Option IDs must be unique within a field.")
        elif self.options:
            raise ValueError("Options are available for dropdown fields.")
        return self


class ReviewedForm(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    version: Literal[1] = 1
    source_sha256: str
    fields: list[ReviewedField]
    answers: dict[LocalId, str | bool]


def build_table_row(page, box, row_label, column_labels, kind):
    row_label = row_label.strip()
    if not row_label:
        raise ValueError("Enter a row label.")
    widget_rect(page, box)
    left, top, right, bottom = box
    labels = [f"{row_label} — {column}" for column in column_labels] or [row_label]
    width = (right - left) / len(labels)
    return [
        ReviewedField(
            id=uuid4().hex, label=label, page=page.number + 1, kind=kind,
            box=[left + index * width, top, right if index == len(labels) - 1 else left + (index + 1) * width, bottom],
            character_count=None, options=[],
        )
        for index, label in enumerate(labels)
    ]


def discover_fields(pdf):
    executable = find_codex()
    fields = []
    usage_by_page = []
    for page in pdf:
        try:
            placements, usage = inspect_page_with_codex(executable, page, placement_prompt(page), PagePlacements)
            usage_by_page.append(usage)
            fields.extend(review_placements(page, placements))
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError(f"Page {page.number + 1}. {exc}") from exc
    return fields, usage_by_page, []


def review_placements(page, placements, *, skipped=None):
    fields = []
    for index, placement in enumerate(placements.fields, 1):
        data = placement.model_dump()
        data["label"] = (placement.label or "").strip() or f"Field {index}"
        try:
            widget_rect(page, placement.box)
        except ValueError as exc:
            if skipped is None:
                raise
            skipped.append(f"Page {page.number + 1}, {data['label']}: {exc}")
            continue
        fields.append(ReviewedField(**data, id=uuid4().hex, page=page.number + 1, options=[]))
    return fields


def validate_form(form, pdf, digest):
    if form.source_sha256 != digest:
        raise ValueError("This JSON belongs to a different source PDF.")
    by_id = {field.id: field for field in form.fields}
    if len(by_id) != len(form.fields):
        raise ValueError("Field IDs must be unique.")
    for field in form.fields:
        if not 1 <= field.page <= len(pdf):
            raise ValueError(f"{field.label}: page is outside the PDF.")
        widget_rect(pdf[field.page - 1], field.box)
    for id_, value in form.answers.items():
        field = by_id.get(id_)
        if field is None:
            raise ValueError("An answer refers to a missing field.")
        if isinstance(value, bool) != (field.kind == "checkbox"):
            raise ValueError(f"{field.label}: answer type does not match the field.")
        if field.kind == "choice" and value not in {option.id for option in field.options}:
            raise ValueError(f"{field.label}: the selected option no longer exists.")
        if field.kind == "segmented" and len(value) > field.character_count:
            raise ValueError(f"{field.label}: the answer exceeds the number of character boxes.")


def draw_field_text(page, rect, value, *, multiline=False, centered=False, signature=False):
    value = value if multiline else value.replace("\r", " ").replace("\n", " ")
    if not value.strip():
        return
    # Helvetica's built-in PDF encoding covers Western text. Use the bundled
    # Unicode font for other scripts and reject glyphs it cannot represent.
    fontname = "tiit" if signature else "helv"
    try:
        value.encode("cp1252")
    except UnicodeEncodeError:
        fontname = "china-s"
        font = pymupdf.Font("cjk")
        if any(not font.has_glyph(ord(char)) for char in value if not char.isspace()):
            raise ValueError("The PDF font does not support a character in this answer.")

    margin = min(2, rect.width * 0.08, rect.height * 0.08)
    rotation = page.rotation
    for size in range(18 if signature else 12, 4, -1):
        area = rect + (margin, margin, -margin, -margin)
        if not multiline:
            top_offset = max(0, (area.height - size * 1.45) / 2)
            area.y0 += top_offset
        result = page.insert_textbox(
            area * page.derotation_matrix, value, fontsize=size, fontname=fontname,
            rotate=rotation, align=pymupdf.TEXT_ALIGN_CENTER if centered else pymupdf.TEXT_ALIGN_LEFT,
        )
        if result >= 0:
            return
    raise ValueError("The answer does not fit. Enlarge the field or shorten the answer.")


def generate_reviewed_pdf(source, form):
    with open_flat_pdf(source) as pdf:
        validate_form(form, pdf, sha256(source).hexdigest())
        if not form.fields:
            raise ValueError("Add at least one field before generating a PDF.")
        for field in form.fields:
            if field.id not in form.answers:
                continue
            page = pdf[field.page - 1]
            box = widget_rect(page, field.box)
            rect = box * page.rotation_matrix
            value = form.answers[field.id]
            try:
                if field.kind == "checkbox":
                    if value:
                        mark = [
                            pymupdf.Point(rect.x0 + x * rect.width, rect.y0 + y * rect.height)
                            * page.derotation_matrix
                            for x, y in ((0.18, 0.52), (0.4, 0.76), (0.82, 0.24))
                        ]
                        page.draw_polyline(mark, width=min(1.5, rect.height * 0.12, rect.width * 0.12))
                    continue
                if field.kind == "choice":
                    value = next(option.label for option in field.options if option.id == value)
                if field.kind == "segmented":
                    width = rect.width / field.character_count
                    for index, character in enumerate(value):
                        left = rect.x0 + index * width
                        cell = pymupdf.Rect(left, rect.y0, left + width, rect.y1)
                        draw_field_text(page, cell, character, centered=True)
                else:
                    draw_field_text(
                        page, rect, value, multiline=field.kind == "multiline",
                        signature=field.kind == "signature",
                    )
            except ValueError as exc:
                raise ValueError(f"Page {field.page}, {field.label}. {exc}") from exc
        return pdf.tobytes(deflate=True)
