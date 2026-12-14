# BI Midterm Exam

Data warehouse for BGN / SPPG / MBG, built from the three SIPGN OLTP
databases (`sipgn_produksi`, `sipgn_distribusi`,
`sipgn_penerima_manfaat`).

## Stack

- **Postgres 19** — three OLTP source databases, seeded with a deterministic
  50 SPPG x 30 day simulation.
- **dlt** — extracts every OLTP table into DuckDB `raw_sipgn_*` schemas.
- **dbt** — staging, intermediate, dimensions, facts and five dashboard marts.
- **DuckDB** — analytical warehouse at `data/warehouse.duckdb` (storage v1.5
  for Metabase driver compatibility).
- **Prefect** — orchestrates file, API and OLTP extraction plus `dbt build`.
- **Metabase** — dashboards over the DuckDB warehouse (read-only mount).

## Model overview

- 17 conformed and junk dimensions
- 9 fact tables (production, delivery trip, distribution stop, meal service,
  inventory movement, quality inspection, complaint, partner scorecard,
  beneficiary measurement)
- 13 intermediate models
- 5 dashboard marts: SPPG daily performance, inventory daily, beneficiary
  coverage, quality compliance, executive KPI

Fact volume is roughly 110k rows: 90k meal-service rows (3,000 sampled
beneficiaries x 30 days), 4.5k distribution loads, 10k inventory movements and
smaller production, delivery, quality, complaint and scorecard facts.

## Run

On a fresh checkout, one command starts everything:

```bash
docker compose up -d
```

The one-shot `bootstrap` service seeds the three OLTP databases (50 SPPG x 30
days by default), runs the ETL/dbt build once, then exits. Metabase waits for
that first build. Follow it with:

```bash
docker compose logs -f bootstrap
```

Once the first bootstrap has completed, later `docker compose up -d` runs skip
seeding and ETL immediately. To start only the two web UIs:

```bash
docker compose up -d prefect_server metabase
```

- Prefect: http://localhost:4200
- Metabase: http://localhost:3000

`oltp_seeder` and `etl_pipeline` are manual tools behind the `tools` profile,
so they never run on a normal `up`:

```bash
# Re-seed the OLTP databases (rebuilds the public schema)
docker compose run --rm oltp_seeder

# Re-run the ETL/dbt build against the current OLTP data
docker compose run --rm etl_pipeline

# Re-run the full first-boot bootstrap (seed + ETL)
docker compose run --rm -e FORCE_BOOTSTRAP=true bootstrap
```

`docker compose down -v` also removes the `bootstrap_state` marker, so the next
`up -d` performs a full first boot again.

When adding the DuckDB data source in Metabase, use `/data/warehouse.duckdb`
and enable the driver's **Read Only** option. The bind mount is already
read-only; the driver flag prevents DuckDB from attempting a write lock.

Scale can be changed in `compose.yaml` or with environment variables
(`SIM_SPPG_COUNT`, `SIM_DAYS`, `SIM_BENEFICIARIES_PER_INSTITUTION`).

## Schedule

The `etl_scheduler` service is part of the default stack. It serves the ETL
flow as a Prefect deployment named `mbg-etl-daily`, scheduled daily at 02:00
Asia/Jakarta. It does not run the ETL on startup; it only registers the
schedule.

```bash
# Start only the scheduler (its dependencies start too)
docker compose up -d etl_scheduler

# Trigger one run immediately instead of waiting for 02:00.
PREFECT_API_URL=http://localhost:4200/api \
  .venv/bin/prefect deployment run "mbg-etl-pipeline/mbg-etl-daily"
```

Inspect the deployment schedule and run history at
http://localhost:4200/deployments; use its **Run** button to trigger a manual
test run. The first-boot bootstrap already seeds the OLTP databases.

## Local dbt

```bash
DUCKDB_PATH=data/warehouse.duckdb \
  .venv/bin/dbt build --project-dir dbt_project --profiles-dir dbt_project
```

## Regenerate file sources

The CRM complaint export and SPPG scorecard are external files. Regenerate
them so their SPPG codes match the simulation:

```bash
PYTHONPATH=. .venv/bin/python scripts/generate_reference_files.py
```

## Design

The original conceptual design is in `docs/design_doc.md`; section 11 records
the implemented scope, bus matrix, model inventory and simulation assumptions.

## Bukti kepatuhan: standar transformasi, aturan bisnis, dan strategi pemuatan

