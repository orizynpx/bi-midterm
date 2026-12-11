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
import hashlib
import uuid
from datetime import date, datetime, time, timedelta, timezone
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
# sipgn_distribusi
# ---------------------------------------------------------------------------

CITY_BY_REGION = {
    "3171": "Jakarta Pusat",
    "3172": "Jakarta Utara",
    "3173": "Jakarta Barat",
    "3273": "Bandung",
    "3374": "Semarang",
    "3578": "Surabaya",
    "1271": "Medan",
    "5171": "Denpasar",
    "7371": "Makassar",
}

CITY_COORDS = {
    "3171": (-6.175, 106.827),
    "3172": (-6.121, 106.774),
    "3173": (-6.168, 106.758),
    "3273": (-6.917, 107.619),
    "3374": (-6.993, 110.420),
    "3578": (-7.257, 112.752),
    "1271": (3.595, 98.672),
    "5171": (-8.670, 115.212),
    "7371": (-5.147, 119.432),
}

POINT_TYPES = ("sd", "smp", "paud")
COURIER_NAMES = [
    "Slamet Riyadi", "Yusuf Maulana", "Teguh Wibowo", "Ahmad Fauzi",
    "Rizal Pratama", "Bagus Setiawan", "Doni Kurniawan", "Ilham Saputra",
    "Wahyu Hidayat", "Arif Firmansyah",
]
PIC_NAMES = [
    "Ibu Ratna", "Bapak Surya", "Ibu Ningsih", "Bapak Darmawan",
    "Ibu Wulandari", "Bapak Hidayat", "Ibu Puspasari", "Bapak Mahendra",
    "Ibu Kusuma", "Bapak Nugraha",
]
OFFICER_NAMES = [
    "Rahmat Hidayat", "Sari Dewi", "Ahmad Junaidi", "Nurul Hidayah",
    "Yuni Astuti", "Agung Saputra", "Mira Sari", "Dedi Kurnia",
    "Rina Marlina", "Hadi Purnomo",
]

BENEFICIARY_FIRST_NAMES = [
    "Aisyah", "Budi", "Citra", "Dimas", "Eka", "Fajar", "Gita", "Hasan",
    "Indra", "Jihan", "Kartika", "Lukman", "Maya", "Nanda", "Oki", "Putri",
    "Rafi", "Sinta", "Taufik", "Uma", "Vina", "Wahyu", "Yani", "Zaki", "Nabila",
]
BENEFICIARY_LAST_NAMES = [
    "Pratama", "Lestari", "Saputra", "Wijaya", "Rahmawati", "Hidayat",
    "Kusuma", "Anggraini", "Setiawan", "Permata", "Nugroho", "Safitri",
]


def _institution_name(location_type: str, city: str, number: int) -> str:
    if location_type == "sd":
        return f"SD Negeri {number:03d} {city}"
    if location_type == "smp":
        return f"SMP Negeri {number:03d} {city}"
    return f"PAUD Tunas Bangsa {number:03d}"


def _distribution_layout() -> list[dict]:
    layout = []
    for unit_index, (sppg_code, _unit_name, region_code, _address, _capacity) in enumerate(SERVICE_UNITS):
        city = CITY_BY_REGION[region_code]
        base_lat, base_lng = CITY_COORDS[region_code]
        for point_index, location_type in enumerate(POINT_TYPES):
            number = unit_index * len(POINT_TYPES) + point_index + 1
            location_name = _institution_name(location_type, city, number)
            point_id = _uuid(f"distribution_point/{sppg_code}/{point_index}")
            institution_id = _uuid(f"recipient_institution/{sppg_code}/{point_index}")
            layout.append(
                {
                    "sppg_code": sppg_code,
                    "unit_index": unit_index,
                    "unit_id": _uuid(f"service_unit/{sppg_code}"),
                    "region_code": region_code,
                    "city": city,
                    "point_index": point_index,
                    "point_id": point_id,
                    "point_code": f"DP-{unit_index + 1:02d}-{point_index + 1:02d}",
                    "location_name": location_name,
                    "location_type": location_type,
                    "address": f"Jl. Pendidikan No. {number}, {city}",
                    "latitude": round(base_lat + point_index * 0.002, 6),
                    "longitude": round(base_lng + point_index * 0.003, 6),
                    "open_time": time(9, 0) if location_type != "paud" else time(8, 0),
                    "close_time": time(12, 0) if location_type != "paud" else time(10, 0),
                    "pic_name": PIC_NAMES[number % len(PIC_NAMES)],
                    "pic_contact": f"0812-3000-{number:04d}",
                    "institution_id": institution_id,
                    "institution_code": f"INS-{unit_index + 1:02d}-{point_index + 1:02d}",
                    "institution_name": location_name,
                    "institution_type": location_type,
                }
            )
    return layout


