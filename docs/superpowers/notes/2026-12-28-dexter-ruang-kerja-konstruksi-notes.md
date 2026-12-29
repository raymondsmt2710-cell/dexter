# Catatan Dexter Ruang Kerja Konstruksi (Tahap 1, UI-only)

Tanggal: 2026-12-28
Branch: `ruang-kerja-konstruksi` (dari `main` commit `d9868d3`)
Desain: `docs/superpowers/specs/2026-12-28-dexter-ruang-kerja-konstruksi-design.md`
Rencana: `docs/superpowers/plans/2026-12-28-dexter-ruang-kerja-konstruksi.md`

## Ringkasan

Tahap 1 mengubah frontend Dexter menjadi ruang kerja konstruksi bergaya gambar
kerja tanpa mengubah backend, API, skema database, atau logika bisnis. Tidak
ada dependensi npm baru. Seluruh data asisten, anggaran, dan temuan berasal
dari respons API yang sudah ada; tidak ada data atau jadwal yang dikarang.

### 1. Fondasi visual dan font

- Token baru di `web/src/styles/tokens.css`: kertas `#F7F8F6`, tinta `#17212B`,
  biru cetak `#1F5AA6`, kuning alat berat `#F2B705`, hijau `#2E7D4F`, merah
  `#C23B32`, termasuk alias token lama agar kelas lama tetap berlaku.
- Font IBM Plex di-host sendiri di `web/public/fonts/`:
  `ibm-plex-sans-var.woff2` (400–700), `ibm-plex-sans-condensed-600.woff2`,
  `ibm-plex-sans-condensed-700.woff2`, dimuat lewat
  `web/src/styles/fonts.css` (`@font-face` lokal, tanpa jaringan).
- `base.css`, `layout.css`, `components.css`, `pages.css`, dan
  `workspace.css` ditulis ulang ke tema kertas-tinta: latar grid gambar kerja,
  label teknis, angka tabular, fokus `:focus-visible`, `prefers-reduced-motion`,
  perbaikan overflow ponsel, dan kontras tombol tautan di dalam panel.
- `PetaIndonesia` dan `LahanPreview` diselaraskan ke palet kertas-biru.

### 2. Mode lapangan dan shell

- `FieldModeToggle` di header: `aria-pressed`, label "Mode lapangan" /
  "Mode lapangan aktif", menyimpan status di `localStorage` key
  `dexter-field-mode`, dan memberi kelas `field-mode` pada `.app-shell`.
- Mode lapangan memperbesar tombol menjadi minimal **56 px**, input minimal
  49,6 px, menaikkan kontras panel/peringatan, dan menyembunyikan footer.
- Judul Beranda "Lima langkah" dikoreksi menjadi "Enam langkah"; karakter
  panah rusak diperbaiki.
- `/analisis` kini dibungkus `Layout`.

### 3. Komponen ruang kerja dan helper murni

- `web/src/workspace.ts`:
  - `buildRecommendationSuggestions` — opsi pertama = Sebelum, opsi berikutnya
    = Sesudah, selisih dari `estimasi_biaya`, alasan, keyakinan + alasan,
    data hilang, sumber, kelebihan, risiko.
  - `buildAnalysisInsights` — perpindahan maksimum (kode node untuk
    penyorotan), reaksi dasar, model & waktu, bersumber `AnalysisOut`.
  - `buildRabInsights` — total, material dominan + persentase, peringatan
    harga contoh bila wilayah masih "Contoh", sumber RAB.
  - `buildStudiKasusInsights` — dimensi, koordinat, ketentuan lokal, kondisi
    lahan, tahap lanjutan.
  - `buildTimeline(activeStep, { selesai?, belumTersedia? })` — tahap nyata
    (`A` Lokasi & Lahan, `B` Denah, `C` Analisis, `R` Rekomendasi, `D` RAB,
    `E` 3D) dengan status `selesai | aktif | menunggu | belum_tersedia`;
    tanpa tanggal/jadwal. Halaman Rekomendasi memakai tahap `R`, bukan
    memaksakan tahap Analisis/RAB.
