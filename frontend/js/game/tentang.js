// Halaman "Tentang Aplikasi": teknologi yang dipakai & status API key.
// Isi key tidak pernah dikirim ke browser — server hanya memberi status aktif + 4 karakter terakhir.
import { get } from '../api.js';
import { STATIS } from '../config.js';
import { h } from '../ui/dom.js';
import { state } from '../state.js';
import { TENTANG } from '../teks.js';

function baris(label, aktif, detail) {
  return h('div', { class: 'baris-status' },
    h('span', { class: 'label-status' }, label),
    h('span', { class: aktif ? 'status-aktif' : 'status-mati' }, aktif ? TENTANG.aktif : TENTANG.mati),
    detail ? h('small', { class: 'keterangan' }, detail) : null);
}

export async function layarTentang() {
  const d = await get('/info');
  const app = d.api_key_aplikasi;
  const ai = d.gemini;
  return h('div', { class: 'layar' },
    h('h1', {}, TENTANG.judul),
    h('p', { class: 'keterangan' }, TENTANG.ringkas),
    h('section', { class: 'kartu' },
      h('h2', {}, TENTANG.judulKey),
      baris(TENTANG.keyAplikasi, app.aktif,
        app.aktif ? TENTANG.keyAplikasiAktif(app.akhir) : STATIS ? TENTANG.statisTidakPerlu : TENTANG.belumDiisi('HR_API_KEY')),
      baris(TENTANG.keyGemini, ai.aktif,
        ai.aktif ? TENTANG.keyGeminiAktif(ai.akhir, ai.model) : TENTANG.belumDiisi('GEMINI_API_KEY')),
      h('p', { class: 'keterangan', style: 'margin:12px 0 0' }, TENTANG.catatanKeamanan)),
    h('section', { class: 'kartu' },
      h('h2', {}, TENTANG.judulTeknologi),
      h('ul', { style: 'margin:0;padding-left:20px' }, TENTANG.teknologi.map((t) => h('li', {}, t)))),
    h('div', { class: 'aksi' },
      h('a', { class: 'btn btn-utama', href: state.kode ? '#/peta' : '#/masuk' }, state.kode ? 'Kembali ke peta' : 'Kembali ke halaman masuk')),
  );
}
