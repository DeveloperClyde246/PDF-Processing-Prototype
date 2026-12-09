from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import pandas as pd
import pymupdf
import streamlit as st

from codex_pdf import render_page
from fillable_pdf import open_flat_pdf, widget_rect
from reviewed_form import (
    FormOption, ReviewedField, ReviewedForm, build_table_row,
    generate_reviewed_pdf, validate_form,
)
from token_usage import show_token_usage


KINDS = {
    "text": "Text", "multiline": "Multiline text", "segmented": "Segmented text",
    "checkbox": "Checkbox", "choice": "Dropdown", "signature": "Typed signature",
}

placement_preview = st.components.v2.component(
    "reviewed_pdf_field_preview",
    html="""<div class="reviewed-preview">
        <img alt="PDF page with editable field boxes">
        <div class="reviewed-fields"></div>
    </div>""",
    css="""
        .reviewed-preview { position: relative; overflow: hidden; }
        .reviewed-preview img { display: block; width: 100%; height: auto; }
        .reviewed-fields { position: absolute; inset: 0; }
        .reviewed-box { box-sizing: border-box; position: absolute; border: 1px solid #2462d0;
            background: #2462d01a; cursor: move; touch-action: none; }
        .reviewed-box.selected { border: 2px solid #c14419; background: #c1441926; z-index: 1; }
        .reviewed-resize { position: absolute; width: 16px; height: 16px; border: 2px solid white;
            border-radius: 3px; background: #c14419; transform: translate(-65%, -65%);
            cursor: nwse-resize; touch-action: none; z-index: 2; }
    """,
    js=(Path(__file__).resolve().parent / "reviewed_field_preview.js").read_text(encoding="utf-8"),
)


def box_inputs(box):
    return [
        column.number_input(edge, min_value=0.0, max_value=1000.0, value=float(value), step=1.0)
        for column, edge, value in zip(st.columns(2) + st.columns(2),
                                      ("Left", "Top", "Right", "Bottom"), box)
    ]


def add_table_row(page, form, widget_scope, state):
    with st.expander("Add a table row"):
        with st.form(f"reviewed-table-{widget_scope}"):
            st.caption("Use the writable area only. Coordinates run from 0 to 1000 across the page.")
            row_label = st.text_input("Row label")
            kind = st.selectbox(
                "Cell type", ["text", "multiline", "signature", "checkbox"], format_func=KINDS.get,
            )
            columns = st.text_area(
                "Column headings, one per writable cell",
                help="Leave blank for a merged row. For a row with unused cells, enter only the writable headings and set the row bounds to that area.",
            )
            box = box_inputs([350.0, 450.0, 850.0, 490.0])
            add = st.form_submit_button("Add row fields")
        if add:
            labels = [line.strip() for line in columns.splitlines() if line.strip()]
            try:
                fields = build_table_row(page, box, row_label, labels, kind)
            except ValueError as exc:
                st.error(str(exc))
            else:
                change_form(state, form.model_copy(update={"fields": [*form.fields, *fields]}), fields[0].id)


