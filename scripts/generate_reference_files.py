"""Regenerate the file-based sources from the simulation layout.

The CRM complaint export and the SPPG partner scorecard are external files in
the design, not OLTP tables. This helper keeps them aligned with the SPPG codes
produced by the simulation.

Usage::

    uv run python scripts/generate_reference_files.py
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import polars as pl

from pipelines.sources.simulation import SimulationConfig, build_simulation
from pipelines.sources.simulation.reference import (
    COMPLAINT_CATEGORIES,
    COMPLAINT_CHANNELS,
    COMPLAINT_SEVERITIES,
)
from pipelines.sources.simulation.model import weighted_choice

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCES = PROJECT_ROOT / "sources"
COMPLAINT_COUNT_PER_SPPG = 6
EVALUATION_PERIODS = ("2026-S1", "2026-S2", "2026-S3")


def build_complaints(sim) -> pl.DataFrame:
    rng = random.Random(sim.config.seed + 404)
    rows = []
    ticket_number = 0
    for unit in sim.units:
        for _ in range(COMPLAINT_COUNT_PER_SPPG):
            ticket_number += 1
            day = rng.choice(sim.config.dates)
            created = datetime(
                day.year, day.month, day.day, rng.randint(7, 16), rng.randint(0, 59)
            )
            created_at = created.strftime("%Y-%m-%dT%H:%M:%SZ")
            category = rng.choice(COMPLAINT_CATEGORIES)
            severity = weighted_choice(rng, COMPLAINT_SEVERITIES)
            status = weighted_choice(
                rng, (("resolved", 0.70), ("in_progress", 0.20), ("open", 0.10))
            )
            resolved_at = ""
            if status == "resolved":
                resolved = created + timedelta(hours=rng.randint(3, 72))
                resolved_at = resolved.strftime("%Y-%m-%dT%H:%M:%SZ")
            rows.append(
                {
                    "ticket_id": f"TKT-2026-{ticket_number:04d}",
                    "created_at": created_at,
                    "sppg_code": unit.code,
                    "region_code": unit.region.code,
                    "channel": rng.choice(COMPLAINT_CHANNELS),
                    "category": category,
                    "severity": severity,
                    "status": status,
                    "resolved_at": resolved_at,
                    "description": (
                        f"{severity.capitalize()} {category.replace('_', ' ')} "
                        f"report for {unit.code} in {unit.region.city}."
                    ),
                }
            )
    return pl.DataFrame(rows)


def build_scorecards(sim, complaints: pl.DataFrame) -> pl.DataFrame:
    rng = random.Random(sim.config.seed + 505)
    complaint_counts = dict(
        complaints.group_by("sppg_code").len().iter_rows()
    )
    rows = []
    for unit in sim.units:
        base = 78 + (unit.index * 7) % 20
        for period_index, period in enumerate(EVALUATION_PERIODS):
            hygiene = min(100.0, base + period_index * 1.5 + rng.uniform(-4, 4))
            on_time = min(100.0, 82 + (unit.index * 5) % 17 + rng.uniform(-3, 3))
            nutrition = min(100.0, 84 + (unit.index * 3) % 15 + rng.uniform(-2, 2))
            score = (hygiene + on_time + nutrition) / 3
            grade = "A" if score >= 92 else ("B" if score >= 85 else ("C" if score >= 78 else "D"))
            rows.append(
                {
                    "sppg_code": unit.code,
                    "partner_name": unit.name,
                    "region_code": unit.region.code,
                    "evaluation_period": period,
                    "hygiene_score": round(hygiene, 1),
                    "on_time_delivery_pct": round(on_time, 1),
                    "nutrition_compliance_pct": round(nutrition, 1),
                    "complaint_count": complaint_counts.get(unit.code, 0) // len(EVALUATION_PERIODS),
                    "overall_grade": grade,
                    "evaluator_notes": (
                        "Consistent performance across the evaluation period"
                        if grade == "A"
                        else "Minor operational gaps; improvement plan agreed"
                        if grade == "B"
                        else "Follow-up audit scheduled"
                    ),
                }
            )
    return pl.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate file sources")
    parser.add_argument("--sppg", type=int, default=None)
    args = parser.parse_args()
    base = SimulationConfig.from_env()
    config = SimulationConfig(
        sppg_count=args.sppg or base.sppg_count,
        days=base.days,
        institutions_per_sppg=base.institutions_per_sppg,
        beneficiaries_per_institution=base.beneficiaries_per_institution,
        seed=base.seed,
        end_date=base.end_date,
    )
    sim = build_simulation(config)
    complaints = build_complaints(sim)
    scorecards = build_scorecards(sim, complaints)
    SOURCES.mkdir(parents=True, exist_ok=True)
    complaints.write_csv(SOURCES / "crm_tiket_pengaduan_publik_raw.csv")
    scorecards.write_excel(
        SOURCES / "Scorecard_Evaluasi_Mitra_SPPG_2026-S2.xlsx",
        worksheet="Scorecard",
        autofit=True,
    )
    print(f"crm complaints: {complaints.height} rows")
    print(f"partner scorecards: {scorecards.height} rows")


if __name__ == "__main__":
    main()
