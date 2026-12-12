"""Project the simulation model into ``sipgn_produksi`` tables."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import polars as pl

from pipelines.sources.simulation.model import Simulation, stable_uuid
from pipelines.sources.simulation.reference import EQUIPMENT, INGREDIENTS, MENUS

SUPPLIER_TYPES = ("msme", "cooperative", "distributor")
SUPPLIER_NAMES = (
    "CV Sumber Pangan",
    "Koperasi Tani Makmur",
    "PT Distribusi Gizi",
    "UD Berkah Pasar",
    "CV Rasa Nusantara",
    "Koperasi Produsen Desa",
    "PT Bahan Baku Sehat",
    "UD Segar Alami",
)
SOUP_KITCHEN = ("supplier", "distributor", "cooperative")


def _supplier_rows(sim: Simulation) -> list[dict]:
    rng = random.Random(sim.config.seed + 11)
    count = max(60, sim.config.sppg_count * 2)
    rows = []
    for index in range(count):
        region = sim.regions[index % len(sim.regions)]
        prefix = SUPPLIER_NAMES[index % len(SUPPLIER_NAMES)]
        supplier_id = stable_uuid(f"supplier/{index}")
        rows.append(
            {
                "id": supplier_id,
                "supplier_name": f"{prefix} {region.city} {index + 1:03d}",
                "supplier_type": SUPPLIER_TYPES[index % len(SUPPLIER_TYPES)],
                "contact": f"0813-{7000 + index % 2000:04d}-{index + 1:04d}",
                "address": f"Jl. Raya Pasar No. {index + 1}, {region.city}",
                "verification_status": (
                    "verified"
                    if rng.random() < 0.85
                    else ("pending" if rng.random() < 0.7 else "suspended")
                ),
                "created_at": sim.master_created_at,
                "updated_at": sim.master_created_at,
            }
        )
    return rows


def _region_price_index(region_code: str) -> float:
    return 1.0 + (int(region_code) % 13) * 0.008


def generate_produksi_tables(sim: Simulation) -> dict[str, pl.DataFrame]:
    config = sim.config
    rng = random.Random(config.seed + 101)

    service_units = []
    users = []
    kitchen_equipment = []
    role_names = (
        ("nutritionist", "nutritionist_id"),
        ("chef", "chef_id"),
        ("warehouse", "warehouse_id"),
        ("admin", "admin_id"),
    )
    for unit in sim.units:
        service_units.append(
            {
                "id": unit.id,
                "sppg_code": unit.code,
                "unit_name": unit.name,
                "address": unit.address,
                "region_code": unit.region.code,
                "daily_portion_capacity": unit.capacity,
                "is_active": True,
                "created_at": unit.created_at,
                "updated_at": unit.created_at,
            }
        )
        for role_index, (role, attr) in enumerate(role_names):
            first = ("Dewi", "Agus", "Siti", "Budi", "Rina", "Joko")[(unit.index + role_index) % 6]
            last = ("Lestari", "Pratama", "Rahmawati", "Santoso", "Kartika", "Susilo")[
                (unit.index * 2 + role_index) % 6
            ]
            users.append(
                {
                    "id": getattr(unit, attr),
                    "service_unit_id": unit.id,
                    "full_name": f"{first} {last}",
                    "role": role,
                    "email": f"{role}.{unit.index + 1:03d}@sppg.example.id",
                    "is_active": True,
                    "created_at": unit.created_at + timedelta(days=1),
                    "updated_at": unit.created_at + timedelta(days=1),
                }
            )
        for index in range(4):
            name, capacity = EQUIPMENT[(unit.index + index) % len(EQUIPMENT)]
            kitchen_equipment.append(
                {
                    "id": stable_uuid(f"kitchen_equipment/{unit.code}/{index}"),
                    "service_unit_id": unit.id,
                    "equipment_name": name,
                    "capacity": capacity,
                    "condition": (
                        "good"
                        if rng.random() < 0.86
                        else ("needs_maintenance" if rng.random() < 0.8 else "damaged")
                    ),
                    "created_at": unit.created_at,
                    "updated_at": unit.created_at,
                }
            )

    suppliers = _supplier_rows(sim)
    supplier_ids = [row["id"] for row in suppliers]

    raw_ingredients = [
        {
            "id": stable_uuid(f"raw_ingredient/{item.code}"),
            "ingredient_code": item.code,
            "ingredient_name": item.name,
            "category": item.category,
            "base_unit": item.unit,
            "shelf_life_days": item.shelf_life_days,
            "created_at": sim.master_created_at,
            "updated_at": sim.master_created_at,
        }
        for item in INGREDIENTS
    ]

    menus = []
    compositions = []
    for menu in MENUS:
        menus.append(
            {
                "id": stable_uuid(f"menu/{menu.code}"),
                "menu_code": menu.code,
                "menu_name": menu.name,
                "target_category": menu.target_category,
                "target_calories": menu.target_calories,
                "target_protein_g": menu.target_protein_g,
                "is_active": True,
                "created_at": sim.master_created_at,
                "updated_at": sim.master_created_at,
            }
        )
        for ingredient_code, quantity in menu.composition:
            compositions.append(
                {
                    "id": stable_uuid(f"menu_composition/{menu.code}/{ingredient_code}"),
                    "menu_id": stable_uuid(f"menu/{menu.code}"),
                    "raw_ingredient_id": stable_uuid(f"raw_ingredient/{ingredient_code}"),
                    "quantity_per_portion": quantity,
                    "unit": "g",
                }
            )

    plans = []
    realizations = []
    quality_inspections = []
    packaging = []
    usages = []
    stock_mutations = []
    waste_rows = []
    receipt_rows = []
    receipt_detail_rows = []
    detail_by_unit_ingredient: dict[tuple[int, str], str] = {}

    # Total ingredient demand for the whole window, used to size opening stock
    # and top-up receipts so closing inventory never goes negative.
    usage_totals: dict[tuple[int, str], float] = defaultdict(float)
    for (unit_index, _day), simulation_batch in sim.batches.items():
        for ingredient_code, quantity_per_portion in MENUS[
            simulation_batch.menu_index
        ].composition:
            usage_totals[(unit_index, ingredient_code)] += (
                quantity_per_portion / 1000.0 * simulation_batch.portions_produced
            )

    for unit in sim.units:
        unit_suppliers = [
            supplier_ids[(unit.index * 3 + offset) % len(supplier_ids)] for offset in range(3)
        ]
        price_index = _region_price_index(unit.region.code)

        # Opening stock covers every ingredient; top-up receipts refresh a
        # subset every five days.
        receipt_specs: list[tuple[int, list[str]]] = [
            (-2, [item.code for item in INGREDIENTS])
        ]
        for day_index in range(0, config.days, 5):
            subset = [
                INGREDIENTS[(unit.index + day_index + offset * 3) % len(INGREDIENTS)].code
                for offset in range(6)
            ]
            receipt_specs.append((day_index, sorted(set(subset))))

        for receipt_index, (day_offset, ingredient_codes) in enumerate(receipt_specs):
            if day_offset < 0:
                received_date = config.start_date + timedelta(days=day_offset)
            else:
                received_date = config.dates[day_offset]
            received_at = datetime(
                received_date.year,
                received_date.month,
                received_date.day,
                7,
                0,
                tzinfo=timezone.utc,
            )
            supplier_id = unit_suppliers[receipt_index % len(unit_suppliers)]
            receipt_id = stable_uuid(f"ingredient_receipt/{unit.code}/{receipt_index}")
            receipt_rows.append(
                {
                    "id": receipt_id,
                    "service_unit_id": unit.id,
                    "supplier_id": supplier_id,
                    "invoice_number": f"INV-{unit.index + 1:03d}-{receipt_index + 1:03d}",
                    "received_at": received_at,
                    "received_by": unit.warehouse_id,
                    "condition_notes": (
                        "Good condition"
                        if rng.random() < 0.9
                        else "Minor packaging damage on arrival"
                    ),
                    "created_at": received_at,
                }
            )
            for ingredient_code in ingredient_codes:
                ingredient = next(i for i in INGREDIENTS if i.code == ingredient_code)
                detail_id = stable_uuid(
                    f"ingredient_receipt_detail/{receipt_id}/{ingredient_code}"
                )
                if day_offset < 0:
                    quantity = max(
                        5.0,
                        usage_totals.get((unit.index, ingredient_code), 0.0) * 1.15,
                    )
                    quantity *= rng.uniform(0.97, 1.05)
                else:
                    quantity = max(
                        5.0,
                        usage_totals.get((unit.index, ingredient_code), 0.0) * 0.05,
                    )
                    quantity *= rng.uniform(0.9, 1.1)
                unit_price = round(ingredient.base_price * price_index * rng.uniform(0.95, 1.08), 2)
                expiry = received_date + timedelta(days=ingredient.shelf_life_days)
                receipt_detail_rows.append(
                    {
                        "id": detail_id,
                        "ingredient_receipt_id": receipt_id,
                        "raw_ingredient_id": stable_uuid(f"raw_ingredient/{ingredient_code}"),
                        "supplier_batch_code": (
                            f"{ingredient_code}-{received_date:%Y%m%d}-"
                            f"{receipt_index + 1:02d}"
                        ),
                        "quantity_received": round(quantity, 3),
                        "expiry_date": expiry,
                        "unit_price": unit_price,
                    }
                )
                detail_by_unit_ingredient.setdefault((unit.index, ingredient_code), detail_id)
                stock_mutations.append(
                    {
                        "id": stable_uuid(f"stock_mutation/inbound/{detail_id}"),
                        "service_unit_id": unit.id,
                        "raw_ingredient_id": stable_uuid(
                            f"raw_ingredient/{ingredient_code}"
                        ),
                        "mutation_type": "inbound",
                        "quantity": round(quantity, 3),
                        "reference_id": detail_id,
                        "mutated_at": received_at,
                    }
                )
                if rng.random() < 0.02:
                    damaged = round(quantity * rng.uniform(0.01, 0.04), 3)
                    stock_mutations.append(
                        {
                            "id": stable_uuid(f"stock_mutation/damaged/{detail_id}"),
                            "service_unit_id": unit.id,
                            "raw_ingredient_id": stable_uuid(
                                f"raw_ingredient/{ingredient_code}"
                            ),
                            "mutation_type": "damaged",
                            "quantity": damaged,
                            "reference_id": detail_id,
                            "mutated_at": received_at + timedelta(hours=6),
                        }
                    )

    for (unit_index, day), batch in sim.batches.items():
        unit = sim.units[unit_index]
        menu = MENUS[batch.menu_index]
        plans.append(
            {
                "id": batch.plan_id,
                "service_unit_id": unit.id,
                "menu_id": stable_uuid(f"menu/{menu.code}"),
                "production_date": day,
                "target_portions": batch.target_portions,
                "approved_by": unit.nutritionist_id,
                "status": "completed",
                "created_at": batch.cooking_started_at - timedelta(hours=3),
                "updated_at": batch.cooking_finished_at,
            }
        )
        realizations.append(
            {
                "id": batch.realization_id,
                "production_plan_id": batch.plan_id,
                "production_batch_code": batch.batch_code,
                "cooking_started_at": batch.cooking_started_at,
                "cooking_finished_at": batch.cooking_finished_at,
                "portions_produced": batch.portions_produced,
                "person_in_charge_id": unit.chef_id,
                "status": batch.status,
                "created_at": batch.cooking_started_at,
                "updated_at": batch.cooking_finished_at,
            }
        )
        quality_inspections.append(
            {
                "id": stable_uuid(f"quality_inspection/{batch.realization_id}"),
                "production_realization_id": batch.realization_id,
                "inspected_by": unit.nutritionist_id,
                "inspected_at": batch.inspected_at,
                "food_temperature_c": batch.food_temperature_c,
                "organoleptic_result": "pass" if batch.quality_pass else "fail",
                "sample_retained": True,
                "notes": (
                    "Within temperature and organoleptic limits"
                    if batch.quality_pass
                    else "Temperature below hot-holding threshold"
                ),
            }
        )
        container_count = max(1, math.ceil(batch.portions_produced / 250))
        remaining = batch.portions_produced
        for container_index in range(container_count):
            portions = min(250, remaining)
            packaging.append(
                {
                    "id": stable_uuid(f"batch_packaging/{batch.realization_id}/{container_index}"),
                    "production_realization_id": batch.realization_id,
                    "container_code": (
                        f"CONT-{unit.index + 1:03d}-{container_index + 1:02d}"
                    ),
                    "portions_per_container": portions,
                    "packaged_at": batch.cooking_finished_at
                    + timedelta(minutes=10 + container_index),
                    "handover_status": (
                        "handed_over"
                        if batch.status == "ready_for_distribution"
                        else "awaiting_courier"
                    ),
                }
            )
            remaining -= portions
        for ingredient_code, quantity_per_portion in menu.composition:
            detail_id = detail_by_unit_ingredient[(unit.index, ingredient_code)]
            used = round(
                quantity_per_portion / 1000.0
                * batch.portions_produced
                * rng.uniform(0.96, 1.04),
                3,
            )
            usage_id = stable_uuid(
                f"production_ingredient_usage/{batch.realization_id}/{ingredient_code}"
            )
            usages.append(
                {
                    "id": usage_id,
                    "production_realization_id": batch.realization_id,
                    "raw_ingredient_id": stable_uuid(f"raw_ingredient/{ingredient_code}"),
                    "ingredient_receipt_detail_id": detail_id,
                    "quantity_used": used,
                }
            )
            stock_mutations.append(
                {
                    "id": stable_uuid(f"stock_mutation/usage/{usage_id}"),
                    "service_unit_id": unit.id,
                    "raw_ingredient_id": stable_uuid(f"raw_ingredient/{ingredient_code}"),
                    "mutation_type": "production_use",
                    "quantity": used,
                    "reference_id": batch.realization_id,
                    "mutated_at": batch.cooking_finished_at,
                }
            )
        if rng.random() < 0.04:
            ingredient = INGREDIENTS[rng.randrange(len(INGREDIENTS))]
            waste_rows.append(
                {
                    "id": stable_uuid(f"production_waste/{batch.realization_id}"),
                    "service_unit_id": unit.id,
                    "production_realization_id": batch.realization_id,
                    "raw_ingredient_id": stable_uuid(
                        f"raw_ingredient/{ingredient.code}"
                    ),
                    "quantity": round(rng.uniform(1.0, 15.0), 3),
                    "unit": ingredient.unit,
                    "disposal_reason": (
                        "Trim loss and preparation waste"
                        if rng.random() < 0.7
                        else "Spoiled before cooking"
                    ),
                    "recorded_at": batch.cooking_finished_at + timedelta(minutes=30),
                }
            )

    return {
        "service_units": pl.DataFrame(service_units),
        "users": pl.DataFrame(users),
        "suppliers": pl.DataFrame(suppliers),
        "raw_ingredients": pl.DataFrame(raw_ingredients),
        "menus": pl.DataFrame(menus),
        "menu_compositions": pl.DataFrame(compositions),
        "kitchen_equipment": pl.DataFrame(kitchen_equipment),
        "production_plans": pl.DataFrame(plans),
        "ingredient_receipts": pl.DataFrame(receipt_rows),
        "ingredient_receipt_details": pl.DataFrame(receipt_detail_rows),
        "stock_mutations": pl.DataFrame(stock_mutations),
        "production_realizations": pl.DataFrame(realizations),
        "production_ingredient_usages": pl.DataFrame(usages),
        "quality_inspections": pl.DataFrame(quality_inspections),
        "batch_packaging": pl.DataFrame(packaging),
        "production_waste": pl.DataFrame(waste_rows),
    }
