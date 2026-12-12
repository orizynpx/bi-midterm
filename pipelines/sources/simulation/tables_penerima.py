"""Project the simulation model into ``sipgn_penerima_manfaat`` tables."""

from __future__ import annotations

import random
from datetime import timedelta

import polars as pl

from pipelines.sources.simulation.model import (
    Simulation,
    _minutes,
    stable_uuid,
    weighted_choice,
)
from pipelines.sources.simulation.reference import (
    ALLERGEN_SEVERITY,
    ALLERGENS,
    OFFICER_NAMES,
)

SYMPTOMS = (
    "Mild stomach ache",
    "Nausea after meal",
    "Skin rash",
    "Dizziness",
    "Vomiting",
)
ACTIONS = (
    "Observed at school clinic",
    "Referred to Puskesmas",
    "Rest and hydration",
    "Parent notified",
)


def _nutritional_status(weight_kg: float, height_cm: float) -> str:
    bmi = weight_kg / ((height_cm / 100.0) ** 2)
    if bmi < 14.0:
        return "severely_underweight"
    if bmi < 18.0:
        return "underweight"
    if bmi < 25.0:
        return "normal"
    return "overweight_risk"


def generate_penerima_manfaat_tables(sim: Simulation) -> dict[str, pl.DataFrame]:
    config = sim.config
    rng = random.Random(config.seed + 303)

    recipient_institutions = []
    target_groups = []
    field_officers = []
    beneficiaries = []
    allergies = []
    officer_by_institution: dict[str, list[str]] = {}
    group_by_institution: dict[str, list[str]] = {}
    beneficiary_by_institution: dict[str, list] = {}
    allergy_by_beneficiary: dict[str, str] = {}

    for point in sim.points:
        recipient_institutions.append(
            {
                "id": point.institution_id,
                "distribution_point_id": point.id,
                "institution_code": point.institution_code,
                "institution_name": point.location_name,
                "institution_type": point.institution_type,
                "address": point.address,
                "region_code": point.unit.region.code,
                "is_active": True,
                "created_at": point.unit.created_at,
                "updated_at": point.unit.created_at,
            }
        )
        group_by_institution[point.institution_id] = []
        for group_index, group in enumerate(point.target_groups):
            target_groups.append(
                {
                    "id": group.id,
                    "recipient_institution_id": point.institution_id,
                    "group_name": group.name,
                    "academic_period": group.academic_period,
                    "group_supervisor": OFFICER_NAMES[
                        (point.index * 2 + group_index) % len(OFFICER_NAMES)
                    ],
                    "is_active": True,
                    "created_at": point.unit.created_at,
                    "updated_at": point.unit.created_at,
                }
            )
            group_by_institution[point.institution_id].append(group.id)

        officer_ids = []
        for officer_index, role in enumerate(
            ("teacher" if point.institution_type != "posyandu" else "posyandu_cadre", "institution_admin")
        ):
            officer_id = point.officer_ids[officer_index]
            officer_ids.append(officer_id)
            field_officers.append(
                {
                    "id": officer_id,
                    "recipient_institution_id": point.institution_id,
                    "full_name": OFFICER_NAMES[
                        (point.index * 2 + officer_index) % len(OFFICER_NAMES)
                    ],
                    "role": role,
                    "contact": f"0812-{5000 + point.index % 4000:04d}-{officer_index + 1:04d}",
                    "is_active": True,
                    "created_at": point.unit.created_at,
                    "updated_at": point.unit.created_at,
                }
            )
        officer_by_institution[point.institution_id] = officer_ids

        institution_beneficiaries = []
        for person in point.beneficiaries:
            beneficiaries.append(
                {
                    "id": person.id,
                    "recipient_institution_id": person.institution_id,
                    "target_group_id": person.group_id,
                    "encrypted_nik": "\\x" + person.encrypted_nik.hex(),
                    "nisn": person.nisn,
                    "full_name": person.full_name,
                    "date_of_birth": person.date_of_birth,
                    "gender": person.gender,
                    "target_category": person.target_category,
                    "is_active": person.is_active,
                    "created_at": person.created_at,
                    "updated_at": person.created_at,
                }
            )
            institution_beneficiaries.append(person)
            if rng.random() < 0.03:
                allergen = weighted_choice(rng, ALLERGENS)
                allergy_id = stable_uuid(f"allergy/{person.id}/{allergen}")
                allergy_by_beneficiary[person.id] = allergy_id
                allergies.append(
                    {
                        "id": allergy_id,
                        "beneficiary_id": person.id,
                        "allergen_type": allergen,
                        "severity_level": weighted_choice(rng, ALLERGEN_SEVERITY),
                        "medical_notes": f"Parent-reported {allergen} allergy",
                        "created_at": person.created_at + timedelta(days=2),
                    }
                )
        beneficiary_by_institution[point.institution_id] = institution_beneficiaries

    shipment_receipts = []
    daily_distributions = []
    consumption_feedback = []
    health_incidents = []

    for load in sim.loads:
        point = load.point
        officer_id = officer_by_institution[point.institution_id][0]
        institution_beneficiaries = beneficiary_by_institution[point.institution_id]
        if load.acceptance_status == "rejected" or load.is_spoiled:
            physical_condition = "rejected" if load.acceptance_status == "rejected" else "partially_damaged"
        else:
            physical_condition = "good"
        shipment_receipts.append(
            {
                "id": load.receipt_id,
                "recipient_institution_id": point.institution_id,
                "distribution_handover_id": load.handover_id,
                "production_batch_code": load.batch.batch_code,
                "received_date": load.order.day,
                "received_at": load.handed_over_at,
                "portions_received": load.portions_received,
                "received_by": officer_id,
                "physical_condition": physical_condition,
            }
        )

        rejected = load.acceptance_status == "rejected"
        base_absent = 0.03 + (0.05 if load.acceptance_status == "short" else 0.0)
        for position, person in enumerate(institution_beneficiaries):
            if rejected:
                status = "rejected_by_recipient"
            elif not person.is_active:
                status = "absent"
            else:
                roll = rng.random()
                if roll < base_absent:
                    status = "absent"
                elif roll < base_absent + 0.01:
                    status = "rejected_by_recipient"
                else:
                    status = "received"
            daily_distributions.append(
                {
                    "id": stable_uuid(f"daily_distribution/{load.receipt_id}/{person.id}"),
                    "shipment_receipt_id": load.receipt_id,
                    "beneficiary_id": person.id,
                    "distribution_date": load.order.day,
                    "receipt_status": status,
                    "is_allergy_special_portion": (
                        person.id in allergy_by_beneficiary and rng.random() < 0.9
                    ),
                    "recorded_by": officer_id,
                    "created_at": load.handed_over_at + timedelta(minutes=5 + position // 10),
                }
            )

        if rng.random() < 0.12:
            for group_index, group_id in enumerate(group_by_institution[point.institution_id]):
                completion = round(70 + rng.random() * 30, 2) if not rejected else 0.0
                consumption_feedback.append(
                    {
                        "id": stable_uuid(f"consumption_feedback/{load.receipt_id}/{group_id}"),
                        "shipment_receipt_id": load.receipt_id,
                        "target_group_id": group_id,
                        "average_completion_pct": completion,
                        "taste_rating": rng.randint(3, 5) if not rejected else rng.randint(1, 2),
                        "menu_notes": (
                            "Portions finished well"
                            if completion >= 90
                            else "Some rice and vegetables left over"
                        ),
                        "recorded_by": officer_id,
                        "created_at": load.handed_over_at + timedelta(hours=1),
                    }
                )

        if not rejected and rng.random() < 0.025:
            person = rng.choice(institution_beneficiaries)
            symptom_at = load.handed_over_at + timedelta(hours=rng.randint(1, 6))
            health_incidents.append(
                {
                    "id": stable_uuid(f"health_incident/{load.receipt_id}/{person.id}"),
                    "shipment_receipt_id": load.receipt_id,
                    "beneficiary_id": person.id,
                    "production_batch_code": load.batch.batch_code,
                    "symptom_onset_at": symptom_at,
                    "symptom_type": rng.choice(SYMPTOMS),
                    "initial_action": rng.choice(ACTIONS),
                    "handling_status": (
                        "resolved"
                        if rng.random() < 0.7
                        else ("investigating" if rng.random() < 0.7 else "reported")
                    ),
                    "reported_by": officer_id,
                    "created_at": symptom_at + timedelta(minutes=30),
                    "updated_at": symptom_at + timedelta(hours=6),
                }
            )

    anthropometric_measurements = []
    for point in sim.points:
        officer_id = officer_by_institution[point.institution_id][1]
        for person in beneficiary_by_institution[point.institution_id]:
            if rng.random() >= 0.2:
                continue
            if person.target_category == "student":
                base_height = rng.uniform(120, 165)
                base_weight = rng.uniform(22, 55)
            elif person.target_category == "toddler":
                base_height = rng.uniform(75, 108)
                base_weight = rng.uniform(9, 20)
            else:
                base_height = rng.uniform(148, 168)
                base_weight = rng.uniform(48, 78)
            for measurement_index, day_offset in enumerate((5, config.days - 5)):
                height = base_height + measurement_index * rng.uniform(0.0, 0.8)
                weight = base_weight + measurement_index * rng.uniform(0.1, 1.2)
                measurement_date = config.start_date + timedelta(days=day_offset)
                anthropometric_measurements.append(
                    {
                        "id": stable_uuid(
                            f"anthropometric/{person.id}/{measurement_index}"
                        ),
                        "beneficiary_id": person.id,
                        "measurement_date": measurement_date,
                        "weight_kg": round(weight, 2),
                        "height_cm": round(height, 2),
                        "arm_circumference_cm": round(
                            rng.uniform(13.0, 27.0), 1
                        ),
                        "nutritional_status": _nutritional_status(weight, height),
                        "measured_by": officer_id,
                        "created_at": _minutes(measurement_date, 9 * 60),
                    }
                )

    mutations = []
    mutation_date = config.start_date + timedelta(days=config.days // 2)
    for point in sim.points:
        groups = group_by_institution[point.institution_id]
        for person in beneficiary_by_institution[point.institution_id]:
            if rng.random() >= 0.03:
                continue
            old_group = person.group_id
            new_group = groups[0] if old_group == groups[1] else groups[1]
            if person.target_category == "student":
                new_category = "student"
            elif person.target_category == "toddler":
                new_category = "student"
            elif person.target_category == "pregnant_women":
                new_category = "lactating_women"
            else:
                new_category = "lactating_women"
            mutations.append(
                {
                    "id": stable_uuid(f"beneficiary_mutation/{person.id}"),
                    "beneficiary_id": person.id,
                    "previous_group_id": old_group,
                    "new_group_id": new_group,
                    "previous_category": person.target_category,
                    "new_category": new_category,
                    "effective_date": mutation_date,
                    "mutation_reason": (
                        "Academic promotion"
                        if person.target_category == "student"
                        else "Health status reassessment"
                    ),
                    "created_at": _minutes(mutation_date, 9 * 60),
                }
            )

    return {
        "recipient_institutions": pl.DataFrame(recipient_institutions),
        "target_groups": pl.DataFrame(target_groups),
        "field_officers": pl.DataFrame(field_officers),
        "beneficiaries": pl.DataFrame(beneficiaries),
        "allergies_restrictions": pl.DataFrame(allergies),
        "shipment_receipts": pl.DataFrame(shipment_receipts),
        "daily_distributions": pl.DataFrame(daily_distributions),
        "consumption_feedback": pl.DataFrame(consumption_feedback),
        "anthropometric_measurements": pl.DataFrame(anthropometric_measurements),
        "health_incident_reports": pl.DataFrame(health_incidents),
        "beneficiary_mutation_history": pl.DataFrame(mutations),
    }