- `WorkspaceShell`: grid desktop `260px | kanvas | 340px` + baris bawah,
  tablet satu kolom, ponsel tab bawah `Tahap | Asisten | Biaya`. Tab membuka
  lembar geser `role="dialog" aria-modal="true"`; fokus pindah ke tombol
  Tutup saat dibuka, Escape/backdrop menutup, fokus kembali ke tombol tab asal.
  Fokus Tab/Shift+Tab terjebak di dalam dialog, latar diberi `inert`, scroll
  body dikunci selama sheet terbuka, dan sheet otomatis ditutup bila viewport
  melebar melewati 760 px.
- `AssistantPanel`: kartu usulan sebelum-sesudah dengan selisih biaya
  (naik/turun/sama), alasan, keyakinan, data kurang, sumber, detail
  kelebihan/risiko (disembunyikan bila keduanya kosong); tombol
  Terapkan/Tolak/Sorot di kanvas; daftar temuan dengan `Sumber: ...` dan
  tombol sorot node; catatan "hanya status tampilan dan belum disimpan ke
  server"; keadaan kosong jujur. Keputusan dapat dikendalikan dari halaman
  (dibagi bersama salinan panel di sheet ponsel), klik tombol yang sama
  membatalkan keputusan, dan "Tolak" tidak menyorot opsi yang ditolak.
- `BudgetTimeline`: nilai anggaran berformat Rupiah atau "Anggaran belum
  dihitung.", tautan terkait, dan daftar tahap dengan teks status (tidak
  hanya warna). Kelas status (`is-done`, `is-active`, `is-later`) sudah
  diselaraskan dengan CSS.
- `WorkspacePanels`: `StageChecklist` dan `LayerList` (swatch berlabel).

### 4. Integrasi halaman

- `/analisis`: `WorkspaceShell` dengan tahap/lapisan + `ControlPanel` di kiri,
  `FrameViewer` di kanvas, temuan nyata di asisten, linimasa + anggaran kosong
  di bawah, `ResultsPanel` tetap di bawah ruang kerja. `FrameViewer` memakai
  latar kertas, DPR dibatasi (1,5 ponsel; 2 desktop), render dijeda saat di
  luar layar/tab tersembunyi dan dibersihkan saat unmount, keyboard panah/+/-,
  sorotan node, serta tombol manual "Tampilan 2D" ke fallback SVG (juga
  otomatis bila WebGL gagal). Renderer/kamera tidak dibangun ulang saat
  sorotan node, bentuk terdeformasi, atau skala berubah; pada
  `prefers-reduced-motion` loop animasi tidak berjalan dan render dilakukan saat
  kontrol berubah. Disclaimer memakai nama Dexter.
- `/studi-kasus/:id`: ruang kerja dengan tahap A aktif (B, C, R, D, E `belum_tersedia`),
  lapisan, catatan ketentuan lokal, kanvas `LahanPreview` + `PetaIndonesia`,
  temuan studi kasus di asisten, anggaran "belum dihitung", tautan
  `/rekomendasi` dan `/rab`; form ubah tetap di bawah ruang kerja.
- `/rekomendasi`: hasil memakai ruang kerja; papan opsi di kanvas
  (`id="opsi-<kode>"`); asisten memakai `buildRecommendationSuggestions`;
  Terapkan/Sorot hanya mengubah status tampilan dan menyorot kartu opsi
  (menggulir dengan menghormati `prefers-reduced-motion`), sedangkan Tolak
  membersihkan sorotan dan tidak menandai opsi yang ditolak; keputusan
  di-reset saat hasil rekomendasi baru masuk; linimasa menandai tahap `R`
  (Rekomendasi); anggaran dari `total_rab_dasar` dengan sumber jumlah baris
  material; tautan `/rab`.
- `/rab`: hasil memakai ruang kerja; tabel RAB di kanvas (lebar minimum
  diturunkan dari 1560 px ke 960 px agar lebih ringkas di desktop, tetap
  menggulir di dalam pembungkus pada layar sempit); asisten memakai
  `buildRabInsights`; anggaran dari `result.total` dengan catatan "Perkiraan
  awal — bukan penawaran harga."; linimasa + tautan laporan (bila parameter
  proyek ada) dan `/rekomendasi`.

### 5. Aksesibilitas

