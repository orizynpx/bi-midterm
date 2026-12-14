#!/bin/sh
# One-time first-boot bootstrap:
#   1. seed the three SIPGN OLTP databases
#   2. run the ETL/dbt pipeline to build the DuckDB warehouse
#   3. write a marker so future `docker compose up -d` runs skip this work
#
# The marker lives in the `bootstrap_state` volume. Removing the volumes
# (`docker compose down -v`) or setting FORCE_BOOTSTRAP=true re-runs the
# bootstrap.

set -eu

marker=/state/bootstrap-complete

if [ "${FORCE_BOOTSTRAP:-false}" = "true" ]; then
  echo "FORCE_BOOTSTRAP=true: clearing the bootstrap marker."
  rm -f "$marker"
fi

if [ -f "$marker" ]; then
  echo "Bootstrap already complete; skipping OLTP seeding and ETL."
  exit 0
fi

echo "First boot detected: seeding the OLTP databases..."
python scripts/seed_all.py

echo "First boot detected: running the ETL / dbt pipeline..."
python -m pipelines.flows.etl_pipeline

mkdir -p "$(dirname "$marker")"
touch "$marker"
echo "Bootstrap complete. Future 'docker compose up -d' runs will skip seeding and ETL."
