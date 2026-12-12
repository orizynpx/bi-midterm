"""Cross-domain simulation model.

The model is built once per run and then projected into the three OLTP
databases. Building it centrally guarantees that production batch codes,
delivery handovers and beneficiary receipts agree across databases.
"""

from __future__ import annotations

import hashlib
import math
import random
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone

from pipelines.sources.simulation.config import SimulationConfig
from pipelines.sources.simulation.reference import (
    ENROLLMENT_RANGE,
    EXTRA_SPPG_REGIONS,
    FIRST_NAMES,
    INSTITUTION_PREFIX,
    INSTITUTION_TYPES,
    LAST_NAMES,
    MENUS,
    PARTNER_PREFIXES,
    PARTNER_SUFFIXES,
    PIC_NAMES,
    REGIONS,
    Region,
)

NAMESPACE = uuid.NAMESPACE_URL


def stable_uuid(key: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"bi_midterm/simulation/v2/{key}"))


def _ts(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


def _minutes(day: date, minutes_after_midnight: int) -> datetime:
    return _ts(day, 0) + timedelta(minutes=minutes_after_midnight)


def weighted_choice(rng: random.Random, options: tuple[tuple[str, float], ...]) -> str:
    threshold = rng.random()
    cumulative = 0.0
    for value, weight in options:
        cumulative += weight
        if threshold <= cumulative:
            return value
    return options[-1][0]


def _birth_date(rng: random.Random, institution_type: str, category: str, today: date) -> date:
    if category == "student":
        age = {
            "sd": rng.randint(6, 12),
            "smp": rng.randint(12, 15),
            "sma": rng.randint(15, 18),
            "pesantren": rng.randint(12, 18),
            "paud": rng.randint(4, 6),
        }.get(institution_type, rng.randint(7, 12))
    elif category == "toddler":
        age = rng.randint(1, 5)
    elif category == "pregnant_women":
        age = rng.randint(20, 38)
    else:
        age = rng.randint(20, 35)
    return date(today.year - age, rng.randint(1, 12), rng.randint(1, 27))


@dataclass(slots=True)
class Unit:
    index: int
    id: str
    code: str
    name: str
    region: Region
    address: str
    capacity: int
    created_at: datetime
    nutritionist_id: str
    chef_id: str
    warehouse_id: str
    admin_id: str


@dataclass(slots=True)
class TargetGroup:
    id: str
    name: str
    academic_period: str = "2026/2027"


@dataclass(slots=True)
class Beneficiary:
    index: int
    id: str
    institution_id: str
    group_id: str
    full_name: str
    nisn: str
    encrypted_nik: bytes
    date_of_birth: date
    gender: str
    target_category: str
    is_active: bool
    created_at: datetime


@dataclass(slots=True)
class Point:
    index: int
    id: str
    code: str
    unit: Unit
    location_type: str
    institution_type: str
    location_name: str
    address: str
    latitude: float
    longitude: float
    open_time: time
    close_time: time
    pic_name: str
    pic_contact: str
    institution_id: str
    institution_code: str
    enrollment: int
    target_groups: list[TargetGroup] = field(default_factory=list)
    officer_ids: list[str] = field(default_factory=list)
    beneficiaries: list[Beneficiary] = field(default_factory=list)


@dataclass(slots=True)
class Batch:
    unit: Unit
    day: date
    day_index: int
    plan_id: str
    realization_id: str
    batch_code: str
    menu_index: int
    target_portions: int
    portions_produced: int
    status: str
    cooking_started_at: datetime
    cooking_finished_at: datetime
    quality_pass: bool
    food_temperature_c: float
    inspected_at: datetime


@dataclass(slots=True)
class Load:
    id: str
    handover_id: str
    receipt_id: str
    order: "Order"
    point: Point
    batch: Batch
    sequence: int
    portion_count: int
    portions_received: int
    loaded_at: datetime
    arrived_at: datetime
    handed_over_at: datetime
    acceptance_status: str
    temperature_at_loading_c: float
    temperature_at_receipt_c: float
    is_on_time: bool
    is_spoiled: bool


@dataclass(slots=True)
class Order:
    id: str
    unit: Unit
    day: date
    day_index: int
    number: str
    route_id: str
    vehicle_id: str
    courier_id: str
    batch: Batch
    departed_at: datetime
    returned_at: datetime
    status: str
    tracking_points: list[tuple[datetime, float, float, float, float]] = field(
        default_factory=list
    )
    loads: list[Load] = field(default_factory=list)


class Simulation:
    """Deterministic in-memory model for one simulation run."""

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.rng = random.Random(config.seed)
        self.master_created_at = _ts(config.start_date - timedelta(days=180), 8)
        self.regions = REGIONS
        self.units: list[Unit] = []
        self.points: list[Point] = []
        self.batches: dict[tuple[int, date], Batch] = {}
        self.orders: list[Order] = []
        self.loads: list[Load] = []
        self._build_units()
        self._build_points()
        self._build_operations()

    # ------------------------------------------------------------------
    # Master data
    # ------------------------------------------------------------------
    def _region_counts(self) -> list[tuple[Region, int]]:
        count = self.config.sppg_count
        base, remainder = divmod(count, len(self.regions))
        result = []
        remaining = remainder
        ordered = sorted(
            enumerate(self.regions),
            key=lambda item: (item[1].code not in EXTRA_SPPG_REGIONS, item[0]),
        )
        extra = {index for index, _ in ordered[:remaining]}
        for index, region in enumerate(self.regions):
            result.append((region, base + (1 if index in extra else 0)))
        return result

    def _build_units(self) -> None:
        global_index = 0
        for region, count in self._region_counts():
            for sequence in range(1, count + 1):
                code = f"SPPG-{region.code}-{sequence:03d}"
                unit_id = stable_uuid(f"service_unit/{code}")
                prefix = PARTNER_PREFIXES[global_index % len(PARTNER_PREFIXES)]
                suffix = PARTNER_SUFFIXES[(global_index // len(PARTNER_PREFIXES)) % len(PARTNER_SUFFIXES)]
                unit = Unit(
                    index=global_index,
                    id=unit_id,
                    code=code,
                    name=f"{prefix} {suffix} {region.city}",
                    region=region,
                    address=(
                        f"Jl. Pangan Sehat No. {12 + global_index % 80}, "
                        f"{region.city}, {region.province}"
                    ),
                    capacity=2200 + (global_index * 137) % 900,
                    created_at=self.master_created_at,
                    nutritionist_id=stable_uuid(f"user/{code}/nutritionist"),
                    chef_id=stable_uuid(f"user/{code}/chef"),
                    warehouse_id=stable_uuid(f"user/{code}/warehouse"),
                    admin_id=stable_uuid(f"user/{code}/admin"),
                )
                self.units.append(unit)
                global_index += 1

    def _build_points(self) -> None:
        for unit in self.units:
            start = (unit.index * 2) % len(INSTITUTION_TYPES)
            for offset in range(self.config.institutions_per_sppg):
                point_index = len(self.points)
                location_type = INSTITUTION_TYPES[(start + offset) % len(INSTITUTION_TYPES)]
                institution_type = location_type
                if location_type == "smp" and (unit.index + offset) % 11 == 0:
                    institution_type = "pesantren"
                prefix = INSTITUTION_PREFIX[institution_type]
                number = point_index + 1
                location_name = f"{prefix} {number:03d} {unit.region.city}"
                code = f"DP-{number:04d}"
                point_id = stable_uuid(f"distribution_point/{code}")
                jitter_lat = ((number * 37) % 60 - 30) / 1000
                jitter_lng = ((number * 53) % 60 - 30) / 1000
                enrollment_range = ENROLLMENT_RANGE[institution_type]
                enrollment = self.rng.randint(*enrollment_range)
                if location_type == "posyandu":
                    open_time, close_time = time(7, 30), time(10, 30)
                elif location_type == "paud":
                    open_time, close_time = time(8, 0), time(10, 0)
                else:
                    open_time, close_time = time(9, 0), time(12, 0)
                point = Point(
                    index=point_index,
                    id=point_id,
                    code=code,
                    unit=unit,
                    location_type=location_type,
                    institution_type=institution_type,
                    location_name=location_name,
                    address=(
                        f"Jl. Pendidikan No. {number}, {unit.region.city}, "
                        f"{unit.region.province}"
                    ),
                    latitude=round(unit.region.latitude + jitter_lat, 6),
                    longitude=round(unit.region.longitude + jitter_lng, 6),
                    open_time=open_time,
                    close_time=close_time,
                    pic_name=PIC_NAMES[number % len(PIC_NAMES)],
                    pic_contact=f"0812-{3000 + number % 6000:04d}-{number:04d}",
                    institution_id=stable_uuid(f"recipient_institution/{code}"),
                    institution_code=f"INS-{number:04d}",
                    enrollment=enrollment,
                )
                point.target_groups = self._target_groups(point)
                point.officer_ids = [
                    stable_uuid(f"field_officer/{point_id}/{role}")
                    for role in ("primary", "secondary")
                ]
                self._build_beneficiaries(point)
                self.points.append(point)

    def _target_groups(self, point: Point) -> list[TargetGroup]:
        if point.institution_type == "posyandu":
            names = ("Balita", "Ibu Hamil & Menyusui")
        elif point.institution_type in {"sd", "smp", "sma", "pesantren"}:
            names = ("Kelas A", "Kelas B")
        else:
            names = ("Kelompok A", "Kelompok B")
        return [
            TargetGroup(
                id=stable_uuid(f"target_group/{point.institution_id}/{index}"),
                name=name,
            )
            for index, name in enumerate(names)
        ]

    def _build_beneficiaries(self, point: Point) -> None:
        count = self.config.beneficiaries_per_institution
        for index in range(count):
            global_index = point.index * count + index
            first = self.rng.choice(FIRST_NAMES)
            last = self.rng.choice(LAST_NAMES)
            if point.institution_type == "posyandu":
                share = index / max(count, 1)
                if share < 0.7:
                    category, group_index, gender = "toddler", 0, self.rng.choice("MF")
                elif share < 0.85:
                    category, group_index, gender = "pregnant_women", 1, "F"
                else:
                    category, group_index, gender = "lactating_women", 1, "F"
            elif point.institution_type in {"paud"}:
                category, group_index = "toddler", index % 2
                gender = self.rng.choice("MF")
            else:
                category, group_index = "student", index % 2
                gender = self.rng.choice("MF")
            point.beneficiaries.append(
                Beneficiary(
                    index=global_index,
                    id=stable_uuid(f"beneficiary/{point.institution_id}/{index}"),
                    institution_id=point.institution_id,
                    group_id=point.target_groups[group_index].id,
                    full_name=f"{first} {last}",
                    nisn=f"NISN{global_index + 1:08d}",
                    encrypted_nik=hashlib.sha256(
                        f"nik/{point.institution_id}/{index}".encode("utf-8")
                    ).digest(),
                    date_of_birth=_birth_date(
                        self.rng, point.institution_type, category, self.config.end_date
                    ),
                    gender=gender,
                    target_category=category,
                    is_active=self.rng.random() > 0.02,
                    created_at=self.master_created_at,
                )
            )

    # ------------------------------------------------------------------
    # Daily operations
    # ------------------------------------------------------------------
    def _build_operations(self) -> None:
        for day_index, day in enumerate(self.config.dates):
            for unit in self.units:
                batch = self._build_batch(unit, day, day_index)
                self.batches[(unit.index, day)] = batch
                order = self._build_order(unit, day, day_index, batch)
                self.orders.append(order)
                self.loads.extend(order.loads)

    def _build_batch(self, unit: Unit, day: date, day_index: int) -> Batch:
        rng = self.rng
        menu_index = (unit.index * 3 + day_index * 7) % len(MENUS)
        weekend_factor = 0.88 if day.weekday() >= 5 else 1.0
        target = int(round(unit.capacity * weekend_factor * rng.uniform(0.92, 1.0)))
        target = max(150, target)
        yield_ratio = rng.uniform(0.94, 1.03)
        produced = max(0, int(round(target * yield_ratio)))
        status = "ready_for_distribution" if rng.random() > 0.01 else "rejected"
        start_minutes = 4 * 60 + 30 + (unit.index % 12) * 3 + rng.randint(0, 20)
        finish_minutes = start_minutes + rng.randint(105, 165)
        quality_pass = rng.random() > 0.035
        if status == "rejected":
            quality_pass = False
        temperature = round(rng.uniform(56.0, 66.0), 2)
        if not quality_pass and rng.random() < 0.6:
            temperature = round(rng.uniform(48.0, 55.0), 2)
        code = f"BATCH-{day:%Y%m%d}-{unit.index + 1:03d}"
        return Batch(
            unit=unit,
            day=day,
            day_index=day_index,
            plan_id=stable_uuid(f"production_plan/{code}"),
            realization_id=stable_uuid(f"production_realization/{code}"),
            batch_code=code,
            menu_index=menu_index,
            target_portions=target,
            portions_produced=produced,
            status=status,
            cooking_started_at=_minutes(day, start_minutes),
            cooking_finished_at=_minutes(day, finish_minutes),
            quality_pass=quality_pass,
            food_temperature_c=temperature,
            inspected_at=_minutes(day, finish_minutes + rng.randint(5, 20)),
        )

    def _allocate_portions(self, batch: Batch, points: list[Point]) -> list[int]:
        weights = []
        for point in points:
            type_factor = 1.0 if point.institution_type in {"sd", "smp", "sma", "pesantren"} else 0.8
            weights.append(max(point.enrollment, 20) * type_factor)
        total_weight = sum(weights) or 1.0
        raw = [batch.portions_produced * weight / total_weight for weight in weights]
        allocations = [int(math.floor(value)) for value in raw]
        remainder = batch.portions_produced - sum(allocations)
        allocations[-1] += remainder
        return allocations

    def _build_order(
        self, unit: Unit, day: date, day_index: int, batch: Batch
    ) -> Order:
        rng = self.rng
        points = [p for p in self.points if p.unit.index == unit.index]
        allocations = self._allocate_portions(batch, points)
        departed_at = batch.cooking_finished_at + timedelta(minutes=rng.randint(15, 45))
        order_id = stable_uuid(f"delivery_order/{unit.code}/{day}")
        order = Order(
            id=order_id,
            unit=unit,
            day=day,
            day_index=day_index,
            number=f"DO-{day:%Y%m%d}-{unit.index + 1:03d}",
            route_id=stable_uuid(f"route/{unit.code}"),
            vehicle_id=stable_uuid(f"fleet_vehicle/{unit.code}/{(day_index + unit.index) % 3}"),
            courier_id=stable_uuid(f"courier/{unit.code}/{(day_index + unit.index) % 2}"),
            batch=batch,
            departed_at=departed_at,
            returned_at=departed_at,
            status="completed",
        )

        last_handover = order.departed_at
        for sequence, (point, portions) in enumerate(zip(points, allocations), start=1):
            loaded_at = order.departed_at - timedelta(minutes=15)
            travel = 20 + (sequence - 1) * 10 + rng.randint(0, 15)
            if rng.random() < 0.05:
                travel += rng.randint(30, 70)
            arrived_at = order.departed_at + timedelta(minutes=travel)
            handed_over_at = arrived_at + timedelta(minutes=rng.randint(5, 18))
            # Inject a small number of genuine late handovers so on-time
            # performance is not a flat 100% in the marts.
            if rng.random() < 0.018:
                close_at = datetime(
                    day.year,
                    day.month,
                    day.day,
                    point.close_time.hour,
                    point.close_time.minute,
                    tzinfo=timezone.utc,
                )
                handed_over_at = max(
                    handed_over_at,
                    close_at + timedelta(minutes=rng.randint(5, 75)),
                )
                arrived_at = handed_over_at - timedelta(minutes=rng.randint(5, 15))
            is_on_time = handed_over_at.time() <= point.close_time
            roll = rng.random()
            is_spoiled = rng.random() < 0.008
            if is_spoiled and roll > 0.25:
                roll = 0.90  # force a short or rejected handover
            if roll < 0.955 and not is_spoiled:
                acceptance = "matched"
                received = portions
            elif roll < 0.985 or is_spoiled:
                acceptance = "short"
                received = int(portions * rng.uniform(0.80, 0.96))
            else:
                acceptance = "rejected"
                received = 0
            if portions == 0:
                acceptance = "rejected"
                received = 0
            last_handover = max(last_handover, handed_over_at)
            load_id = stable_uuid(f"shipment_load/{order_id}/{point.id}")
            handover_id = stable_uuid(f"handover/{order_id}/{point.id}")
            load = Load(
                id=load_id,
                handover_id=handover_id,
                receipt_id=stable_uuid(f"shipment_receipt/{handover_id}"),
                order=order,
                point=point,
                batch=batch,
                sequence=sequence,
                portion_count=portions,
                portions_received=received,
                loaded_at=loaded_at,
                arrived_at=arrived_at,
                handed_over_at=handed_over_at,
                acceptance_status=acceptance,
                temperature_at_loading_c=round(rng.uniform(56.0, 65.0), 2),
                temperature_at_receipt_c=round(rng.uniform(52.0, 62.0), 2),
                is_on_time=is_on_time,
                is_spoiled=is_spoiled,
            )
            order.loads.append(load)
            for stop in range(3):
                recorded = order.departed_at + timedelta(minutes=stop * 20)
                progress = stop / 3
                order.tracking_points.append(
                    (
                        recorded,
                        round(
                            unit.region.latitude
                            + (point.latitude - unit.region.latitude) * progress
                            + rng.uniform(-0.003, 0.003),
                            6,
                        ),
                        round(
                            unit.region.longitude
                            + (point.longitude - unit.region.longitude) * progress
                            + rng.uniform(-0.003, 0.003),
                            6,
                        ),
                        round(rng.uniform(54.0, 63.0), 2),
                        round(rng.uniform(18.0, 46.0), 2),
                    )
                )
        order.returned_at = last_handover + timedelta(minutes=rng.randint(20, 50))
        return order


def build_simulation(config: SimulationConfig | None = None) -> Simulation:
    return Simulation(config or SimulationConfig.from_env())
