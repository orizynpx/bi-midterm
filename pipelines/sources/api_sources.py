from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import polars as pl

CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "api_cache"
DEFAULT_TIMEOUT = 20.0
USER_AGENT = "bi-midterm-etl/0.1 (https://github.com/orizyn/bi_midterm)"

# One representative desa per SPPG region. The BMKG forecast endpoint requires
# a full adm4 code; these come from api-wilayah-indo's desa listings.
WEATHER_STATIONS = {
    "3171": "31.71.01.1001",
    "3172": "31.72.01.1001",
    "3173": "31.73.01.1001",
    "3273": "32.73.01.1001",
    "3374": "33.74.01.1001",
    "3578": "35.78.01.1001",
    "1271": "12.71.01.1001",
    "5171": "51.71.01.1001",
    "7371": "73.71.01.1001",
}


def _fetch_json(url: str, cache_name: str, force_refresh: bool = False) -> Any:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{cache_name}.json"
    if cache_path.exists() and not force_refresh:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    with httpx.Client(
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()

    cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def extract_wilayah_indonesia(force_refresh: bool = False) -> pl.DataFrame:
    provinces = _fetch_json(
        "https://api-wilayah-indo.pages.dev/data/provinsi.json",
        "wilayah_provinsi",
        force_refresh=force_refresh,
    )
    regencies = _fetch_json(
        "https://api-wilayah-indo.pages.dev/data/kabupaten.json",
        "wilayah_kabupaten",
        force_refresh=force_refresh,
    )

    prov_map = {str(p["kode"]): p["nama"] for p in provinces}
    rows = [
        {
            "region_code": str(r["kode"]).replace(".", ""),
            "regency_code": str(r["kode"]),
            "regency_name": str(r["nama"]),
            "province_code": str(r["kode"]).split(".")[0],
            "province_name": prov_map.get(str(r["kode"]).split(".")[0], ""),
        }
        for r in regencies
    ]
    return pl.DataFrame(rows)


def extract_bmkg_weather(
    adm4: str = "63.71.02.1005",
    force_refresh: bool = False,
) -> pl.DataFrame:
    url = f"https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={adm4}"
    payload = _fetch_json(url, f"bmkg_{adm4}", force_refresh=force_refresh)

    rows: list[dict[str, Any]] = []
    for entry in payload.get("data", []):
        loc = entry.get("lokasi", {})
        for day_slots in entry.get("cuaca", []):
            for slot in day_slots:
                rows.append(
                    {
                        "adm4": str(loc.get("adm4", adm4)),
                        "province": loc.get("provinsi"),
                        "regency": loc.get("kotkab"),
                        "district": loc.get("kecamatan"),
                        "village": loc.get("desa"),
                        "local_datetime": slot.get("local_datetime"),
                        "utc_datetime": slot.get("utc_datetime"),
                        "temperature_c": slot.get("t"),
                        "humidity_pct": slot.get("hu"),
                        "weather_desc": slot.get("weather_desc_en") or slot.get("weather_desc"),
                        "wind_speed_kmh": slot.get("ws"),
                        "wind_direction": slot.get("wd"),
                    }
                )
    return pl.DataFrame(rows)


def extract_bmkg_weather_all(force_refresh: bool = False) -> pl.DataFrame:
    frames = [
        extract_bmkg_weather(adm4=adm4, force_refresh=force_refresh)
        for adm4 in WEATHER_STATIONS.values()
    ]
    return pl.concat([frame for frame in frames if frame.height > 0], how="vertical")


def extract_searchalicious(
    query: str = "nasi",
    page_size: int = 20,
    force_refresh: bool = False,
) -> pl.DataFrame:
    url = f"https://search.openfoodfacts.org/search?q={query}&page_size={page_size}"
    payload = _fetch_json(url, f"searchalicious_{query}", force_refresh=force_refresh)

    rows = [
        {
            "code": str(hit.get("code", "")),
            "product_name": hit.get("product_name") or "",
            "brands": ", ".join(hit.get("brands") or []),
            "nutriscore_grade": hit.get("nutriscore_grade"),
            "lang": hit.get("lang"),
            "last_indexed_datetime": hit.get("last_indexed_datetime"),
        }
        for hit in payload.get("hits", [])
    ]
    return pl.DataFrame(rows)


def extract_openfoodfacts(
    codes: tuple[str, ...] = ("8992761139018", "8996001301014", "8991002101128"),
    force_refresh: bool = False,
) -> pl.DataFrame:
    rows: list[dict[str, Any]] = []
    for code in codes:
        url = f"https://id.openfoodfacts.org/api/v3/product/{code}.json"
        try:
            payload = _fetch_json(url, f"openfoodfacts_{code}", force_refresh=force_refresh)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                continue
            raise
        prod = payload.get("product") or {}
        nutriments = prod.get("nutriments") or {}
        rows.append(
            {
                "code": str(payload.get("code", code)),
                "product_name": prod.get("product_name") or prod.get("product_name_id") or "",
                "brands": prod.get("brands") or "",
                "nutriscore_grade": prod.get("nutriscore_grade"),
                "energy_kcal_100g": nutriments.get("energy-kcal_100g"),
                "proteins_100g": nutriments.get("proteins_100g"),
                "carbohydrates_100g": nutriments.get("carbohydrates_100g"),
                "fat_100g": nutriments.get("fat_100g"),
            }
        )
    return pl.DataFrame(rows)
