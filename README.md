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

```bash
# 1. Start the source databases
docker compose up -d \
  pg_sipgn_produksi pg_sipgn_distribusi pg_sipgn_penerima_manfaat

# 2. Populate the OLTP databases (50 SPPG x 30 days by default)
docker compose run --rm oltp_seeder

# 3. Extract with dlt and build the warehouse with dbt
docker compose up -d etl_pipeline

# 4. Metabase
open http://localhost:3000
```

When adding the DuckDB data source in Metabase, use `/data/warehouse.duckdb`
and enable the driver's **Read Only** option. The bind mount is already
read-only; the driver flag prevents DuckDB from attempting a write lock.

Scale can be changed in `compose.yaml` or with environment variables
(`SIM_SPPG_COUNT`, `SIM_DAYS`, `SIM_BENEFICIARIES_PER_INSTITUTION`).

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
