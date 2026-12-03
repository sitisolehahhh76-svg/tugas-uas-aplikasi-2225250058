# Penerapan RMT & Pengelolaan Cognitive Load

Dokumen ini menjelaskan bagaimana aplikasi HitungRuntut menerapkan model **Rigorous Mathematical
Thinking (RMT)** dan **pengelolaan Cognitive Load** untuk meningkatkan **Mathematical Literacy**,
serta bagaimana keduanya diturunkan dari **hasil wawancara** siswa S01
([ANALISIS_KEBUTUHAN.md](ANALISIS_KEBUTUHAN.md)).

```
Wawancara (IL/EL/GL/DS) ──► Kebutuhan (FR) ──► RMT (3 fase) + Cognitive Load ──► Fitur & Pembimbing AI
Uji coba instrumen (Tahap 1) ─────────────────────────────────────────────┘ (penyesuaian berikutnya)
```

Rujukan RMT: Kinard, J. T., & Kozulin, A. (2008). *Rigorous Mathematical Thinking: Conceptual
Formation in the Mathematics Classroom*. Cambridge University Press.

> Nama, tujuan, dan pertanyaan mediasi tiap fase disimpan di
> [backend/data/rmt.json](../backend/data/rmt.json). Untuk menyesuaikan dengan ringkasan RMT dari
> dosen, cukup ubah file itu lalu jalankan `pytest`. Tidak perlu mengubah kode.

---

## 1. Model RMT dalam aplikasi

Dalam RMT, guru berperan sebagai **mediator** yang membantu siswa membangun fungsi kognitif dan
konsep memakai **alat psikologis** (simbol, aturan, diagram). Di aplikasi ini, peran mediator dijalankan
oleh alur aktivitas dan oleh **Pembimbing AI "Kak Runtut"**.

Nama fase mengikuti istilah asli Kinard & Kozulin: *Cognitive Development* (Pengembangan Kognitif), *Content-as-Process Development* (Pengembangan Konten sebagai Proses), dan *Cognitive Conceptual Practice* (Praktik Kognitif-Konseptual).

| Fase RMT | Tujuan | Fungsi kognitif | Aktivitas di aplikasi | Peran Pembimbing AI |
|---|---|---|---|---|
| **1. Pengembangan Kognitif** (Memahami) | Mengamati dengan teliti, memberi label pada informasi, mencari informasi secara sistematis, menentukan yang ditanyakan | pengamatan teliti, pelabelan, pencarian sistematis, menentukan tujuan | Kartu Aturan, Pemanasan × ÷, Misi tahap *pilih info* & *apa yang ditanyakan* | Membuka dengan: *"Informasi apa saja yang kamu temukan, dan apa yang ditanyakan?"* |
| **2. Pengembangan Konten sebagai Proses** (Merencanakan) | Membandingkan, menghubungkan, merencanakan: memilih operasi & urutannya, menyusun kalimat matematika | membandingkan, menghubungkan, merencanakan, memilih strategi | Tonton contoh, Pilih langkah pertama, Lengkapi contoh, memilih operasi di setiap langkah, Misi tahap *susun model* & *temukan kesalahan* | *"Bagian mana yang dikerjakan lebih dulu, dan apa alasannya?"* |
| **3. Praktik Kognitif-Konseptual** (Menerapkan & memeriksa) | Menerapkan rencana langkah demi langkah, memeriksa kewajaran, menjelaskan alasan, memakai cara yang sama di soal lain | mengerjakan bertahap, memeriksa ulang, menjelaskan, transfer | Kerjakan sendiri, menghitung hasil tiap langkah, Cek ulang, Soal sejenis, Misi tahap *hitung/isian/keputusan/alasan* | *"Ceritakan langkah yang sedang kamu kerjakan atau bagian yang membuatmu ragu."* |

