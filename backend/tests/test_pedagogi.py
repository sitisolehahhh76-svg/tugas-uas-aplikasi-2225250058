"""Model RMT & pengelolaan Cognitive Load untuk Pembimbing AI (tanpa memanggil AI)."""
import pytest

from backend import pedagogi
from backend.api.misi import PESAN_MODEL
from backend.engine.checker import PESAN


def test_rmt_json_sehat():
    assert pedagogi.validasi() == []
    assert [f["nama"] for f in pedagogi.rmt()["fase"]] == [
        "Pengembangan Kognitif", "Pengembangan Konten sebagai Proses", "Praktik Kognitif-Konseptual"]


def test_semua_diagnosis_punya_pemetaan_kesulitan():
    """Setiap kesalahan yang bisa dideteksi engine terhubung ke temuan wawancara."""
    kode = (set(PESAN) - {"BUKAN_ANGKA"}) | set(PESAN_MODEL)
    assert kode <= set(pedagogi.rmt()["kesulitan"])


@pytest.mark.parametrize("konteks, tipe, fase", [
    ({"jenis": "langkah", "langkah": "pilih"}, None, 2),   # memilih operasi = merencanakan
    ({"jenis": "langkah", "langkah": "jawab"}, None, 3),   # menghitung = menerapkan
    ({"jenis": "misi"}, "pilih_info", 1),                  # apa yang diketahui = memahami
    ({"jenis": "misi"}, "susun_model", 2),                 # kalimat matematika = merencanakan
    ({"jenis": "misi"}, "alasan", 3),                      # menilai kewajaran = memeriksa
])
def test_fase_rmt_dari_aktivitas(konteks, tipe, fase):
    assert pedagogi.fase_untuk(konteks, tipe)["no"] == fase


def test_tanpa_konteks_fase_belum_diketahui():
    assert pedagogi.fase_untuk({}) is None


@pytest.mark.parametrize("konteks, tingkat", [
    ({}, 1),
    ({"salah": 1}, 2),
    ({"petunjuk": 2}, 2),
    ({"beban": 2}, 2),
    ({"salah": 3}, 3),
    ({"petunjuk": 3}, 3),
    ({"beban": 3}, 3),
    ({"beban": 1}, 1),
    ({"salah": "rusak", "beban": True}, 1),  # data aneh dari browser diabaikan
])
def test_tingkat_bantuan_sesuai_kesulitan(konteks, tingkat):
    assert pedagogi.tingkat_bantuan(konteks)["no"] == tingkat


def test_instruksi_memuat_rmt_beban_kognitif_dan_situasi():
    k = {"jenis": "langkah", "langkah": "pilih", "salah": 3, "diagnosis": "ABAIKAN_KURUNG", "beban": 3}
    ins = pedagogi.instruksi_pembimbing(
        fase_rmt=pedagogi.fase_untuk(k), tingkat=pedagogi.tingkat_bantuan(k), konteks=k,
        fakta=["(24 − 8) ÷ 4 + 5 → langkah yang benar berikutnya: 24 − 8"],
        contoh_mirip="(30 − 6) ÷ 3 + 2 → …")
    for wajib in ("MEDIATOR", "Rigorous Mathematical Thinking", "Pengembangan Kognitif",
                  "Beban intrinsik", "Beban ekstrinsik", "Beban germane",
                  "Fase RMT saat ini: 2. Pengembangan Konten sebagai Proses", "Tingkat bantuan: 3 (Contoh mirip)",
                  "IL02", "MASIH BINGUNG", "FAKTA DARI APLIKASI", "CONTOH MIRIP",
                  "Jangan pernah memberi jawaban akhir"):
        assert wajib in ins, wajib


def test_instruksi_umum_tanpa_konteks():
    ins = pedagogi.instruksi_pembimbing(fase_rmt=None, tingkat=pedagogi.tingkat_bantuan({}), konteks={}, fakta=[])
    assert "Fase RMT belum diketahui" in ins and "FAKTA DARI APLIKASI" not in ins


def test_data_publik_tanpa_isi_internal():
    d = pedagogi.publik()
    assert len(d["fase"]) == 3 and "pemetaan" in d
    assert d["fase"][1]["nama_asli"] == "Content-as-Process Development"
    assert "pembuka" not in d["fase"][0] and "kesulitan" not in d
