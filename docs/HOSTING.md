# Hosting

| Pilihan | Alamat | Database | Cocok untuk |
|---|---|---|---|
| **GitHub Pages** | `https://sitisolehahhh76-svg.github.io/tugas-uas-aplikasi-2225250058/` | Di browser tiap perangkat (permanen per perangkat) | Siswa belajar mandiri, dibagikan ke publik |
| PythonAnywhere | `https://<username>.pythonanywhere.com` | Satu database di server | Uji coba penelitian (data semua siswa terkumpul) |
| Vercel | `https://tugas-uas-aplikasi-2225250058.vercel.app` | Tidak permanen | Demo saja |

## API key (Vercel / PythonAnywhere)
Agar API hanya bisa dipakai oleh aplikasi ini, tambahkan environment variable:

| Key | Value |
|---|---|
| `HR_API_KEY` | teks acak panjang, mis. `hr-7Qm2xK9pL4vT8sWz` |
| `PENELITI_PIN` | PIN panel peneliti (bukan 1234) |
| `DEEPSEEK_API_KEY` | key dari https://platform.deepseek.com/api_keys (berawalan `sk-`). **Penyedia utama** Pembimbing AI. API DeepSeek berbayar: isi saldo di platform.deepseek.com |
| `GEMINI_API_KEY` | key gratis dari https://aistudio.google.com/apikey. **Cadangan**: dipakai bila DeepSeek belum diisi atau gagal (mis. saldo habis) |
| `DEEPSEEK_MODEL` *(opsional)* | bawaan `deepseek-chat` |
| `AI_BATAS_WAKTU` *(opsional)* | total detik menunggu AI, bawaan `9` |

Key AI **jangan pernah** ditulis di kode frontend atau diunggah ke GitHub. Key hanya dibaca backend dari
environment (`.env` di laptop, *Environment Variables* di Vercel). Cukup isi salah satu key AI agar
Pembimbing AI aktif; bila keduanya diisi, DeepSeek dipakai lebih dulu. Fitur AI tidak tersedia di
GitHub Pages/Netlify (key akan terlihat publik).

- **Vercel:** Project → **Settings → Environment Variables** → tambahkan keduanya, lalu **Deployments → Redeploy**.
- **PythonAnywhere:** di file WSGI, tambahkan `os.environ["HR_API_KEY"] = "..."`, lalu **Reload**.
- Cek: membuka `https://<situs>/api/misi` langsung di browser harus menampilkan `"API key tidak valid"`,
  sedangkan aplikasinya tetap berjalan normal.

---

# A. GitHub Pages (gratis, tanpa server)

GitHub Pages hanya menyajikan file statis, jadi backend Python **dijalankan di dalam browser**
memakai Pyodide (Python versi WebAssembly). Kode Python yang dipakai sama persis dengan di server.

## Menyalakan (sekali saja)
1. Pastikan `git push` dari laptop berhasil.
2. Di GitHub, buka repository → **Settings** → **Pages**.
3. Bagian **Build and deployment** → **Source**: pilih **GitHub Actions**.
4. Buka tab **Actions** dan tunggu workflow **GitHub Pages** berwarna hijau (±2 menit).
   Jika workflow belum berjalan, klik **GitHub Pages** → **Run workflow**.
5. Buka `https://sitisolehahhh76-svg.github.io/tugas-uas-aplikasi-2225250058/`

Setiap `git push` berikutnya otomatis menjalankan tes lalu memperbarui situs.

## Perlu diketahui
- **Pertama kali dibuka ±20–40 detik**, karena browser mengunduh mesin Python (±10 MB).
  Kunjungan berikutnya ±10 detik karena sudah tersimpan di cache.
  Sarankan siswa membuka situs sekali saat memakai Wi-Fi.
- Progres dan log tersimpan **di browser perangkat masing-masing**: tidak hilang saat refresh,
  tetapi hilang jika data browser dihapus atau siswa berganti HP.