- Tes kontras `web/src/contrast.test.ts` membaca token dan memastikan pasangan
  teks/latar utama >= 4,5:1 serta teks putih tidak dipakai di atas kuning.
- Semua field yang menampilkan error validasi kini memiliki `aria-invalid` dan
  `aria-describedby` yang menunjuk ke elemen error (Login, Register,
  ProjectForm, ControlPanel, StudiKasus, StudiKasusDetail, Rekomendasi, Rab,
  Tanah).
- Dua bug lama ikut diperbaiki: key error pada field status/catatan bahaya di
  `Rekomendasi.tsx` dan `Tanah.tsx` sebelumnya memakai literal
  `errors["status_${jenis}"]` sehingga tidak pernah cocok; kini memakai
  template string yang benar.
- Error tidak hanya ditandai warna: pesan teks dan `aria-invalid` disertakan;
  status tahap memakai teks.

## Bukti verifikasi

### Tes dan build (setelah perubahan terakhir)

- `cd web; npm test` - **20 berkas, 133 tes lulus** (termasuk
  `contrast.test.ts`, `workspace.test.ts`, `workspaceComponents.test.tsx`,
  `fieldMode.test.tsx`).
- `cd web; npm run build` — sukses (`tsc --noEmit` + `vite build`), aset
  produksi diperbarui di `web/dist`.
- `pytest -o addopts="" -q` — **604 tes lulus** (backend tidak diubah).

### Audit Chrome headless (CDP) pada `http://127.0.0.1:8000`

Akun dan studi kasus uji dibuat sementara di database lokal lewat API
(`ui-audit-<timestamp>@example.com`, studi kasus "Rumah contoh Bu Sari").
Skrip audit memeriksa `scrollWidth` halaman, elemen melewati viewport, grid
ruang kerja, kanvas WebGL, kesalahan konsol, lembar geser ponsel, dan mode
lapangan.

- **Tidak ada overflow horizontal halaman** di semua skenario dan ukuran:
  `scrollWidth === innerWidth` pada 390x844, 768x1024, 1440x900 untuk
  Beranda, `/analisis`, `/studi-kasus/:id`, hasil `/rekomendasi`, dan hasil
  `/rab`. (Tabel lebar di dalam `.dexter-table-wrap` / `.table-scroll`
  menggulir di dalam pembungkusnya.)
- **Grid ruang kerja** terukur:
  - 1440x900: `260px 784px 340px`
  - 768x1024: `736px` (satu kolom)
  - 390x844: `minmax(0px, 1fr)`
- **`/analisis`**: kanvas WebGL (`viewer-canvas`) aktif pada ketiga ukuran.
- **Konsol**: tidak ada error konsol.
- **Lembar geser ponsel** (`/rab` 390x844, klik tab "Asisten"): dialog muncul
  (`role="dialog"`, judul "Asisten"), fokus berpindah ke tombol "Tutup",
  `aria-expanded` tab Asisten `true`. Escape menutup dialog, fokus kembali ke
  tombol tab "Asisten", semua `aria-expanded` kembali `false`.
- **Mode lapangan** (`/` 390x844, `localStorage['dexter-field-mode']='1'`,
  reload): `aria-pressed="true"`, label "Mode lapangan aktif", kelas
  `app-shell field-mode`, tinggi minimum tombol terlihat **56 px**, tanpa
  overflow; status dibersihkan setelah uji.

### Verifikasi tindak lanjut review independen

Temuan review (tanpa Critical) ditindaklanjuti dan diverifikasi ulang dengan
skrip CDP terfokus: **13/13 pemeriksaan lulus**, tanpa error konsol.

- `/analisis`: klik "Sorot node 13 di kanvas" mempertahankan elemen kanvas
  WebGL yang sama (bukan membangun ulang renderer) dan menampilkan legenda
  "Node disorot"; tombol "Tampilan 2D" menampilkan fallback SVG
  (`role="img"`, 18 node) lalu kembali ke WebGL.
- `/rekomendasi`: linimasa menandai tahap `R · Rekomendasi` (bukan RAB);
  "Terapkan" menyorot opsi sesudah, "Tolak" menghapus sorotan dan tidak
  menandai opsi yang ditolak.
