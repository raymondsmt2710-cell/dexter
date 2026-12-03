# Lisensi Pustaka — Wajib Dibaca Sebelum Pemakaian Komersial

> **Dokumen ini bukan nasihat hukum.** Periksa selalu teks lisensi asli pada
> sumber resmi setiap pustaka sebelum memakai proyek ini untuk produk
> komersial. Lisensi dapat berubah antar versi.
>
> Audit otomatis tersedia: `python -m structcollapse.tools.licenses`
> menghasilkan `docs/DEPENDENCY_LICENSES.md` dari paket yang benar-benar
> terpasang.

## 1. Ringkasan risiko

| Pustaka | Fase | Lisensi | Komersial? |
|---------|------|---------|------------|
| Python | semua | PSF License (setara BSD) | ✅ |
| NumPy | 0+ | BSD-3-Clause | ✅ |
| Pydantic | 0+ | MIT | ✅ |
| PyYAML | 0+ | MIT | ✅ |
| pytest, pytest-cov | 0+ | MIT | ✅ |
| ruff | 0+ | MIT | ✅ |
| mypy | 0+ | MIT | ✅ |
| pip-licenses | 0+ | MIT | ✅ |
| httpx2 | 5A+ | BSD-3-Clause | ✅ |
| **OpenSeesPy / OpenSees** | **1+** | **UC Berkeley (non-OSI, non-komersial)** | ⚠️ **TIDAK** tanpa izin |
| FastAPI | 5+ | MIT | ✅ |
| Uvicorn | 5+ | BSD-3-Clause | ✅ |
| SQLAlchemy | 5+ | MIT | ✅ |
| Alembic | 5+ | MIT | ✅ |
| **psycopg (3)** | **5+** | **LGPL-3.0** | ⚠️ dengan syarat |
| Celery | 5+ | BSD-3-Clause | ✅ |
| Redis (klien) | 5+ | MIT | ✅ |
| websockets | 5+ | BSD-3-Clause | ✅ |
| React | 6+ | MIT | ✅ |
| React DOM | 6+ | MIT | ✅ |
| Three.js | 6+ | MIT | ✅ |
| Vite | 6+ | MIT | ✅ |
| TypeScript | 6+ | Apache-2.0 | ✅ |
| @types/react, @types/react-dom, @types/three | 6+ | MIT | ✅ |
| scikit-learn | 10+ | BSD-3-Clause | ✅ |
| PyTorch | 10+ | BSD-3-Clause | ✅ |
| Optuna | 10+ | MIT | ✅ |
| **IfcOpenShell** | **11+** | **LGPL-3.0** | ⚠️ dengan syarat |
| WeasyPrint | 13+ | BSD-3-Clause | ✅ |
| Jinja2 | 13+ | BSD-3-Clause | ✅ |
| PyBullet | 14+ | zlib | ✅ |
| Blender (bila dipakai) | 14+ | GPL-2.0+ | ⚠️ lihat catatan |

## 2. ⚠️ RISIKO UTAMA: OpenSeesPy

**Bukan open source menurut definisi OSI.** Ini bukan GPL, tetapi lebih ketat
untuk kasus komersial.

