"""Fitur AI diuji tanpa internet: panggilan ke DeepSeek/Gemini diganti tiruan."""
import io
import re
import urllib.error

import pytest

from backend.api import ai
from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "ai.sqlite")}).test_client()


def _tiruan_tanya(monkeypatch, balasan="Coba lihat bagian itu dulu, ya. Menurutmu kenapa?"):
    """Ganti tanya_ai; kembalikan dict berisi instruksi & pesan yang dikirim."""
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-palsu")
    tangkap = {}

    def palsu(instruksi, pesan, suhu=0.6, maks_token=350):
        tangkap.update(instruksi=instruksi, pesan=pesan)
        return balasan, "deepseek"

    monkeypatch.setattr(ai, "tanya_ai", palsu)
    return tangkap


def _chat(client, pesan, konteks=None):
    return client.post("/api/ai/chat", json={"pesan": pesan, "konteks": konteks})


def _siswa(teks):
    return [{"peran": "siswa", "teks": teks}]


# ---------------------------------------------------------------- status & penyedia

def test_nonaktif_tanpa_key(client):
    assert client.get("/api/ai/status").get_json()["data"] == {"aktif": False, "penyedia": []}
    assert client.post("/api/ai/jelaskan", json={"ekspresi": "12 + 6 × 3"}).status_code == 503
    assert _chat(client, _siswa("halo")).status_code == 503


