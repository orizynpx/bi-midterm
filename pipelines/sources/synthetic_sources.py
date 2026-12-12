"""Synthetic SIPGN OLTP data.

The generator is the fallback used when the Postgres OLTP databases are not
reachable. It produces deterministic, referentially consistent records for the
three SIPGN databases at a student-project scale (50 SPPG x 30 days).

The primary ETL path extracts the same tables from Postgres via
``pipelines.sources.oltp_sources``.

Run with::

    uv run python -m pipelines.sources.synthetic_sources --domain produksi
    uv run python -m pipelines.sources.synthetic_sources --domain all
"""

from __future__ import annotations

import argparse
from pathlib import Path

import polars as pl

from pipelines.loaders.duckdb_loader import load_dataframe
from pipelines.sources.simulation import Simulation, SimulationConfig, build_simulation
from pipelines.sources.simulation.tables_distribusi import (
    generate_distribusi_tables as _generate_distribusi,
)
from pipelines.sources.simulation.tables_penerima import (
    generate_penerima_manfaat_tables as _generate_penerima,
)
from pipelines.sources.simulation.tables_produksi import (
    generate_produksi_tables as _generate_produksi,
)

__all__ = [
    "SimulationConfig",
    "generate_distribusi_tables",
    "generate_penerima_manfaat_tables",
    "generate_produksi_tables",
    "load_distribusi",
    "load_penerima_manfaat",
    "load_produksi",
]


def generate_produksi_tables(
    sim: Simulation | None = None, config: SimulationConfig | None = None
) -> dict[str, pl.DataFrame]:
    return _generate_produksi(sim or build_simulation(config))


def generate_distribusi_tables(
    sim: Simulation | None = None, config: SimulationConfig | None = None
) -> dict[str, pl.DataFrame]:
    return _generate_distribusi(sim or build_simulation(config))


def generate_penerima_manfaat_tables(
    sim: Simulation | None = None, config: SimulationConfig | None = None
) -> dict[str, pl.DataFrame]:
    return _generate_penerima(sim or build_simulation(config))


def _load(
    tables: dict[str, pl.DataFrame], schema: str, duckdb_path: Path | None
) -> dict[str, int]:
    return {
        table: load_dataframe(frame, schema, table, duckdb_path)
        for table, frame in tables.items()
    }


def load_produksi(duckdb_path: Path | None = None) -> dict[str, int]:
    return _load(generate_produksi_tables(), "raw_sipgn_produksi", duckdb_path)


def load_distribusi(duckdb_path: Path | None = None) -> dict[str, int]:
    return _load(generate_distribusi_tables(), "raw_sipgn_distribusi", duckdb_path)


def load_penerima_manfaat(duckdb_path: Path | None = None) -> dict[str, int]:
    return _load(
        generate_penerima_manfaat_tables(),
        "raw_sipgn_penerima_manfaat",
        duckdb_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic SIPGN raw data")
    parser.add_argument(
        "--domain",
        choices=["produksi", "distribusi", "penerima_manfaat", "all"],
        default="all",
    )
    parser.add_argument("--sppg", type=int, default=None, help="Number of SPPG units")
    parser.add_argument("--days", type=int, default=None, help="Number of operating days")
    args = parser.parse_args()

    base = SimulationConfig.from_env()
    config = SimulationConfig(
        sppg_count=args.sppg or base.sppg_count,
        days=args.days or base.days,
        institutions_per_sppg=base.institutions_per_sppg,
        beneficiaries_per_institution=base.beneficiaries_per_institution,
        seed=base.seed,
        end_date=base.end_date,
    )
    sim = build_simulation(config)

    if args.domain in {"produksi", "all"}:
        for table, count in _load(
            generate_produksi_tables(sim), "raw_sipgn_produksi", None
        ).items():
            print(f"raw_sipgn_produksi.{table}: {count} rows")
    if args.domain in {"distribusi", "all"}:
        for table, count in _load(
            generate_distribusi_tables(sim), "raw_sipgn_distribusi", None
        ).items():
            print(f"raw_sipgn_distribusi.{table}: {count} rows")
    if args.domain in {"penerima_manfaat", "all"}:
        for table, count in _load(
            generate_penerima_manfaat_tables(sim),
            "raw_sipgn_penerima_manfaat",
            None,
        ).items():
            print(f"raw_sipgn_penerima_manfaat.{table}: {count} rows")


if __name__ == "__main__":
    main()
