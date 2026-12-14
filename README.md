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
