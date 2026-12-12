"""Project the simulation model into ``sipgn_distribusi`` tables."""

from __future__ import annotations

import random
from datetime import timedelta

import polars as pl

from pipelines.sources.simulation.model import Simulation, stable_uuid

VEHICLE_TYPES = ("box_truck", "thermal_van", "box_motorcycle")
RETURN_CONDITIONS = (("intact", 0.94), ("damaged", 0.04), ("missing", 0.02))


def _weighted(rng: random.Random, options: tuple[tuple[str, float], ...]) -> str:
    threshold = rng.random()
    cumulative = 0.0
    for value, weight in options:
        cumulative += weight
        if threshold <= cumulative:
            return value
    return options[-1][0]


def generate_distribusi_tables(sim: Simulation) -> dict[str, pl.DataFrame]:
    config = sim.config
    rng = random.Random(config.seed + 202)

    fleet_vehicles = []
    couriers = []
    routes = []
    route_stops = []
    container_assets = []
    for unit in sim.units:
        for vehicle_index in range(3):
            vehicle_type = VEHICLE_TYPES[vehicle_index % len(VEHICLE_TYPES)]
            fleet_vehicles.append(
                {
                    "id": stable_uuid(f"fleet_vehicle/{unit.code}/{vehicle_index}"),
                    "service_unit_id": unit.id,
                    "license_plate": f"B {1000 + unit.index * 7 + vehicle_index} KZ",
                    "vehicle_type": vehicle_type,
                    "container_capacity": 1200 if vehicle_type != "box_motorcycle" else 60,
                    "has_temperature_control": vehicle_type != "box_motorcycle",
                    "operational_status": (
                        "on_duty"
                        if rng.random() < 0.94
                        else ("maintenance" if rng.random() < 0.7 else "ready")
                    ),
                    "created_at": unit.created_at,
                    "updated_at": unit.created_at,
                }
            )
        for courier_index in range(2):
            couriers.append(
                {
                    "id": stable_uuid(f"courier/{unit.code}/{courier_index}"),
                    "service_unit_id": unit.id,
                    "full_name": (
                        f"Kurir {unit.region.city} {unit.index + 1:02d}"
                        f"-{courier_index + 1}"
                    ),
                    "phone_number": (
                        f"0813-{4000 + unit.index % 5000:04d}-{courier_index + 1:04d}"
                    ),
                    "driver_license_number": (
                        f"SIM-{unit.region.code}-{unit.index + 1:03d}-{courier_index + 1}"
                    ),
                    "is_active": True,
                    "created_at": unit.created_at,
                    "updated_at": unit.created_at,
                }
            )
        route_id = stable_uuid(f"route/{unit.code}")
        points = [p for p in sim.points if p.unit.index == unit.index]
        routes.append(
            {
                "id": route_id,
                "service_unit_id": unit.id,
                "route_code": f"RTE-{unit.index + 1:03d}",
                "route_name": f"Rute Distribusi {unit.region.city} {unit.index + 1:03d}",
                "estimated_duration_minutes": 60 + len(points) * 15,
                "is_active": True,
                "created_at": unit.created_at,
                "updated_at": unit.created_at,
            }
        )
        for sequence, point in enumerate(points, start=1):
            route_stops.append(
                {
                    "id": stable_uuid(f"route_stop/{route_id}/{sequence}"),
                    "route_id": route_id,
                    "distribution_point_id": point.id,
                    "stop_sequence": sequence,
                    "estimated_distance_km": round(2.5 + sequence * 1.7 + unit.index % 5, 2),
                }
            )
        for container_index in range(6):
            container_assets.append(
                {
                    "id": stable_uuid(f"container_asset/{unit.code}/{container_index}"),
                    "service_unit_id": unit.id,
                    "container_code": f"CONT-{unit.index + 1:03d}-{container_index + 1:02d}",
                    "container_type": "insulated_food_pan",
                    "portion_capacity": 250,
                    "condition": (
                        "good"
                        if rng.random() < 0.9
                        else ("needs_repair" if rng.random() < 0.8 else "damaged")
                    ),
                    "created_at": unit.created_at,
                    "updated_at": unit.created_at,
                }
            )

    distribution_points = []
    for point in sim.points:
        distribution_points.append(
            {
                "id": point.id,
                "point_code": point.code,
                "location_name": point.location_name,
                "location_type": point.location_type,
                "address": point.address,
                "latitude": point.latitude,
                "longitude": point.longitude,
                "receiving_open_time": point.open_time,
                "receiving_close_time": point.close_time,
                "pic_name": point.pic_name,
                "pic_contact": point.pic_contact,
                "created_at": point.unit.created_at,
                "updated_at": point.unit.created_at,
            }
        )

    delivery_orders = []
    shipment_loads = []
    handovers = []
    tracking_logs = []
    incidents = []
    container_returns = []
    container_return_details = []
    tracking_id = 0

    for order in sim.orders:
        unit = order.unit
        delivery_orders.append(
            {
                "id": order.id,
                "delivery_order_number": order.number,
                "service_unit_id": unit.id,
                "route_id": order.route_id,
                "fleet_vehicle_id": order.vehicle_id,
                "courier_id": order.courier_id,
                "delivery_date": order.day,
                "departed_at": order.departed_at,
                "returned_at": order.returned_at,
                "status": order.status,
                "created_at": order.departed_at - timedelta(hours=1),
                "updated_at": order.returned_at,
            }
        )
        for timestamp, latitude, longitude, temperature, speed in order.tracking_points:
            tracking_id += 1
            tracking_logs.append(
                {
                    "id": tracking_id,
                    "delivery_order_id": order.id,
                    "recorded_at": timestamp,
                    "latitude": latitude,
                    "longitude": longitude,
                    "cargo_temperature_c": temperature,
                    "speed_kmh": speed,
                }
            )
        for load in order.loads:
            point = load.point
            container_id = stable_uuid(
                f"container_asset/{unit.code}/{(load.sequence - 1) % 6}"
            )
            shipment_loads.append(
                {
                    "id": load.id,
                    "delivery_order_id": order.id,
                    "distribution_point_id": point.id,
                    "container_asset_id": container_id,
                    "production_batch_code": order.batch.batch_code,
                    "portion_count": load.portion_count,
                    "loaded_at": load.loaded_at,
                    "temperature_at_loading_c": load.temperature_at_loading_c,
                }
            )
            handovers.append(
                {
                    "id": load.handover_id,
                    "delivery_order_id": order.id,
                    "distribution_point_id": point.id,
                    "arrived_at": load.arrived_at,
                    "handed_over_at": load.handed_over_at,
                    "portions_received": load.portions_received,
                    "temperature_at_receipt_c": load.temperature_at_receipt_c,
                    "recipient_name": point.pic_name,
                    "photo_proof_url": (
                        f"s3://sipgn/handovers/{point.code}/{order.day}/photo.jpg"
                    ),
                    "signature_url": (
                        f"s3://sipgn/handovers/{point.code}/{order.day}/signature.png"
                    ),
                    "acceptance_status": load.acceptance_status,
                }
            )
            if not load.is_on_time:
                incidents.append(
                    {
                        "id": stable_uuid(f"distribution_incident/delay/{load.id}"),
                        "delivery_order_id": order.id,
                        "distribution_point_id": point.id,
                        "incident_type": "delay",
                        "occurred_at": load.handed_over_at,
                        "affected_portions": 0,
                        "description": (
                            "Vehicle arrived after the receiving window closed."
                        ),
                        "photo_proof_url": None,
                        "resolution_status": _weighted(
                            rng,
                            (("resolved", 0.75), ("in_progress", 0.18), ("open", 0.07)),
                        ),
                    }
                )
            if load.acceptance_status == "short":
                incidents.append(
                    {
                        "id": stable_uuid(f"distribution_incident/short/{load.id}"),
                        "delivery_order_id": order.id,
                        "distribution_point_id": point.id,
                        "incident_type": "rejection",
                        "occurred_at": load.handed_over_at,
                        "affected_portions": load.portion_count - load.portions_received,
                        "description": (
                            "Portions short of the loaded count; partial handover "
                            "accepted by the institution."
                        ),
                        "photo_proof_url": None,
                        "resolution_status": "resolved",
                    }
                )
            if load.acceptance_status == "rejected":
                incidents.append(
                    {
                        "id": stable_uuid(f"distribution_incident/rejected/{load.id}"),
                        "delivery_order_id": order.id,
                        "distribution_point_id": point.id,
                        "incident_type": "rejection",
                        "occurred_at": load.handed_over_at,
                        "affected_portions": load.portion_count,
                        "description": (
                            "Institution rejected the handover due to food quality "
                            "or temperature concerns."
                        ),
                        "photo_proof_url": None,
                        "resolution_status": "in_progress",
                    }
                )
            if load.is_spoiled:
                incidents.append(
                    {
                        "id": stable_uuid(f"distribution_incident/spoilage/{load.id}"),
                        "delivery_order_id": order.id,
                        "distribution_point_id": point.id,
                        "incident_type": "food_spoilage",
                        "occurred_at": load.handed_over_at,
                        "affected_portions": load.portion_count,
                        "description": "Cargo temperature exceeded the safe holding range.",
                        "photo_proof_url": None,
                        "resolution_status": "resolved",
                    }
                )
        if rng.random() < 0.02:
            point = order.loads[0].point
            incidents.append(
                {
                    "id": stable_uuid(f"distribution_incident/vehicle/{order.id}"),
                    "delivery_order_id": order.id,
                    "distribution_point_id": point.id,
                    "incident_type": "vehicle_issue",
                    "occurred_at": order.departed_at + timedelta(minutes=35),
                    "affected_portions": 0,
                    "description": "Tyre pressure warning required a short roadside check.",
                    "photo_proof_url": None,
                    "resolution_status": "resolved",
                }
            )

        return_id = stable_uuid(f"container_return/{order.id}")
        returned_containers = min(6, max(1, len(order.loads) + 2))
        container_ids = [
            stable_uuid(f"container_asset/{unit.code}/{index}")
            for index in range(returned_containers)
        ]
        container_returns.append(
            {
                "id": return_id,
                "delivery_order_id": order.id,
                "distribution_point_id": order.loads[-1].point.id,
                "picked_up_at": order.loads[-1].handed_over_at + timedelta(minutes=10),
                "arrived_at_kitchen_at": order.returned_at,
                "containers_returned": returned_containers,
                "containers_discrepancy": 0 if rng.random() > 0.08 else 1,
                "kitchen_staff_name": f"Petugas Dapur {unit.index + 1:03d}",
                "notes": None if rng.random() > 0.15 else "One lid returned with a crack.",
            }
        )
        for container_id in container_ids:
            container_return_details.append(
                {
                    "id": stable_uuid(f"container_return_detail/{return_id}/{container_id}"),
                    "container_return_id": return_id,
                    "container_asset_id": container_id,
                    "return_condition": _weighted(rng, RETURN_CONDITIONS),
                }
            )

    return {
        "fleet_vehicles": pl.DataFrame(fleet_vehicles),
        "couriers": pl.DataFrame(couriers),
        "distribution_points": pl.DataFrame(distribution_points),
        "routes": pl.DataFrame(routes),
        "route_stops": pl.DataFrame(route_stops),
        "container_assets": pl.DataFrame(container_assets),
        "delivery_orders": pl.DataFrame(delivery_orders),
        "shipment_loads": pl.DataFrame(shipment_loads),
        "tracking_logs": pl.DataFrame(tracking_logs),
        "handovers": pl.DataFrame(handovers),
        "distribution_incidents": pl.DataFrame(incidents),
        "container_returns": pl.DataFrame(container_returns),
        "container_return_details": pl.DataFrame(container_return_details),
    }
