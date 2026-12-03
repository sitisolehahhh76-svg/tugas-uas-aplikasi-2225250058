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

export const CHAT = {
  tombol: '💬 Tanya Pembimbing AI',
  ikonBilah: '💬',
  judul: 'Pembimbing AI',
  subjudul: 'Kak Runtut · membantu kalau kamu bingung',
  kartuJudul: 'Pembimbing AI',
  kartuSub: 'Bingung? Tanya Kak Runtut di sini',
  tutup: '✕ Tutup',
  kirim: 'Kirim',
  placeholder: 'Tulis pertanyaanmu…',
  mengetik: 'Kak Runtut sedang mengetik…',
  membahas: 'Sekarang membahas:',
  sapa: 'Halo! Aku Kak Runtut, Pembimbing AI-mu 👋\nCeritakan bagian mana yang membuatmu bingung. '
    + 'Aku akan membantu pelan-pelan, tapi jawabannya tetap kamu yang menemukan, ya!',
  sapaKonteks: (label) => `Halo! Aku Kak Runtut, Pembimbing AI-mu 👋\nKita bahas ${label}, ya. Bagian mana yang membuatmu bingung?`,
  catatan: 'Pembimbing AI bisa keliru. Jangan tulis nama lengkap atau data pribadi.',
  saranUmum: ['Kenapa × dikerjakan sebelum +?', 'Apa bedanya × dan ÷?', 'Kenapa isi kurung dulu?', 'Aku bingung mulai dari mana'],
  saranLangkah: ['Langkah pertamanya yang mana?', 'Kenapa bagian ini dulu?', 'Aku salah terus, bantu aku dong', 'Kasih contoh yang mirip'],
  saranMisi: ['Aku bingung maksud soalnya', 'Informasi apa yang penting?', 'Bagaimana membuat kalimat matematikanya?', 'Kasih petunjuk kecil dong'],
  labelMisi: (judul, tahap) => `misi "${judul}" tahap ${tahap}`,
  // perasaan siswa → tingkat bantuan (pengelolaan beban kognitif)
  perasaan: [[3, '😵 Aku masih bingung banget'], [2, '🤔 Aku agak paham'], [1, '😀 Aku sudah paham']],
  subFase: (f) => `Fase ${f.no} RMT · ${f.nama}`,
  metaFase: (f) => (f ? `Fase ${f.no} RMT · ${f.nama}` : null),
  meta: (f, t) => [f ? `Fase ${f.no} RMT · ${f.nama}` : null, t ? `Bantuan: ${t.nama}` : null].filter(Boolean).join(' · ') || null,
};

// Laporan beban kognitif siswa setelah soal/misi (skala sederhana 3 tingkat, adaptasi skala Paas)
export const BEBAN = {
  tanya: 'Bagaimana rasanya mengerjakan tadi?',
  pilihan: [[1, '😀 Ringan'], [2, '😐 Sedang'], [3, '😵 Berat']],
  saran: {
    1: 'Hebat! Coba soal sejenis untuk menantang dirimu, lalu jelaskan caranya dengan kata-katamu sendiri.',
    2: 'Bagus! Kalau ada langkah yang ragu, pakai tombol "Cek ulang dari awal".',
    3: 'Tidak apa-apa, itu tanda kamu sedang belajar. Coba tanya Pembimbing AI atau tonton contoh lagi pelan-pelan.',
  },
};

export const PESAN_KUNCI = 'Selesaikan bagian sebelumnya dulu untuk membuka ini.';

export const LENCANA_IKON = {
  'penjaga-kurung': '( )',
  'kiri-ke-kanan': '→',
  'pemeriksa-teliti': '✓✓',
  mandiri: '★',
};
