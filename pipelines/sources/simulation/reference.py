"""Reference data used by the SIPGN simulation.

All codes are derived from the real Indonesian region codes already present in
``raw_apis.wilayah_indonesia`` so the warehouse can join the API dimension.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    code: str
    city: str
    province: str
    latitude: float
    longitude: float


REGIONS: tuple[Region, ...] = (
    Region("1271", "Kota Medan", "Sumatera Utara", 3.595, 98.672),
    Region("1371", "Kota Padang", "Sumatera Barat", -0.947, 100.417),
    Region("1671", "Kota Palembang", "Sumatera Selatan", -2.976, 104.775),
    Region("3171", "Jakarta Pusat", "DKI Jakarta", -6.175, 106.827),
    Region("3172", "Jakarta Utara", "DKI Jakarta", -6.121, 106.774),
    Region("3173", "Jakarta Barat", "DKI Jakarta", -6.168, 106.758),
    Region("3201", "Kabupaten Bogor", "Jawa Barat", -6.597, 106.806),
    Region("3273", "Kota Bandung", "Jawa Barat", -6.917, 107.619),
    Region("3374", "Kota Semarang", "Jawa Tengah", -6.993, 110.420),
    Region("3471", "Kota Yogyakarta", "DI Yogyakarta", -7.795, 110.369),
    Region("3578", "Kota Surabaya", "Jawa Timur", -7.257, 112.752),
    Region("5171", "Kota Denpasar", "Bali", -8.670, 115.212),
    Region("5371", "Kota Kupang", "Nusa Tenggara Timur", -10.177, 123.607),
    Region("6171", "Kota Pontianak", "Kalimantan Barat", -0.026, 109.342),
    Region("6471", "Kota Balikpapan", "Kalimantan Timur", -1.237, 116.852),
    Region("7371", "Kota Makassar", "Sulawesi Selatan", -5.147, 119.432),
    Region("8171", "Kota Ambon", "Maluku", -3.695, 128.181),
    Region("9171", "Kota Jayapura", "Papua", -2.591, 140.669),
)

# Regions that receive a third SPPG in the default 50-unit configuration.
EXTRA_SPPG_REGIONS = {
    "1271",
    "1671",
    "3171",
    "3172",
    "3173",
    "3201",
    "3273",
    "3374",
    "3471",
    "3578",
    "5171",
    "6171",
    "6471",
    "7371",
}

PARTNER_PREFIXES = (
    "Yayasan Gizi",
    "Koperasi Pangan",
    "Mitra Dapur",
    "BUMDes Gizi",
    "Yayasan Bakti",
    "Koperasi Tani",
)

PARTNER_SUFFIXES = (
    "Nusantara",
    "Sejahtera",
    "Mandiri",
    "Bersama",
    "Sentosa",
    "Lestari",
    "Utama",
)

FIRST_NAMES = (
    "Aisyah", "Budi", "Citra", "Dimas", "Eka", "Fajar", "Gita", "Hasan",
    "Indra", "Jihan", "Kartika", "Lukman", "Maya", "Nanda", "Oki", "Putri",
    "Rafi", "Sinta", "Taufik", "Uma", "Vina", "Wahyu", "Yani", "Zaki",
    "Nabila", "Adi", "Bella", "Cahya", "Dewi", "Erlangga", "Farah", "Galih",
    "Hana", "Iqbal", "Joko", "Kiki", "Laras", "Mega", "Naufal", "Olivia",
)

LAST_NAMES = (
    "Pratama", "Lestari", "Saputra", "Wijaya", "Rahmawati", "Hidayat",
    "Kusuma", "Anggraini", "Setiawan", "Permata", "Nugroho", "Safitri",
    "Firmansyah", "Maulana", "Puspita", "Ramadhan", "Suryani", "Wibowo",
    "Hartono", "Handayani",
)

COURIER_NAMES = (
    "Slamet Riyadi", "Yusuf Maulana", "Teguh Wibowo", "Ahmad Fauzi",
    "Rizal Pratama", "Bagus Setiawan", "Doni Kurniawan", "Ilham Saputra",
    "Wahyu Hidayat", "Arif Firmansyah", "Bambang Suryo", "Candra Wijaya",
    "Dedi Kurnia", "Eko Prasetyo", "Fajar Nugraha", "Galih Permana",
    "Hendra Susanto", "Irfan Maulana", "Jaka Santosa", "Kurnia Adi",
)

PIC_NAMES = (
    "Ibu Ratna", "Bapak Surya", "Ibu Ningsih", "Bapak Darmawan",
    "Ibu Wulandari", "Bapak Hidayat", "Ibu Puspasari", "Bapak Mahendra",
    "Ibu Kusuma", "Bapak Nugraha", "Ibu Sari", "Bapak Joko",
    "Ibu Endang", "Bapak Sigit", "Ibu Retno", "Bapak Yanto",
    "Ibu Tuti", "Bapak Asep", "Ibu Lilis", "Bapak Dedi",
)

OFFICER_NAMES = (
    "Rahmat Hidayat", "Sari Dewi", "Ahmad Junaidi", "Nurul Hidayah",
    "Yuni Astuti", "Agung Saputra", "Mira Sari", "Dedi Kurnia",
    "Rina Marlina", "Hadi Purnomo", "Laila Fitriani", "Sentot Prabowo",
    "Nadia Rahma", "Oscar Simbolon", "Putu Ayu", "Rendi Saputra",
    "Siti Aminah", "Toni Gunawan", "Umi Kalsum", "Vera Simanjuntak",
)

STUDENT_FIRST_NAMES = FIRST_NAMES
STUDENT_LAST_NAMES = LAST_NAMES


@dataclass(frozen=True)
class Ingredient:
    code: str
    name: str
    category: str
    unit: str
    shelf_life_days: int
    base_price: float


INGREDIENTS: tuple[Ingredient, ...] = (
    Ingredient("ING-001", "Rice", "carbohydrate", "kg", 180, 14_500),
    Ingredient("ING-002", "Chicken", "protein", "kg", 3, 38_000),
    Ingredient("ING-003", "Egg", "protein", "kg", 14, 30_000),
    Ingredient("ING-004", "Tofu", "protein", "kg", 5, 12_000),
    Ingredient("ING-005", "Tempeh", "protein", "kg", 7, 14_000),
    Ingredient("ING-006", "Spinach", "vegetable", "kg", 3, 9_000),
    Ingredient("ING-007", "Carrot", "vegetable", "kg", 14, 12_000),
    Ingredient("ING-008", "Banana", "fruit", "kg", 7, 15_000),
    Ingredient("ING-009", "Mung Beans", "protein", "kg", 90, 26_000),
    Ingredient("ING-010", "Fish", "protein", "kg", 3, 42_000),
    Ingredient("ING-011", "Milk", "protein", "l", 5, 19_000),
    Ingredient("ING-012", "Cooking Oil", "seasoning", "l", 180, 17_000),
    Ingredient("ING-013", "Sugar", "seasoning", "kg", 365, 15_000),
    Ingredient("ING-014", "Salt", "seasoning", "kg", 730, 6_000),
    Ingredient("ING-015", "Shallot", "seasoning", "kg", 21, 28_000),
    Ingredient("ING-016", "Garlic", "seasoning", "kg", 30, 32_000),
    Ingredient("ING-017", "Potato", "carbohydrate", "kg", 30, 13_000),
    Ingredient("ING-018", "Cabbage", "vegetable", "kg", 7, 8_000),
    Ingredient("ING-019", "Tomato", "vegetable", "kg", 7, 11_000),
    Ingredient("ING-020", "Orange", "fruit", "kg", 10, 18_000),
    Ingredient("ING-021", "Beef", "protein", "kg", 3, 95_000),
    Ingredient("ING-022", "Corn", "carbohydrate", "kg", 30, 12_000),
    Ingredient("ING-023", "Cassava", "carbohydrate", "kg", 14, 7_000),
    Ingredient("ING-024", "Peanut", "protein", "kg", 90, 24_000),
    Ingredient("ING-025", "Coconut Milk", "seasoning", "l", 5, 22_000),
    Ingredient("ING-026", "Noodles", "carbohydrate", "kg", 120, 20_000),
    Ingredient("ING-027", "Wheat Flour", "carbohydrate", "kg", 180, 13_000),
    Ingredient("ING-028", "Red Chili", "seasoning", "kg", 14, 35_000),
    Ingredient("ING-029", "Sweet Soy Sauce", "seasoning", "l", 180, 25_000),
    Ingredient("ING-030", "Yogurt", "protein", "l", 14, 28_000),
)

INGREDIENT_BY_CODE = {item.code: item for item in INGREDIENTS}

PROTEINS = ("ING-002", "ING-003", "ING-004", "ING-005", "ING-010", "ING-021")
PLANT_PROTEINS = ("ING-004", "ING-005", "ING-009", "ING-024")
CARBOHYDRATES = ("ING-001", "ING-017", "ING-022", "ING-023", "ING-026", "ING-027")
VEGETABLES = ("ING-006", "ING-007", "ING-018", "ING-019")
FRUITS = ("ING-008", "ING-020")
SEASONINGS = ("ING-012", "ING-013", "ING-014", "ING-015", "ING-016", "ING-025", "ING-028", "ING-029")

MENU_TARGETS = ("paud", "sd", "smp", "sma", "pregnant_women")

MENU_NAMES = (
    "Nasi Ayam Sayur", "Nasi Telur Bacem", "Nasi Tempe Orek", "Nasi Ikan Kuah Kuning",
    "Nasi Tofu Kukus", "Bubur Kacang Hijau", "Nasi Ayam Kecap", "Nasi Telur Dadar",
    "Nasi Ikan Bakar", "Nasi Sayur Tempe", "Nasi Ayam Bumbu Kuning", "Nasi Buah Pisang",
    "Nasi Rendang Daging", "Nasi Sayur Lodeh", "Nasi Telur Balado", "Nasi Pepes Ikan",
    "Bubur Ayam Sayur", "Nasi Goreng Sayur", "Nasi Tahu Bacem", "Nasi Ayam Panggang",
    "Nasi Ikan Teriyaki", "Nasi Tempe Bacem", "Nasi Sayur Asem", "Nasi Telur Kukus",
    "Nasi Daging Semur", "Nasi Bola-Bola Tempe", "Nasi Sup Ayam", "Nasi Ikan Kukus",
    "Nasi Capcay Telur", "Nasi Buah Jeruk",
)


@dataclass(frozen=True)
class Menu:
    code: str
    name: str
    target_category: str
    target_calories: float
    target_protein_g: float
    composition: tuple[tuple[str, float], ...]


def _build_menus() -> tuple[Menu, ...]:
    menus: list[Menu] = []
    for index, name in enumerate(MENU_NAMES):
        protein = PROTEINS[index % len(PROTEINS)]
        carb = (
            "ING-001"
            if index % 5 != 4
            else CARBOHYDRATES[index % len(CARBOHYDRATES)]
        )
        vegetable = VEGETABLES[index % len(VEGETABLES)]
        seasoning = SEASONINGS[index % len(SEASONINGS)]
        composition: list[tuple[str, float]] = [
            (carb, 100.0 + (index % 4) * 10.0),
            (protein, 55.0 + (index % 5) * 5.0),
            (vegetable, 35.0 + (index % 3) * 5.0),
            (seasoning, 5.0 + (index % 3) * 2.0),
        ]
        if index % 2 == 0:
            composition.append((FRUITS[index % len(FRUITS)], 50.0))
        if index % 3 != 0:
            composition.append(("ING-012", 7.0))
        if index % 4 == 0:
            composition.append(("ING-014", 1.0))
        merged: dict[str, float] = {}
        for ingredient_code, quantity in composition:
            merged[ingredient_code] = merged.get(ingredient_code, 0.0) + quantity
        composition = list(merged.items())
        target_category = MENU_TARGETS[index % len(MENU_TARGETS)]
        calories = 430.0 + (index % 8) * 40.0
        protein_g = 14.0 + (index % 7) * 2.5
        menus.append(
            Menu(
                code=f"MNU-{index + 1:03d}",
                name=name,
                target_category=target_category,
                target_calories=calories,
                target_protein_g=protein_g,
                composition=tuple(composition),
            )
        )
    return tuple(menus)


MENUS: tuple[Menu, ...] = _build_menus()

EQUIPMENT = (
    ("Steam Boiler", "200 L"),
    ("Industrial Rice Cooker", "150 kg"),
    ("Cold Storage", "2,000 L"),
    ("Food Warmer", "300 portions"),
    ("Vegetable Cutter", "80 kg/hour"),
)

INSTITUTION_TYPES = ("sd", "smp", "paud", "sma", "posyandu")

INSTITUTION_PREFIX = {
    "sd": "SD Negeri",
    "smp": "SMP Negeri",
    "sma": "SMA Negeri",
    "paud": "PAUD Tunas Bangsa",
    "posyandu": "Posyandu Melati",
    "pesantren": "Pesantren Al-Hikmah",
}

ENROLLMENT_RANGE = {
    "sd": (240, 430),
    "smp": (180, 340),
    "sma": (150, 300),
    "paud": (40, 90),
    "posyandu": (50, 110),
    "pesantren": (120, 260),
}

TARGET_CATEGORY_WEIGHTS = {
    "sd": (("student", 1.0),),
    "smp": (("student", 1.0),),
    "sma": (("student", 1.0),),
    "pesantren": (("student", 1.0),),
    "paud": (("toddler", 1.0),),
    "posyandu": (("toddler", 0.7), ("pregnant_women", 0.15), ("lactating_women", 0.15)),
}

ALLERGENS = (("peanut", 0.3), ("dairy", 0.2), ("egg", 0.25), ("seafood", 0.15), ("gluten", 0.1))
ALLERGEN_SEVERITY = (("mild", 0.55), ("moderate", 0.35), ("severe", 0.10))

COMPLAINT_CATEGORIES = (
    "delivery_delay",
    "portion_shortage",
    "food_quality",
    "packaging_hygiene",
    "allergy_incident",
    "menu_variety",
)
COMPLAINT_CHANNELS = ("web_portal", "hotline_150", "whatsapp", "email", "field_visit")
COMPLAINT_SEVERITIES = (("low", 0.30), ("medium", 0.45), ("high", 0.20), ("critical", 0.05))
