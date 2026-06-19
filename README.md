# SISTER - Distributed Log Aggregator

Sistem ini merupakan implementasi layanan **Distributed Log Aggregator** menggunakan arsitektur berbasis Microservices. Terdiri dari antarmuka API Event Receiver (FastAPI) yang mampu menangani pengiriman log secara terdistribusi, memfilter log duplikat menggunakan *persistence idempotency*, serta mencatat *metric/stats* proses ke database (PostgreSQL) serta broker backend (Redis). Terdapat pula environment script K6 untuk keperluan *stress test*.

## 1. Arsitektur

![Arsitektur](https://img.shields.io/badge/Architecture-Microservices-blue)
Secara fungsional, arsitektur layanan mencakup komponen berikut:
1. **Aggregator (FastAPI)**: Web Service yang bertugas menerima *event log*, melakukan deduplikasi persisten, mencatat metrik ke internal memory, dan menyimpan payload ke dalam database relasional. Berjalan dengan 4 uvicorn workers untuk concurrency optimal.
2. **Database Relasional (PostgreSQL 16)**: *Persistence storage* utama untuk seluruh event unik. Terlindungi (tidak dieskpos ke mesin lokal/public) dan data disimpan dengan aman melalui `Named Volumes` (`pg_data`).
3. **Message Broker (Redis 7)**: Bekerja sebagai *internal broker/cache layer*. Keamanannya dijamin dengan tidak diekspos di network publik.
4. **Publisher (Python Simulator)**: Disiapkan sebagai container *dummy* atau idle *container* bagi eksekusi script *generate*/*publish* satu-persatu manual jika diperlukan.
5. **Load Tester (K6)**: Container *Grafana K6* digunakan secara khusus untuk mengeksekusi secara otomatis `stress_test.js` untuk mensimulasikan ribuan request masuk, termasuk manipulasi rasio data *duplicate*.

## 2. Cara Build & Run

Pastikan sudah memiliki **Docker** dan **Docker Compose** yang terinstall pada sistem.

### Menjalankan Seluruh Service
Jalankan command ini di root / direktori utama (tempat file `docker-compose.yml` berada):
```bash
docker-compose up -d --build
```

Command tersebut akan secara otomatis mem-build image `aggregator` dan `publisher`, lalu me-run semua services (Database, Broker, Aggregator).

### Memantau Proses Service
Untuk memastikan semua backend berjalan normal:
```bash
docker-compose logs -f aggregator
```

### Mematikan Service & Membersihkan Data
Jika ingin mematikan sistem beserta database dan data broker:
```bash
docker-compose down -v
```

## 3. Endpoints (Aggregator)

Aggregator service mengekspos endpoint melalui *port* `8080` (Akses di: `http://localhost:8080`).

### `POST /publish`
Menerima payload log/event. Mengembalikan respons apakah transaksi berhasil tersimpan atau justru terhitung duplikat.
- **Payload/Body**:
  ```json
  {
    "topic": "payment_gateway",
    "event_id": "trx-0",
    "timestamp": "2026-06-19T10:00:00.000Z",
    "source": "service_xyz",
    "payload": {
      "amount": 1000,
      "currency": "IDR"
    }
  }
  ```
- **Response Sukses (Processed)**: `{"status": "processed", "event_id": "trx-0"}`
- **Response Duplikat (Ignored)**: `{"status": "ignored", "detail": "duplicate event"}`

### `GET /events`
Mengambil rekam jejak atau list log event unik yang ada di dalam database sesuai target filtering tertentu. 
- **Query Params**:
  - `topic` (wajib): String dari *topic* yang dicari.
  - `limit` (opsional): Limit pagination data (Default: `50` untuk mencegah antarmuka swagger crash dilanda belasan ribu list event tes).

### `GET /stats`
Melihat status agregat / data statistik saat ini dari aplikasi selama container aktif *uptime*.
- **Response**:
  ```json
  {
      "received": 20000,
      "unique_processed": 14000,
      "duplicate_dropped": 6000,
      "topics": ["payment_gateway", "auth_service", "email_service", "user_action"],
      "uptime": "120s"
  }
  ```

## 4. Asumsi Implementasi
- **Idempotency Berdasarkan `event_id`**: Logika filter deduplikasi secara tunggal berpatokan pada *field* / kunci deterministik `event_id`. Parameter DB menjamin bahwa event dengan `event_id` yang sama merupakan **Data Duplikat** (*idempotent*).
- **Network Docker (Host Internal)**: `k6` container dalam docker melakukan eksekusi request ke `http://host.docker.internal:8080`. Sistem mengasumsikan mapping `host.docker.internal` berjalan valid, yang mana berjalan baik di Docker for Mac/Windows namun pengguna Linux host (tanpa Docker Desktop) mungkin wajib melakukan tambahan routing IP/Network tersendiri bilamana simulasi tak dapat menembak port.
- Secara skenario load balancer, target dari uji coba `k6` menghasilkan exactly 20.000 requests. Desain tes dirancang secara algoritmik mengirim 14.000 requests `new events` berturut-turut, lalu diikuti 6.000 `duplicate events` mereplikasi list pertama untuk memastikan *Dropped ratio* 30% terlaksana secara ketat dan terpusat.
- **Port Isolasi**: Layanan Storage dan Broker tidak dapat diakses langsung oleh sistem diluar docker (tidak memoles port bindings luar) untuk security standard.

## 5. Cara Test

Anda dapat menjalankan kedua mekanisme *testing* yaitu *automated tests / stress tests* dan *unit testing*.

### A. *Stress Testing* via K6
Langkah ini mengeksekusi pengiriman 20.000 data event secara remote, langsung memastikan stabilitas backend Aggregator terhadap beban tinggi.

1. Pastikan docker desktop target service sedang aktif: `docker-compose up -d`
2. Jalankan spesifik docker service `k6`:
   ```bash
   docker-compose up k6
   ```
3. Pantau hasil pengujian via Endpoint statistik. Silakan refresh via browser atau curl:
   ```bash
   curl http://localhost:8080/stats
   ```
   *Anda akan menemukan rasio presisi "Received: 20000", "Unique Processed: 14000", dan "Dropped: 6000".*

### B. *Unit & Integration Testing* Menggunakan Pytest
Beragam file testing disertakan di dalam struktur `/tests` meliputi skenario Deduplikasi, Validasi Tipe Endpoint Schema, serta Konkurensi Stress (*Concurrency*).

Menjalankan Pytest secara langsung dalam Container Aggregator:
```bash
docker-compose exec aggregator pytest tests/ -v
```
*(Pastikan service `aggregator` sedang dalam state Running (`Up`) sebelum memanggil exec.*)