Kutipan inti dari file `COPYRIGHT` repositori OpenSees
(https://github.com/OpenSees/OpenSees/blob/master/COPYRIGHT):

> "The Regents grants permission, without fee and without a written license
> agreement, for (a) use, reproduction, modification, and distribution of this
> software and its documentation by educational, research, and non-profit
> entities for noncommercial purposes only; and (b) use, reproduction and
> modification of this software by other entities for internal purposes only."

> "Permission to incorporate this software into products for commercial
> distribution may be obtained by contacting the University of California,
> Office of Technology Licensing, 2150 Shattuck Avenue #510, Berkeley, CA
> 94720-1620, (510) 643-7201."

### Implikasi praktis

| Skenario | Status |
|----------|--------|
| Tugas kuliah / skripsi / tesis | ✅ boleh |
| Penelitian akademik & publikasi | ✅ boleh |
| Prototipe internal perusahaan (tidak dijual) | ✅ boleh |
| Aplikasi/SaaS yang dijual ke klien | ⚠️ **perlu izin UC Berkeley** |
| Produk komersial yang menyertakan OpenSees | ⚠️ **perlu izin UC Berkeley** |
| Mengklaim proyek ini "open source" | ❌ tidak boleh bila bergantung OpenSees |

### Mitigasi yang sudah diterapkan

1. OpenSeesPy dipisah ke extra `solver` — bukan dependensi inti.
2. Impor *lazy*; aplikasi tetap bisa di-install dan diuji tanpa OpenSees.
3. Audit lisensi otomatis menandainya `RESTRICTED`.
4. Abstraksi engine ([ADR-0002](adr/0002-solver-abstraction.md)) memungkinkan
   penggantian mesin tanpa menulis ulang aplikasi.

### Alternatif bila proyek menjadi komersial

| Alternatif | Lisensi | Catatan |
|-----------|---------|---------|
| Mesin FE original (NumPy) | milik Anda | Paling aman; cukup untuk rangka 2D linier |
| code_aster | GPL-3.0 | Mewajibkan sumber dibuka |
| CalculiX | GPL-2.0 | Mewajibkan sumber dibuka |
| frame3dd | GPL-2.0 | Mewajibkan sumber dibuka |
| FEniCS / FEniCSx | LGPL-3.0 | Boleh komersial dengan syarat |
| deal.II | LGPL-2.1 | Boleh komersial dengan syarat |
| OpenSees + lisensi komersial | berbayar | Jalur resmi |

**Catatan GPL:** menautkan kode GPL ke produk tertutup mewajibkan sumber
produk dirilis dengan GPL. LGPL lebih longgar: boleh ditautkan dinamis tanpa
membuka kode Anda, **selama** pustaka tidak dimodifikasi dan pengguna bisa
mengganti versinya.

## 3. LGPL (psycopg, IfcOpenShell)

LGPL-3.0 mengizinkan penggunaan komersial bila:

- Pustaka dipakai sebagai dependensi terpisah (tidak ditanam statis).
- Anda tidak memodifikasi pustaka itu (bila memodifikasi, perubahan itu
  wajib dibuka dengan LGPL).
- Anda menyertakan notice lisensi dan memberi pengguna kemampuan mengganti
  versi pustaka.

Untuk psycopg (driver PostgreSQL), pemakaian normal sebagai dependensi pip
**umumnya aman**. Untuk IfcOpenShell, periksa kembali sebelum distribusi.

## 4. Lisensi paket permissive (aman)

MIT, BSD-2/3-Clause, Apache-2.0, PSF, ISC, zlib. Boleh dipakai komersial;
kewajiban utama: **menyertakan notice hak cipta** pada distribusi Anda.

## 5. Kewajiban saat mendistribusikan

1. Sertakan `THIRD_PARTY_NOTICES.md` berisi teks lisensi setiap pustaka.
2. Bila menjual produk yang memakai OpenSees: **urus izin komersial** atau
   ganti mesin.
3. Jangan mengklaim "open source" bila fungsi intinya bergantung pada
   komponen non-OSI.
4. Tandai bagian kode yang berasal dari pihak ketiga (tidak ada saat ini —
   seluruh kode proyek ditulis sendiri).
5. Untuk frontend, periksa juga lisensi transitif di `web/package-lock.json`.
   Audit otomatis Python belum mencakup paket npm; jalankan `npm ls --all`
   dan periksa teks lisensi sebelum distribusi.

## 6. Keputusan lisensi proyek ini

**Status: BELUM DITETAPKAN.** `pyproject.toml` saat ini menyatakan
`Proprietary` sebagai pengaman sementara. Pemilik proyek harus memilih:

- **MIT / BSD** bila akan dipublikasikan terbuka (paling baik untuk penelitian
  dan portofolio).
- **Proprietary** bila akan dijual. Perhatikan konsekuensi OpenSees di §2.
- **GPL-3.0** bila ingin memastikan turunannya tetap terbuka (tidak umum untuk
  karya skripsi karena membatasi penggunaan oleh orang lain).

Lihat pertanyaan terbuka di ringkasan Fase 0.
