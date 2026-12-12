"""Synthetic SIPGN OLTP simulation package."""

from __future__ import annotations

from pipelines.sources.simulation.config import SimulationConfig
from pipelines.sources.simulation.model import Simulation, build_simulation
from pipelines.sources.simulation.tables_distribusi import generate_distribusi_tables
from pipelines.sources.simulation.tables_penerima import (
    generate_penerima_manfaat_tables,
)
from pipelines.sources.simulation.tables_produksi import generate_produksi_tables


def generate_all_tables(
    config: SimulationConfig | None = None,
) -> tuple[Simulation, dict[str, dict]]:
    sim = build_simulation(config)
    return sim, {
        "produksi": generate_produksi_tables(sim),
        "distribusi": generate_distribusi_tables(sim),
        "penerima_manfaat": generate_penerima_manfaat_tables(sim),
    }


__all__ = [
    "Simulation",
    "SimulationConfig",
    "build_simulation",
    "generate_all_tables",
    "generate_distribusi_tables",
    "generate_penerima_manfaat_tables",
    "generate_produksi_tables",
]