Bagian ini mendokumentasikan aturan yang benar-benar diterapkan di kode
(`dbt_project/models`, `pipelines/flows/etl_pipeline.py`, file `*.yml`) dan
buktinya pada data warehouse saat ini. Terakhir diverifikasi dengan
`dbt build`: **451 PASS, 0 ERROR** (termasuk dua singular test baru di
`dbt_project/tests/`).

### 1. Standar tipe data, format, satuan, kode, dan zona waktu

| Atribut utama | Standar yang diterapkan |
|---|---|
| ID & kode (`*_id`, `sppg_code`, `region_code`) | Staging OLTP mewarisi tipe Postgres (via dlt) dan me-rename `id → <entitas>_id`. `region_code` di-cast ke `varchar` di **semua** staging (OLTP: `stg_sipgn_produksi__service_units`, `...__recipient_institutions`; files/APIs: semua staging files & wilayah) agar join kode wilayah konsisten antar sumber. Kunci dim/fact selalu surrogate key `dbt_utils.generate_surrogate_key` |
| Skor & ukuran file/API (`hygiene_score`, persen, nutrisi per-100g, suhu, kelembapan, kecepatan angin) | `double`; `complaint_count` `integer`; kode produk/kode wilayah `varchar` |
| Timestamp file/API | `timestamptz` (CRM, Search-a-licious); BMKG mempertahankan kolom `local_datetime` dan `utc_datetime` terpisah sebagai `timestamp` |
| Tanggal | Di-cast ke `date` di intermediate/marts; `dim_date.date_key` adalah integer `YYYYMMDD` |
| Rasio & uang | Rasio `double` dibulatkan 4 desimal (yield, coverage, pass/on-time rate); biaya/nilai uang 2 desimal; nutrisi menu 1 desimal; BMI 2 desimal |
| Satuan | Nama kolom membawa satuan (`_c`, `_kg`, `_cm`, `_kcal`, `_g`, `_kmh`, `_pct`, `_minutes`, `_hours`). Konversi nyata: `height_cm/100` untuk BMI (m²), nutrisi per-100g × `quantity_per_portion/100`, menit→jam untuk `resolution_hours` |
| Kode khusus | `evaluation_period` format `YYYY-Sn` dipecah menjadi tahun & semester (`dim_evaluation_period`); kategori komplain dipeta ulang (`food_quality`/`allergy_incident`/`packaging_hygiene` → `food_safety`, `delivery_delay`/`portion_shortage` → `service_delivery`, lainnya → `menu_quality`, `dim_complaint_category`) |
| Zona waktu | Jadwal load 02:00 `Asia/Jakarta`. Timestamp operasional sumber disimpan sebagai `timestamptz` pada jam operasional UTC yang sama; satu-satunya aturan lintas-zona di dbt adalah `is_on_time` pada `fct_distribution_load`, yang menormalkan `handed_over_at` dengan `AT TIME ZONE 'UTC'` sebelum dibandingkan dengan `receiving_close_time` |

Aturan casting yang sama dipakai konsisten di semua staging file/API, dan
nilai turunan yang sama (mis. `quality_pass`, flag `is_received`, `date_key`,
surrogate key) diturunkan sekali di intermediate lalu dipakai ulang oleh
fact & mart hilir.

### 2. Aturan perhitungan bisnis (di `models/intermediate` dan `models/marts`)