- Panel peneliti (`#/peneliti`, PIN `1234`) hanya menampilkan data dari perangkat yang sedang dipakai.
  Untuk mengumpulkan data semua siswa di satu tempat, gunakan PythonAnywhere (bagian B).

Cara kerja: [deploy/build_pages.py](../deploy/build_pages.py) menyalin `frontend/` + kode Python
`backend/` ke `_site/` dan mengubah `js/config.js` menjadi `STATIS = true`. Di browser,
[frontend/js/python-lokal.js](../frontend/js/python-lokal.js) memuat Pyodide, memasang Flask,
lalu meneruskan setiap panggilan `/api/...` ke aplikasi Flask yang berjalan di browser.
Database SQLite disimpan di IndexedDB.

---

# B. PythonAnywhere (gratis, database permanen)

Hasil akhir: aplikasi bisa dibuka siapa saja di
`https://<username>.pythonanywhere.com`, dan progres serta log siswa **tersimpan permanen**
di `instance/hitungruntut.sqlite`.

> Mengapa bukan Vercel saja? Vercel tidak menyimpan database secara permanen, sehingga log
> penelitian bisa hilang. Vercel tetap boleh dipakai untuk demo.

Waktu yang dibutuhkan: ±10 menit.

---

## 1. Buat akun
1. Buka https://www.pythonanywhere.com/registration/register/beginner/
2. Pilih paket **Beginner (Free)**, isi username, email, dan password, lalu konfirmasi email.
   Username menjadi alamat situs: `username.pythonanywhere.com`.

## 2. Ambil kode dari GitHub
Menu **Consoles** → **Bash**. Ketik baris per baris:

```bash
git clone https://github.com/sitisolehahhh76-svg/tugas-uas-aplikasi-2225250058.git
cd tugas-uas-aplikasi-2225250058
mkvirtualenv --python=python3.11 hitungruntut
pip install -r requirements.txt
pytest -q
```
Baris terakhir harus menampilkan `passed` tanpa `failed`.

## 3. Buat Web App
1. Menu **Web** → **Add a new web app** → **Next**.
2. Pilih **Manual configuration** (bukan "Flask") → **Python 3.11** → **Next**.
3. Di halaman Web, bagian **Virtualenv**, isi:
   `/home/<username>/.virtualenvs/hitungruntut`
4. Bagian **Code** → klik link **WSGI configuration file**. Hapus semua isinya, lalu tempel isi
   [deploy/pythonanywhere_wsgi.py](../deploy/pythonanywhere_wsgi.py). Ganti `USERNAME` dan
   `PENELITI_PIN`, lalu klik **Save**.
5. (Disarankan) Bagian **Security** → aktifkan **Force HTTPS**.
6. Klik tombol hijau **Reload** di bagian atas.

## 4. Coba
- Siswa: `https://<username>.pythonanywhere.com` → masuk dengan kode, mis. `S01`
- Guru/uji ahli: kode `GURU1` (semua zona terbuka)
- Peneliti: `https://<username>.pythonanywhere.com/#/peneliti` → PIN dari langkah 3.4

Jika muncul "Something went wrong", buka tab **Web** → **Error log** (baris paling bawah).

## 5. Memperbarui aplikasi setelah ada perubahan
Setelah `git push` dari laptop, buka console Bash di PythonAnywhere:
```bash
cd ~/tugas-uas-aplikasi-2225250058
git pull
```
Lalu tab **Web** → **Reload**. Database siswa tidak ikut terhapus.

## 6. Hal yang perlu diingat (akun gratis)
- Situs harus **diperpanjang setiap 3 bulan**: tab **Web** → tombol **"Run until 3 months from today"**.
  PythonAnywhere mengirim email pengingat.
- Satu situs per akun gratis. Kapasitasnya cukup untuk uji coba satu kelas.
- **Cadangkan data penelitian** secara berkala: panel peneliti → **⬇ CSV log** dan **⬇ CSV progres**,
  atau unduh file `instance/hitungruntut.sqlite` dari tab **Files**.
