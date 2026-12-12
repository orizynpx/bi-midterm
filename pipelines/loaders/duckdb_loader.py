from __future__ import annotations

import logging
import os
from pathlib import Path

import duckdb
import polars as pl

DEFAULT_DUCKDB_PATH = "data/warehouse.duckdb"

# Metabase's DuckDB driver bundles DuckDB 1.5.6, which only reads storage
# versions 64-68. DuckDB 2.x creates storage version 69 by default, so the
# warehouse must be created (and kept) at the v1.5 storage format.
STORAGE_COMPAT_VERSION = "v1.5.0"

_COMPATIBILITY_CHECKED: set[Path] = set()
_LOGGER = logging.getLogger(__name__)

_POLARS_TO_DUCKDB = {
    pl.Boolean: "BOOLEAN",
    pl.Int8: "TINYINT",
    pl.Int16: "SMALLINT",
    pl.Int32: "INTEGER",
    pl.Int64: "BIGINT",
    pl.UInt8: "UTINYINT",
    pl.UInt16: "USMALLINT",
    pl.UInt32: "UINTEGER",
    pl.UInt64: "UBIGINT",
    pl.Float32: "FLOAT",
    pl.Float64: "DOUBLE",
    pl.Date: "DATE",
    pl.Datetime: "TIMESTAMPTZ",
    pl.Time: "TIME",
    pl.Binary: "BLOB",
}


def get_duckdb_path() -> Path:
    return Path(os.environ.get("DUCKDB_PATH", DEFAULT_DUCKDB_PATH))


def _duckdb_type(dtype: pl.DataType) -> str:
    return _POLARS_TO_DUCKDB.get(type(dtype), "VARCHAR")


def _storage_version(conn: duckdb.DuckDBPyConnection) -> str | None:
    row = conn.execute(
        "SELECT tags['storage_version'] FROM duckdb_databases() "
        "WHERE database_name = current_database()"
    ).fetchone()
    return str(row[0]) if row and row[0] is not None else None


def _needs_storage_rewrite(version: str | None) -> bool:
    if version is None or not version.startswith("v"):
        return False
    major = version[1:].split(".", 1)[0]
    return major.isdigit() and int(major) >= 2


def ensure_storage_compatibility(duckdb_path: Path | None = None) -> None:
    """Rewrite a DuckDB 2.x warehouse into the v1.5 storage format.

    DuckDB 2.x can read and write a v1.5 file without upgrading it, so this
    conversion is only needed for files created before the compatibility
    setting was added. New files are created directly at v1.5.
    """
    target = duckdb_path or get_duckdb_path()
    if not target.exists() or target.stat().st_size == 0:
        return

    wal_path = Path(f"{target}.wal")
    if wal_path.exists():
        # Let DuckDB replay pending WAL writes before copying the database.
        with duckdb.connect(str(target)):
            pass

    with duckdb.connect(str(target), read_only=True) as conn:
        current = _storage_version(conn)
    if not _needs_storage_rewrite(current):
        return

    compat_path = target.with_name(f"{target.name}.compat")
    compat_wal = Path(f"{compat_path}.wal")
    compat_path.unlink(missing_ok=True)
    compat_wal.unlink(missing_ok=True)

    target_sql = str(target).replace("'", "''")
    compat_sql = str(compat_path).replace("'", "''")
    _LOGGER.info(
        "Rewriting %s from DuckDB storage %s to %s for Metabase compatibility",
        target,
        current,
        STORAGE_COMPAT_VERSION,
    )

    with duckdb.connect() as conn:
        conn.execute(f"ATTACH '{target_sql}' AS src (READ_ONLY)")
        conn.execute(
            f"ATTACH '{compat_sql}' AS dst "
            f"(STORAGE_VERSION '{STORAGE_COMPAT_VERSION}')"
        )
        conn.execute("COPY FROM DATABASE src TO dst")
        conn.execute("CHECKPOINT dst")
        conn.execute("DETACH dst")
        conn.execute("DETACH src")

    os.replace(compat_path, target)
    wal_path.unlink(missing_ok=True)


def _ensure_compatibility_once(target: Path) -> None:
    key = target.resolve()
    if key in _COMPATIBILITY_CHECKED:
        return
    ensure_storage_compatibility(target)
    _COMPATIBILITY_CHECKED.add(key)


def load_dataframe(
    df: pl.DataFrame,
    schema: str,
    table: str,
    duckdb_path: Path | None = None,
) -> int:
    """Idempotently land a Polars DataFrame into a DuckDB raw schema."""
    target = duckdb_path or get_duckdb_path()
    _ensure_compatibility_once(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    cols_ddl = ", ".join(f'"{name}" {_duckdb_type(dtype)}' for name, dtype in df.schema.items())
    placeholders = ", ".join(["?"] * len(df.columns))
    with duckdb.connect(
        str(target),
        config={"storage_compatibility_version": STORAGE_COMPAT_VERSION},
    ) as conn:
        conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        conn.execute(f'CREATE OR REPLACE TABLE "{schema}"."{table}" ({cols_ddl})')
        if df.height > 0:
            conn.executemany(
                f'INSERT INTO "{schema}"."{table}" VALUES ({placeholders})',
                df.rows(),
            )
    return df.height
