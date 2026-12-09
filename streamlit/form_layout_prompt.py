FORM_LAYOUT_GUIDANCE = """Segmented inputs:
- A strip of small adjacent character boxes under one label is one logical field,
  even when the strip spans most of the page. Use the label for the whole strip.
  Each small box holds one character of the same answer.
- A standalone evenly divided strip can also be a segmented field with no
  visible label. Keep it as one field and use null for its label.
- Distinguish character boxes from table cells by looking for a single shared
  label, one baseline, and narrow, regularly spaced divisions. A grid with
  separate row or column labels represents independently fillable cells.

Tables and approval grids:
- Trace the printed borders and headers before listing fields. Read row by row
  and left to right within each row. Include every independently writable cell
  for applicants or staff, including separate signature cells in the same row.
- In a row with multiple entry cells, distinguish them using the printed row
  label and column header in the form "Row label — Column header", preserving
  the original language. For example, "Nama — Verifikasi Tandatangan".
  For a row with a single entry cell spanning the table, use the row label alone.
  When one header is absent, use the available label.
- Follow merged cell boundaries. An intended entry area spanning multiple
  columns is one field. Blank merged areas that are structural or inapplicable,
  header cells, row-label cells, and cells containing only instructions are
  excluded. Use borders, shading when present, and adjacent rows to tell them
  apart. A signature placeholder such as "click to sign" marks a signature entry
  area and is excluded from its label.
"""
