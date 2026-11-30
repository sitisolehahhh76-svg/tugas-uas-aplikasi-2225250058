// Pembungkus fetch + antrean log belajar (tetap tersimpan saat offline).
// Mode STATIS (GitHub Pages): permintaan diteruskan ke Flask yang berjalan di browser.
import { API_KEY, STATIS } from './config.js';
import { mintaLokal } from './python-lokal.js';
import { gabungProgres, simpanProgresLokal, state } from './state.js';

/** Permintaan mentah → {status, teks}. API key dikirim lewat header X-API-Key. */
export async function apiTeks(path, { method = 'GET', body } = {}) {
  if (STATIS) return mintaLokal(method, '/api' + path, body);
  const headers = {};
  if (body) headers['Content-Type'] = 'application/json';
  if (API_KEY) headers['X-API-Key'] = API_KEY;
  let r;
  try {
    r = await fetch('/api' + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Tidak terhubung ke server. Periksa internet atau Wi-Fi kamu.');
  }
  // 401 = API key ditolak. Biasanya karena tab lama masih memakai versi sebelum key dipasang:
  // muat ulang sekali agar mengambil config.js terbaru (dibatasi sekali per sesi agar tidak berulang).
  if (r.status === 401) {
    let sudah = false;
    try { sudah = sessionStorage.getItem('hr_muat_ulang_401') === '1'; sessionStorage.setItem('hr_muat_ulang_401', '1'); } catch { /* abaikan */ }
    if (!sudah) {
      location.reload();
      return new Promise(() => {}); // tunggu halaman dimuat ulang
    }
  }
  return { status: r.status, teks: await r.text() };
}

export async function api(path, opsi = {}) {
  const { teks } = await apiTeks(path, opsi);
  let j;
  try {
    j = JSON.parse(teks);
  } catch {
    throw new Error('Server sedang bermasalah. Coba lagi sebentar.');
  }
  if (!j.ok) throw new Error(j.pesan || 'Terjadi kesalahan.');
  return j.data;
}

export const get = (p) => api(p);
export const post = (p, body) => api(p, { method: 'POST', body });

/** Simpan hasil latihan/aturan/pemanasan; cadangan progres browser ikut dikirim. */
export async function kirimProgres(body) {
  const r = await post('/progres', { kode: state.kode, progres_lokal: state.progres, ...body });
  state.progres = gabungProgres(state.progres, r.progres);
  simpanProgresLokal();
  return r;
}

// ---------- log ----------
const KUNCI_LOG = 'hr_log_antre';
let pewaktu = null;

function bacaAntre() {
  try { return JSON.parse(localStorage.getItem(KUNCI_LOG) || '[]'); } catch { return []; }
}
function tulisAntre(a) {
  try { localStorage.setItem(KUNCI_LOG, JSON.stringify(a.slice(-2000))); } catch { /* penyimpanan penuh/diblokir */ }
}

/** Catat aktivitas: {item, langkah, jenis, isi, benar, diagnosis}. */
export function catat(entri) {
  const a = bacaAntre();
  a.push({ waktu: new Date().toISOString(), ...entri });
  tulisAntre(a);
  // throttle: kirim paling lambat 4 detik setelah entri pertama, walau siswa terus aktif
  if (!pewaktu) {
    pewaktu = setTimeout(() => { pewaktu = null; kirimLog(); }, 4000);
  }
}

export async function kirimLog() {
  const a = bacaAntre();
  if (!a.length || !state.kode || (!STATIS && !navigator.onLine)) return;
  try {
    await post('/log', { kode: state.kode, entri: a });
    // hapus hanya yang sudah terkirim (entri baru mungkin masuk saat menunggu)
    tulisAntre(bacaAntre().slice(a.length));
  } catch { /* coba lagi nanti */ }
}

window.addEventListener('online', kirimLog);
window.addEventListener('pagehide', () => {
  const a = bacaAntre();
  if (STATIS || !a.length || !state.kode) return; // mode statis: antrean dikirim saat dibuka lagi
  // sendBeacon tidak bisa memasang header, jadi API key dikirim lewat ?api_key=
  const url = '/api/log' + (API_KEY ? '?api_key=' + encodeURIComponent(API_KEY) : '');
  const ok = navigator.sendBeacon?.(url,new Blob([JSON.stringify({ kode: state.kode, entri: a })], { type: 'application/json' }));
  if (ok) tulisAntre([]);
});
