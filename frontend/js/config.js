// Mode jalan aplikasi.
//   false → ada server Flask (laptop, PythonAnywhere, Vercel)
//   true  → situs statis GitHub Pages: backend Python dijalankan di browser (Pyodide)
// File ini ditimpa menjadi `true` oleh deploy/build_pages.py.
export const STATIS = false;