Fase tampil sebagai label kecil (mis. **"Fase 2 RMT · Pengembangan Konten sebagai Proses"**) di setiap aktivitas dan
di kepala panel Pembimbing AI. Fase dipilih otomatis oleh server dari aktivitas siswa
([backend/pedagogi.py](../backend/pedagogi.py) `fase_untuk`).

**Prinsip mediasi** yang diberikan ke AI: intensionalitas & timbal balik (jelaskan tujuan, ajak
berpikir), makna (alasan aturan / kejadian sehari-hari), transendensi (hubungkan ke soal lain), rasa
mampu (pujian spesifik), dan pengaturan diri (berhenti, rencanakan, periksa).

### Misi literasi: tahap rubrik ↔ fase RMT ↔ proses literasi

| Tahap misi (contoh Misi 2 "Bazar") | Tipe | Fase RMT | Proses literasi |
|---|---|---|---|
| 1. Apa yang diketahui? | pilih info | 1 | Formulate: mengenali informasi relevan |
| 2. Apa yang ditanyakan? | pilih tanya | 1 | Formulate: menentukan tujuan |
| 3. Buat model matematika | susun model | 2 | Formulate: menerjemahkan situasi ke model |
| 4–5. Hitung | hitung langkah | 3 | Employ: memakai prosedur |
| 6. Keuntungan / kesimpulan | isian / keputusan / alasan | 3 | Interpret & evaluate |

---

## 2. Pengelolaan Cognitive Load

| Jenis beban | Temuan wawancara | Pengelolaan di aktivitas | Pengelolaan oleh Pembimbing AI |
|---|---|---|---|
| **Intrinsik** (kerumitan materi) | IL01 lupa × sebelum +, IL02 melewatkan kurung, IL03 bingung × dan ÷, IL04 kehilangan urutan, IL05 salah fakta × ÷ | Satu langkah per layar; latihan bertahap dasar → sedang → lanjutan; pemanasan fakta × ÷ | Satu langkah per balasan; **tingkat bantuan** disesuaikan dengan kesulitan (lihat §3); jenis kesalahan dikenali dan dipetakan ke IL01–IL05 |
| **Ekstrinsik** (cara penyajian) | EL01 soal satu baris padat, EL02 penjelasan terlalu cepat, EL03 hiasan mengganggu | Ekspresi berjarak & dipecah per suku; sorotan bagian aktif; bingkai kurung; tanpa timer; tombol ulangi; tampilan minim hiasan | Maks. 4 kalimat pendek, bahasa sederhana, menyebut langsung bagian soal (tidak membuat siswa mencari), tanpa format berlebihan; tombol pertanyaan cepat |
| **Germane** (membangun skema) | GL01 contoh konkret, GL02 cek ulang, GL03 petunjuk sedikit-sedikit, GL04 tahu bagian yang salah, GL05 soal sejenis | Contoh bertahap → lengkapi → mandiri; petunjuk 3 tingkat; umpan balik per langkah; cek ulang; soal sejenis | Setiap balasan diakhiri satu pertanyaan/tugas; mengajak menjelaskan alasan sendiri, memeriksa ulang, dan memakai cara yang sama di soal lain |

### Mengukur beban yang dirasakan siswa
- **Laporan beban kognitif** setelah setiap soal & misi: 😀 Ringan / 😐 Sedang / 😵 Berat
  (skala 3 tingkat, adaptasi skala Paas). Pilihan *Berat* langsung menawarkan Pembimbing AI dengan
  bantuan tertinggi.
- **Perasaan saat bertanya** di chat: *masih bingung / agak paham / sudah paham* → mengatur tingkat
  bantuan. *Sudah paham* → AI memberi tantangan transfer / meminta penjelasan (beban germane).
- Semua tercatat di log dan tampil di **panel peneliti** (rata-rata beban kognitif & jumlah
  pertanyaan ke Pembimbing AI per siswa), dapat diekspor CSV.

---

## 3. Bantuan bertingkat sesuai kesulitan (tanpa memberi jawaban)

