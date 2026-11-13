// Mode GitHub Pages: menjalankan backend Python (Flask + mesin hitung) di dalam browser
// memakai Pyodide. Kode Python yang dipakai SAMA dengan di server — tidak ada logika
// matematika yang ditulis ulang di JavaScript.
//
// Database SQLite disimpan di IndexedDB browser, jadi progres & log tersimpan per perangkat.

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.27.2/full/';
const PAKET_PIP = [
  'flask==3.1.0', 'werkzeug==3.1.3', 'jinja2==3.1.5',
  'itsdangerous==2.2.0', 'click==8.1.8', 'blinker==1.9.0',
];

let siap = null;
let tangani = null;
let py = null;

function muatSkrip(src) {
  return new Promise((ok, gagal) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = ok;
    s.onerror = () => gagal(new Error('Gagal mengunduh mesin Python. Periksa koneksi internet.'));
    document.head.append(s);
  });
}

const sinkron = (dariPenyimpanan) => new Promise((ok) => py.FS.syncfs(dariPenyimpanan, () => ok()));

// Penyimpanan ke IndexedDB dijalankan berurutan (tidak boleh tumpang tindih).
let antreanSimpan = Promise.resolve();
const simpanDB = () => (antreanSimpan = antreanSimpan.then(() => sinkron(false)));

/** Siapkan Python sekali saja. `onStatus` menerima teks kemajuan untuk ditampilkan. */
export function muatPython(onStatus) {
  if (siap) return siap;
  siap = (async () => {
    onStatus?.('Mengunduh mesin Python… (hanya lama saat pertama kali)');
    await muatSkrip(PYODIDE + 'pyodide.js');
    py = await window.loadPyodide({ indexURL: PYODIDE });

    onStatus?.('Memasang paket Python…');
    await py.loadPackage(['micropip', 'sqlite3', 'markupsafe']);
    await py.pyimport('micropip').install(PAKET_PIP);

    onStatus?.('Menyiapkan bank soal…');
    const daftar = await (await fetch('py/daftar.json')).json();
    const isi = await Promise.all(daftar.map(async (f) => [f, await (await fetch('py/backend/' + f)).text()]));
    for (const [f, teks] of isi) {
      const tujuan = '/home/pyodide/backend/' + f;
      py.FS.mkdirTree(tujuan.slice(0, tujuan.lastIndexOf('/')));
      py.FS.writeFile(tujuan, teks);
    }

    py.FS.mkdirTree('/data');
    py.FS.mount(py.FS.filesystems.IDBFS, {}, '/data');
    await sinkron(true);

    py.runPython(`
import os, sys
sys.path.insert(0, '/home/pyodide')
os.environ['HR_DATABASE'] = '/data/hitungruntut.sqlite'
from backend.app import create_app
_klien = create_app().test_client()

def tangani(metode, jalur, isi):
    r = _klien.open(jalur, method=metode, data=isi or None,
                    content_type='application/json' if isi else None)
    return [r.status_code, r.get_data(as_text=True)]
`);
    tangani = py.globals.get('tangani');
    onStatus?.('Siap!');
  })();
  siap.catch(() => { siap = null; }); // boleh dicoba lagi bila gagal
  return siap;
}

/** Kirim permintaan ke Flask yang berjalan di browser. Mengembalikan {status, teks}. */
export async function mintaLokal(metode, jalur, body) {
  await muatPython();
  const hasil = tangani(metode, jalur, body ? JSON.stringify(body) : '');
  const [status, teks] = hasil.toJs();
  hasil.destroy();
  if (metode !== 'GET') await simpanDB(); // simpan database ke IndexedDB
  return { status, teks };
}
