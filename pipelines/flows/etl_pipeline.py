"""End-to-end ETL entrypoint for the MBG data warehouse.

Run with::

    uv run python -m pipelines.flows.etl_pipeline

The flow performs three stages:

1. Land the file sources (CRM complaints and SPPG partner scorecards).
2. Land the API sources (wilayah, BMKG, Search-a-licious, OpenFoodFacts).
3. Extract the three SIPGN Postgres OLTP databases into DuckDB raw schemas,
   then run ``dbt deps`` + ``dbt build``.

Postgres is the source of truth. The deterministic synthetic generator is only
used when ``USE_SYNTHETIC_OLTP=true`` or when Postgres cannot be reached and
``ALLOW_SYNTHETIC_FALLBACK=true`` (the default for local runs without Docker).
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path

from prefect import flow, task

from pipelines.loaders.duckdb_loader import load_dataframe
from pipelines.sources.api_sources import (
    extract_bmkg_weather_all,
    extract_openfoodfacts,
    extract_searchalicious,
    extract_wilayah_indonesia,
)
from pipelines.sources.file_sources import (
    extract_crm_complaints,
    extract_sppg_scorecard,
)
from pipelines.sources.oltp_sources import (
    extract_distribusi_oltp,
    extract_penerima_manfaat_oltp,
    extract_produksi_oltp,
)
from pipelines.sources.synthetic_sources import (
    load_distribusi,
    load_penerima_manfaat,
    load_produksi,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DBT_PROJECT_DIR = PROJECT_ROOT / "dbt_project"
LOGGER = logging.getLogger(__name__)


def _env_flag(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _dbt_dir(env_var: str, default: Path) -> Path:
    return Path(os.environ.get(env_var) or default)


def _run_dbt(*args: str) -> subprocess.CompletedProcess[str]:
    """Run a dbt command, streaming the tail of its output on failure."""
    dbt_bin = shutil.which("dbt")
    if dbt_bin is None:
        raise RuntimeError(
            "dbt executable not found on PATH. Run via `uv run` or activate "
            "the project virtualenv first."
        )

    project_dir = _dbt_dir("DBT_PROJECT_DIR", DEFAULT_DBT_PROJECT_DIR)
    profiles_dir = _dbt_dir("DBT_PROFILES_DIR", project_dir)
    command = [
        dbt_bin,
        *args,
        "--project-dir",
        str(project_dir),
        "--profiles-dir",
        str(profiles_dir),
    ]
    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).splitlines()[-40:])
        raise RuntimeError(f"`{' '.join(command)}` failed:\n{tail}")
    return result


def _log_dbt_tail(result: subprocess.CompletedProcess[str], lines: int = 8) -> None:
    tail = "\n".join(result.stdout.splitlines()[-lines:])
    if tail:
        LOGGER.info(tail)


@task
def land_file_sources() -> dict[str, int]:
    counts = {
        "raw_files.crm_complaints": load_dataframe(
            extract_crm_complaints(), "raw_files", "crm_complaints"
        ),
        "raw_files.sppg_partner_scorecard": load_dataframe(
            extract_sppg_scorecard(), "raw_files", "sppg_partner_scorecard"
        ),
    }
    LOGGER.info("Landed file sources: %s", counts)
    return counts


@task(retries=2, retry_delay_seconds=10)
def land_api_sources(force_refresh: bool = False) -> dict[str, int]:
    datasets = {
        "wilayah_indonesia": extract_wilayah_indonesia(force_refresh),
        "bmkg_weather": extract_bmkg_weather_all(force_refresh),
        "searchalicious": extract_searchalicious(force_refresh=force_refresh),
        "openfoodfacts_nutrition": extract_openfoodfacts(force_refresh=force_refresh),
    }
    counts = {
        f"raw_apis.{name}": load_dataframe(frame, "raw_apis", name)
        for name, frame in datasets.items()
    }
    LOGGER.info("Landed API sources: %s", counts)
    return counts


@task
def land_postgres_oltp() -> dict[str, int]:
    counts: dict[str, int] = {}
    for prefix, extractor in (
        ("raw_sipgn_produksi", extract_produksi_oltp),
        ("raw_sipgn_distribusi", extract_distribusi_oltp),
        ("raw_sipgn_penerima_manfaat", extract_penerima_manfaat_oltp),
    ):
        domain_counts = extractor()
        counts.update({f"{prefix}.{table}": rows for table, rows in domain_counts.items()})
    LOGGER.info("Extracted SIPGN OLTP databases from Postgres")
    return counts


@task
def land_synthetic_oltp() -> dict[str, int]:
    """Fallback extractor that writes the simulation straight to DuckDB."""
    counts = {
        **{f"raw_sipgn_produksi.{t}": c for t, c in load_produksi().items()},
        **{f"raw_sipgn_distribusi.{t}": c for t, c in load_distribusi().items()},
        **{
            f"raw_sipgn_penerima_manfaat.{t}": c
            for t, c in load_penerima_manfaat().items()
        },
    }
    LOGGER.info("Landed synthetic SIPGN fallback: %s", counts)
    return counts


@task
def run_dbt() -> None:
    project_dir = _dbt_dir("DBT_PROJECT_DIR", DEFAULT_DBT_PROJECT_DIR)
    packages_dir = project_dir / "dbt_packages" / "dbt_utils"
    if packages_dir.exists():
        LOGGER.info("dbt packages already installed; skipping dbt deps")
    else:
        LOGGER.info("Installing dbt packages")
        _run_dbt("deps")
    LOGGER.info("Running dbt build")
    result = _run_dbt("build")
    _log_dbt_tail(result)


@flow(name="mbg-etl-pipeline", log_prints=True)
def etl_pipeline(force_refresh_apis: bool = False) -> dict[str, object]:

    file_counts = land_file_sources()
    api_counts = land_api_sources(force_refresh=force_refresh_apis)

    if _env_flag("USE_SYNTHETIC_OLTP", False):
        LOGGER.warning("USE_SYNTHETIC_OLTP=true: bypassing Postgres OLTP extraction")
        oltp_counts = land_synthetic_oltp()
        oltp_source = "synthetic"
    else:
        try:
            oltp_counts = land_postgres_oltp()
            oltp_source = "postgres"
        except Exception:
            if not _env_flag("ALLOW_SYNTHETIC_FALLBACK", True):
                raise
            LOGGER.exception(
                "Postgres OLTP extraction failed; falling back to the synthetic "
                "generator because ALLOW_SYNTHETIC_FALLBACK is enabled"
            )
            oltp_counts = land_synthetic_oltp()
            oltp_source = "synthetic_fallback"

    run_dbt()

    summary = {
        "file_sources": file_counts,
        "api_sources": api_counts,
        "oltp_source": oltp_source,
        "oltp_sources": oltp_counts,
        "dbt": "build completed",
    }
    LOGGER.info("ETL pipeline finished: %s", summary)
    return summary


if __name__ == "__main__":
    etl_pipeline()
