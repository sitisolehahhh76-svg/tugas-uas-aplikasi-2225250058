"""Bangun situs statis untuk GitHub Pages.

    python deploy/build_pages.py _site

Isi hasil:
  frontend/*            → _site/
  backend/ (tanpa tes)  → _site/py/backend/   (dijalankan di browser oleh Pyodide)
  _site/py/daftar.json  → daftar file Python yang diunduh browser
  _site/js/config.js    → STATIS = true
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent


def bangun(tujuan: Path) -> list[str]:
    if tujuan.exists():
        shutil.rmtree(tujuan)
    shutil.copytree(AKAR / "frontend", tujuan)

    sumber = AKAR / "backend"
    berkas: list[str] = []
    for p in sorted(sumber.rglob("*")):
        rel = p.relative_to(sumber)
        if p.is_dir() or {"tests", "__pycache__"} & set(rel.parts) or p.suffix not in (".py", ".json"):
            continue
        target = tujuan / "py" / "backend" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        berkas.append(rel.as_posix())

    (tujuan / "py" / "daftar.json").write_text(json.dumps(berkas), encoding="utf-8")
    (tujuan / "js" / "config.js").write_text(
        "// Dibuat oleh deploy/build_pages.py\n"
        "// Mode statis: API berjalan di browser, tidak lewat jaringan, jadi tidak perlu API key.\n"
        "export const STATIS = true;\nexport const API_KEY = '';\n",
        encoding="utf-8",
    )
    (tujuan / ".nojekyll").write_text("", encoding="utf-8")  # jangan buang file berawalan _ (mis. __init__.py)
    return berkas


if __name__ == "__main__":
    tujuan = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()
    daftar = bangun(tujuan)
    print(f"Situs statis dibuat di {tujuan} ({len(daftar)} file Python)")