| Tingkat | Diberikan bila | Yang dilakukan Pembimbing AI |
|---|---|---|
| 1. Orientasi | belum ada tanda kesulitan | Satu pertanyaan pancingan agar siswa menemukan sendiri langkahnya |
| 2. Fokus | salah 1–2 kali, ≥ 2 petunjuk dibuka, atau siswa merasa "agak paham" | Menunjuk bagian soal/aturan yang perlu diperhatikan, lalu minta siswa mencoba lagi |
| 3. Contoh mirip | salah ≥ 3 kali, semua petunjuk dibuka, atau siswa merasa "masih bingung" | Mengerjakan bersama **contoh mirip dengan angka berbeda** (dibuat & dihitung engine Python), lalu siswa memakai cara yang sama pada soalnya |

Tidak ada tingkat "beri jawaban". Server **menyensor** hasil hitungan soal siswa (menjadi "…") dan
tidak pernah mengirim kunci jawaban misi ke AI.

### Jenis kesalahan → temuan wawancara → fokus mediasi

| Diagnosis engine | Kode | Kesulitan | Fokus mediasi AI |
|---|---|---|---|
| TAMBAH_SEBELUM_KALI | IL01 | mengerjakan + − sebelum × ÷ | arahkan ke tanda × ÷ yang masih ada |
| ABAIKAN_KURUNG | IL02 | melewatkan isi kurung | ajak menandai isi kurung dulu |
| KALI_SEBELUM_BAGI | IL03 | mengira × selalu sebelum ÷ | × dan ÷ setara, dari kiri |
| TIDAK_DARI_KIRI | IL03 | operasi setara tidak dari kiri | baca dari kiri |
| LEWAT_LANGKAH | IL04 | melompati langkah | tulis satu langkah dulu |
| SALAH_FAKTA | IL05 | salah fakta × ÷ | urutan benar, hitung ulang pelan-pelan |
| PERLU_KURUNG (misi) | IL02 | model tanpa kurung yang diperlukan | bagian cerita mana yang dihitung dulu |
| ANGKA_TIDAK_SESUAI (misi) | EL01 | informasi kurang/berlebih | memilah informasi penting |

---

## 4. Integrasi API DeepSeek

- Pembimbing AI memakai **DeepSeek** (`deepseek-chat`, endpoint Chat Completions) sebagai penyedia utama.
  Jika DeepSeek gagal (mis. saldo habis), aplikasi otomatis memakai **Gemini** sebagai cadangan.
- **Keamanan key:** `DEEPSEEK_API_KEY` hanya dibaca **backend** dari environment, yaitu file `.env`
  di laptop (diabaikan git) atau *Environment Variables* di Vercel. Key **tidak pernah** dikirim ke
  browser dan **tidak ada** di GitHub. Tes otomatis memastikan key tidak muncul di respons.
- Alur satu pertanyaan:
  1. Browser mengirim pertanyaan + konteks aktivitas (tanpa data pribadi).
  2. Server menentukan **fase RMT** & **tingkat bantuan**, mengambil fakta langkah benar dari engine Python.
  3. Server menyusun instruksi mediator, lalu memanggil DeepSeek.
  4. Server menyensor hasil hitungan, lalu mengirim jawaban ke siswa.
- Kode: [backend/api/ai.py](../backend/api/ai.py) (penyedia & endpoint),
  [backend/pedagogi.py](../backend/pedagogi.py) (RMT & cognitive load).

---

## 5. Tindak lanjut setelah uji coba instrumen (Tahap 1)

Hasil pekerjaan siswa S01 pada instrumen Mathematical Literacy dipakai untuk menyesuaikan aplikasi:
1. Kesalahan baru yang muncul → tambahkan ke `kesulitan` di `rmt.json` (beserta fokus mediasinya).
2. Tahap soal yang paling berat → tambahkan contoh/petunjuk pada tahap itu di `misi_literasi.json`.
3. Bentuk bantuan yang paling dibutuhkan → sesuaikan `tingkat_bantuan` dan `pembuka` tiap fase.