def generate_distribusi_tables() -> dict[str, pl.DataFrame]:
    layout = _distribution_layout()

    fleet_vehicles = []
    couriers = []
    routes = []
    container_assets = []
    for unit_index, (sppg_code, _unit_name, region_code, _address, _capacity) in enumerate(SERVICE_UNITS):
        unit_id = _uuid(f"service_unit/{sppg_code}")
        created = _ts(date(2026, 2, 1), 8)
        vehicle_types = ["box_truck", "thermal_van", "box_motorcycle"]
        fleet_vehicles.append(
            {
                "id": _uuid(f"fleet_vehicle/{sppg_code}"),
                "service_unit_id": unit_id,
                "license_plate": f"B {9000 + unit_index} XY",
                "vehicle_type": vehicle_types[unit_index % len(vehicle_types)],
                "container_capacity": 60,
                "has_temperature_control": True,
                "operational_status": "on_duty",
                "created_at": created,
                "updated_at": created,
            }
        )
        couriers.append(
            {
                "id": _uuid(f"courier/{sppg_code}"),
                "service_unit_id": unit_id,
                "full_name": COURIER_NAMES[unit_index % len(COURIER_NAMES)],
                "phone_number": f"0813-4000-{unit_index + 1:04d}",
                "driver_license_number": f"SIM-{region_code}-{unit_index + 1:04d}",
                "is_active": True,
                "created_at": created,
                "updated_at": created,
            }
        )
        routes.append(
            {
                "id": _uuid(f"route/{sppg_code}"),
                "service_unit_id": unit_id,
                "route_code": f"RTE-{unit_index + 1:02d}",
                "route_name": f"Route {sppg_code}",
                "estimated_duration_minutes": 45,
                "is_active": True,
                "created_at": created,
                "updated_at": created,
            }
        )
        container_assets.append(
            {
                "id": _uuid(f"container_asset/{sppg_code}"),
                "service_unit_id": unit_id,
                "container_code": f"CONT-{unit_index + 1:03d}",
                "container_type": "insulated_box",
                "portion_capacity": 20,
                "condition": "good",
                "created_at": created,
                "updated_at": created,
            }
        )

    distribution_points = []
    for point in layout:
        created = _ts(date(2026, 2, 3), 8)
        distribution_points.append(
            {
                "id": point["point_id"],
                "point_code": point["point_code"],
                "location_name": point["location_name"],
                "location_type": point["location_type"],
                "address": point["address"],
                "latitude": point["latitude"],
                "longitude": point["longitude"],
                "receiving_open_time": point["open_time"],
                "receiving_close_time": point["close_time"],
                "pic_name": point["pic_name"],
                "pic_contact": point["pic_contact"],
                "created_at": created,
                "updated_at": created,
            }
        )

    delivery_orders = []
    order_ids: dict[tuple[int, date], str] = {}
    for unit_index, (sppg_code, _unit_name, _region_code, _address, _capacity) in enumerate(SERVICE_UNITS):
        for production_date in PRODUCTION_DATES:
            order_id = _uuid(f"delivery_order/{sppg_code}/{production_date}")
            order_ids[(unit_index, production_date)] = order_id
            created = _ts(production_date, 8)
            delivery_orders.append(
                {
                    "id": order_id,
                    "delivery_order_number": f"DO-{production_date:%Y%m%d}-{unit_index + 1:02d}",
                    "service_unit_id": _uuid(f"service_unit/{sppg_code}"),
                    "route_id": _uuid(f"route/{sppg_code}"),
                    "fleet_vehicle_id": _uuid(f"fleet_vehicle/{sppg_code}"),
                    "courier_id": _uuid(f"courier/{sppg_code}"),
                    "delivery_date": production_date,
                    "departed_at": _ts(production_date, 1, 30),
                    "returned_at": _ts(production_date, 4, 0),
                    "status": "completed",
                    "created_at": created,
                    "updated_at": created,
                }
            )

    shipment_loads = []
    handovers = []
    for point in layout:
        unit_index = point["unit_index"]
        sppg_code = point["sppg_code"]
        for production_date in PRODUCTION_DATES:
            order_id = order_ids[(unit_index, production_date)]
            batch_code = _batch_code(production_date, unit_index)
            load_id = _uuid(f"shipment_load/{sppg_code}/{production_date}/{point['point_index']}")
            shipment_loads.append(
                {
                    "id": load_id,
                    "delivery_order_id": order_id,
                    "distribution_point_id": point["point_id"],
                    "container_asset_id": _uuid(f"container_asset/{sppg_code}"),
                    "production_batch_code": batch_code,
                    "portion_count": 5,
                    "loaded_at": _ts(production_date, 1, 0),
                    "temperature_at_loading_c": round(60.0 + point["point_index"] * 0.5, 2),
                }
            )
            arrived_at = _ts(production_date, 2, 0 + point["point_index"] * 15)
            handed_over_at = _ts(production_date, 2, 5 + point["point_index"] * 15)
            handovers.append(
                {
                    "id": _uuid(f"handover/{sppg_code}/{production_date}/{point['point_index']}"),
                    "delivery_order_id": order_id,
                    "distribution_point_id": point["point_id"],
                    "arrived_at": arrived_at,
                    "handed_over_at": handed_over_at,
                    "portions_received": 5,
                    "temperature_at_receipt_c": round(58.5 + point["point_index"] * 0.3, 2),
                    "recipient_name": point["pic_name"],
                    "photo_proof_url": f"s3://sipgn/handovers/{sppg_code}/{production_date}/photo.jpg",
                    "signature_url": f"s3://sipgn/handovers/{sppg_code}/{production_date}/signature.png",
                    "acceptance_status": "matched",
                }
            )

    return {
        "fleet_vehicles": pl.DataFrame(fleet_vehicles),
        "couriers": pl.DataFrame(couriers),
        "routes": pl.DataFrame(routes),
        "container_assets": pl.DataFrame(container_assets),
        "distribution_points": pl.DataFrame(distribution_points),
        "delivery_orders": pl.DataFrame(delivery_orders),
        "shipment_loads": pl.DataFrame(shipment_loads),
        "handovers": pl.DataFrame(handovers),
    }


