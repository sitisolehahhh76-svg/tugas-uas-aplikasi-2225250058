// Laporan beban kognitif siswa setelah soal/misi (skala 3 tingkat, adaptasi skala Paas).
// Dicatat di log penelitian (jenis "beban_kognitif"); jawaban "berat" langsung menawarkan
// Pembimbing AI dengan bantuan tingkat tertinggi (mengurangi beban intrinsik).
import { catat } from '../api.js';
import { BEBAN } from '../teks.js';
import { tombolChat } from './chat.js';
import { h, kosongkan } from './dom.js';

/** @param {{item: string, ambilKonteks?: (() => object) | null}} p */
export function LaporBeban({ item, ambilKonteks = null }) {
  const saran = h('div', { 'aria-live': 'polite' });
  const tombol = BEBAN.pilihan.map(([nilai, label]) => h('button', {
    type: 'button', class: 'btn btn-kecil', 'aria-pressed': 'false', onclick: () => pilih(nilai),
  }, label));

  function pilih(nilai) {
    catat({ item, jenis: 'beban_kognitif', isi: String(nilai) });
    tombol.forEach((t, i) => {
      t.setAttribute('aria-pressed', String(BEBAN.pilihan[i][0] === nilai));
      t.disabled = true;
    });
    kosongkan(saran,
      h('p', { class: 'keterangan', style: 'margin:10px 0 0' }, BEBAN.saran[nilai]),
      nilai === 3 ? tombolChat(() => ({ ...(ambilKonteks?.() || {}), beban: 3 })) : null);
  }

  return h('div', { class: 'kartu lapor-beban' },
    h('p', { class: 'isian-label', style: 'margin-bottom:8px' }, BEBAN.tanya),
    h('div', { class: 'baris-beban', role: 'group', 'aria-label': BEBAN.tanya }, tombol),
    saran);
}
