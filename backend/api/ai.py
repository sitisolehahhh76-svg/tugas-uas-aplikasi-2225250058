"""Fitur "Jelaskan dengan cara lain" memakai Gemini (Google AI Studio, paket gratis).

Prinsip:
- Python (engine) tetap sumber kebenaran: langkah yang benar dihitung engine, lalu diberikan
  ke Gemini sebagai fakta. Gemini hanya diminta menjelaskan ALASANNYA dengan cara lain.
- Jawaban tidak boleh dibocorkan (DS01): hasil langkah & hasil akhir disensor bila muncul.
- Hanya ekspresi yang dikirim ke Google — tidak ada kode siswa atau data pribadi.
- API key dibaca dari environment GEMINI_API_KEY; tanpa key fitur nonaktif.
- Tanpa dependensi baru: memakai urllib dari pustaka standar.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from flask import Blueprint

from ..engine import format_angka, tokenisasi
from ..engine.solver import PENJELASAN, alasan_untuk, langkah_langkah, op_kanonik
from . import body, gagal, ok

bp = Blueprint("ai", __name__, url_prefix="/api/ai")

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Urutan dicoba: yang ringan & cepat dulu. Model yang sibuk (503), hilang (404), atau terlalu
# lambat dilewati otomatis. (Nov 2026: gemini-2.5-flash sudah tidak tersedia untuk pengguna baru.)
MODEL_CADANGAN = ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.8-flash")

INSTRUKSI = (
    "Kamu adalah guru matematika SMP yang sabar. Jelaskan dalam bahasa Indonesia sederhana, "
    "maksimal 3 kalimat pendek, untuk siswa kelas VIII. "
    "Tugasmu HANYA menjelaskan MENGAPA bagian tertentu dikerjakan lebih dulu, dengan cara lain "
    "(misalnya cerita sehari-hari atau perumpamaan). "
    "DILARANG menyebutkan hasil perhitungan atau jawaban akhir dalam bentuk angka. "
    "Ingat aturan: kurung dulu; × dan ÷ setara dikerjakan dari kiri ke kanan; "
    "+ dan − setara dikerjakan dari kiri ke kanan. Jangan pernah bilang × selalu sebelum ÷. "
    "Jangan memakai format markdown, tanpa daftar, tanpa emoji."
)


def kunci_gemini() -> str:
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _model() -> list[str]:
    pilihan = os.environ.get("GEMINI_MODEL", "").strip()
    return [pilihan] if pilihan else list(MODEL_CADANGAN)


def model_utama() -> str:
    """Model Gemini yang dicoba pertama (ditampilkan di halaman Tentang Aplikasi)."""
    return _model()[0]


def panggil_gemini(prompt: str) -> str:
    """Kirim prompt ke Gemini, kembalikan teks jawaban. Mencoba model cadangan bila model tidak ada."""
    data = json.dumps({
        "systemInstruction": {"parts": [{"text": INSTRUKSI}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
    }).encode()
    galat_terakhir = "Model Gemini tidak tersedia."
    for model in _model():
        req = urllib.request.Request(
            URL.format(model=model), data=data, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": kunci_gemini()},
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                hasil = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue  # nama model berubah → coba cadangan
            if e.code == 429:
                raise RuntimeError("Kuota gratis Gemini hari ini sudah habis. Pakai tombol Petunjuk dulu, ya.") from e
            if e.code in (400, 401, 403):
                raise RuntimeError("API key Gemini tidak valid. Hubungi gurumu.") from e
            galat_terakhir = "Gemini sedang sibuk. Coba lagi sebentar, atau pakai tombol Petunjuk."
            continue  # 503 sibuk / 5xx lain → coba model berikutnya
        except (urllib.error.URLError, TimeoutError, OSError):
            galat_terakhir = "Gemini terlalu lama menjawab. Coba lagi sebentar, atau pakai tombol Petunjuk."
            continue  # lambat / putus → coba model berikutnya
        bagian = (hasil.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        teks = " ".join(p.get("text", "") for p in bagian).strip()
        if teks:
            return teks
        galat_terakhir = "Gemini tidak memberi jawaban. Coba lagi."
    raise RuntimeError(galat_terakhir)


def sensor_jawaban(teks: str, angka_rahasia: set[int]) -> str:
    """Ganti angka hasil (dengan/ tanpa titik ribuan) menjadi '…' agar jawaban tidak bocor."""
    for n in sorted(angka_rahasia, reverse=True):
        for bentuk in {str(n), format_angka(n)}:
            teks = re.sub(rf"(?<![\d.]){re.escape(bentuk)}(?![\d]|\.\d)", "…", teks)
    return teks


def buat_prompt(ekspresi: str) -> tuple[str, set[int]]:
    """Prompt berisi fakta dari engine Python + angka yang wajib dirahasiakan."""
    token = tokenisasi(ekspresi)
    if len(token) < 3:
        raise ValueError("Soal ini sudah selesai.")
    idx = op_kanonik(token)
    alasan, _ = alasan_untuk(token, idx)
    a, op, b = token[idx - 1 : idx + 2]
    langkah = langkah_langkah(token)
    angka_di_soal = {int(t.nilai) for t in token if t.jenis == "angka"}
    rahasia = {l.hasil for l in langkah} - angka_di_soal  # jangan sensor angka yang memang ada di soal
    prompt = (
        f"Soal: {ekspresi}\n"
        f"Bagian yang harus dikerjakan lebih dulu: {a.tampil()} {op.tampil()} {b.tampil()}\n"
        f"Aturan yang berlaku: {PENJELASAN[alasan]}\n"
        "Jelaskan kepada siswa mengapa bagian itu dikerjakan lebih dulu, dengan cara yang berbeda "
        "dari kalimat aturan di atas. Jangan sebutkan hasil hitungannya."
    )
    return prompt, rahasia


@bp.get("/status")
def status():
    return ok({"aktif": bool(kunci_gemini())})


@bp.post("/jelaskan")
def jelaskan():
    if not kunci_gemini():
        return gagal("Fitur AI belum diaktifkan (GEMINI_API_KEY belum diisi).", 503)
    ekspresi = body().get("ekspresi", "")
    try:
        prompt, rahasia = buat_prompt(ekspresi)
    except ValueError as e:
        return gagal(str(e))
    try:
        teks = panggil_gemini(prompt)
    except RuntimeError as e:
        return gagal(str(e), 502)
    return ok({"teks": sensor_jawaban(teks, rahasia)[:800]})
