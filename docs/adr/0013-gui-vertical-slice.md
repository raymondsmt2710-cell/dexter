# ADR-0013: GUI vertical slice dengan FastAPI + React/Three.js

- **Status**: Accepted
- **Tanggal**: 2026-12-03
- **Konteks**: Fase 4A sudah memberi solver rangka 3D elastis yang tervalidasi,
  tetapi belum ada antarmuka selain CLI. Pengguna memilih jalur GUI
  FastAPI + React/Three.js dan memberi kebebasan penuh untuk memilih bentuk
  implementasi pertama.
- **Keputusan**:
  1. Membuat **vertical slice** Fase 5–6: satu perjalanan ujung-ke-ujung
     (model contoh → analisis → viewer 3D → ringkasan), bukan seluruh backend
     produksi.
  2. Backend memakai **FastAPI** dan **Uvicorn**; endpoint `/api/health`,
     `/api/demo`, dan `/api/analyze`.
  3. Frontend memakai **Vite + React + TypeScript** dan **Three.js langsung**
     (tanpa react-three-fiber) agar dependensi sedikit dan kontrol render jelas.
  4. FastAPI menyajikan `web/dist` bila sudah dibangun, sehingga satu perintah
     memberi UI dan API di satu port.
  5. Database, antrian kerja, autentikasi, WebSocket progres, impor IFC, editor
     node/element bebas, dan prediksi AI **ditunda**.
  6. OpenSeesPy tetap opsional: API harus start tanpa solver dan mengembalikan
     HTTP 503 dengan pesan instalasi.
- **Alternatif yang ditolak**:
  - **Full Fase 5+6 sekaligus** (DB, queue, auth, editor penuh): terlalu besar
    untuk slice pertama dan menunda umpan balik visual.
  - **Streamlit**: cepat, tetapi bukan arsitektur roadmap dan menyulitkan
    viewer 3D serta pengembangan frontend jangka panjang.
  - **HTML + Three.js statis tanpa backend**: tidak memakai solver Python dan
    tidak menjadi fondasi API.
  - **react-three-fiber**: nyaman, tetapi menambah lapisan dependensi yang belum
    diperlukan untuk viewer garis sederhana.
- **Konsekuensi**:
  - Positif: jalur nyata yang bisa dijalankan, diuji, dan dikembangkan; fisika
    tetap di modul yang sudah tervalidasi; frontend hanya bicara JSON.
  - Negatif: belum ada penyimpanan hasil, antrian, auth, atau editor penuh;
    `web/dist` harus dibangun sebelum UI tersedia; model masih dibatasi
    generator grid dan analisis elastis linier.
  - Yang harus dijaga: `api` boleh mengimpor `model`, `engine`, `core`;
    `engine`/`model` tidak boleh mengimpor `api`; disclaimer wajib muncul di
    UI dan response API.
