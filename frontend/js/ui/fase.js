// Label fase Rigorous Mathematical Thinking (RMT) di setiap aktivitas.
// Nama fase & pemetaan aktivitas → fase berasal dari server (backend/data/rmt.json, GET /api/rmt).
import { state } from '../state.js';
import { h } from './dom.js';

/** Nomor fase untuk suatu aktivitas, mis. faseDari('mode_latihan', 'mandiri') → 3. */
export function faseDari(peta, kunci) {
  return state.rmt?.pemetaan?.[peta]?.[kunci] ?? null;
}

/** Chip kecil "Fase 2 RMT · Pengembangan Konten sebagai Proses" (null bila data RMT belum ada). */
export function chipFase(no) {
  const f = state.rmt?.fase?.find((x) => x.no === no);
  if (!f) return null;
  return h('p', { class: 'chip-fase', title: `${f.nama_asli ? f.nama_asli + ' — ' : ''}${f.tujuan}` }, `Fase ${f.no} RMT · ${f.nama}`);
}
