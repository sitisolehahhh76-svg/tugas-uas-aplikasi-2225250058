"""Aplikasi Flask HitungRuntut: API JSON + menyajikan frontend statis.

Jalankan:  python -m backend.app
"""
from __future__ import annotations

import hmac
import json
import os
import tempfile
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory

from . import bank, db
from .engine import EkspresiTidakValid

AKAR = Path(__file__).resolve().parent.parent
FRONTEND = AKAR / "frontend"


def create_app(konfigurasi: dict | None = None) -> Flask:
    try:
        from dotenv import load_dotenv

        load_dotenv(AKAR / ".env")
    except ImportError:
        pass

    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
    di_vercel = bool(os.environ.get("VERCEL"))
    # Vercel: folder proyek read-only, hanya /tmp yang bisa ditulis (dan tidak permanen).
    db_bawaan = Path(tempfile.gettempdir()) / "hitungruntut.sqlite" if di_vercel else AKAR / "instance" / "hitungruntut.sqlite"
    app.config.update(
        DATABASE=os.environ.get("HR_DATABASE", str(db_bawaan)),
        # Di internet, panel peneliti mati sampai PENELITI_PIN diisi di pengaturan Vercel.
        PENELITI_PIN=os.environ.get("PENELITI_PIN", "" if di_vercel else "1234"),
        # API key aplikasi: bila diisi, setiap /api/... wajib menyertakan header X-API-Key.
        # Kosong = tanpa pemeriksaan (pengembangan di laptop).
        API_KEY=os.environ.get("HR_API_KEY", ""),
        JSON_AS_ASCII=False,
    )
    if konfigurasi:
        app.config.update(konfigurasi)
    app.json.ensure_ascii = False
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    masalah = bank.validasi()
    if masalah:
        raise RuntimeError("Bank soal bermasalah:\n" + "\n".join(masalah))

    db.siapkan(app)

    from .api import ai, latihan, misi, siswa

    app.register_blueprint(ai.bp)
    app.register_blueprint(latihan.bp)
    app.register_blueprint(misi.bp)
    app.register_blueprint(siswa.bp)

    @app.before_request
    def _cek_api_key():
        """Tolak permintaan /api/... tanpa API key yang benar (tanpa sistem token login)."""
        kunci = app.config["API_KEY"]
        if not kunci or not request.path.startswith("/api/"):
            return None
        # header untuk fetch biasa; ?api_key= untuk navigator.sendBeacon (tidak bisa memasang header)
        dikirim = request.headers.get("X-API-Key") or request.args.get("api_key", "")
        if not hmac.compare_digest(dikirim.encode(), kunci.encode()):
            return jsonify({"ok": False, "pesan": "API key tidak valid atau tidak dikirim."}), 401
        return None

    @app.get("/api/info")
    def info():
        """Status API key untuk halaman "Tentang Aplikasi".

        Isi key TIDAK pernah dikirim: hanya status aktif + 4 karakter terakhir sebagai bukti.
        """
        from .api.ai import kunci_gemini, model_utama

        def samar(k: str) -> str | None:
            return "…" + k[-4:] if len(k) >= 8 else None

        kunci_app, kunci_ai = app.config["API_KEY"], kunci_gemini()
        return jsonify({"ok": True, "data": {
            "api_key_aplikasi": {"aktif": bool(kunci_app), "akhir": samar(kunci_app)},
            "gemini": {"aktif": bool(kunci_ai), "akhir": samar(kunci_ai),
                       "model": model_utama() if kunci_ai else None},
        }})

    @app.get("/js/config.js")
    def config_js():
        """Konfigurasi frontend dibuat server agar API key diambil dari environment, bukan ditulis di kode."""
        isi = f"export const STATIS = false;\nexport const API_KEY = {json.dumps(app.config['API_KEY'])};\n"
        return Response(isi, mimetype="text/javascript", headers={"Cache-Control": "no-cache"})

    @app.errorhandler(EkspresiTidakValid)
    def _ekspresi_tidak_valid(e):
        return jsonify({"ok": False, "pesan": str(e)}), 400

    @app.errorhandler(404)
    def _tidak_ada(_e):
        return jsonify({"ok": False, "pesan": "Tidak ditemukan."}), 404

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND, "index.html")

    @app.get("/sw.js")
    def service_worker():
        r = send_from_directory(FRONTEND, "sw.js")
        r.headers["Cache-Control"] = "no-cache"
        return r

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"HitungRuntut berjalan di http://localhost:{port}")
    print("Dari HP (Wi-Fi yang sama): http://<IP-laptop>:%d" % port)
    create_app().run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
