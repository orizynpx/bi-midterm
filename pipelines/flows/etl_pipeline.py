"""End-to-end ETL entrypoint for the MBG data warehouse.

Run with::

    uv run python -m pipelines.flows.etl_pipeline

The flow performs three stages:

1. Land the file sources (CRM complaints and SPPG partner scorecards).
2. Land the API sources (wilayah, BMKG, Search-a-licious, OpenFoodFacts).
3. Land the SIPGN OLTP extracts and run ``dbt deps`` + ``dbt build``.

The OLTP stage currently uses deterministic synthetic data because the
Postgres containers are not available in every environment. Replace
``load_synthetic_oltp`` with the Postgres extractor when the Docker stack is
available; the raw schema contract stays the same.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from prefect import flow, task
from prefect.logging import get_run_logger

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
from pipelines.sources.synthetic_sources import (
    load_distribusi,
    load_penerima_manfaat,
    load_produksi,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DBT_PROJECT_DIR = PROJECT_ROOT / "dbt_project"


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
    logger = get_run_logger()
    tail = "\n".join(result.stdout.splitlines()[-lines:])
    if tail:
        logger.info(tail)


@task
def land_file_sources() -> dict[str, int]:
    logger = get_run_logger()
    counts = {
        "raw_files.crm_complaints": load_dataframe(
            extract_crm_complaints(), "raw_files", "crm_complaints"
        ),
        "raw_files.sppg_partner_scorecard": load_dataframe(
            extract_sppg_scorecard(), "raw_files", "sppg_partner_scorecard"
        ),
    }
    logger.info("Landed file sources: %s", counts)
    return counts


@task(retries=2, retry_delay_seconds=10)
def land_api_sources(force_refresh: bool = False) -> dict[str, int]:
    logger = get_run_logger()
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
    logger.info("Landed API sources: %s", counts)
    return counts


@task
def land_synthetic_oltp() -> dict[str, int]:
    """Stand-in extractor for the three Postgres OLTP databases."""
    logger = get_run_logger()
    counts = {
        **{f"raw_sipgn_produksi.{t}": c for t, c in load_produksi().items()},
        **{f"raw_sipgn_distribusi.{t}": c for t, c in load_distribusi().items()},
        **{
            f"raw_sipgn_penerima_manfaat.{t}": c
            for t, c in load_penerima_manfaat().items()
        },
    }
    logger.info("Landed SIPGN OLTP extracts: %s", counts)
    return counts


@task
def run_dbt() -> None:
    logger = get_run_logger()
    logger.info("Installing dbt packages")
    _run_dbt("deps")
    logger.info("Running dbt build")
    result = _run_dbt("build")
    _log_dbt_tail(result)


@flow(name="mbg-etl-pipeline", log_prints=True)
def etl_pipeline(force_refresh_apis: bool = False) -> dict[str, object]:
    logger = get_run_logger()

    file_counts = land_file_sources()
    api_counts = land_api_sources(force_refresh=force_refresh_apis)
    oltp_counts = land_synthetic_oltp()
    run_dbt()

    summary = {
        "file_sources": file_counts,
        "api_sources": api_counts,
        "oltp_sources": oltp_counts,
        "dbt": "build completed",
    }
    logger.info("ETL pipeline finished: %s", summary)
    return summary


if __name__ == "__main__":
    etl_pipeline()
