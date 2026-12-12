"""Seed the three SIPGN Postgres OLTP databases from the simulation.

The seeder rebuilds the schema from the DDL files, then bulk-loads every table
with COPY. Running it repeatedly is safe: the public schema is recreated first.

Usage::

    uv run python scripts/seed_all.py
    uv run python scripts/seed_all.py --sppg 30 --days 14
"""

from __future__ import annotations

import argparse
import io
import os
from dataclasses import replace
from pathlib import Path

import psycopg2

from pipelines.sources.simulation import SimulationConfig, generate_all_tables

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DDL_DIR = PROJECT_ROOT / "scripts"

DOMAIN_CONFIG = {
    "produksi": {
        "db_env": "PG_DB_PRODUKSI",
        "host_env": "PG_HOST_PRODUKSI",
        "port_env": "PG_PORT_PRODUKSI",
        "default_db": "sipgn_produksi",
        "default_port": "5433",
        "ddl": DDL_DIR / "sipgn_produksi_ddl.sql",
        "tables": [
            "service_units",
            "users",
            "suppliers",
            "raw_ingredients",
            "menus",
            "menu_compositions",
            "kitchen_equipment",
            "production_plans",
            "ingredient_receipts",
            "ingredient_receipt_details",
            "stock_mutations",
            "production_realizations",
            "production_ingredient_usages",
            "quality_inspections",
            "batch_packaging",
            "production_waste",
        ],
    },
    "distribusi": {
        "db_env": "PG_DB_DISTRIBUSI",
        "host_env": "PG_HOST_DISTRIBUSI",
        "port_env": "PG_PORT_DISTRIBUSI",
        "default_db": "sipgn_distribusi",
        "default_port": "5434",
        "ddl": DDL_DIR / "sipgn_distribusi_ddl.sql",
        "tables": [
            "fleet_vehicles",
            "couriers",
            "distribution_points",
            "routes",
            "route_stops",
            "container_assets",
            "delivery_orders",
            "shipment_loads",
            "tracking_logs",
            "handovers",
            "distribution_incidents",
            "container_returns",
            "container_return_details",
        ],
    },
    "penerima_manfaat": {
        "db_env": "PG_DB_PENERIMA_MANFAAT",
        "host_env": "PG_HOST_PENERIMA_MANFAAT",
        "port_env": "PG_PORT_PENERIMA_MANFAAT",
        "default_db": "sipgn_penerima_manfaat",
        "default_port": "5435",
        "ddl": DDL_DIR / "sipgn_penerima_manfaat_ddl.sql",
        "tables": [
            "recipient_institutions",
            "target_groups",
            "field_officers",
            "beneficiaries",
            "allergies_restrictions",
            "shipment_receipts",
            "daily_distributions",
            "consumption_feedback",
            "anthropometric_measurements",
            "health_incident_reports",
            "beneficiary_mutation_history",
        ],
    },
}

# tracking_logs uses BIGSERIAL, so its id is assigned by Postgres.
SERIAL_TABLES = {"tracking_logs"}


def _pg_uri(domain: dict) -> str:
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "password")
    database = os.getenv(domain["db_env"], domain["default_db"])
    host = os.getenv(domain["host_env"], "localhost")
    port = os.getenv(domain["port_env"], domain["default_port"])
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def _reset_schema(conn, ddl_path: Path) -> None:
    with conn.cursor() as cursor:
        cursor.execute("DROP SCHEMA IF EXISTS public CASCADE")
        cursor.execute("CREATE SCHEMA public")
    conn.commit()
    with conn.cursor() as cursor:
        cursor.execute(ddl_path.read_text(encoding="utf-8"))
    conn.commit()


def _copy_dataframe(conn, table: str, frame) -> int:
    if frame.width == 0:
        return 0
    columns = [column for column in frame.columns if column != "id" or table not in SERIAL_TABLES]
    buffer = io.StringIO()
    frame.select(columns).write_csv(buffer, include_header=False)
    buffer.seek(0)
    column_list = ", ".join(f'"{column}"' for column in columns)
    with conn.cursor() as cursor:
        cursor.copy_expert(
            f'COPY "{table}" ({column_list}) FROM STDIN WITH (FORMAT csv)',
            buffer,
        )
    conn.commit()
    return frame.height


def seed_domain(domain_name: str, tables: dict, reset: bool = True) -> dict[str, int]:
    domain = DOMAIN_CONFIG[domain_name]
    uri = _pg_uri(domain)
    counts: dict[str, int] = {}
    conn = psycopg2.connect(uri)
    try:
        if reset:
            _reset_schema(conn, domain["ddl"])
        for table in domain["tables"]:
            counts[table] = _copy_dataframe(conn, table, tables[table])
    finally:
        conn.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed SIPGN OLTP databases")
    parser.add_argument("--sppg", type=int, default=None)
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--beneficiaries", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Append to existing tables instead of rebuilding the schema.",
    )
    args = parser.parse_args()

    base = SimulationConfig.from_env()
    config = replace(
        base,
        sppg_count=args.sppg or base.sppg_count,
        days=args.days or base.days,
        beneficiaries_per_institution=(
            args.beneficiaries or base.beneficiaries_per_institution
        ),
        seed=args.seed or base.seed,
    )

    print(
        "Simulating "
        f"{config.sppg_count} SPPG x {config.days} days, "
        f"{config.institution_count} institutions, "
        f"{config.beneficiary_count} sampled beneficiaries"
    )
    _, domains = generate_all_tables(config)

    total = 0
    for domain_name in ("produksi", "distribusi", "penerima_manfaat"):
        counts = seed_domain(
            domain_name, domains[domain_name], reset=not args.no_reset
        )
        domain_total = sum(counts.values())
        total += domain_total
        print(f"\n{domain_name}: {domain_total:,} rows")
        for table, count in counts.items():
            print(f"  {table:40s} {count:>9,}")
    print(f"\nTotal rows loaded: {total:,}")


if __name__ == "__main__":
    main()
