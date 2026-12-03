"""Fitur AI: Pembimbing AI "Kak Runtut" (model RMT + pengelolaan Cognitive Load).

Endpoint
- POST /api/ai/chat      : siswa bertanya; AI membimbing sebagai mediator RMT (tidak memberi jawaban)
- POST /api/ai/fase      : fase RMT + pertanyaan pembuka untuk konteks yang sedang dikerjakan (tanpa AI)
- POST /api/ai/jelaskan  : "Jelaskan dengan cara lain" untuk satu langkah
- GET  /api/ai/status    : AI aktif? penyedia apa?

Penyedia AI (dicoba berurutan, key HANYA dari environment backend / file .env — tidak pernah
dikirim ke browser atau diunggah ke GitHub):
1. DeepSeek  — DEEPSEEK_API_KEY  (utama; API kompatibel OpenAI)
2. Gemini    — GEMINI_API_KEY    (cadangan, mis. bila saldo DeepSeek habis)

Prinsip:
- Engine Python tetap sumber kebenaran: langkah benar dihitung engine lalu diberikan ke AI sebagai fakta.
- Jawaban tidak pernah dibocorkan (DS01): hasil langkah & angka jawaban misi disensor; kunci misi
  tidak pernah dikirim ke AI.
- Yang dikirim ke penyedia AI hanya soal & pertanyaan — tanpa kode siswa atau data pribadi.
- Tanpa dependensi baru: urllib dari pustaka standar.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

from flask import Blueprint

from .. import bank, pedagogi
from ..engine import EkspresiTidakValid, Token, format_angka, ke_teks, tokenisasi
from ..engine.generator import soal_sejenis
from ..engine.solver import PENJELASAN, alasan_untuk, langkah_langkah, op_kanonik
from . import body, gagal, ok

bp = Blueprint("ai", __name__, url_prefix="/api/ai")

DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Model Gemini cadangan, yang ringan & cepat dulu (Nov 2026: gemini-2.5-flash sudah tidak tersedia
# untuk pengguna baru). Model yang sibuk/hilang/lambat dilewati otomatis.
GEMINI_MODEL = ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.8-flash")
MAKS_PESAN = 10  # riwayat chat yang dikirim ke AI

INSTRUKSI_JELASKAN = (
    "Kamu adalah guru matematika SMP yang sabar. Jelaskan dalam bahasa Indonesia sederhana, "
    "maksimal 3 kalimat pendek, untuk siswa kelas VIII. "
    "Tugasmu HANYA menjelaskan MENGAPA bagian tertentu dikerjakan lebih dulu, dengan cara lain "
    "(misalnya cerita sehari-hari atau perumpamaan). "
    "DILARANG menyebutkan hasil perhitungan atau jawaban akhir dalam bentuk angka. "
    "Ingat aturan: kurung dulu; × dan ÷ setara dikerjakan dari kiri ke kanan; "
    "+ dan − setara dikerjakan dari kiri ke kanan. Jangan pernah bilang × selalu sebelum ÷. "
    "Jangan memakai format markdown, tanpa daftar, tanpa emoji."
)

_POLA_EKSPRESI = re.compile(r"[\d(][\d\s.()+\-−–×xX*÷:/]*[\d)]")
_POLA_ANGKA = re.compile(r"\d{1,3}(?:\.\d{3})+(?!\d)|\d+")


class GalatAI(RuntimeError):
    """Kegagalan penyedia AI dengan pesan yang ramah untuk siswa."""


# ---------------------------------------------------------------- konfigurasi penyedia

def kunci_deepseek() -> str:
    return os.environ.get("DEEPSEEK_API_KEY", "").strip()


def kunci_gemini() -> str:
    return os.environ.get("GEMINI_API_KEY", "").strip()


def penyedia_aktif() -> list[str]:
    """Penyedia yang punya key, dalam urutan dicoba."""
    return [p for p, k in (("deepseek", kunci_deepseek()), ("gemini", kunci_gemini())) if k]


def batas_waktu() -> float:
    """Total waktu menunggu AI per permintaan (detik). Bawaan 9 detik agar di bawah batas fungsi
    serverless; bisa diubah dengan environment AI_BATAS_WAKTU."""
    try:
        return max(3.0, float(os.environ.get("AI_BATAS_WAKTU", "9")))
    except ValueError:
        return 9.0


def _post_json(url: str, isi: dict, headers: dict, timeout: float) -> dict:
    req = urllib.request.Request(url, data=json.dumps(isi).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


# ---------------------------------------------------------------- penyedia: DeepSeek

def _deepseek(instruksi: str, pesan: list[dict], suhu: float, maks_token: int, batas: float) -> str:
    """DeepSeek Chat Completions (format OpenAI). pesan: [{'role': 'user'|'assistant', 'content'}]."""
    isi = {
        "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat").strip() or "deepseek-chat",
        "messages": [{"role": "system", "content": instruksi}, *pesan],
        "temperature": suhu,
        "max_tokens": maks_token,
        "stream": False,
    }
    try:
        hasil = _post_json(DEEPSEEK_URL, isi, {"Authorization": f"Bearer {kunci_deepseek()}"}, batas)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise GalatAI("API key DeepSeek tidak valid. Hubungi gurumu.") from e
        if e.code == 402:
            raise GalatAI("Saldo DeepSeek habis. Hubungi gurumu.") from e
        if e.code == 429:
            raise GalatAI("Pembimbing AI sedang ramai. Coba lagi sebentar, atau pakai tombol Petunjuk.") from e
        raise GalatAI("DeepSeek sedang bermasalah. Coba lagi sebentar, atau pakai tombol Petunjuk.") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise GalatAI("Pembimbing AI terlalu lama menjawab. Coba lagi sebentar, atau pakai tombol Petunjuk.") from e
    teks = ((hasil.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not teks.strip():
        raise GalatAI("Pembimbing AI tidak memberi jawaban. Coba lagi.")
    return teks.strip()


# ---------------------------------------------------------------- penyedia: Gemini (cadangan)

def _gemini_model() -> list[str]:
    pilihan = os.environ.get("GEMINI_MODEL", "").strip()
    return [pilihan] if pilihan else list(GEMINI_MODEL)


def _gemini(instruksi: str, pesan: list[dict], suhu: float, maks_token: int, batas: float) -> str:
    contents = [{"role": "model" if p["role"] == "assistant" else "user", "parts": [{"text": p["content"]}]}
                for p in pesan]
    isi = {
        "systemInstruction": {"parts": [{"text": instruksi}]},
        "contents": contents,
        "generationConfig": {"temperature": suhu, "maxOutputTokens": max(maks_token, 700)},
    }
    galat = "Gemini sedang sibuk. Coba lagi sebentar, atau pakai tombol Petunjuk."
    mulai = time.monotonic()
    for model in _gemini_model():
        sisa = batas - (time.monotonic() - mulai)
        if sisa < 1.5:
            break
        try:
            hasil = _post_json(GEMINI_URL.format(model=model), isi, {"x-goog-api-key": kunci_gemini()}, min(8.0, sisa))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue  # nama model berubah → coba cadangan
            if e.code == 429:
                raise GalatAI("Kuota gratis Gemini hari ini sudah habis. Pakai tombol Petunjuk dulu, ya.") from e
            if e.code in (400, 401, 403):
                raise GalatAI("API key Gemini tidak valid. Hubungi gurumu.") from e
            continue  # 503 sibuk / 5xx lain → model berikutnya
        except (urllib.error.URLError, TimeoutError, OSError):
            galat = "Pembimbing AI terlalu lama menjawab. Coba lagi sebentar, atau pakai tombol Petunjuk."
            continue
        bagian = (hasil.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        teks = " ".join(p.get("text", "") for p in bagian).strip()
        if teks:
            return teks
    raise GalatAI(galat)


PENYEDIA = {"deepseek": _deepseek, "gemini": _gemini}


def tanya_ai(instruksi: str, pesan: list[dict], suhu: float = 0.6, maks_token: int = 350) -> tuple[str, str]:
    """Tanya penyedia AI berurutan (DeepSeek → Gemini) dalam batas waktu. Kembalikan (teks, penyedia)."""
    aktif = penyedia_aktif()
    if not aktif:
        raise GalatAI("Pembimbing AI belum aktif (API key belum diisi di server).")
    galat: list[GalatAI] = []
    mulai = time.monotonic()
    for nama in aktif:
        sisa = batas_waktu() - (time.monotonic() - mulai)
        if sisa < 2:
            break
        try:
            return PENYEDIA[nama](instruksi, pesan, suhu, maks_token, sisa), nama
        except GalatAI as e:
            galat.append(e)
    raise galat[0] if galat else GalatAI("Pembimbing AI terlalu lama menjawab. Coba lagi sebentar.")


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
    teks = teks.replace("**", "").replace("__", "").replace("#", "")
    baris = [re.sub(r"^\s*[*\-]\s+", "• ", b) for b in teks.splitlines()]
    return "\n".join(baris).strip()


def fakta_langkah(token: list[Token]) -> str:
    """Kalimat fakta untuk AI: soal + langkah benar berikutnya + aturannya."""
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


def contoh_mirip_langkah(token: list[Token], hindari: set[int] | None = None) -> str | None:
    """Contoh mirip (angka berbeda) lengkap dengan langkahnya — untuk tingkat bantuan 3.

    Angka di contoh tidak boleh sama dengan hasil soal siswa (`hindari`), supaya contohnya tidak
    ikut tersensor dan tidak membocorkan jawaban.
    """
    hindari = hindari or set()
    for percobaan in range(30):
        try:
            baru = soal_sejenis(ke_teks(token), seed=None if percobaan == 0 else percobaan * 7919)
            langkah = langkah_langkah(baru)
        except (EkspresiTidakValid, ValueError):
            continue
        angka = {l.hasil for l in langkah} | angka_dalam_teks(baru)
        if angka & hindari:
            continue
        urutan = "; ".join(f"langkah {l.no}: {l.operasi} = {format_angka(l.hasil)}" for l in langkah)
        return f"{baru} → {urutan}"
    return None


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


def _bagian_misi(k: dict) -> tuple[dict | None, dict | None, dict]:
    m = bank.cari_misi(str(k.get("misi_id", "")))
    if not m:
        return None, None, {}
    tahap = next((t for t in m["tahap"] if t["no"] == k.get("tahap")), None)
    no_bagian = k.get("bagian") if isinstance(k.get("bagian"), int) else 0
    b = (bank.cari_bagian(m, tahap["no"], no_bagian) if tahap else None) or {}
    return m, tahap, b


def konteks_misi(k: dict) -> tuple[str, set[int]]:
    """Fakta misi literasi yang sedang dikerjakan + semua angka jawaban misi itu (untuk disensor)."""
    m, tahap, b = _bagian_misi(k)
    if not m:
        return "", set()
    cerita = " ".join(re.sub(r"[*`]", "", c) for c in m["cerita"])
    baris = [f'Siswa sedang mengerjakan Misi Literasi "{m["judul"]}" (indikator: {m["indikator_nama"]}).',
             f"Cerita soal: {cerita}"]
    if tahap:
        tugas = b.get("pertanyaan") or b.get("label") or ""
        baris.append(f'Sekarang di tahap {tahap["no"]} dari {len(m["tahap"])} "{tahap["judul"]}": {tugas}')
        baris.append("Jika tugasnya berupa pilihan, jangan sebutkan pilihan mana yang benar.")
    rahasia: set[int] = set()
    for t in m["tahap"]:
        for bb in t["bagian"]:
            if bb["tipe"] == "isian":
                rahasia.add(int(bb["kunci"]))
            for e in (bb.get("ekspresi"), bb.get("kunci_ekspresi")):
                if e:
                    rahasia |= {l.hasil for l in langkah_langkah(e)}
    return "\n".join(baris), rahasia - angka_dalam_teks(cerita)


def susun_percakapan(pesan) -> tuple[list[dict], list[str]]:
    """Bersihkan riwayat dari browser → [{'role','content'}] yang dimulai dari siswa.

    Pesan pembimbing di awal (sapaan/pertanyaan pembuka fase) dikembalikan terpisah agar
    dimasukkan ke instruksi, karena sebagian penyedia mewajibkan percakapan dimulai dari pengguna.
    """
    bersih = [
        {"role": "user" if p["peran"] == "siswa" else "assistant", "content": p["teks"].strip()[:600]}
        for p in (pesan if isinstance(pesan, list) else [])[-MAKS_PESAN:]
        if isinstance(p, dict) and p.get("peran") in ("siswa", "pembimbing")
        and isinstance(p.get("teks"), str) and p["teks"].strip()
    ]
    pembuka: list[str] = []
    while bersih and bersih[0]["role"] != "user":
        pembuka.append(bersih.pop(0)["content"])
    gabung: list[dict] = []
    for p in bersih:
        if gabung and gabung[-1]["role"] == p["role"]:
            gabung[-1]["content"] += "\n" + p["content"]
        else:
            gabung.append(dict(p))
    return gabung, pembuka


def _konteks(d: dict) -> dict:
    k = d.get("konteks")
    return k if isinstance(k, dict) else {}


def _fase_konteks(k: dict) -> dict | None:
    tipe = _bagian_misi(k)[2].get("tipe") if k.get("jenis") == "misi" else None
    return pedagogi.fase_untuk(k, tipe)


# ---------------------------------------------------------------- endpoint

@bp.get("/status")
def status():
    aktif = penyedia_aktif()
    return ok({"aktif": bool(aktif), "penyedia": aktif})


@bp.post("/fase")
def fase():
    """Fase RMT + pertanyaan pembuka untuk konteks yang sedang dikerjakan (tanpa memanggil AI)."""
    k = _konteks(body())
    f = _fase_konteks(k)
    return ok({"fase": pedagogi.ringkas_fase(f), "pembuka": f["pembuka"] if f else None,
               "tingkat": pedagogi.tingkat_bantuan(k)})


@bp.post("/jelaskan")
def jelaskan():
    if not penyedia_aktif():
        return gagal("Fitur AI belum diaktifkan (API key belum diisi di server).", 503)
    ekspresi = body().get("ekspresi", "")
    try:
        prompt, rahasia = buat_prompt(ekspresi)
    except ValueError as e:
        return gagal(str(e))
    try:
        teks, _ = tanya_ai(INSTRUKSI_JELASKAN, [{"role": "user", "content": prompt}], suhu=0.7, maks_token=250)
    except GalatAI as e:
        return gagal(str(e), 502)
    return ok({"teks": sensor_jawaban(rapikan(teks), rahasia)[:800]})


@bp.post("/chat")
def chat():
    """Pembimbing AI: mediator RMT yang mengelola beban kognitif.

    body: {pesan: [{peran: "siswa"|"pembimbing", teks}],
           konteks?: {jenis: "langkah", ekspresi, langkah: "pilih"|"jawab", salah, diagnosis, petunjuk, beban}
                   | {jenis: "misi", misi_id, tahap, bagian, salah, diagnosis, petunjuk, beban}
                   | {beban}}
    """
    if not penyedia_aktif():
        return gagal("Pembimbing AI belum aktif (API key belum diisi di server).", 503)
    d = body()
    pesan, pembuka = susun_percakapan(d.get("pesan"))
    if not pesan or pesan[-1]["role"] != "user":
        return gagal("Tulis pertanyaanmu dulu, ya.")
    k = _konteks(d)

    fakta: list[str] = []
    rahasia: set[int] = set()
    token_soal: list[Token] = []
    if k.get("jenis") == "langkah":
        try:
            token_soal = tokenisasi(str(k.get("ekspresi", "")))
        except EkspresiTidakValid:
            token_soal = []
        if len(token_soal) >= 3:
            fakta.append("Siswa sedang mengerjakan soal: " + fakta_langkah(token_soal))
            rahasia |= rahasia_dari(token_soal)
        else:
            token_soal = []
    elif k.get("jenis") == "misi":
        teks_misi, rahasia_misi = konteks_misi(k)
        if teks_misi:
            fakta.append(teks_misi)
            rahasia |= rahasia_misi
    for token in ekspresi_dalam(pesan[-1]["content"]):
        fakta.append("Soal yang ditulis siswa: " + fakta_langkah(token))
        rahasia |= rahasia_dari(token)
        token_soal = token_soal or token
    if pembuka:
        fakta.append("Pesan yang sudah kamu kirim sebelumnya kepada siswa: " + " / ".join(pembuka))

    fase_rmt = _fase_konteks(k)
    tingkat = pedagogi.tingkat_bantuan(k)
    contoh = None
    if tingkat["no"] == 3 and token_soal:
        contoh = contoh_mirip_langkah(token_soal, hindari=rahasia_dari(token_soal) | angka_dalam_teks(ke_teks(token_soal)))
    elif tingkat["no"] == 3 and k.get("jenis") == "misi":
        contoh = "Buat sendiri contoh mirip dengan cerita dan angka yang berbeda, lalu kerjakan bersama tahap yang sama."

    # angka yang ditulis siswa sendiri boleh disebut (mis. "apakah 18 benar?")
    rahasia -= angka_dalam_teks(" ".join(p["content"] for p in pesan if p["role"] == "user"))

    instruksi = pedagogi.instruksi_pembimbing(fase_rmt=fase_rmt, tingkat=tingkat, konteks=k,
                                              fakta=fakta, contoh_mirip=contoh)
    try:
        teks, penyedia = tanya_ai(instruksi, pesan)
    except GalatAI as e:
        return gagal(str(e), 502)
    return ok({
        "teks": sensor_jawaban(rapikan(teks), rahasia)[:1200],
        "fase": pedagogi.ringkas_fase(fase_rmt),
        "tingkat": {"no": tingkat["no"], "nama": tingkat["nama"]},
        "penyedia": penyedia,
    })
