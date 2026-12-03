// Pembimbing AI "Kak Runtut": mediator Rigorous Mathematical Thinking (RMT) yang mengelola beban kognitif.
// - Dibuka dari soal/misi → konteks (aktivitas, jumlah salah, jenis kesalahan, petunjuk yang dibuka) dikirim
//   setiap bertanya; server memilih fase RMT & tingkat bantuan (Orientasi → Fokus → Contoh mirip).
// - Siswa bisa menyatakan perasaannya (masih bingung / agak paham / sudah paham) → mengatur bantuan.
// - Jawaban tidak pernah diberikan (DS01): server menyensor hasil hitungan.
// - Panel melayang di atas layar sehingga soal yang sedang dikerjakan tidak hilang.
import { catat, post } from '../api.js';
import { state } from '../state.js';
import { CHAT } from '../teks.js';
import { h } from './dom.js';

const MAKS_RIWAYAT = 10;

let panel = null;
let daftar = null;
let input = null;
let tombolKirim = null;
let wadahSaran = null;
let subjudul = null;
let pembuka = null;
let sudahSapa = false;
let sibuk = false;
let ambilKonteks = null; // fungsi → konteks soal terkini (dibaca setiap kali bertanya)
let labelKonteks = '';
let beban = 0; // perasaan siswa: 1 sudah paham, 2 agak paham, 3 masih bingung
const riwayat = []; // {peran: 'siswa'|'pembimbing', teks} — yang dikirim ke server

const gulirBawah = () => requestAnimationFrame(() => { daftar.scrollTop = daftar.scrollHeight; });

function gelembung(jenis, teks, meta = null) {
  return h('div', { class: `chat-pesan chat-${jenis}` }, teks, meta ? h('span', { class: 'chat-meta' }, meta) : null);
}

function labelDari(k) {
  if (!k) return '';
  if (k.jenis === 'langkah') return `soal ${k.ekspresi}`;
  if (k.jenis === 'misi') return CHAT.labelMisi(k.judul, k.tahap);
  return '';
}

function buatPanel() {
  daftar = h('div', { class: 'chat-daftar', 'aria-live': 'polite' });
  input = h('textarea', {
    class: 'chat-input', rows: '1', maxlength: '400', placeholder: CHAT.placeholder, 'aria-label': CHAT.placeholder,
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); kirim(input.value); }
  });
  tombolKirim = h('button', { type: 'button', class: 'btn btn-utama', onclick: () => kirim(input.value) }, CHAT.kirim);
  wadahSaran = h('div', { class: 'chat-saran', role: 'group', 'aria-label': 'Contoh pertanyaan' });
  subjudul = h('small', { class: 'keterangan' }, CHAT.subjudul);
  panel = h('div', { class: 'chat-panel', role: 'dialog', 'aria-modal': 'true', 'aria-label': CHAT.judul, hidden: true },
    h('div', { class: 'chat-kepala' },
      h('div', {}, h('strong', {}, '💬 ' + CHAT.judul), subjudul),
      h('button', { type: 'button', class: 'btn btn-kecil', onclick: tutupChat }, CHAT.tutup)),
    daftar,
    wadahSaran,
    h('div', { class: 'chat-bawah' }, input, tombolKirim),
    h('p', { class: 'chat-catatan' }, CHAT.catatan));
  panel.addEventListener('keydown', (e) => { if (e.key === 'Escape') tutupChat(); });
  document.body.append(panel);
}

function tampilSaran(k) {
  const perasaan = CHAT.perasaan.map(([nilai, teks]) => h('button', {
    type: 'button', class: 'chat-chip chat-chip-perasaan',
    onclick: () => {
      beban = nilai;
      catat({ item: 'chat', jenis: 'beban_chat', isi: String(nilai) });
      kirim(teks);
    },
  }, teks));
  const saran = !k ? CHAT.saranUmum : k.jenis === 'misi' ? CHAT.saranMisi : CHAT.saranLangkah;
  wadahSaran.replaceChildren(...perasaan,
    ...saran.map((s) => h('button', { type: 'button', class: 'chat-chip', onclick: () => kirim(s) }, s)));
}

/** Konteks yang dikirim ke server: aktivitas + tanda kesulitan + perasaan siswa. */
function konteksKirim() {
  const k = ambilKonteks?.() || {};
  const hasil = { beban };
  if (k.jenis === 'langkah') {
    Object.assign(hasil, {
      jenis: 'langkah', ekspresi: k.ekspresi, langkah: k.langkah, salah: k.salah, diagnosis: k.diagnosis, petunjuk: k.petunjuk,
    });
  } else if (k.jenis === 'misi') {
    Object.assign(hasil, {
      jenis: 'misi', misi_id: k.misi_id, tahap: k.tahap, bagian: k.bagian, salah: k.salah, diagnosis: k.diagnosis, petunjuk: k.petunjuk,
    });
  }
  return hasil;
}

