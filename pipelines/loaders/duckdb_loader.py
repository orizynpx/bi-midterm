from __future__ import annotations

import os
from pathlib import Path

import duckdb
import polars as pl

DEFAULT_DUCKDB_PATH = "data/warehouse.duckdb"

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


def load_dataframe(
    df: pl.DataFrame,
    schema: str,
    table: str,
    duckdb_path: Path | None = None,
) -> int:
    """Idempotently land a Polars DataFrame into a DuckDB raw schema."""
    target = duckdb_path or get_duckdb_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    cols_ddl = ", ".join(f'"{name}" {_duckdb_type(dtype)}' for name, dtype in df.schema.items())
    placeholders = ", ".join(["?"] * len(df.columns))
    with duckdb.connect(str(target)) as conn:
        conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        conn.execute(f'CREATE OR REPLACE TABLE "{schema}"."{table}" ({cols_ddl})')
        if df.height > 0:
            conn.executemany(
                f'INSERT INTO "{schema}"."{table}" VALUES ({placeholders})',
                df.rows(),
            )
    return df.height