- Lembar geser ponsel (`/rab` dan `/analisis` 390x844): fokus awal ke Tutup,
  latar `inert`, scroll body terkunci, Tab/Shift+Tab terjebak di dialog
  (19 kontrol pada sheet Tahap), Escape menutup dan mengembalikan fokus ke
  tab asal; resize ke 900 px menutup sheet, menghapus `inert`, memulihkan
  overflow, dan menampilkan kembali panel asisten tanpa overflow halaman.
- Mode lapangan (`/analisis` 390x844): semua tombol terlihat minimal **56 px**,
  termasuk tombol tersier "Sorot node 13 di kanvas" di dalam sheet Asisten.
- Audit 18 tangkapan layar dijalankan ulang setelah perbaikan; berkas di
  folder tangkapan layar sudah diganti dengan hasil build terbaru.

### Tindak lanjut audit celah brief (setelah merge ke `main`)

Audit ulang terhadap brief menemukan tiga celah yang belum ditangani dan
kini sudah diimplementasikan tanpa menyentuh API/logika bisnis:

- **Proses analisis nyata** — `buildAnalysisProcess` (murni, `workspace.ts`)
  memetakan fase klien yang benar-benar terjadi (`boot | idle | running |
  done | error` + ketersediaan parameter model) menjadi tiga langkah:
  parameter model, respons solver, dan temuan/kanvas. Tidak ada timer,
  persentase, atau animasi palsu; waktu solver diambil dari `elapsed_ms`
  respons API. Komponen `AnalysisProcess` (`role="status"`,
  `aria-live="polite"`) menampilkan label status teks (`selesai`, `sedang
  berjalan`, `menunggu`, `gagal`) di atas kanvas `/analisis`.
- **Sorotan asisten kontekstual** — `Insight.highlight` membawa target nyata:
  `lahan` (pratinjau lahan studi kasus), `peta` (peta koordinat studi kasus),
  dan `rab` (material pada baris RAB). `AssistantPanel` menampilkan tombol
  sorot ber-`aria-pressed` untuk target tersebut; halaman menyorot elemen
  sasaran dengan kelas `is-highlighted` dan **catatan teks status** (bukan
  hanya warna): "Disorot dari asisten — ...". Sorotan node 3D kini juga
  menandai temuan terkait di panel asisten. Klik ulang membatalkan sorotan;
  memilih sorotan lain memindahkan sorotan.
- **Bukti visual baru** — 6 tangkapan layar tambahan (proses analisis desktop
  dan ponsel, sorot lahan/peta studi kasus desktop dan tablet, sorot baris
  RAB) ditambahkan; 18 tangkapan layar audit standar diregenerasi.

Verifikasi setelah tindak lanjut:

- `cd web; npm test` — **20 berkas, 133 tes lulus** (6 tes baru untuk proses
  analisis, target sorotan, dan kelas sorotan).
- `cd web; npm run build` — sukses.
- Skrip CDP terfokus baru — **10/10 pemeriksaan lulus**, tanpa error konsol:
  3 langkah proses selesai dengan waktu solver nyata; sorot node
  `aria-pressed` + legenda kanvas dan bisa dibatalkan; sorot lahan/peta
  memindahkan sorotan dengan catatan teks; sorot baris RAB menandai baris dan
  teks "Disorot" lalu bisa dibatalkan; ponsel 390 proses tampil di kanvas
  tanpa overflow; tablet 768 kanvas studi kasus bertumpuk tanpa overflow.
- Audit 3 viewport diulang: tidak ada overflow horizontal halaman; 18 PNG
  standar sudah diganti dengan hasil build terbaru.

### Tangkapan layar

Disimpan di `docs/superpowers/screenshots/2026-12-28-ruang-kerja/` (24 PNG;
390x844, 768x1024, 1440x900):

- `01-beranda-*` (3 ukuran)
- `02-analisis-*` (3 ukuran + `02-analisis-390x844-kanvas.png`)
- `03-studi-kasus-*` (3 ukuran)
- `04-rekomendasi-hasil-*` (3 ukuran)
- `05-rab-hasil-*` (3 ukuran)
- `06-rab-sheet-asisten-390x844.png` (lembar geser asisten)
- `07-mode-lapangan-390x844.png` (mode lapangan)
- `08-analisis-proses-1440x900.png`,
  `09-analisis-proses-390x844.png` (langkah proses nyata)