| Hasil | Rumus / aturan | Lokasi |
|---|---|---|
| `bmi` | `weight_kg / (height_cm/100)^2`, 2 desimal; `is_underweight` bila status `severely_underweight`/`underweight` | `int_beneficiary_nutrition` |
| `age_years`, `age_band` | Umur pada `current_date`; band: `<6`, `6–12`, `13–15`, `16–18`, `adult` | `int_beneficiary_profiles` |
| `yield_ratio`, `portions_variance`, `cost_per_portion` | `produced/target` (4 desimal), `target − produced`, `Σ(quantity_used × unit_price)/produced` | `int_production_batches` |
| `quality_pass` | `organoleptic_result = 'pass'` | `int_production_batches`, `int_quality_events` |
| `received_ratio`, `on_time_trip` | `portions_received/portions_loaded`; tepat waktu bila tidak ada insiden `delay` | `int_delivery_trips` |
| `is_on_time` (handover) | Waktu serah-terima (UTC) ≤ `receiving_close_time` titik distribusi | `fct_distribution_load` |
| Nutrisi menu | `Σ quantity_per_portion × nutrisi_per_100g / 100` per bahan (seed `ingredient_nutrition`) | `int_menu_nutrition` |
| `signed_quantity`, `movement_value`, `closing_quantity` | `inbound` positif, mutasi lain negatif; `quantity × unit_price` unit; saldo kumulatif di mart inventori | `int_inventory_movements`, `mart_inventory_daily` |
| `coverage_weight`, coverage rate mart | `portions_received/sampled_beneficiaries`; rate = diterima/sample tersurvei | `int_meal_services`, `mart_beneficiary_coverage` |
| `resolution_hours`, `is_resolved` | Selisih menit/60 (2 desimal) bila `resolved_at` terisi; resolved bila `status='resolved'` | `int_complaints` |
| `is_compliant`, `is_grade_a` | Ketiga skor (higiene, ketepatan, nutrisi) ≥90; grade `A` (grade `A`/`B` = `is_strong_grade` di dim) | `int_partner_scorecards`, `dim_scorecard_grade` |
| Estimasi nasional | `portions_received × 27000 / active_units` per hari (var `national_sppg_count`) | `mart_executive_kpi` |

Kebenaran dua perhitungan inti dibuktikan otomatis setiap build oleh
singular test `dbt_project/tests/assert_bmi_calculation.sql` dan
`assert_production_yield_and_cost.sql`.

### 3. Penanganan data kosong/tidak valid dan duplikat/konflik

| Situasi | Tindakan (dan dampaknya) |
|---|---|
| String kosong (`resolved_at=''`) | `nullif` → `NULL` di staging; `resolution_hours` tetap `NULL` (tiket belum selesai, bukan 0 jam) |
| Nilai tak bisa di-cast (file/API) | `try_cast` → `NULL`; kolom kunci yang wajib tetap menggagalkan build lewat test `not_null`, ukurannya menjadi `NULL` dan tidak dihitung sebagai lulus/patuh |
| Penyebut 0 pada rasio | `nullif(penyebut,0)` → rasio `NULL`, bukan error dan bukan 0 |
| Tidak ada baris anak (left join) | Count & total porsi/biaya = `0` (memang tidak ada kejadian), tetapi rata-rata/max terukur (temperatur, kecepatan) tetap `NULL` — "tidak terukur" dibedakan dari angka 0 (`int_delivery_trips`) |
| Baris yatim tanpa pasangan wajib (inner join) | Baris dikeluarkan dari model hilir (mis. pengukuran tanpa penerima manfaat, distribusi tanpa shipment) — tidak terhitung di fact/mart, bukan diisi nilai karangan |
| Kode status di luar daftar | Test `accepted_values` menggagalkan build (acceptance/receipt/mutation/severity/status gizi/status karyawan & supplier) |
| Duplikat kunci/grain | Test `unique` / `unique_combination_of_columns` menggagalkan build — duplikat tidak digabung diam-diam; sumber harus diperbaiki lalu load diulang |
| Konflik satu titik → banyak SPPG | `int_point_directory`: diambil satu baris deterministik per titik distribusi — urut `stop_sequence` terkecil, lalu `route_id`, lalu `service_unit_id` |
| Konflik scorecard beberapa periode | `mart_quality_compliance`: diambil periode **terbaru** (`evaluation_period desc`) per SPPG |
| Dimensi junk | `distinct` kombinasi nilai (`dim_complaint_category`, `dim_scorecard_grade`, `dim_evaluation_period`) |

### 4. Strategi pemuatan dan perubahan data saat load