def edit_fields(pdf, form, selection, state, widget_prefix):
    page_number = st.selectbox("Page to review", range(1, len(pdf) + 1), key=f"reviewed-page-{widget_prefix}")
    fields = {field.id: field for field in form.fields if field.page == page_number}
    field_labels = {id_: f"{index}. {field.label}" for index, (id_, field) in enumerate(fields.items(), 1)}
    field_labels[""] = "Add a field"
    widget_scope = f"{widget_prefix}-{page_number}-{state['revision']}"
    preview, editor = st.columns([3, 2])
    with editor:
        selected_id = st.selectbox(
            "Field to review", ["", *fields], index=list(fields).index(selection) + 1 if selection in fields else 0,
            format_func=field_labels.get, key=f"reviewed-select-{widget_scope}",
        )
        field = fields.get(selected_id)
    with preview:
        page = pdf[page_number - 1]
        st.caption("Drag a field to move it. Drag the square at its lower-right corner to resize it.")
        result = placement_preview(
            key=f"reviewed-preview-{widget_scope}",
            data={
                "image": "data:image/png;base64," + b64encode(render_page(page)).decode("ascii"),
                "selected": selected_id,
                "fields": [
                    {"id": item.id, "label": item.label, "box": item.box,
                     "cells": item.character_count if item.kind == "segmented" else None}
                    for item in fields.values()
                ],
            },
            on_placement_change=lambda: None,
        )
        placement = result.get("placement")
        if isinstance(placement, dict) and isinstance(placement.get("id"), str) and placement["id"] in fields:
            moved = fields[placement["id"]]
            box = placement.get("box")
            try:
                if not isinstance(box, list) or not all(type(value) in (int, float) for value in box):
                    raise ValueError("Invalid field coordinates.")
                widget_rect(page, box)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if moved.box != box:
                    moved.box = box
                    change_form(state, form, moved.id)
                if selected_id != moved.id:
                    state.update(selection=moved.id, revision=state["revision"] + 1)
                    st.rerun()
    with editor, st.form(f"reviewed-edit-{widget_scope}-{selected_id}"):
        label = st.text_input("Field label", value=field.label if field else "")
        kind = st.selectbox(
            "Field type", list(KINDS), index=list(KINDS).index(field.kind) if field else 0,
            format_func=KINDS.get,
        )
        with st.expander("Position and size"):
            st.caption("Coordinates run from 0 to 1000 across the page, starting at the top left.")
            default_box = field.box if field else [350.0, 450.0, 650.0, 490.0]
            box = box_inputs(default_box)
        with st.expander("Dropdown options and segmented text"):
            rows = pd.DataFrame(
                [option.model_dump() for option in field.options] if field else [],
                columns=["id", "label"],
            )
            options = st.data_editor(
                rows, column_config={"id": None, "label": st.column_config.TextColumn("Option label")},
                num_rows="dynamic", hide_index=True, disabled=["id"],
            )
            length = st.number_input(
                "Character boxes for segmented text", min_value=2, step=1,
                value=field.character_count if field and field.character_count is not None else 2,
            )
        save = st.form_submit_button("Save field" if field else "Add field", type="primary")
        remove = field is not None and st.form_submit_button("Remove field")

    if save:
        try:
            options = [
                FormOption(
                    id=row.id if isinstance(row.id, str) and row.id else uuid4().hex,
                    label=row.label.strip() if isinstance(row.label, str) else "",
                )
                for row in options.itertuples(index=False)
            ] if kind == "choice" else []
            updated = ReviewedField(
                id=field.id if field else uuid4().hex,
                label=label.strip(), kind=kind, page=page_number, box=box,
                character_count=length if kind == "segmented" else None, options=options,
            )
            widget_rect(pdf[page_number - 1], box)
        except ValueError as exc:
            st.error(str(exc))
        else:
            form.fields = [updated if item.id == updated.id else item for item in form.fields]
            if field is None:
                form.fields.append(updated)
            if updated.id in form.answers:
                value = form.answers[updated.id]
                if (field.kind != kind
                        or (kind == "choice" and value not in {option.id for option in options})
                        or (kind == "segmented" and len(value) > length)):
                    form.answers.pop(updated.id)
            change_form(state, form, updated.id)
    elif remove:
        form.fields = [item for item in form.fields if item.id != selected_id]
        form.answers.pop(selected_id, None)
        change_form(state, form)

    add_table_row(page, form, widget_scope, state)


def change_form(state, form, selection=None):
    state.update(form=form, selection=selection, revision=state["revision"] + 1, output=None)
    st.rerun()


def enter_answers(form, pdf, state, widget_prefix, source, digest):
    if not form.fields:
        st.info("Add or detect fields before entering answers.")
        return
    answers = {}
    ordered_fields = sorted(form.fields, key=lambda field: (field.page, field.box[1], field.box[0]))
    widget_scope = f"{widget_prefix}-{state['revision']}"
    with st.form(f"reviewed-answers-{widget_scope}"):
        page_number = 0
        for field in ordered_fields:
            if field.page != page_number:
                page_number = field.page
                st.subheader(f"Page {page_number}")
            default = form.answers.get(field.id)
            if field.kind == "signature":
                value = st.text_input(
                    field.label, value=default or "", placeholder="Type your full name",
                    help="Your typed name will appear in the signature area of the exported PDF.",
                    key=f"answer-{widget_scope}-{field.id}",
                ).strip()
            elif field.kind == "checkbox":
                value = st.checkbox(field.label, value=bool(default), key=f"answer-{widget_scope}-{field.id}")
            elif field.kind == "choice":
                labels = {option.id: option.label for option in field.options}
                value = st.selectbox(
                    field.label, list(labels), index=list(labels).index(default) if default in labels else None,
                    format_func=labels.get, key=f"answer-{widget_scope}-{field.id}",
                )
            else:
                widget = st.text_area if field.kind == "multiline" else st.text_input
                value = widget(
                    field.label, value=default or "", max_chars=field.character_count,
                    key=f"answer-{widget_scope}-{field.id}",
                )
            if value is not None and value != "":
                answers[field.id] = value
        save = st.form_submit_button("Save answers")
        generate = st.form_submit_button("Generate filled PDF", type="primary")

    if save or generate:
        revised = form.model_copy(update={"answers": answers})
        try:
            validate_form(revised, pdf, digest)
            output = generate_reviewed_pdf(source, revised) if generate else None
        except (OSError, RuntimeError, ValueError) as exc:
            st.error(f"Could not save the result. {exc}")
        else:
            state.update(form=revised, output=output)
            st.success("Filled PDF is ready." if generate else "Answers saved to the reviewed form.")