def load_distribusi(duckdb_path: Path | None = None) -> dict[str, int]:
    tables = generate_distribusi_tables()
    counts = {}
    for table, df in tables.items():
        counts[table] = load_dataframe(df, "raw_sipgn_distribusi", table, duckdb_path)
    return counts


# ---------------------------------------------------------------------------
# sipgn_penerima_manfaat
# ---------------------------------------------------------------------------


def _group_name(location_type: str, group_index: int) -> str:
    if location_type == "sd":
        return f"Kelas {group_index + 1}"
    if location_type == "smp":
        return f"Kelas {7 + group_index}"
    if location_type == "sma":
        return f"Kelas {10 + group_index}"
    if location_type == "paud":
        return f"Kelompok {'AB'[group_index]}"
    return f"Kelompok Posyandu {'AB'[group_index]}"


def _beneficiary_birth_year(location_type: str, offset: int) -> int:
    if location_type == "paud":
        return 2021 + offset % 2
    if location_type == "sd":
        return 2015 + offset % 4
    if location_type == "smp":
        return 2011 + offset % 3
    if location_type == "sma":
        return 2008 + offset % 3
    return 2022 + offset % 2


def generate_penerima_manfaat_tables() -> dict[str, pl.DataFrame]:
    layout = _distribution_layout()

    institutions = []
    target_groups = []
    field_officers = []
    beneficiaries = []
    beneficiaries_by_institution: dict[str, list[str]] = {}
    group_ids_by_institution: dict[str, list[str]] = {}

    for index, point in enumerate(layout):
        created = _ts(date(2026, 2, 5), 8)
        institutions.append(
            {
                "id": point["institution_id"],
                "distribution_point_id": point["point_id"],
                "institution_code": point["institution_code"],
                "institution_name": point["institution_name"],
                "institution_type": point["institution_type"],
                "address": point["address"],
                "region_code": point["region_code"],
                "is_active": True,
                "created_at": created,
                "updated_at": created,
            }
        )

        officer_id = _uuid(f"field_officer/{point['institution_id']}")
        officer_name = OFFICER_NAMES[index % len(OFFICER_NAMES)]
        field_officers.append(
            {
                "id": officer_id,
                "recipient_institution_id": point["institution_id"],
                "full_name": officer_name,
                "role": "posyandu_cadre" if point["institution_type"] == "paud" else "teacher",
                "contact": f"0812-5000-{index + 1:04d}",
                "is_active": True,
                "created_at": created,
                "updated_at": created,
            }
        )

        group_ids = []
        for group_index in range(2):
            group_id = _uuid(f"target_group/{point['institution_id']}/{group_index}")
            group_ids.append(group_id)
            target_groups.append(
                {
                    "id": group_id,
                    "recipient_institution_id": point["institution_id"],
                    "group_name": _group_name(point["institution_type"], group_index),
                    "academic_period": "2026/2027",
                    "group_supervisor": officer_name,
                    "is_active": True,
                    "created_at": created,
                    "updated_at": created,
                }
            )
        group_ids_by_institution[point["institution_id"]] = group_ids

        institution_beneficiaries = []
        for student_index in range(5):
            k = index * 5 + student_index
            first_name = BENEFICIARY_FIRST_NAMES[k % len(BENEFICIARY_FIRST_NAMES)]
            last_name = BENEFICIARY_LAST_NAMES[(k // len(BENEFICIARY_FIRST_NAMES)) % len(BENEFICIARY_LAST_NAMES)]
            beneficiary_id = _uuid(f"beneficiary/{point['institution_id']}/{student_index}")
            institution_beneficiaries.append(beneficiary_id)
            beneficiaries.append(
                {
                    "id": beneficiary_id,
                    "recipient_institution_id": point["institution_id"],
                    "target_group_id": group_ids[student_index % 2],
                    "encrypted_nik": hashlib.sha256(
                        f"nik/{point['institution_id']}/{student_index}".encode("utf-8")
                    ).digest(),
                    "nisn": f"NISN{k + 1:06d}",
                    "full_name": f"{first_name} {last_name}",
                    "date_of_birth": date(
                        _beneficiary_birth_year(point["institution_type"], student_index),
                        (k % 12) + 1,
                        (k % 27) + 1,
                    ),
                    "gender": "M" if k % 2 == 0 else "F",
                    "target_category": (
                        "toddler" if point["institution_type"] == "posyandu" else "student"
                    ),
                    "is_active": True,
                    "created_at": created,
                    "updated_at": created,
                }
            )
        beneficiaries_by_institution[point["institution_id"]] = institution_beneficiaries

    shipment_receipts = []
    daily_distributions = []
    officers_by_institution = {
        row["recipient_institution_id"]: row["id"] for row in field_officers
    }

    for point in layout:
        institution_id = point["institution_id"]
        officer_id = officers_by_institution[institution_id]
        for production_date in PRODUCTION_DATES:
            handover_id = _uuid(
                f"handover/{point['sppg_code']}/{production_date}/{point['point_index']}"
            )
            receipt_id = _uuid(f"shipment_receipt/{handover_id}")
            received_at = _ts(production_date, 2, 30) + timedelta(
                minutes=point["point_index"] * 15
            )
            shipment_receipts.append(
                {
                    "id": receipt_id,
                    "recipient_institution_id": institution_id,
                    "distribution_handover_id": handover_id,
                    "production_batch_code": _batch_code(production_date, point["unit_index"]),
                    "received_date": production_date,
                    "received_at": received_at,
                    "portions_received": 5,
                    "received_by": officer_id,
                    "physical_condition": "good",
                }
            )
            for beneficiary_id in beneficiaries_by_institution[institution_id]:
                daily_distributions.append(
                    {
                        "id": _uuid(f"daily_distribution/{receipt_id}/{beneficiary_id}"),
                        "shipment_receipt_id": receipt_id,
                        "beneficiary_id": beneficiary_id,
                        "distribution_date": production_date,
                        "receipt_status": "received",
                        "is_allergy_special_portion": False,
                        "recorded_by": officer_id,
                        "created_at": received_at,
                    }
                )

    return {
        "recipient_institutions": pl.DataFrame(institutions),
        "target_groups": pl.DataFrame(target_groups),
        "field_officers": pl.DataFrame(field_officers),
        "beneficiaries": pl.DataFrame(beneficiaries, infer_schema_length=None),
        "shipment_receipts": pl.DataFrame(shipment_receipts),
        "daily_distributions": pl.DataFrame(daily_distributions),
    }


def load_penerima_manfaat(duckdb_path: Path | None = None) -> dict[str, int]:
    tables = generate_penerima_manfaat_tables()
    counts = {}
    for table, df in tables.items():
        counts[table] = load_dataframe(
            df, "raw_sipgn_penerima_manfaat", table, duckdb_path
        )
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
    if args.domain in {"distribusi", "all"}:
        for table, count in load_distribusi().items():
            print(f"raw_sipgn_distribusi.{table}: {count} rows")
    if args.domain in {"penerima_manfaat", "all"}:
        for table, count in load_penerima_manfaat().items():
            print(f"raw_sipgn_penerima_manfaat.{table}: {count} rows")


if __name__ == "__main__":
    main()