| Aspek | Strategi yang ditentukan |
|---|---|
| Cakupan | **Muat ulang penuh (full-refresh replace)** di semua layer: raw file/API `CREATE OR REPLACE TABLE` (`loaders/duckdb_loader.py`), raw OLTP dlt `write_disposition="replace"` (`sources/oltp_sources.py`), staging/intermediate `view` dihitung ulang, marts `table` dibangun ulang |
| Kapan dijalankan | Batch terjadwal Prefect `mbg-etl-daily` tiap hari 02:00 `Asia/Jakarta` (`etl_scheduler`, batas 1 run paralel); manual via `docker compose run --rm etl_pipeline`, `prefect deployment run`, atau bootstrap pertama kali |
| Data/periode terpilih tiap load | **Seluruh isi sumber saat load berjalan**, tanpa jendela tanggal: semua tabel & baris ketiga OLTP, seluruh CSV/XLSX di `sources/`, API dengan cakupan tetap (9 stasiun BMKG, provinsi+regency wilayah, 3 kode OpenFoodFacts, query Search-a-licious). API selalu di-fetch segar pada tiap run (`force_refresh_apis=True` sebagai default flow) |
| Alasan pemilihan strategi | Data kecil (±110k baris fact, warehouse ±54 MB) dan sumber lokal bertipe tabel penuh, sehingga replace total murah dan selalu selesai jauh di dalam jendela malam; kebutuhan bisnis adalah potret harian per 02:00, bukan latensi menit; kesederhanaan ini juga membuat rerun aman (idempotent) |
| Catatan baru | Ikut termuat karena snapshot sumber diganti utuh lalu view/table dbt dibangun ulang |
| Perubahan catatan lama | **Ditiban snapshot terbaru**: tidak ada CDC/SCD — warehouse adalah potret terkini, bukan histori versi. `beneficiary_mutation_history` tetap dimuat ke raw/staging untuk audit, tetapi tidak dibentuk menjadi dimensi historis |
| Penghapusan/pembatalan sumber | Terpropagasi pada load berikutnya: baris terhapus hilang dari raw sampai mart (termasuk histori yang sempat termuat); status pembatalan/penolakan mengalir sebagai nilai status (`rejected`, `rejected_by_recipient`) dan terhitung pada KPI terkait |
| Pengulangan load | Aman & idempotent: replace penuh menghasilkan warehouse yang sama persis; test `unique` menangkap duplikat; `--limit 1` scheduler dan lock file DuckDB mencegah dua penulis bersamaan |

### 5. Contoh sebelum–sesudah (data warehouse saat ini)

**a. String kosong & resolusi komplain** — sebelum: `raw_files.crm_complaints`

| ticket_id | resolved_at (raw) | Sesudah: `stg_files__crm_complaints` | Sesudah: `int_complaints` |
|---|---|---|---|
| `TKT-2026-0004` | `''` (kosong) | `NULL` | `resolution_hours = NULL`, `is_resolved = false` |
| `TKT-2026-0001` | terisi | `timestamptz` valid | `resolution_hours = 30.0` jam |

**b. BMI** — sebelum: `raw_sipgn_penerima_manfaat.anthropometric_measurements`

| id | weight_kg | height_cm | nutritional_status | Sesudah: `int_beneficiary_nutrition` |
|---|---|---|---|---|
| `477a850b-…932a6` | 29.53 | 160.34 | `severely_underweight` | `bmi = 29.53/(1.6034)² = 11.49`, `is_underweight = true` |

**c. Yield & biaya produksi** — sesudah: `int_production_batches`

| production_batch_code | target_portions | portions_produced | → portions_variance | → yield_ratio | → ingredient_cost | → cost_per_portion |
|---|---|---|---|---|---|---|
| `BATCH-20261114-011` | 2308 | 2248 | 60 | 0.9740 | 11,804,391.09 | 5,251.06 |

**d. Mutasi inventori bertanda** — sebelum: `quantity = 0.834`, `mutation_type = damaged`, `unit_price = 9823.57`

| Sesudah: `int_inventory_movements` | Nilai |
|---|---|
| `signed_quantity` | −0.834 (selain `inbound` selalu negatif) |
| `movement_value` | 0.834 × 9823.57 = 8,192.86 |

**e. Rasio penerimaan pengiriman** — sesudah: `int_delivery_trips`

| delivery_order_id | portions_loaded | portions_received | → received_ratio | → on_time_trip |
|---|---|---|---|---|
| `022efff4-…496ed` | 1893 | 1449 | 0.7655 | `false` (ada insiden delay) |

**f. Nutrisi menu per porsi** — sebelum: komposisi bahan & seed nutrisi per-100g (`ingredient_nutrition`)

| menu_id | bahan | Sesudah: `int_menu_nutrition` (Σ qty × per-100g/100) |
|---|---|---|
| `05ac9346-…c4a44` | 5 bahan, total 249.0 g | `calories_kcal = 634.2`, `protein_g = 17.8` |

**g. Kepatuhan scorecard** — sesudah: `int_partner_scorecards`

| sppg_code | hygiene | on_time_pct | nutrition_pct | grade | → is_compliant |
|---|---|---|---|---|---|
| `SPPG-1271-001` | 74.4 | 83.2 | 83.3 | C | `false` (ketiga skor harus ≥90) |
