"""Extract the three SIPGN OLTP databases into DuckDB raw schemas with dlt.

The dashboard warehouse must be loaded from Postgres, not from the synthetic
generator. ``etl_pipeline`` calls these functions by default; the direct
Polars-to-DuckDB generator remains available behind ``USE_SYNTHETIC_OLTP=true``
for environments without Docker.
"""

from __future__ import annotations

import os

import duckdb
import dlt
from dlt.sources.sql_database import sql_database

from pipelines.loaders.duckdb_loader import (
    STORAGE_COMPAT_VERSION,
    ensure_storage_compatibility,
    get_duckdb_path,
)

DEFAULT_DATABASES = {
    "PG_DB_PRODUKSI": "sipgn_produksi",
    "PG_DB_DISTRIBUSI": "sipgn_distribusi",
    "PG_DB_PENERIMA_MANFAAT": "sipgn_penerima_manfaat",
}


def _pg_credentials(db_env: str, host_env: str, port_env: str) -> dict:
    return {
        "drivername": "postgresql+psycopg2",
        "database": os.getenv(db_env, DEFAULT_DATABASES.get(db_env, "")),
        "username": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD", "password"),
        "host": os.getenv(host_env, "localhost"),
        "port": int(os.getenv(port_env, "5432")),
    }


def _prepare_warehouse(path) -> None:
    """Create a v1.5 DuckDB file when missing so Metabase can read it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.stat().st_size == 0:
        with duckdb.connect(
            str(path), config={"storage_compatibility_version": STORAGE_COMPAT_VERSION}
        ):
            pass
    else:
        ensure_storage_compatibility(path)


def _table_counts(duckdb_path, schema_name: str) -> dict[str, int]:
    with duckdb.connect(str(duckdb_path), read_only=True) as conn:
        rows = conn.execute(
            "select table_name from information_schema.tables "
            "where table_schema = ? order by table_name",
            [schema_name],
        ).fetchall()
        return {
            table_name: conn.execute(
                f'select count(*) from "{schema_name}"."{table_name}"'
            ).fetchone()[0]
            for (table_name,) in rows
            if not table_name.startswith("_dlt")
        }


def extract_load_oltp_domain(
    db_env: str, schema_name: str, host_env: str, port_env: str
) -> dict[str, int]:
    """Full-refresh one OLTP database into its DuckDB raw schema."""
    credentials = _pg_credentials(db_env, host_env, port_env)
    duckdb_path = get_duckdb_path()
    _prepare_warehouse(duckdb_path)

    pipeline = dlt.pipeline(
        pipeline_name=f"extract_{schema_name}",
        destination=dlt.destinations.duckdb(str(duckdb_path)),
        dataset_name=schema_name,
    )

    source = sql_database(credentials, backend="pyarrow")
    for resource in source.resources.values():
        resource.apply_hints(write_disposition="replace")

    pipeline.run(source)
    return _table_counts(duckdb_path, schema_name)


def extract_produksi_oltp() -> dict[str, int]:
    return extract_load_oltp_domain(
        "PG_DB_PRODUKSI",
        "raw_sipgn_produksi",
        "PG_HOST_PRODUKSI",
        "PG_PORT_PRODUKSI",
    )


def extract_distribusi_oltp() -> dict[str, int]:
    return extract_load_oltp_domain(
        "PG_DB_DISTRIBUSI",
        "raw_sipgn_distribusi",
        "PG_HOST_DISTRIBUSI",
        "PG_PORT_DISTRIBUSI",
    )


def extract_penerima_manfaat_oltp() -> dict[str, int]:
    return extract_load_oltp_domain(
        "PG_DB_PENERIMA_MANFAAT",
        "raw_sipgn_penerima_manfaat",
        "PG_HOST_PENERIMA_MANFAAT",
        "PG_PORT_PENERIMA_MANFAAT",
    )
