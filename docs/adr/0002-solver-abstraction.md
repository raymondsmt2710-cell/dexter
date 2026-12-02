# ADR-0002: Abstraksi mesin simulasi

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Kita memakai OpenSeesPy sebagai mesin simulasi utama. Tetapi OpenSeesPy punya
lisensi yang membatasi penggunaan komersial (lihat ADR-0003). Bila suatu saat
proyek ini menjadi produk komersial, mesin harus bisa diganti **tanpa menulis
ulang seluruh aplikasi**.

Selain itu, untuk pengujian cepat (mis. unit test logika pasca-proses),
memuat OpenSees itu lambat dan tidak perlu.

## Keputusan

Mesin simulasi diakses lewat **antarmuka abstrak** (`Protocol`) yang
didefinisikan di lapisan yang tidak bergantung pada OpenSees:

```python
class SimulationEngine(Protocol):
    """Kontrak minimal yang harus dipenuhi mesin simulasi apa pun."""

    def run_gravity(self, load_vector) -> AnalysisResult: ...
    def run_pushover(self, target_displacement) -> PushoverResult: ...
    def run_seismic(self, gravity, lateral) -> AnalysisResult: ...
    def remove_elements(self, tags) -> None: ...
```

Implementasi:
- `OpenSeesEngine` — implementasi utama (Fase 1+).
- `MockEngine` — implementasi palsu untuk unit test (mengembalikan hasil
  yang sudah ditentukan), sehingga logika analisis bisa diuji tanpa solver.
- (nanti) `NumpyFrameEngine` — mesin FE original berbasis NumPy untuk
  rangka 2D linier, sebagai jalan keluar lisensi.

`AnalysisResult` adalah **objek data netral** (dataclass) yang tidak tahu
solver mana yang menghasilkannya.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Memanggil `ops.*` langsung dari modul analisis | Mengunci aplikasi ke OpenSees; mustahil mengganti mesin |
| Abstraksi berbasis file input (Tcl) | Lambat, sulit di-debug, kehilangan keunggulan Python |
| Membuat abstraksi penuh sejak Fase 0 (semua metode) | Over-engineering; kontrak tumbuh bersama kebutuhan |
| Tidak ada abstraksi, "nanti saja di-refactor" | Utang teknis menyebar ke seluruh kode; refactor jadi mahal |

## Konsekuensi

**Positif**
- Penggantian mesin = menulis satu kelas baru, bukan menulis ulang aplikasi.
- Unit test cepat tanpa OpenSees.
- Bisa membandingkan dua mesin pada model yang sama (verifikasi silang).

**Negatif / harus dijaga**
- Abstraksi menambah satu lapisan tipis (sedikit kode lebih banyak).
- **Bahaya kebocoran abstraksi**: bila modul analisis mulai memakai detail
  spesifik OpenSees (mis. tag elemen OpenSees, `basicForce`), abstraksi bocor.
  Aturan: hasil solver harus dinormalisasi ke `AnalysisResult` di dalam
  implementasi engine, **sebelum** keluar dari lapisan engine.
- Kontrak `Protocol` harus dijaga tetap minimal. Menambah metode ke kontrak
  memaksa semua implementasi mengikutinya.
