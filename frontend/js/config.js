// Mode jalan aplikasi.
//   STATIS false → ada server Flask (laptop, PythonAnywhere, Vercel)
//   STATIS true  → situs statis (GitHub Pages / Netlify): backend Python berjalan di browser (Pyodide)
// Saat ada server Flask, file ini DIBUAT oleh server (/js/config.js) beserta API_KEY dari
// environment variable HR_API_KEY. Salinan ini hanya cadangan; deploy/build_pages.py menimpanya.
export const STATIS = false;
export const API_KEY = '';
