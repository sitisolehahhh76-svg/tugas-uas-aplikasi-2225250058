# Salin SELURUH isi file ini ke file WSGI PythonAnywhere
# (tab "Web" → bagian "Code" → klik link "WSGI configuration file").
# Ganti 2 nilai yang ditandai  <<< GANTI  di bawah.

import os
import sys

USERNAME = "namapengguna"          # <<< GANTI: username PythonAnywhere Anda
proyek = f"/home/{USERNAME}/tugas-uas-aplikasi-2225250058"

if proyek not in sys.path:
    sys.path.insert(0, proyek)

# PIN panel peneliti (https://<username>.pythonanywhere.com/#/peneliti)
os.environ["PENELITI_PIN"] = "ganti-pin-rahasia"   # <<< GANTI: jangan 1234

# API key aplikasi: setiap /api/... wajib membawa header X-API-Key (kosongkan untuk mematikan)
os.environ["HR_API_KEY"] = "ganti-dengan-teks-acak"  # <<< GANTI

# Pembimbing AI: DeepSeek (utama) dan/atau Gemini (cadangan) — isi minimal salah satu
os.environ["DEEPSEEK_API_KEY"] = ""   # <<< key dari platform.deepseek.com (sk-...)
os.environ["GEMINI_API_KEY"] = ""     # <<< key dari aistudio.google.com/apikey

from backend.app import create_app  # noqa: E402

application = create_app()
