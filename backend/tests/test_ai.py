"""Fitur Gemini diuji tanpa internet: panggilan ke Google diganti tiruan."""
import pytest

from backend.api import ai
from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "ai.sqlite")}).test_client()


def test_nonaktif_tanpa_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert client.get("/api/ai/status").get_json()["data"] == {"aktif": False}
    r = client.post("/api/ai/jelaskan", json={"ekspresi": "12 + 6 × 3"})
    assert r.status_code == 503 and r.get_json()["ok"] is False


def test_prompt_berisi_fakta_dari_engine():
    prompt, rahasia = ai.buat_prompt("36 ÷ 6 × 2 − 3")
    assert "36 ÷ 6" in prompt          # langkah benar (bukan 6 × 2)
    assert rahasia == {12, 9}          # 6 ada di soal → tidak disensor; 12 & 9 dirahasiakan


def test_jawaban_disensor(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "kunci-palsu")
    tangkap = {}

    def palsu(prompt):
        tangkap["prompt"] = prompt
        return "Kurung itu seperti kotak bekal. Jadi 24 − 8 = 16 dulu, dan hasil akhirnya 9."

    monkeypatch.setattr(ai, "panggil_gemini", palsu)
    assert client.get("/api/ai/status").get_json()["data"] == {"aktif": True}
    d = client.post("/api/ai/jelaskan", json={"ekspresi": "(24 − 8) ÷ 4 + 5"}).get_json()["data"]
    assert "16" not in d["teks"] and "9" not in d["teks"]
    assert "24 − 8" in d["teks"]       # angka yang ada di soal tetap tampil
    assert "24 − 8" in tangkap["prompt"]


def test_sensor_bilangan_ribuan():
    teks = ai.sensor_jawaban("Totalnya 130.000 atau 130000, bukan 1.300.", {130000, 300})
    assert "130.000" not in teks and "130000" not in teks
    assert "1.300" in teks             # 300 di dalam 1.300 tidak ikut disensor


def test_galat_gemini_diteruskan(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "kunci-palsu")

    def gagal(_):
        raise RuntimeError("Kuota gratis Gemini hari ini sudah habis.")

    monkeypatch.setattr(ai, "panggil_gemini", gagal)
    r = client.post("/api/ai/jelaskan", json={"ekspresi": "12 + 6 × 3"})
    assert r.status_code == 502 and "Kuota" in r.get_json()["pesan"]


# ---------------------------------------------------------------- Pembimbing AI (chat)

def _tiruan(monkeypatch, balasan):
    """Ganti panggilan Google dengan tiruan; kembalikan dict berisi permintaan yang dikirim."""
    monkeypatch.setenv("GEMINI_API_KEY", "kunci-palsu")
    tangkap = {}

    def palsu(isi):
        tangkap["isi"] = isi
        return balasan

    monkeypatch.setattr(ai, "_kirim", palsu)
    return tangkap


def _instruksi(tangkap):
    return tangkap["isi"]["systemInstruction"]["parts"][0]["text"]


def test_chat_nonaktif_tanpa_key(client):
    r = client.post("/api/ai/chat", json={"pesan": [{"peran": "siswa", "teks": "halo"}]})
    assert r.status_code == 503 and r.get_json()["ok"] is False


def test_chat_konteks_langkah_jawaban_disensor(client, monkeypatch):
    tangkap = _tiruan(monkeypatch, "**Coba** lihat 6 × 3 dulu.\n* Hasilnya 18\n* Jadi totalnya 30.")
    r = client.post("/api/ai/chat", json={
        "pesan": [{"peran": "siswa", "teks": "aku bingung"}],
        "konteks": {"jenis": "langkah", "ekspresi": "12 + 6 × 3"},
    })
    teks = r.get_json()["data"]["teks"]
    assert "18" not in teks and "30" not in teks       # jawaban tidak bocor
    assert "6 × 3" in teks and "**" not in teks         # angka soal tetap tampil, markdown dibuang
    assert "• " in teks
    ins = _instruksi(tangkap)
    assert "Kak Runtut" in ins and "Pembimbing AI" in ins
    assert "langkah yang benar berikutnya: 6 × 3" in ins  # fakta dari engine Python
    assert tangkap["isi"]["contents"] == [{"role": "user", "parts": [{"text": "aku bingung"}]}]


