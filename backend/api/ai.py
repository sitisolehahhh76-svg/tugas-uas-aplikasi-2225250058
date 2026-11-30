"""Fitur AI memakai Gemini (Google AI Studio, paket gratis).

1. "Jelaskan dengan cara lain"  — POST /api/ai/jelaskan
2. Pembimbing AI "Kak Runtut"   — POST /api/ai/chat  (siswa bertanya bebas saat kesulitan)

Prinsip:
- Python (engine) tetap sumber kebenaran: langkah yang benar dihitung engine, lalu diberikan
  ke Gemini sebagai fakta. Gemini hanya membimbing / menjelaskan alasannya.
- Jawaban tidak boleh dibocorkan (DS01): hasil langkah & hasil akhir disensor bila muncul.
- Yang dikirim ke Google hanya soal & pertanyaan — tidak ada kode siswa atau data pribadi.
- API key dibaca dari environment GEMINI_API_KEY; tanpa key fitur nonaktif.
- Tanpa dependensi baru: memakai urllib dari pustaka standar.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

from flask import Blueprint

from .. import bank
from ..engine import EkspresiTidakValid, Token, format_angka, ke_teks, tokenisasi
from ..engine.solver import PENJELASAN, alasan_untuk, langkah_langkah, op_kanonik
from . import body, gagal, ok

bp = Blueprint("ai", __name__, url_prefix="/api/ai")

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Urutan dicoba: yang ringan & cepat dulu. Model yang sibuk (503), hilang (404), atau terlalu
# lambat dilewati otomatis. (Nov 2026: gemini-2.5-flash sudah tidak tersedia untuk pengguna baru.)
MODEL_CADANGAN = ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.8-flash")
# Total waktu menunggu Gemini per permintaan (detik) — di bawah batas fungsi serverless Vercel.
BATAS_WAKTU = 9.0
MAKS_PESAN = 10  # riwayat chat yang dikirim ke Gemini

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

PEMBIMBING = (
    "Kamu adalah \"Kak Runtut\", Pembimbing AI di aplikasi belajar HitungRuntut untuk siswa SMP kelas VIII. "
    "Materinya: operasi hitung bilangan campuran dan soal cerita (literasi matematika).\n"
    "Cara membimbing:\n"
    "- Pakai bahasa Indonesia sederhana, hangat, dan sabar. Jawab singkat: paling banyak 4 kalimat pendek, satu ide saja.\n"
    "- JANGAN memberi jawaban akhir atau hasil hitungan. Bimbing dengan pertanyaan pancingan dan petunjuk kecil "
    "satu langkah, lalu minta siswa mencoba sendiri.\n"
    "- Jika siswa meminta jawaban langsung, tolak dengan ramah lalu beri petunjuk kecil.\n"
    "- Jelaskan alasan aturan dengan contoh sehari-hari bila membantu.\n"
    "- Aturan urutan operasi: kerjakan isi kurung dulu; × dan ÷ setara, dikerjakan dari kiri ke kanan; "
    "+ dan − setara, dikerjakan dari kiri ke kanan. Jangan pernah mengatakan × selalu sebelum ÷.\n"
    "- Tulis simbol ×, ÷, −, + dan titik ribuan (contoh 35.000).\n"
    "- Jika siswa sedih atau frustrasi, beri semangat singkat.\n"
    "- Hanya bahas pelajaran ini. Jika ditanya hal lain, arahkan kembali ke belajar dengan sopan.\n"
    "- Jangan meminta atau menyebut data pribadi.\n"
    "- Tulis teks biasa tanpa format markdown dan tanpa tabel."
)

_POLA_EKSPRESI = re.compile(r"[\d(][\d\s.()+\-−–×xX*÷:/]*[\d)]")
_POLA_ANGKA = re.compile(r"\d{1,3}(?:\.\d{3})+(?!\d)|\d+")


def kunci_gemini() -> str:
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _model() -> list[str]:
    pilihan = os.environ.get("GEMINI_MODEL", "").strip()
    return [pilihan] if pilihan else list(MODEL_CADANGAN)


def model_utama() -> str:
    """Model Gemini yang dicoba pertama (ditampilkan di halaman Tentang Aplikasi)."""
    return _model()[0]


# ---------------------------------------------------------------- panggilan Gemini

def _kirim(isi: dict) -> str:
    """Kirim permintaan generateContent; coba model cadangan bila sibuk/hilang/lambat."""
    data = json.dumps(isi).encode()
    galat_terakhir = "Model Gemini tidak tersedia."
    mulai = time.monotonic()
    for model in _model():
        sisa = BATAS_WAKTU - (time.monotonic() - mulai)
        if sisa < 2:
            break
        req = urllib.request.Request(
            URL.format(model=model), data=data, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": kunci_gemini()},
        )
        try:
            with urllib.request.urlopen(req, timeout=min(8.0, sisa)) as r:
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


def panggil_gemini(prompt: str) -> str:
    """Satu pertanyaan → satu penjelasan (fitur "Jelaskan dengan cara lain")."""
    return _kirim({
        "systemInstruction": {"parts": [{"text": INSTRUKSI}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
    })


def obrolan(contents: list[dict], instruksi: str) -> str:
    """Percakapan beberapa giliran (Pembimbing AI)."""
    return _kirim({
        "systemInstruction": {"parts": [{"text": instruksi}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 700},
    })


# ---------------------------------------------------------------- fakta dari engine & sensor

def sensor_jawaban(teks: str, angka_rahasia: set[int]) -> str:
    """Ganti angka hasil (dengan/ tanpa titik ribuan) menjadi '…' agar jawaban tidak bocor."""
    for n in sorted(angka_rahasia, reverse=True):
        for bentuk in {str(n), format_angka(n)}:
            teks = re.sub(rf"(?<![\d.]){re.escape(bentuk)}(?![\d]|\.\d)", "…", teks)
    return teks


def angka_dalam_teks(teks: str) -> set[int]:
    return {int(x.replace(".", "")) for x in _POLA_ANGKA.findall(teks)}


def rapikan(teks: str) -> str:
    """Buang format markdown sederhana agar tampil rapi sebagai teks biasa."""
    teks = teks.replace("**", "").replace("__", "")
    baris = [re.sub(r"^\s*[*\-]\s+", "• ", b) for b in teks.splitlines()]
    return "\n".join(baris).strip()


def fakta_langkah(token: list[Token]) -> str:
    """Kalimat fakta untuk Gemini: soal + langkah benar berikutnya + aturannya."""
    idx = op_kanonik(token)
    alasan, _ = alasan_untuk(token, idx)
    a, op, b = token[idx - 1 : idx + 2]
    return (f"{ke_teks(token)} → langkah yang benar berikutnya: {a.tampil()} {op.tampil()} {b.tampil()} "
            f"(aturan: {PENJELASAN[alasan]})")


def rahasia_dari(token: list[Token]) -> set[int]:
    """Semua hasil langkah yang belum dikerjakan (kecuali angka yang memang tertulis di soal)."""
    angka_di_soal = {int(t.nilai) for t in token if t.jenis == "angka"}
    return {l.hasil for l in langkah_langkah(token)} - angka_di_soal


def ekspresi_dalam(teks: str) -> list[list[Token]]:
    """Cari soal hitung campuran yang ditulis siswa di pesannya, mis. "kenapa 12 + 6 x 3 begitu?"."""
    hasil: list[list[Token]] = []
    for m in _POLA_EKSPRESI.finditer(teks):
        calon = m.group(0).strip()
        for versi in (calon, calon.rstrip(")"), calon.lstrip("("), calon.strip("()")):
            try:
                token = tokenisasi(versi)
                if len(token) >= 3:
                    langkah_langkah(token)  # pastikan bisa diselesaikan (bulat, tidak negatif)
                    hasil.append(token)
                    break
            except (EkspresiTidakValid, ValueError):
                continue
    return hasil[:3]


def buat_prompt(ekspresi: str) -> tuple[str, set[int]]:
    """Prompt "Jelaskan dengan cara lain": fakta dari engine Python + angka yang wajib dirahasiakan."""
    token = tokenisasi(ekspresi)
    if len(token) < 3:
        raise ValueError("Soal ini sudah selesai.")
    idx = op_kanonik(token)
    alasan, _ = alasan_untuk(token, idx)
    a, op, b = token[idx - 1 : idx + 2]
    prompt = (
        f"Soal: {ekspresi}\n"
        f"Bagian yang harus dikerjakan lebih dulu: {a.tampil()} {op.tampil()} {b.tampil()}\n"
        f"Aturan yang berlaku: {PENJELASAN[alasan]}\n"
        "Jelaskan kepada siswa mengapa bagian itu dikerjakan lebih dulu, dengan cara yang berbeda "
        "dari kalimat aturan di atas. Jangan sebutkan hasil hitungannya."
    )
    return prompt, rahasia_dari(token)


def konteks_misi(k: dict) -> tuple[str, set[int]]:
    """Fakta misi literasi yang sedang dikerjakan + semua angka jawaban misi itu (untuk disensor)."""
    m = bank.cari_misi(str(k.get("misi_id", "")))
    if not m:
        return "", set()
    cerita = " ".join(re.sub(r"[*`]", "", c) for c in m["cerita"])
    baris = [f'Siswa sedang mengerjakan Misi Literasi "{m["judul"]}" ({m["indikator_nama"]}).', f"Cerita soal: {cerita}"]
    tahap = next((t for t in m["tahap"] if t["no"] == k.get("tahap")), None)
    if tahap:
        bagian = bank.cari_bagian(m, tahap["no"], k.get("bagian", 0) if isinstance(k.get("bagian"), int) else 0) or {}
        tugas = bagian.get("pertanyaan") or bagian.get("label") or ""
        baris.append(f'Sekarang di tahap {tahap["no"]} "{tahap["judul"]}": {tugas}')
        baris.append("Jika tugasnya berupa pilihan, jangan sebutkan pilihan mana yang benar.")
    rahasia: set[int] = set()
    for t in m["tahap"]:
        for b in t["bagian"]:
            if b["tipe"] == "isian":
                rahasia.add(int(b["kunci"]))
            for e in (b.get("ekspresi"), b.get("kunci_ekspresi")):
                if e:
                    rahasia |= {l.hasil for l in langkah_langkah(e)}
    return "\n".join(baris), rahasia - angka_dalam_teks(cerita)


def susun_percakapan(pesan) -> list[dict]:
    """Bersihkan riwayat dari browser → format 'contents' Gemini (user/model bergantian)."""
    bersih = [
        {"peran": p["peran"], "teks": p["teks"].strip()[:600]}
        for p in (pesan if isinstance(pesan, list) else [])[-MAKS_PESAN:]
        if isinstance(p, dict) and p.get("peran") in ("siswa", "pembimbing")
        and isinstance(p.get("teks"), str) and p["teks"].strip()
    ]
    while bersih and bersih[0]["peran"] != "siswa":
        bersih.pop(0)  # Gemini harus dimulai dari pesan pengguna
    contents: list[dict] = []
    for p in bersih:
        peran = "user" if p["peran"] == "siswa" else "model"
        if contents and contents[-1]["role"] == peran:
            contents[-1]["parts"][0]["text"] += "\n" + p["teks"]
        else:
            contents.append({"role": peran, "parts": [{"text": p["teks"]}]})
    return contents


# ---------------------------------------------------------------- endpoint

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


@bp.post("/chat")
def chat():
    """Pembimbing AI: siswa bertanya bebas; konteks soal (bila ada) dikirim aplikasi.

    body: {pesan: [{peran: "siswa"|"pembimbing", teks}], konteks?: {jenis: "langkah", ekspresi}
           | {jenis: "misi", misi_id, tahap, bagian}}
    """
    if not kunci_gemini():
        return gagal("Pembimbing AI belum aktif (GEMINI_API_KEY belum diisi).", 503)
    d = body()
    contents = susun_percakapan(d.get("pesan"))
    if not contents or contents[-1]["role"] != "user":
        return gagal("Tulis pertanyaanmu dulu, ya.")

    fakta: list[str] = []
    rahasia: set[int] = set()
    k = d.get("konteks") if isinstance(d.get("konteks"), dict) else {}
    if k.get("jenis") == "langkah":
        try:
            token = tokenisasi(str(k.get("ekspresi", "")))
        except EkspresiTidakValid:
            token = []
        if len(token) >= 3:
            fakta.append("Siswa sedang mengerjakan soal: " + fakta_langkah(token))
            rahasia |= rahasia_dari(token)
    elif k.get("jenis") == "misi":
        teks_misi, rahasia_misi = konteks_misi(k)
        if teks_misi:
            fakta.append(teks_misi)
            rahasia |= rahasia_misi
    for token in ekspresi_dalam(contents[-1]["parts"][0]["text"]):
        fakta.append("Soal yang ditulis siswa: " + fakta_langkah(token))
        rahasia |= rahasia_dari(token)

    # angka yang ditulis siswa sendiri boleh disebut (mis. "apakah 18 benar?")
    tulisan_siswa = " ".join(c["parts"][0]["text"] for c in contents if c["role"] == "user")
    rahasia -= angka_dalam_teks(tulisan_siswa)

    instruksi = PEMBIMBING
    if fakta:
        instruksi += ("\n\nFAKTA DARI APLIKASI (pasti benar; pakai untuk membimbing, tetapi JANGAN sebutkan "
                      "hasil hitungannya):\n- " + "\n- ".join(fakta))
    try:
        teks = obrolan(contents, instruksi)
    except RuntimeError as e:
        return gagal(str(e), 502)
    return ok({"teks": rapikan(sensor_jawaban(teks, rahasia))[:1200]})
