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


def test_ekspresi_rusak(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "kunci-palsu")
    assert client.post("/api/ai/jelaskan", json={"ekspresi": "3 +"}).status_code == 400