def show_reviewed_form_page(title, provider, state_key, detect_fields, *, default_model=None):
    st.set_page_config(page_title=title, layout="wide")
    st.title(title)
    st.caption("Detect fields, review the template, and enter answers. Download the reviewed form as JSON for reuse.")

    model = st.text_input("Ollama model", default_model).strip() if default_model else None

    uploaded = st.file_uploader("Upload the original flat PDF", type=["pdf"])
    if uploaded is None:
        st.session_state.pop(state_key, None)
        st.stop()

    source = uploaded.getvalue()
    digest = sha256(source).hexdigest()
    widget_prefix = f"{state_key}-{digest}"
    stem = Path(uploaded.name).stem
    state = st.session_state.get(state_key)
    if state is None or state["form"].source_sha256 != digest:
        state = {
            "form": ReviewedForm(source_sha256=digest, fields=[], answers={}),
            "selection": None, "output": None, "revision": 0,
        }
        st.session_state[state_key] = state

    try:
        document = open_flat_pdf(source)
    except (OSError, RuntimeError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    with document as pdf:
        form = state["form"]
        with st.expander("Load a saved form or detect fields", expanded=not form.fields):
            previous = st.file_uploader("Reviewed form JSON", type=["json"])
            if st.button("Load reviewed JSON", disabled=previous is None):
                try:
                    restored = ReviewedForm.model_validate_json(previous.getvalue())
                    validate_form(restored, pdf, digest)
                except ValueError as exc:
                    st.error(f"Could not load the JSON. {exc}")
                else:
                    state.pop("usage_by_page", None)
                    state.pop("skipped_placements", None)
                    change_form(state, restored)
            if st.button(
                f"Detect fields with {provider}",
                disabled=bool(form.fields) or model == "", type="primary",
            ):
                with st.spinner(f"{provider} is locating fields…", show_time=True):
                    try:
                        fields, usage_by_page, skipped = (
                            detect_fields(pdf, model) if model is not None else detect_fields(pdf)
                        )
                    except (OSError, RuntimeError, ValueError) as exc:
                        st.error(f"Could not detect fields. {exc}")
                    else:
                        state["usage_by_page"] = usage_by_page
                        state["skipped_placements"] = skipped
                        if fields:
                            change_form(state, form.model_copy(update={"fields": fields}), fields[0].id)
                        st.info(f"{provider} found no valid fields. You can add fields below.")

        if skipped := state.get("skipped_placements"):
            st.warning(f"{provider} skipped {len(skipped)} field placements. Add any missing fields in Review fields.")
            with st.expander("Skipped field placements"):
                for message in skipped:
                    st.text(message)

        if "usage_by_page" in state:
            show_token_usage(
                state["usage_by_page"],
                f"{provider} did not report token usage for this detection.",
            )

        mode = st.radio("Step", ["Review fields", "Enter answers"], horizontal=True, key=f"{state_key}-mode")
        if mode == "Review fields":
            edit_fields(pdf, form, state["selection"], state, widget_prefix)
        else:
            enter_answers(form, pdf, state, widget_prefix, source, digest)

        if state["form"].fields:
            st.download_button(
                "Download reviewed JSON", state["form"].model_dump_json(indent=2),
                file_name=f"{stem}-reviewed.json", mime="application/json",
            )
        if state["output"]:
            st.download_button(
                "Download filled PDF", state["output"], file_name=f"{stem}-filled.pdf", mime="application/pdf",
            )
