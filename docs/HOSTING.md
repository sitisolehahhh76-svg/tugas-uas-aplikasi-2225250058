# Hosting di PythonAnywhere (gratis, database permanen)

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
