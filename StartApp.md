Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass; .\.venv\Scripts\Activate.ps1

python -m streamlit run .\streamlit\app.py



$env:OLLAMA_VULKAN = "1";$env:OLLAMA_IGPU_ENABLE = "1"; ollama serve

{
  "Agent Name": {"type": "text", "value": "Andi Pratama"},
  "Agent Code": {"type": "text", "value": "AGT001234"},
  "Agency": {"type": "text", "value": "Sentral Life Agency"},
  "Region": {"type": "text", "value": "Central"},
  "Contact & Email": {"type": "text", "value": "+60 12-345 6789 / andi.pratama@example.com"},
  "Appeal for": {"type": "option", "value": "Sales Challenge"},
  "Sales Challenge (please specify)": {"type": "text", "value": "November 2026 Production Challenge"},
  "Requirement to Appeal": {"type": "option", "value": "Production"},
  "AFYP": {"type": "checkbox", "value": true},
  "No.": {"type": "text", "value": "1"},
  "Proposal / Policy No.": {"type": "text", "value": "POL12345678"},
  "Submission Date": {"type": "text", "value": "27/11/2026"},
  "Issued Date": {"type": "text", "value": "02/12/2026"},
  "AFYP / FYP": {"type": "text", "value": "MYR 3,600.00"}
}


{
  "Nama Lengkap": {"type": "text", "value": "Andi Pratama", "page": 1},
  "No. KTP / SIM / Paspor": {"type": "text", "value": "1234567890123456", "page": 1},
  "Alamat": {"type": "text", "value": "Jl. Melati No. 12", "page": 1},
  "Kota": {"type": "text", "value": "Jakarta Selatan", "page": 1},
  "Kode Pos": {"type": "text", "value": "12110", "page": 1},
  "Propinsi": {"type": "text", "value": "DKI Jakarta", "page": 1},
  "Nomor Telepon / HP": {"type": "text", "value": "081234567890", "page": 1},
  "Cabang": {"type": "text", "value": "Jakarta Sudirman", "page": 1},
  "No. Rekening": {"type": "text", "value": "1234567890", "page": 1},
  "Bertindak untuk": {"type": "option", "value": "Mewakili Perusahaan Pemilik Rekening dengan data sebagai berikut:", "page": 1},
  "Jabatan (Mewakili Perusahaan)": {"type": "text", "value": "testing", "page": 1},
  "Nama Perusahaan": {"type": "text", "value": "testing", "page": 1},
  "Nama Pemegang Polis": {"type": "text", "value": "Andi Pratama", "page": 1},
  "Nomor SPAJ / Polis": {"type": "text", "value": "POL12345678", "page": 1},
  "Hubungan dengan Pemegang Polis": {"type": "option", "value": "Lain-lain", "page": 1},
  "Keterangan Lain-lain (Hubungan dengan Pemegang Polis)": {"type": "text", "value": "testing", "page": 1},
  "Ditandatangani di": {"type": "text", "value": "Jakarta", "page": 1},
  "Tanggal": {"type": "text", "value": "03/12/2026", "page": 1},
  "Tanda Tangan dan Nama Lengkap Pemberi Kuasa": {"type": "text", "value": "Andi Pratama", "page": 1},
  "Tanda Tangan dan Nama Lengkap Pemegang Polis": {"type": "text", "value": "Andi Pratama", "page": 1},
  "Tanda Tangan dan Nama Lengkap Penerima Kuasa": {"type": "text", "value": "Andi Pratama", "page": 1},
  "Nama RO (Cabang/Business Unit)": {"type": "text", "value": "Rina Contoh", "page": 2},
  "RO Code (Untuk Cabang/Business Unit)": {"type": "text", "value": "RO-TEST-001", "page": 2},
  "Kode Cabang/Business Unit": {"type": "text", "value": "BU-TEST-01", "page": 2},
  "Jabatan (Untuk Diisi oleh Bank)": {"type": "text", "value": "Relationship Officer", "page": 2},
  "Alamat Email (Untuk RO/BM)": {"type": "text", "value": "rina@example.com", "page": 2},
  "Alamat Lengkap Cabang/Business Unit": {"type": "text", "value": "Jl. Contoh No. 10, Jakarta", "page": 2}
}