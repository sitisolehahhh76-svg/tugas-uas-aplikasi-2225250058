"""Pedagogi Pembimbing AI: model RMT + pengelolaan Cognitive Load.

- RMT (Rigorous Mathematical Thinking, Kinard & Kozulin): AI berperan sebagai MEDIATOR proses
  berpikir dalam 3 fase (Pengembangan Kognitif → Pengembangan Konten sebagai Proses → Praktik
  Kognitif-Konseptual). Fase ditentukan dari aktivitas yang sedang dikerjakan siswa.
- Cognitive Load: tingkat bantuan (Orientasi → Fokus → Contoh mirip) dipilih dari kesulitan
  nyata siswa (jumlah salah, petunjuk yang dibuka, perasaan siswa), dan jenis kesalahan dipetakan
  ke temuan wawancara (IL01–IL05, EL01). Jawaban akhir tidak pernah diberikan (DS01).

Data model ada di data/rmt.json agar mudah disesuaikan dengan ringkasan RMT dari dosen.
Modul ini tidak memanggil AI — hanya menyusun keputusan & instruksi, sehingga mudah diuji.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

RMT_PATH = Path(__file__).parent / "data" / "rmt.json"


@lru_cache
def rmt() -> dict:
    return json.loads(RMT_PATH.read_text(encoding="utf-8"))


def fase(no: int | None) -> dict | None:
    return next((f for f in rmt()["fase"] if f["no"] == no), None)


def _angka(nilai, bawah: int = 0, atas: int = 99) -> int:
    """Bilangan bulat aman dari data browser (nilai aneh → 0)."""
    if isinstance(nilai, bool) or not isinstance(nilai, (int, float)):
        return 0
    return max(bawah, min(int(nilai), atas))


def fase_untuk(konteks: dict, tipe_bagian: str | None = None) -> dict | None:
    """Fase RMT dari aktivitas siswa: langkah latihan (pilih/jawab) atau tipe bagian misi."""
    peta = rmt()["pemetaan"]
    if konteks.get("jenis") == "langkah":
        return fase(peta["langkah"].get(konteks.get("langkah"), 2))
    if konteks.get("jenis") == "misi" and tipe_bagian:
        return fase(peta["tipe_bagian_misi"].get(tipe_bagian))
    return None


def tingkat_bantuan(konteks: dict) -> dict:
    """Pilih tingkat bantuan dari kesulitan nyata siswa (petunjuk dibuka sedikit demi sedikit, GL03).

    1 Orientasi  : belum ada tanda kesulitan
    2 Fokus      : sudah salah 1–2 kali, sudah membuka ≥ 2 petunjuk, atau merasa "agak paham"
    3 Contoh mirip: salah ≥ 3 kali, membuka semua petunjuk, atau merasa "masih bingung"
    """
    salah = _angka(konteks.get("salah"))
    petunjuk = _angka(konteks.get("petunjuk"), atas=3)
    beban = _angka(konteks.get("beban"), atas=3)
    no = 1
    if salah >= 1 or petunjuk >= 2 or beban == 2:
        no = 2
    if salah >= 3 or petunjuk >= 3 or beban == 3:
        no = 3
    return next(t for t in rmt()["tingkat_bantuan"] if t["no"] == no)


def kesulitan(konteks: dict) -> dict | None:
    """Jenis kesalahan terakhir (diagnosis engine) → temuan wawancara + fokus mediasi."""
    kode = konteks.get("diagnosis")
    return rmt()["kesulitan"].get(kode) if isinstance(kode, str) else None


def instruksi_pembimbing(*, fase_rmt: dict | None, tingkat: dict, konteks: dict,
                         fakta: list[str], contoh_mirip: str | None = None) -> str:
    """Instruksi sistem untuk AI: peran mediator RMT + aturan beban kognitif + situasi siswa."""
    data = rmt()
    daftar_fase = "\n".join(
        f"{f['no']}. {f['nama']} ({f['nama_asli']}; {f['singkat']}): {f['tujuan']}" for f in data["fase"])
    mediator = "\n".join(f"- {m}" for m in data["peran_mediator"])
    bagian = [
        "Kamu adalah \"Kak Runtut\", Pembimbing AI di aplikasi HitungRuntut untuk siswa SMP kelas VIII "
        "(materi: operasi hitung bilangan campuran dan soal cerita literasi matematika). "
        f"Peranmu adalah MEDIATOR proses berpikir matematis siswa menurut model {data['nama_model']}, "
        "bukan pemberi jawaban.",
        "ATURAN UTAMA\n"
        "- Jangan pernah memberi jawaban akhir atau hasil hitungan soal siswa. Jika diminta, tolak dengan ramah lalu beri petunjuk.\n"
        "- Akhiri setiap balasan dengan SATU pertanyaan atau tugas kecil agar siswa berpikir dan mencoba sendiri.\n"
        "- Urutan operasi: isi kurung dulu; × dan ÷ setara, dikerjakan dari kiri ke kanan; + dan − setara, "
        "dikerjakan dari kiri ke kanan. Jangan pernah mengatakan × selalu sebelum ÷.\n"
        "- Tulis simbol ×, ÷, −, + dan titik ribuan (contoh 35.000).\n"
        "- Hanya bahas pelajaran ini. Jangan meminta atau menyebut data pribadi.\n"
        "- Tulis teks biasa tanpa markdown, tanpa tabel.",
        f"MODEL RMT — 3 FASE\n{daftar_fase}\nSebagai mediator:\n{mediator}",
        "PENGELOLAAN BEBAN KOGNITIF\n"
        "- Beban intrinsik: bahas SATU langkah saja per balasan dan sesuaikan bantuan dengan TINGKAT BANTUAN.\n"
        "- Beban ekstrinsik: paling banyak 4 kalimat pendek, bahasa sederhana, sebut langsung bagian soal "
        "yang dimaksud (jangan membuat siswa mencari), tanpa hiasan.\n"
        "- Beban germane: ajak siswa menjelaskan alasannya dengan kata-katanya sendiri, memeriksa ulang, "
        "dan menghubungkan dengan soal lain.",
    ]

    situasi = []
    if fase_rmt:
        situasi.append(f"- Fase RMT saat ini: {fase_rmt['no']}. {fase_rmt['nama']} — fokus: {fase_rmt['tujuan']}")
    else:
        situasi.append("- Fase RMT belum diketahui: tentukan dari pertanyaan siswa; bila masalahnya belum jelas, "
                       "mulai dari Fase 1 (memahami soal).")
    situasi.append(f"- Tingkat bantuan: {tingkat['no']} ({tingkat['nama']}) — {tingkat['arahan']}")
    sulit = kesulitan(konteks)
    if sulit:
        situasi.append(f"- Kesulitan terdeteksi ({sulit['kode']}): {sulit['uraian']}. Fokus mediasi: {sulit['fokus']}.")
    beban = _angka(konteks.get("beban"), atas=3)
    if beban:
        situasi.append("- " + data["beban_siswa"][str(beban)])
    bagian.append("SITUASI SISWA SAAT INI\n" + "\n".join(situasi))

    if fakta:
        bagian.append("FAKTA DARI APLIKASI (pasti benar; pakai untuk membimbing, tetapi JANGAN sebutkan hasil "
                      "hitungannya):\n- " + "\n- ".join(fakta))
    if contoh_mirip:
        bagian.append("CONTOH MIRIP untuk dikerjakan bersama (angkanya berbeda dari soal siswa, jadi boleh "
                      "dibahas lengkap langkah demi langkah):\n" + contoh_mirip)
    return "\n\n".join(bagian)


def ringkas_fase(f: dict | None) -> dict | None:
    """Data fase yang aman ditampilkan di aplikasi."""
    return {k: f[k] for k in ("no", "nama", "singkat")} if f else None


def publik() -> dict:
    """Model RMT untuk frontend (label fase di layar)."""
    data = rmt()
    return {
        "nama_model": data["nama_model"],
        "fase": [{k: f[k] for k in ("no", "nama", "nama_asli", "singkat", "tujuan")} for f in data["fase"]],
        "pemetaan": data["pemetaan"],
    }


def validasi() -> list[str]:
    """Masalah pada data/rmt.json (kosong = sehat). Dipanggil saat server start & oleh pytest."""
    masalah: list[str] = []
    data = rmt()
    nomor = [f["no"] for f in data["fase"]]
    if nomor != [1, 2, 3]:
        masalah.append("fase harus bernomor 1, 2, 3")
    for f in data["fase"]:
        for k in ("nama", "singkat", "tujuan", "pembuka"):
            if not f.get(k):
                masalah.append(f"fase {f.get('no')}: '{k}' kosong")
    for nama_peta, peta in data["pemetaan"].items():
        for kunci, no in peta.items():
            if no not in nomor:
                masalah.append(f"pemetaan {nama_peta}.{kunci} → fase {no} tidak ada")
    if [t["no"] for t in data["tingkat_bantuan"]] != [1, 2, 3]:
        masalah.append("tingkat_bantuan harus bernomor 1, 2, 3")
    if sorted(data["beban_siswa"]) != ["1", "2", "3"]:
        masalah.append("beban_siswa harus berisi 1, 2, 3")
    return masalah
