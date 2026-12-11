"""Synthetic SIPGN OLTP data.

This module stands in for the Postgres OLTP databases until Docker is
available. It generates deterministic, referentially consistent records and
lands them in DuckDB ``raw_sipgn_*`` schemas using ``load_dataframe``.

Run with::

    uv run python -m pipelines.sources.synthetic_sources --domain produksi
    uv run python -m pipelines.sources.synthetic_sources --domain all
"""

from __future__ import annotations

import argparse
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import polars as pl

from pipelines.loaders.duckdb_loader import load_dataframe

REFERENCE_DATE = date(2026, 12, 11)
PRODUCTION_DATES = [date(2026, 12, 11), date(2026, 12, 12), date(2026, 12, 13)]


def _uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"bi_midterm/{key}"))


def _ts(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Reference data shared across systems
# ---------------------------------------------------------------------------

SERVICE_UNITS = [
    ("SPPG-3171-001", "Yayasan Gizi Nusantara", "3171", "Jl. Gambir Selatan No. 12, Jakarta Pusat", 320),
    ("SPPG-3172-002", "Koperasi Pangan Sejahtera", "3172", "Jl. Pluit Raya No. 8, Jakarta Utara", 280),
    ("SPPG-3173-003", "Mitra Dapur Sehat Mandiri", "3173", "Jl. Daan Mogot No. 44, Jakarta Barat", 300),
    ("SPPG-3273-001", "Yayasan Bakti Pangan Bandung", "3273", "Jl. Sukarasa No. 21, Bandung", 350),
    ("SPPG-3273-002", "Koperasi Tani & Dapur Jabar", "3273", "Jl. Gegerkalong Hilir No. 9, Bandung", 260),
    ("SPPG-3374-001", "Mitra Gizi Semarang", "3374", "Jl. Miroto No. 5, Semarang", 300),
    ("SPPG-3578-001", "Yayasan Pangan Surabaya", "3578", "Jl. Karang Pilang No. 17, Surabaya", 400),
    ("SPPG-1271-001", "Koperasi Mitra Gizi Medan", "1271", "Jl. Pasar Baru No. 3, Medan", 240),
    ("SPPG-5171-001", "Yayasan Sehat Bali", "5171", "Jl. Serangan No. 27, Denpasar", 220),
    ("SPPG-7371-001", "Mitra Dapur Makassar", "7371", "Jl. Bontorannu No. 11, Makassar", 260),
]

USER_NAMES = [
    ("Dewi Lestari", "nutritionist"), ("Agus Pratama", "chef"),
    ("Siti Rahmawati", "nutritionist"), ("Budi Santoso", "chef"),
    ("Rina Kartika", "nutritionist"), ("Joko Susilo", "chef"),
    ("Maya Anggraini", "nutritionist"), ("Rudi Hartono", "chef"),
    ("Fitri Handayani", "nutritionist"), ("Andi Wijaya", "chef"),
    ("Nur Aisyah", "nutritionist"), ("Hendra Gunawan", "chef"),
    ("Lestari Puspita", "nutritionist"), ("Eko Prasetyo", "chef"),
    ("Sri Wahyuni", "nutritionist"), ("Dian Saputra", "chef"),
    ("Ayu Pertiwi", "nutritionist"), ("Bayu Nugroho", "chef"),
    ("Indah Permata", "nutritionist"), ("Fajar Ramadhan", "chef"),
]

RAW_INGREDIENTS = [
    ("ING-001", "Rice", "carbohydrate", "kg", 180),
    ("ING-002", "Chicken", "protein", "kg", 3),
    ("ING-003", "Egg", "protein", "kg", 14),
    ("ING-004", "Tofu", "protein", "kg", 5),
    ("ING-005", "Tempeh", "protein", "kg", 7),
    ("ING-006", "Spinach", "vegetable", "kg", 3),
    ("ING-007", "Carrot", "vegetable", "kg", 14),
    ("ING-008", "Banana", "fruit", "kg", 7),
    ("ING-009", "Mung Beans", "protein", "kg", 90),
    ("ING-010", "Fish", "protein", "kg", 3),
    ("ING-011", "Milk", "protein", "l", 5),
    ("ING-012", "Cooking Oil", "seasoning", "l", 180),
    ("ING-013", "Sugar", "seasoning", "kg", 365),
    ("ING-014", "Salt", "seasoning", "kg", 730),
    ("ING-015", "Shallot", "seasoning", "kg", 21),
]

MENUS = [
    ("MNU-001", "Nasi Ayam Sayur", "sd", 620.0, 24.0),
    ("MNU-002", "Nasi Telur Bacem", "paud", 480.0, 18.0),
    ("MNU-003", "Nasi Tempe Orek", "smp", 680.0, 22.0),
    ("MNU-004", "Nasi Ikan Kuah Kuning", "sma", 720.0, 28.0),
    ("MNU-005", "Nasi Tofu Kukus", "sd", 600.0, 20.0),
    ("MNU-006", "Bubur Kacang Hijau", "paud", 420.0, 15.0),
    ("MNU-007", "Nasi Ayam Kecap", "smp", 690.0, 25.0),
    ("MNU-008", "Nasi Telur Dadar", "sd", 610.0, 19.0),
    ("MNU-009", "Nasi Ikan Bakar", "sma", 730.0, 29.0),
    ("MNU-010", "Nasi Sayur Tempe", "smp", 650.0, 21.0),
    ("MNU-011", "Nasi Ayam Bumbu Kuning", "pregnant_women", 700.0, 30.0),
    ("MNU-012", "Nasi Buah Pisang", "paud", 450.0, 14.0),
]

MENU_COMPOSITIONS = {
    "MNU-001": [("ING-001", 100.0), ("ING-002", 60.0), ("ING-006", 40.0), ("ING-007", 30.0), ("ING-012", 8.0)],
    "MNU-002": [("ING-001", 80.0), ("ING-003", 50.0), ("ING-012", 6.0), ("ING-014", 1.0)],
    "MNU-003": [("ING-001", 110.0), ("ING-005", 60.0), ("ING-013", 8.0), ("ING-012", 7.0)],
    "MNU-004": [("ING-001", 110.0), ("ING-010", 70.0), ("ING-015", 10.0), ("ING-012", 8.0)],
    "MNU-005": [("ING-001", 100.0), ("ING-004", 70.0), ("ING-006", 40.0), ("ING-012", 6.0)],
    "MNU-006": [("ING-009", 50.0), ("ING-013", 15.0), ("ING-011", 50.0)],
    "MNU-007": [("ING-001", 110.0), ("ING-002", 65.0), ("ING-013", 6.0), ("ING-012", 8.0)],
    "MNU-008": [("ING-001", 100.0), ("ING-003", 60.0), ("ING-012", 7.0), ("ING-014", 1.0)],
    "MNU-009": [("ING-001", 110.0), ("ING-010", 80.0), ("ING-015", 10.0), ("ING-012", 9.0)],
    "MNU-010": [("ING-001", 100.0), ("ING-005", 55.0), ("ING-006", 45.0), ("ING-012", 6.0)],
    "MNU-011": [("ING-001", 120.0), ("ING-002", 80.0), ("ING-006", 40.0), ("ING-013", 5.0), ("ING-012", 9.0)],
    "MNU-012": [("ING-001", 70.0), ("ING-008", 50.0), ("ING-011", 30.0)],
}


def _batch_code(day: date, unit_index: int) -> str:
    return f"BATCH-{day:%Y%m%d}-{unit_index + 1:02d}"


# ---------------------------------------------------------------------------
# sipgn_produksi
# ---------------------------------------------------------------------------


def generate_produksi_tables() -> dict[str, pl.DataFrame]:
    units = []
    users = []
    ingredients = []
    menus = []
    compositions = []
    plans = []
    realizations = []

    for i, (sppg_code, unit_name, region_code, address, capacity) in enumerate(SERVICE_UNITS):
        unit_id = _uuid(f"service_unit/{sppg_code}")
        units.append(
            {
                "id": unit_id,
                "sppg_code": sppg_code,
                "unit_name": unit_name,
                "address": address,
                "region_code": region_code,
                "daily_portion_capacity": capacity,
                "is_active": True,
                "created_at": _ts(date(2026, 1, 5), 8),
                "updated_at": _ts(date(2026, 1, 5), 8),
            }
        )

        nutritionist_name, _ = USER_NAMES[i * 2]
        chef_name, _ = USER_NAMES[i * 2 + 1]
        nutritionist_id = _uuid(f"user/{sppg_code}/nutritionist")
        chef_id = _uuid(f"user/{sppg_code}/chef")
        users.extend(
            [
                {
                    "id": nutritionist_id,
                    "service_unit_id": unit_id,
                    "full_name": nutritionist_name,
                    "role": "nutritionist",
                    "email": f"nutritionist.{i + 1:02d}@sppg.example.id",
                    "is_active": True,
                    "created_at": _ts(date(2026, 1, 6), 8),
                    "updated_at": _ts(date(2026, 1, 6), 8),
                },
                {
                    "id": chef_id,
                    "service_unit_id": unit_id,
                    "full_name": chef_name,
                    "role": "chef",
                    "email": f"chef.{i + 1:02d}@sppg.example.id",
                    "is_active": True,
                    "created_at": _ts(date(2026, 1, 6), 8),
                    "updated_at": _ts(date(2026, 1, 6), 8),
                },
            ]
        )

        for day_index, production_date in enumerate(PRODUCTION_DATES):
            batch_code = _batch_code(production_date, i)
            plan_id = _uuid(f"production_plan/{batch_code}")
            realization_id = _uuid(f"production_realization/{batch_code}")
            menu = MENUS[(day_index * len(SERVICE_UNITS) + i) % len(MENUS)]
            menu_id = _uuid(f"menu/{menu[0]}")

            plans.append(
                {
                    "id": plan_id,
                    "service_unit_id": unit_id,
                    "menu_id": menu_id,
                    "production_date": production_date,
                    "target_portions": 15,
                    "approved_by": nutritionist_id,
                    "status": "completed",
                    "created_at": _ts(production_date, 5),
                    "updated_at": _ts(production_date, 5, 30),
                }
            )
            realizations.append(
                {
                    "id": realization_id,
                    "production_plan_id": plan_id,
                    "production_batch_code": batch_code,
                    "cooking_started_at": _ts(production_date, 6),
                    "cooking_finished_at": _ts(production_date, 8),
                    "portions_produced": 15,
                    "person_in_charge_id": chef_id,
                    "status": "ready_for_distribution",
                    "created_at": _ts(production_date, 6),
                    "updated_at": _ts(production_date, 8),
                }
            )

    for code, name, category, unit, shelf_life_days in RAW_INGREDIENTS:
        ingredients.append(
            {
                "id": _uuid(f"raw_ingredient/{code}"),
                "ingredient_code": code,
                "ingredient_name": name,
                "category": category,
                "base_unit": unit,
                "shelf_life_days": shelf_life_days,
                "created_at": _ts(date(2026, 1, 10), 8),
                "updated_at": _ts(date(2026, 1, 10), 8),
            }
        )

    for code, name, target_category, target_calories, target_protein_g in MENUS:
        menus.append(
            {
                "id": _uuid(f"menu/{code}"),
                "menu_code": code,
                "menu_name": name,
                "target_category": target_category,
                "target_calories": target_calories,
                "target_protein_g": target_protein_g,
                "is_active": True,
                "created_at": _ts(date(2026, 1, 12), 8),
                "updated_at": _ts(date(2026, 1, 12), 8),
            }
        )
        for ingredient_code, quantity in MENU_COMPOSITIONS[code]:
            compositions.append(
                {
                    "id": _uuid(f"menu_composition/{code}/{ingredient_code}"),
                    "menu_id": _uuid(f"menu/{code}"),
                    "raw_ingredient_id": _uuid(f"raw_ingredient/{ingredient_code}"),
                    "quantity_per_portion": quantity,
                    "unit": "g",
                }
            )

    return {
        "service_units": pl.DataFrame(units),
        "users": pl.DataFrame(users),
        "raw_ingredients": pl.DataFrame(ingredients),
        "menus": pl.DataFrame(menus),
        "menu_compositions": pl.DataFrame(compositions),
        "production_plans": pl.DataFrame(plans),
        "production_realizations": pl.DataFrame(realizations),
    }


def load_produksi(duckdb_path: Path | None = None) -> dict[str, int]:
    tables = generate_produksi_tables()
    counts = {}
    for table, df in tables.items():
        counts[table] = load_dataframe(df, "raw_sipgn_produksi", table, duckdb_path)
    return counts


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic SIPGN raw data")
    parser.add_argument(
        "--domain",
        choices=["produksi", "distribusi", "penerima_manfaat", "all"],
        default="all",
    )
    args = parser.parse_args()

    if args.domain in {"produksi", "all"}:
        for table, count in load_produksi().items():
            print(f"raw_sipgn_produksi.{table}: {count} rows")


if __name__ == "__main__":
    main()