- `10-studi-kasus-sorot-lahan-1440x900.png`,
  `11-studi-kasus-sorot-peta-1440x900.png`,
  `12-studi-kasus-sorot-lahan-768x1024.png` (sorotan denah/peta)
- `13-rab-sorot-baris-1440x900.png` (sorotan baris RAB)

Tangkapan layar diperiksa visual: tata letak desktop tiga kolom dengan baris
bawah, tablet menumpuk, ponsel menampilkan kanvas di atas dan tab bawah; tidak
ada teks terpotong atau tumpang tindih.

## Keputusan, penundaan, dan batasan

- Terapkan/Tolak dan penyorotan bersifat lokal di tampilan; belum ada
  persistensi ke server (Tahap 2).
- Asisten tidak menampilkan angka atau jadwal yang tidak ada di API. Bila data
  tidak tersedia (mis. anggaran studi kasus), tampil keadaan kosong yang
  jujur beserta tautan langkah berikutnya.
- Linimasa hanya daftar tahap; tidak ada tanggal atau durasi.
- Tidak ada rute `/kerja` baru; ruang kerja memakai rute yang sudah ada.
- Perubahan insidental: perbaikan `aria-describedby`/`aria-invalid` pada form
  yang ada, perbaikan key error status/catatan bahaya, dan tinggi tombol mode
  lapangan dinaikkan dari 52 px menjadi 56 px.
- Tindak lanjut review independen: semantik Terapkan/Tolak, sheet tahan
  resize/focus trap/`inert`, target sentuh 56 px untuk tombol tersier, kanvas
  3D yang tidak dibangun ulang saat sorotan/deformasi berubah, fallback 2D
  manual, tahap Rekomendasi di linimasa, kelas status linimasa, dan lebar
  tabel RAB. Sisa catatan Minor yang diterima: tabel RAB tetap membutuhkan
  gulir horizontal di kanvas sempit karena memuat 10 kolom; duplikasi instance
  panel mobile tetap ada secara DOM, tetapi state keputusan sudah dibagi dari
  halaman sehingga tidak hilang saat sheet ditutup.
- Catatan audit: skrip audit sementara tidak di-commit karena membuat akun dan
  studi kasus uji di database lokal; bukti yang disimpan adalah tangkapan layar
  di folder di atas.

## Cara memeriksa manual

1. Jalankan server: `.\.venv\Scripts\python.exe -m structcollapse.api --host 127.0.0.1 --port 8000`
   (bila `web/dist` belum ada: `cd web; npm run build`).
2. Buka `http://127.0.0.1:8000/` di desktop: header kertas-tinta, tombol
   "Mode lapangan", Beranda dengan "Enam langkah".
3. Buka `/analisis`: ruang kerja 3 kolom, panel "Proses analisis" tiga langkah
   nyata di atas kanvas 3D kertas, tombol "Sorot node N di kanvas" di asisten
   (menyorot temuan dan node), fokus ke kanvas lalu tekan panah/+/-.
4. Buka `/studi-kasus/<id>`: kanvas pratinjau lahan + peta, tahap A aktif,
   asisten temuan dengan tombol "Sorot lahan di denah"/"Sorot lokasi di peta",
   form ubah di bawah.
5. Buka `/rekomendasi`, isi wilayah lalu kirim: hasil memakai ruang kerja;
   klik "Terapkan"/"Tolak"/"Sorot di kanvas" di asisten (catatan "belum
   disimpan ke server" muncul; kartu opsi tersorot).
6. Buka `/rab`, klik "Susun RAB": tabel di kanvas, total di bawah, asisten
   temuan RAB; klik "Sorot N baris di tabel RAB" untuk menandai baris.
7. Perkecil ke 390 px: tab bawah `Tahap | Asisten | Biaya`, buka "Asisten"
   (lembar geser), tekan Escape (fokus kembali ke tab).
8. Aktifkan "Mode lapangan": tombol membesar (>= 56 px), kontras naik; muat
   ulang halaman untuk memastikan status tersimpan; matikan lagi.
