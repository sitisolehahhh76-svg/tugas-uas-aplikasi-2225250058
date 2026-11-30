// Semua teks UI tetap di satu tempat agar mudah direvisi.

export const ALASAN_LABEL = {
  kurung: 'isi kurung dulu',
  'kali-bagi': '× ÷ dari kiri',
  'tambah-kurang': '+ − dari kiri',
};

export const ALASAN_PILIH = {
  kurung: 'Isi tanda kurung selalu dikerjakan paling dulu.',
  'kali-bagi': '× dan ÷ didahulukan dari + dan −, dan yang paling kiri dikerjakan dulu.',
  'tambah-kurang': 'Tinggal + dan −, jadi dikerjakan dari kiri ke kanan.',
};

export const MODE_LABEL = {
  contoh: 'Tonton contoh',
  pilih: 'Pilih langkah pertama',
  lengkapi: 'Lengkapi contoh',
  mandiri: 'Kerjakan sendiri',
};

export const ZONA = [
  { id: 'pemanasan', nama: 'Pemanasan × dan ÷', sub: 'Opsional · 8 soal fakta dasar', href: '#/pemanasan' },
  { id: 'aturan', nama: 'Kartu Aturan', sub: 'Urutan operasi dan alasannya', href: '#/aturan' },
  { id: 'dasar', nama: 'Latihan Dasar', sub: 'Dua operasi', href: '#/level/dasar' },
  { id: 'sedang', nama: 'Latihan Sedang', sub: 'Tiga operasi, ada kurung', href: '#/level/sedang' },
  { id: 'lanjutan', nama: 'Latihan Lanjutan', sub: 'Empat operasi & bilangan ribuan', href: '#/level/lanjutan' },
  { id: 'misi', nama: 'Misi Literasi', sub: '4 masalah sehari-hari', href: '#/misi' },
];

export const AI = {
  tombol: '🤖 Jelaskan dengan cara lain',
  memuat: 'Sedang menyiapkan penjelasan…',
  judul: 'Penjelasan AI',
  catatan: 'Dibuat oleh AI (Gemini) dan bisa keliru. Aturan di aplikasi ini tetap yang utama.',
};

export const TENTANG = {
  judul: 'Tentang Aplikasi',
  ringkas: 'HitungRuntut — game belajar operasi hitung bilangan campuran untuk SMP kelas VIII.',
  judulKey: '🔑 API Key',
  keyAplikasi: 'API key aplikasi (HR_API_KEY)',
  keyAplikasiAktif: (akhir) => `Kunci ${akhir} · dikirim otomatis oleh aplikasi di setiap permintaan (header X-API-Key)`,
  keyGemini: 'API key Gemini AI (GEMINI_API_KEY)',
  keyGeminiAktif: (akhir, model) => `Kunci ${akhir} · model ${model} · dipakai tombol 🤖 Jelaskan dengan cara lain`,
  belumDiisi: (nama) => `${nama} belum diisi di server`,
  statisTidakPerlu: 'Tidak diperlukan: versi ini menjalankan Python langsung di browser',
  aktif: '✓ Aktif',
  mati: '✕ Belum aktif',
  catatanKeamanan: 'Demi keamanan, isi lengkap API key disimpan di server (Vercel → Settings → Environment Variables). '
    + 'Di sini hanya ditampilkan 4 karakter terakhir sebagai bukti.',
  judulTeknologi: '⚙️ Teknologi',
  teknologi: [
    'Backend: Python (Flask) — mesin urutan operasi, pemeriksa langkah, penskoran rubrik',
    'Frontend: JavaScript (tanpa framework) — ringan untuk HP',
    'AI: Google Gemini (gratis, Google AI Studio)',
    'Penyimpanan: SQLite + cadangan progres di HP siswa',
  ],
  tautan: 'ℹ️ Tentang aplikasi & API key',
};

export const PESAN_KUNCI = 'Selesaikan bagian sebelumnya dulu untuk membuka ini.';

export const LENCANA_IKON = {
  'penjaga-kurung': '( )',
  'kiri-ke-kanan': '→',
  'pemeriksa-teliti': '✓✓',
  mandiri: '★',
};
