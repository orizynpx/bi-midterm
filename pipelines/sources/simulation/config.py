"""Scale knobs for the synthetic SIPGN OLTP simulation.

The defaults produce roughly 100k fact rows: 50 SPPG x 30 days, 150
institutions and 3,000 sampled beneficiaries. Every value can be overridden
with an environment variable so the Docker seeder and local runs stay in sync.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, timedelta


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


@dataclass(frozen=True)
class SimulationConfig:
    sppg_count: int = 50
    days: int = 30
    institutions_per_sppg: int = 3
    beneficiaries_per_institution: int = 20
    seed: int = 42
    end_date: date = date(2026, 12, 13)

    @property
    def start_date(self) -> date:
        return self.end_date - timedelta(days=self.days - 1)

    @property
    def dates(self) -> list[date]:
        return [self.start_date + timedelta(days=offset) for offset in range(self.days)]

    @property
    def institution_count(self) -> int:
        return self.sppg_count * self.institutions_per_sppg

    @property
    def beneficiary_count(self) -> int:
        return self.institution_count * self.beneficiaries_per_institution

    @classmethod
    def from_env(cls) -> "SimulationConfig":
        end_raw = os.environ.get("SIM_END_DATE")
        return cls(
            sppg_count=_env_int("SIM_SPPG_COUNT", cls.sppg_count),
            days=_env_int("SIM_DAYS", cls.days),
            institutions_per_sppg=_env_int(
                "SIM_INSTITUTIONS_PER_SPPG", cls.institutions_per_sppg
            ),
            beneficiaries_per_institution=_env_int(
                "SIM_BENEFICIARIES_PER_INSTITUTION",
                cls.beneficiaries_per_institution,
            ),
            seed=_env_int("SIM_SEED", cls.seed),
            end_date=date.fromisoformat(end_raw) if end_raw else cls.end_date,
        )


DEFAULT_CONFIG = SimulationConfig.from_env()
