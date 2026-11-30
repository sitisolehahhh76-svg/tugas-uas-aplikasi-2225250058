// Pembimbing AI "Kak Runtut": siswa bertanya bebas saat kesulitan (GL03, GL04).
// Membimbing dengan petunjuk & pertanyaan pancingan — tidak memberi jawaban (DS01);
// server menyensor hasil hitungan. Panel melayang di atas layar sehingga soal yang sedang
// dikerjakan tidak hilang. Konteks soal (bila dibuka dari soal) dikirim otomatis ke server.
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
let pembuka = null;
let sudahSapa = false;
let sibuk = false;
let konteks = null;
let labelKonteks = '';
const riwayat = []; // {peran: 'siswa'|'pembimbing', teks} — yang dikirim ke server

const gelembung = (jenis, teks) => h('div', { class: `chat-pesan chat-${jenis}` }, teks);
const gulirBawah = () => requestAnimationFrame(() => { daftar.scrollTop = daftar.scrollHeight; });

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
  panel = h('div', { class: 'chat-panel', role: 'dialog', 'aria-modal': 'true', 'aria-label': CHAT.judul, hidden: true },
    h('div', { class: 'chat-kepala' },
      h('div', {}, h('strong', {}, '💬 ' + CHAT.judul), h('small', { class: 'keterangan' }, CHAT.subjudul)),
      h('button', { type: 'button', class: 'btn btn-kecil', onclick: tutupChat }, CHAT.tutup)),
    daftar,
    wadahSaran,
    h('div', { class: 'chat-bawah' }, input, tombolKirim),
    h('p', { class: 'chat-catatan' }, CHAT.catatan));
  panel.addEventListener('keydown', (e) => { if (e.key === 'Escape') tutupChat(); });
  document.body.append(panel);
}

function tampilSaran(k) {
  const saran = !k ? CHAT.saranUmum : k.jenis === 'misi' ? CHAT.saranMisi : CHAT.saranLangkah;
  wadahSaran.replaceChildren(...saran.map((s) => h('button', { type: 'button', class: 'chat-chip', onclick: () => kirim(s) }, s)));
}

/** Buka panel. `k` = konteks soal: {jenis:'langkah', ekspresi} | {jenis:'misi', misi_id, tahap, bagian, judul} | null. */
export function bukaChat(k = null) {
  if (!panel) buatPanel();
  pembuka = document.activeElement;
  const label = labelDari(k);
  if (!sudahSapa) {
    daftar.append(gelembung('pembimbing', k ? CHAT.sapaKonteks(label) : CHAT.sapa));
    sudahSapa = true;
  } else if (label && label !== labelKonteks) {
    daftar.append(gelembung('info', `📌 ${CHAT.membahas} ${label}`));
  }
  konteks = k;
  labelKonteks = label;
  tampilSaran(k);
  panel.hidden = false;
  document.body.classList.add('chat-terbuka');
  gulirBawah();
  requestAnimationFrame(() => input.focus());
  catat({ item: 'chat', jenis: 'chat_buka', isi: label || 'umum' });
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
  konteks = null;
  labelKonteks = '';
  daftar?.replaceChildren();
  if (input) input.value = '';
}

function konteksKirim() {
  if (!konteks) return null;
  if (konteks.jenis === 'langkah') return { jenis: 'langkah', ekspresi: konteks.ekspresi };
  return { jenis: 'misi', misi_id: konteks.misi_id, tahap: konteks.tahap, bagian: konteks.bagian };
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
    mengetik.replaceWith(gelembung('pembimbing', d.teks));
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

/** Tombol pembuka chat (hanya bila Pembimbing AI aktif di server). `ambilKonteks` dipanggil saat diklik. */
export function tombolChat(ambilKonteks = () => null, { label = CHAT.tombol, kelas = 'btn btn-kecil' } = {}) {
  if (!state.aiAktif) return null;
  return h('button', { type: 'button', class: kelas, onclick: () => bukaChat(ambilKonteks()) }, label);
}
