// Status sesi siswa dan aturan membuka zona.

export const state = {
  kode: null,
  progres: {},
  bukaSemua: false,
  lencana: [],
  latihan: null, // daftar level dari /api/latihan
  aiAktif: false, // Pembimbing AI & "Jelaskan dengan cara lain" tampil bila server punya key DeepSeek/Gemini
  rmt: null, // model Rigorous Mathematical Thinking dari /api/rmt (label fase di layar)
};

const KUNCI_KODE = 'hr_kode';

export function kodeTersimpan() {
  try { return localStorage.getItem(KUNCI_KODE); } catch { return null; }
}
export function simpanKode(kode) {
  try {
    if (kode) localStorage.setItem(KUNCI_KODE, kode);
    else localStorage.removeItem(KUNCI_KODE);
  } catch { /* abaikan */ }
}

// ---------- cadangan progres di browser ----------
// Hosting serverless (Vercel) tidak menyimpan database permanen, jadi progres
// juga disimpan di HP siswa dan dikirim ulang ke server saat masuk/menyimpan.
const kunciProgres = (kode) => 'hr_progres_' + kode;

const lebihBaik = (a, b) => !b || (a.bintang || 0) > (b.bintang || 0)
  || ((a.bintang || 0) === (b.bintang || 0) && (a.skor || 0) > (b.skor || 0));

/** Gabungkan dua peta progres; untuk tiap item ambil hasil terbaik. */
export function gabungProgres(a = {}, b = {}) {
  const hasil = { ...a };
  for (const [item, p] of Object.entries(b || {})) {
    if (p && lebihBaik(p, hasil[item])) hasil[item] = p;
  }
  return hasil;
}

export function muatProgresLokal(kode) {
  try { return JSON.parse(localStorage.getItem(kunciProgres(kode)) || '{}'); } catch { return {}; }
}

export function simpanProgresLokal() {
  if (!state.kode) return;
  const ringkas = {};
  for (const [item, p] of Object.entries(state.progres)) {
    ringkas[item] = { bintang: p.bintang, skor: p.skor ?? null, rincian: p.rincian ?? null };
  }
  try { localStorage.setItem(kunciProgres(state.kode), JSON.stringify(ringkas)); } catch { /* abaikan */ }
}

/** Catat satu hasil (yang terbaik dipertahankan) lalu simpan cadangan. */
export function catatProgres(item, p) {
  state.progres = gabungProgres(state.progres, { [item]: p });
  simpanProgresLokal();
}

export const selesai = (id) => !!state.progres[id];
export const level = (id) => state.latihan?.find((l) => l.id === id);
export const levelSelesai = (id) => !!level(id) && level(id).soal.every((s) => selesai(s.id));

export function zonaTerbuka(zona) {
  if (state.bukaSemua) return true;
  switch (zona) {
    case 'pemanasan':
    case 'aturan':
      return true;
    case 'dasar':
      return selesai('aturan');
    case 'sedang':
      return levelSelesai('dasar');
    case 'lanjutan':
      return levelSelesai('sedang');
    case 'misi':
      return levelSelesai('lanjutan');
    default:
      return false;
  }
}

/** Soal ke-i dalam level terbuka bila soal sebelumnya sudah selesai (urutan contoh → mandiri). */
export function soalTerbuka(levelId, i) {
  if (state.bukaSemua || i === 0) return zonaTerbuka(levelId);
  return zonaTerbuka(levelId) && selesai(level(levelId).soal[i - 1].id);
}

export function bintangLevel(id) {
  const lv = level(id);
  if (!lv) return [0, 0];
  return [lv.soal.reduce((n, s) => n + (state.progres[s.id]?.bintang || 0), 0), lv.soal.length * 3];
}
