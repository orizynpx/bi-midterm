from __future__ import annotations

from pathlib import Path

import polars as pl

SOURCES_DIR = Path(__file__).resolve().parents[2] / "sources"


def extract_crm_complaints(sources_dir: Path = SOURCES_DIR) -> pl.DataFrame:
    return pl.read_csv(sources_dir / "crm_tiket_pengaduan_publik_raw.csv")


def extract_sppg_scorecard(sources_dir: Path = SOURCES_DIR) -> pl.DataFrame:
    return pl.read_excel(sources_dir / "Scorecard_Evaluasi_Mitra_SPPG_2026-S2.xlsx")
