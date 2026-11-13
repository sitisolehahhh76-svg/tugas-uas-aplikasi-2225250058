import json
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "deploy"))

from build_pages import bangun  # noqa: E402


def test_bangun_situs_statis(tmp_path):
    tujuan = tmp_path / "_site"
    daftar = bangun(tujuan)

    assert (tujuan / "index.html").exists()
    assert "STATIS = true" in (tujuan / "js" / "config.js").read_text(encoding="utf-8")
    assert "STATIS = false" in (AKAR / "frontend" / "js" / "config.js").read_text(encoding="utf-8")
    assert json.loads((tujuan / "py" / "daftar.json").read_text(encoding="utf-8")) == daftar
    for wajib in ("app.py", "engine/solver.py", "engine/__init__.py", "data/misi_literasi.json"):
        assert wajib in daftar and (tujuan / "py" / "backend" / wajib).exists()
    assert not any(f.startswith("tests/") for f in daftar)
    assert (tujuan / ".nojekyll").exists()


def test_path_frontend_relatif():
    """GitHub Pages berjalan di subfolder, jadi tidak boleh ada path absolut '/...' ke aset."""
    html = (AKAR / "frontend" / "index.html").read_text(encoding="utf-8")
    for atribut in ('href="/', 'src="/'):
        assert atribut not in html
