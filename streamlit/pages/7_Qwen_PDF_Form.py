from qwen_form import DEFAULT_MODEL, discover_fields_with_qwen
from reviewed_form_page import show_reviewed_form_page


show_reviewed_form_page(
    "Qwen PDF Form", "Qwen", "qwen_pdf_form", discover_fields_with_qwen,
    default_model=DEFAULT_MODEL,
)
