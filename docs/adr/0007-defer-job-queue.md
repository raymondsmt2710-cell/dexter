# ADR-0007: Menunda antrian kerja (Celery/RQ + Redis) sampai Fase 5

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Arsitektur target mencakup antrian kerja (Celery/RQ + Redis) dengan progres
real-time via WebSocket. Ini diperlukan agar simulasi berat tidak memblokir
request HTTP.

Namun pada Fase 0-4, antarmuka utama adalah CLI dengan pekerjaan yang berjalan
sinkron. Menambahkan Redis + worker + WebSocket sekarang berarti:

- Dua layanan tambahan yang harus dijalankan saat pengembangan.
- Docker tidak terpasang (ADR-0008), sehingga Redis harus dipasang native
  di Windows (tidak ada Redis resmi untuk Windows).
- Kompleksitas debug naik tajam: kegagalan bisa di API, antrian, atau worker.

Semua itu **tanpa manfaat** selama belum ada API yang perlu dilindungi.

## Keputusan

1. **Fase 0-4: pekerjaan berjalan sinkron** lewat CLI. Tidak ada antrian.
2. **Antrian ditambahkan di Fase 5**, bersamaan dengan API — yaitu saat
   pertama kali dibutuhkan.
3. Agar penambahan nanti murah, sejak sekarang:
   - Pekerjaan simulasi dibungkus dalam **fungsi murni yang panjang umurnya
     lama tidak peduli**: `run_scenario(model, scenario) -> ScenarioResult`.
     Fungsi ini tidak tahu siapa yang memanggilnya (CLI, worker, atau test).
   - `ScenarioResult` adalah objek **serializable** (dataclass → dict/JSON),
     sehingga bisa disimpan di database atau dikirim antrian.
4. Kandidat antrian yang disiapkan: **RQ** (lebih sederhana) di atas
   **Celery** (lebih banyak fitur). Keputusan final diambil di Fase 5.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Pasang Celery + Redis sekarang | Kompleksitas tanpa manfaat; Redis tidak native di Windows |
| `concurrent.futures` sebagai antrian permanen | Hilang saat proses mati; tanpa retry/persistensi; tidak cocok untuk API |
| Langsung jadikan API sinkron selamanya | Simulasi multi-menit akan timeout HTTP dan memblokir server |
| Threading di dalam FastAPI | OpenSees membawa state global; tidak aman untuk thread paralel |

## Konsekuensi

**Positif**
- Fase awal sederhana; fokus pada kebenaran fisika.
- Fungsi `run_scenario` yang netral memudahkan penambahan antrian nanti.
- Bisa menguji seluruh alur skenario tanpa infrastruktur.

**Negatif / harus dijaga**
- **Utang teknis yang tercatat**: tanpa antrian, tidak ada progres real-time
  dan tidak ada persistensi hasil sampai Fase 5.
- Fase 7 (eksekusi paralel ribuan skenario) **bergantung** pada antrian ini.
  Bila Fase 5 tertunda, Fase 7 harus memakai `multiprocessing` lokal lebih
  dulu (bisa diterima, tapi tidak tahan restart).
- Bila di tengah jalan `run_scenario` dibuat bergantung pada objek yang tidak
  serializable (mis. koneksi DB), penambahan antrian jadi mahal. Ini harus
  dijaga.