/** Buka panel. `ambil` = fungsi yang mengembalikan konteks soal terkini (atau null untuk pertanyaan umum). */
export async function bukaChat(ambil = null) {
  if (!panel) buatPanel();
  pembuka = document.activeElement;
  ambilKonteks = typeof ambil === 'function' ? ambil : null;
  const k = ambilKonteks?.() || null;
  if (k?.beban) beban = k.beban;
  const label = labelDari(k);
  const kontekBaru = label !== labelKonteks;
  if (!sudahSapa) {
    daftar.append(gelembung('pembimbing', k ? CHAT.sapaKonteks(label) : CHAT.sapa));
    sudahSapa = true;
  } else if (label && kontekBaru) {
    daftar.append(gelembung('info', `📌 ${CHAT.membahas} ${label}`));
  }
  labelKonteks = label;
  tampilSaran(k);
  panel.hidden = false;
  document.body.classList.add('chat-terbuka');
  gulirBawah();
  requestAnimationFrame(() => input.focus());
  catat({ item: 'chat', jenis: 'chat_buka', isi: label || 'umum' });

  if (!k) { subjudul.textContent = CHAT.subjudul; return; }
  // Fase RMT & pertanyaan pembuka mediasi dari server (tanpa memanggil AI)
  try {
    const f = await post('/ai/fase', { konteks: konteksKirim() });
    subjudul.textContent = f.fase ? CHAT.subFase(f.fase) : CHAT.subjudul;
    if (f.pembuka && kontekBaru) {
      riwayat.push({ peran: 'pembimbing', teks: f.pembuka });
      daftar.append(gelembung('pembimbing', f.pembuka, CHAT.metaFase(f.fase)));
      gulirBawah();
    }
  } catch { /* tanpa pembuka pun chat tetap bisa dipakai */ }
}

export function tutupChat() {
  if (!panel || panel.hidden) return;
  panel.hidden = true;
  document.body.classList.remove('chat-terbuka');
  pembuka?.focus?.();
}

/** Hapus percakapan (dipanggil saat keluar — HP bisa dipakai bergantian oleh siswa lain). */
export function resetChat() {
  tutupChat();
  riwayat.length = 0;
  sudahSapa = false;
  ambilKonteks = null;
  labelKonteks = '';
  beban = 0;
  daftar?.replaceChildren();
  if (input) input.value = '';
  if (subjudul) subjudul.textContent = CHAT.subjudul;
}

async function kirim(teks) {
  teks = (teks || '').trim();
  if (!teks || sibuk) return;
  sibuk = true;
  tombolKirim.disabled = true;
  input.value = '';
  riwayat.push({ peran: 'siswa', teks });
  daftar.append(gelembung('siswa', teks));
  const mengetik = gelembung('mengetik', CHAT.mengetik);
  daftar.append(mengetik);
  gulirBawah();
  catat({ item: 'chat', jenis: 'chat_tanya', isi: teks.slice(0, 200) });
  try {
    const d = await post('/ai/chat', { pesan: riwayat.slice(-MAKS_RIWAYAT), konteks: konteksKirim() });
    riwayat.push({ peran: 'pembimbing', teks: d.teks });
    mengetik.replaceWith(gelembung('pembimbing', d.teks, CHAT.meta(d.fase, d.tingkat)));
    if (d.fase) subjudul.textContent = CHAT.subFase(d.fase);
    catat({ item: 'chat', jenis: 'chat_bantuan', isi: `fase=${d.fase?.no ?? '-'};tingkat=${d.tingkat?.no ?? '-'}` });
  } catch (e) {
    riwayat.pop(); // pertanyaan yang gagal tidak ikut riwayat
    mengetik.replaceWith(gelembung('galat', e.message));
    input.value = teks; // kembalikan agar bisa dikirim ulang
  }
  sibuk = false;
  tombolKirim.disabled = false;
  gulirBawah();
  input.focus();
}

/** Tombol pembuka chat (hanya bila Pembimbing AI aktif di server). `ambil` dipanggil saat membuka & bertanya. */
export function tombolChat(ambil = () => null, { label = CHAT.tombol, kelas = 'btn btn-kecil' } = {}) {
  if (!state.aiAktif) return null;
  return h('button', { type: 'button', class: kelas, onclick: () => bukaChat(ambil) }, label);
}