def test_chat_soal_di_pesan_siswa(client, monkeypatch):
    tangkap = _tiruan(monkeypatch, "36 ÷ 6 dulu, lalu × 2 jadi 12, hasil akhirnya 9 bukan 3.")
    r = client.post("/api/ai/chat", json={"pesan": [
        {"peran": "siswa", "teks": "kenapa 36 : 6 x 2 - 3 hasilnya bukan 3?"}]})
    teks = r.get_json()["data"]["teks"]
    assert "langkah yang benar berikutnya: 36 ÷ 6" in _instruksi(tangkap)  # × tidak didahulukan
    assert "12" not in teks and "9" not in teks
    assert "bukan 3" in teks  # angka yang ditulis siswa sendiri tidak disensor


def test_chat_konteks_misi(client, monkeypatch):
    tangkap = _tiruan(monkeypatch, "Botol terjual 112, untungnya 96.000. Ingat ada 24 botol per kardus.")
    r = client.post("/api/ai/chat", json={
        "pesan": [{"peran": "siswa", "teks": "bingung bikin kalimat matematikanya"}],
        "konteks": {"jenis": "misi", "misi_id": "misi-2", "tahap": 3, "bagian": 0},
    })
    teks = r.get_json()["data"]["teks"]
    assert "112" not in teks and "96.000" not in teks
    assert "24 botol" in teks  # angka dari cerita boleh disebut
    ins = _instruksi(tangkap)
    assert "Bazar Air Mineral" in ins and "Buat model matematika" in ins
    assert "(5 × 24 − 8)" not in ins  # kunci model tidak pernah diberikan ke Gemini


def test_chat_riwayat_dirapikan(client, monkeypatch):
    tangkap = _tiruan(monkeypatch, "Oke!")
    pesan = [{"peran": "pembimbing", "teks": "Halo!"}]  # sapaan awal dibuang
    pesan += [{"peran": "siswa", "teks": f"tanya {i}"} for i in range(14)]
    pesan += [{"peran": "bukan", "teks": "x"}, {"peran": "siswa", "teks": "  "}]
    client.post("/api/ai/chat", json={"pesan": pesan})
    contents = tangkap["isi"]["contents"]
    assert len(contents) == 1 and contents[0]["role"] == "user"          # giliran sama digabung
    assert contents[0]["parts"][0]["text"].count("tanya") <= 10           # riwayat dibatasi


def test_chat_validasi(client, monkeypatch):
    _tiruan(monkeypatch, "Oke!")
    kirim = lambda pesan: client.post("/api/ai/chat", json={"pesan": pesan}).status_code
    assert kirim([]) == 400
    assert kirim("bukan daftar") == 400
    assert kirim([{"peran": "siswa", "teks": "a"}, {"peran": "pembimbing", "teks": "b"}]) == 400


def test_ekspresi_dalam_pesan():
    ketemu = [ai.ke_teks(t) for t in ai.ekspresi_dalam("bingung (24 - 8) : 4 + 5 sama 6x3 ya")]
    assert ketemu == ["(24 − 8) ÷ 4 + 5", "6 × 3"]
    assert ai.ekspresi_dalam("aku kelas 8, tanggal 6/11/2026") == []   # bukan soal
    assert ai.ekspresi_dalam("(kenapa 6 × 3)") != []                    # kurung tak berpasangan


def test_ekspresi_rusak(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "kunci-palsu")
    assert client.post("/api/ai/jelaskan", json={"ekspresi": "3 +"}).status_code == 400