def test_urutan_penyedia(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    assert client.get("/api/ai/status").get_json()["data"]["penyedia"] == ["gemini"]
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    assert client.get("/api/ai/status").get_json()["data"]["penyedia"] == ["deepseek", "gemini"]


def test_batas_waktu(monkeypatch):
    assert ai.batas_waktu() == 9.0
    monkeypatch.setenv("AI_BATAS_WAKTU", "25")
    assert ai.batas_waktu() == 25.0
    monkeypatch.setenv("AI_BATAS_WAKTU", "rusak")
    assert ai.batas_waktu() == 9.0


# ---------------------------------------------------------------- DeepSeek (format permintaan & galat)

def _http_error(url, kode):
    return urllib.error.HTTPError(url, kode, "galat", hdrs=None, fp=io.BytesIO(b"{}"))


def test_deepseek_format_permintaan(client, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-rahasia-123")
    kirim = []

    def palsu(url, isi, headers, timeout):
        kirim.append((url, isi, headers, timeout))
        return {"choices": [{"message": {"content": "Lihat isi kurungnya dulu. Apa yang kamu lihat?"}}]}

    monkeypatch.setattr(ai, "_post_json", palsu)
    r = _chat(client, _siswa("aku bingung"), {"jenis": "langkah", "ekspresi": "(7 + 5) × 2", "langkah": "pilih"})
    d = r.get_json()["data"]
    assert d["penyedia"] == "deepseek" and d["fase"]["no"] == 2 and d["tingkat"]["no"] == 1
    url, isi, headers, timeout = kirim[0]
    assert url == "https://api.deepseek.com/chat/completions"
    assert headers["Authorization"] == "Bearer sk-rahasia-123"
    assert isi["model"] == "deepseek-chat" and isi["stream"] is False
    assert isi["messages"][0]["role"] == "system" and "Rigorous Mathematical Thinking" in isi["messages"][0]["content"]
    assert isi["messages"][1:] == [{"role": "user", "content": "aku bingung"}]
    assert timeout <= 9
    assert "sk-rahasia-123" not in r.get_data(as_text=True)  # key tidak pernah ke browser


def test_cadangan_gemini_bila_saldo_deepseek_habis(client, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    monkeypatch.setenv("GEMINI_API_KEY", "g")

    def palsu(url, isi, headers, timeout):
        if "deepseek" in url:
            raise _http_error(url, 402)
        assert isi["contents"][-1] == {"role": "user", "parts": [{"text": "halo kak"}]}
        return {"candidates": [{"content": {"parts": [{"text": "Halo! Bagian mana yang membingungkan?"}]}}]}

    monkeypatch.setattr(ai, "_post_json", palsu)
    d = _chat(client, _siswa("halo kak")).get_json()["data"]
    assert d["penyedia"] == "gemini" and d["teks"].startswith("Halo")


@pytest.mark.parametrize("kode, pesan", [(401, "tidak valid"), (402, "Saldo DeepSeek habis"), (429, "ramai")])
def test_galat_deepseek_tanpa_cadangan(client, monkeypatch, kode, pesan):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    monkeypatch.setattr(ai, "_post_json", lambda url, *a: (_ for _ in ()).throw(_http_error(url, kode)))
    r = _chat(client, _siswa("halo"))
    assert r.status_code == 502 and pesan in r.get_json()["pesan"]


# ---------------------------------------------------------------- RMT, cognitive load & sensor

def test_chat_langkah_awal_orientasi_dan_jawaban_disensor(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch, "**Coba** lihat 6 × 3 dulu.\n* Hasilnya 18\n* Jadi totalnya 30.")
    d = _chat(client, _siswa("aku bingung"), {"jenis": "langkah", "ekspresi": "12 + 6 × 3", "langkah": "pilih"}).get_json()["data"]
    assert "18" not in d["teks"] and "30" not in d["teks"] and "**" not in d["teks"]
    assert "6 × 3" in d["teks"] and "• " in d["teks"]
    assert d["fase"] == {"no": 2, "nama": "Pengembangan Konten sebagai Proses", "singkat": "Merencanakan"}
    assert d["tingkat"] == {"no": 1, "nama": "Orientasi"}
    assert "langkah yang benar berikutnya: 6 × 3" in tangkap["instruksi"]


def test_chat_kesulitan_berulang_naik_ke_contoh_mirip(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch)
    konteks = {"jenis": "langkah", "ekspresi": "(24 − 8) ÷ 4 + 5", "langkah": "pilih", "salah": 3, "diagnosis": "ABAIKAN_KURUNG"}
    d = _chat(client, _siswa("salah terus"), konteks).get_json()["data"]
    assert d["tingkat"]["no"] == 3
    ins = tangkap["instruksi"]
    assert "IL02" in ins and "melewatkan isi tanda kurung" in ins
    assert "CONTOH MIRIP" in ins and "(24 − 8) ÷ 4 + 5 →" in ins  # contoh mirip dibuat engine, beda angka


def test_chat_perasaan_siswa_mengatur_bantuan(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch)
    d = _chat(client, _siswa("aku masih bingung banget"), {"beban": 3}).get_json()["data"]
    assert d["tingkat"]["no"] == 3 and "MASIH BINGUNG" in tangkap["instruksi"]
    d = _chat(client, _siswa("aku sudah paham"), {"beban": 1}).get_json()["data"]
    assert d["tingkat"]["no"] == 1 and "SUDAH PAHAM" in tangkap["instruksi"]


@pytest.mark.parametrize("tahap, fase", [(1, 1), (3, 2), (4, 3)])
def test_chat_misi_mengikuti_fase_rmt(client, monkeypatch, tahap, fase):
    tangkap = _tiruan_tanya(monkeypatch, "Botol terjual 112, untungnya 96.000. Ingat ada 24 botol per kardus.")
    d = _chat(client, _siswa("bingung"), {"jenis": "misi", "misi_id": "misi-2", "tahap": tahap, "bagian": 0}).get_json()["data"]
    assert d["fase"]["no"] == fase
    assert "112" not in d["teks"] and "96.000" not in d["teks"] and "24 botol" in d["teks"]
    assert "Bazar Air Mineral" in tangkap["instruksi"]
    assert "(5 × 24 − 8)" not in tangkap["instruksi"]  # kunci model tidak pernah dikirim ke AI


def test_chat_soal_di_pesan_siswa(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch, "36 ÷ 6 dulu, lalu × 2 jadi 12, hasil akhirnya 9 bukan 3.")
    d = _chat(client, _siswa("kenapa 36 : 6 x 2 - 3 hasilnya bukan 3?")).get_json()["data"]
    assert "langkah yang benar berikutnya: 36 ÷ 6" in tangkap["instruksi"]
    assert "12" not in d["teks"] and "9" not in d["teks"] and "bukan 3" in d["teks"]


def test_chat_pesan_pembuka_fase_dibawa_ke_instruksi(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch)
    pesan = [{"peran": "pembimbing", "teks": "Informasi apa saja yang kamu temukan?"}] + _siswa("ada 5 kardus")
    _chat(client, pesan, {"jenis": "misi", "misi_id": "misi-2", "tahap": 1, "bagian": 0})
    assert tangkap["pesan"] == [{"role": "user", "content": "ada 5 kardus"}]
    assert "Informasi apa saja yang kamu temukan?" in tangkap["instruksi"]


def test_chat_riwayat_dirapikan(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch)
    pesan = [{"peran": "siswa", "teks": f"tanya {i}"} for i in range(14)]
    pesan += [{"peran": "bukan", "teks": "x"}, {"peran": "siswa", "teks": "  "}]
    _chat(client, pesan)
    assert len(tangkap["pesan"]) == 1 and tangkap["pesan"][0]["content"].count("tanya") <= 10


@pytest.mark.parametrize("pesan", [[], "bukan daftar", [{"peran": "siswa", "teks": "a"}, {"peran": "pembimbing", "teks": "b"}]])
def test_chat_validasi(client, monkeypatch, pesan):
    _tiruan_tanya(monkeypatch)
    assert _chat(client, pesan).status_code == 400


def test_endpoint_fase(client):
    d = client.post("/api/ai/fase", json={"konteks": {"jenis": "misi", "misi_id": "misi-1", "tahap": 1, "bagian": 0}}).get_json()["data"]
    assert d["fase"]["no"] == 1 and d["pembuka"].startswith("Kita mulai dengan memahami")
    d = client.post("/api/ai/fase", json={"konteks": {"jenis": "langkah", "langkah": "jawab", "salah": 1}}).get_json()["data"]
    assert d["fase"]["no"] == 3 and d["tingkat"]["no"] == 2
    d = client.post("/api/ai/fase", json={}).get_json()["data"]
    assert d["fase"] is None and d["pembuka"] is None


def test_endpoint_rmt(client):
    d = client.get("/api/rmt").get_json()["data"]
    assert [f["no"] for f in d["fase"]] == [1, 2, 3] and d["pemetaan"]["mode_latihan"]["mandiri"] == 3


# ---------------------------------------------------------------- "Jelaskan dengan cara lain" & utilitas

def test_jelaskan_disensor(client, monkeypatch):
    tangkap = _tiruan_tanya(monkeypatch, "Kurung itu kotak bekal. Jadi 24 − 8 = 16 dulu, hasil akhirnya 9.")
    d = client.post("/api/ai/jelaskan", json={"ekspresi": "(24 − 8) ÷ 4 + 5"}).get_json()["data"]
    assert "16" not in d["teks"] and "9" not in d["teks"] and "24 − 8" in d["teks"]
    assert "24 − 8" in tangkap["pesan"][0]["content"]


def test_jelaskan_ekspresi_rusak(client, monkeypatch):
    _tiruan_tanya(monkeypatch)
    assert client.post("/api/ai/jelaskan", json={"ekspresi": "3 +"}).status_code == 400


def test_sensor_bilangan_ribuan():
    teks = ai.sensor_jawaban("Totalnya 130.000 atau 130000, bukan 1.300.", {130000, 300})
    assert "130.000" not in teks and "130000" not in teks and "1.300" in teks


def test_ekspresi_dalam_pesan():
    ketemu = [ai.ke_teks(t) for t in ai.ekspresi_dalam("bingung (24 - 8) : 4 + 5 sama 6x3 ya")]
    assert ketemu == ["(24 − 8) ÷ 4 + 5", "6 × 3"]
    assert ai.ekspresi_dalam("aku kelas 8, tanggal 6/11/2026") == []
    assert ai.ekspresi_dalam("(kenapa 6 × 3)") != []


def test_contoh_mirip_berbeda_dan_benar():
    teks = ai.contoh_mirip_langkah(ai.tokenisasi("12 + 6 × 3"))
    soal = teks.split(" → ")[0]
    assert soal != "12 + 6 × 3" and "langkah 1:" in teks and "langkah 2:" in teks


def test_contoh_mirip_tidak_memakai_hasil_soal_siswa():
    """Mis. soal (7 + 5) × 2: contoh mirip tidak boleh menghasilkan 12 atau 24 (akan tersensor / bocor)."""
    token = ai.tokenisasi("(7 + 5) × 2")
    hindari = ai.rahasia_dari(token) | {7, 5, 2}
    for _ in range(20):
        teks = ai.contoh_mirip_langkah(token, hindari=hindari)
        angka_contoh = ai.angka_dalam_teks(re.sub(r"langkah \d+:", "", teks))  # abaikan nomor langkah
        assert teks and not (angka_contoh & hindari), teks
