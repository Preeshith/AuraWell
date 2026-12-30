"""Curated nutrition lookup service (Indian & general foods) with uncertainty labels."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class NutritionEntry:
    key: str
    name: str
    category: str
    default_unit: str
    serving_grams: float
    calories_est: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    aliases: tuple[str, ...]
    source: str = "NIN/IFCT & USDA reference estimates"


NUTRITION_DB: Dict[str, NutritionEntry] = {
    "idli": NutritionEntry(
        key="idli",
        name="Idli (Steamed Rice & Lentil Cake)",
        category="Indian Breakfast",
        default_unit="piece",
        serving_grams=45.0,
        calories_est=58.0,
        protein_g=2.0,
        carbs_g=12.0,
        fat_g=0.3,
        fiber_g=0.6,
        aliases=("idli", "idlis", "idly", "steamed idli"),
    ),
    "dosa": NutritionEntry(
        key="dosa",
        name="Plain Dosa",
        category="Indian Breakfast",
        default_unit="piece",
        serving_grams=80.0,
        calories_est=135.0,
        protein_g=3.5,
        carbs_g=23.0,
        fat_g=3.2,
        fiber_g=1.2,
        aliases=("dosa", "dosas", "plain dosa", "dosai"),
    ),
    "masala_dosa": NutritionEntry(
        key="masala_dosa",
        name="Masala Dosa",
        category="Indian Breakfast",
        default_unit="piece",
        serving_grams=160.0,
        calories_est=270.0,
        protein_g=6.0,
        carbs_g=42.0,
        fat_g=8.5,
        fiber_g=3.0,
        aliases=("masala dosa", "masala dosai"),
    ),
    "sambar": NutritionEntry(
        key="sambar",
        name="Sambar (Lentil & Vegetable Stew)",
        category="Indian Dish",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=110.0,
        protein_g=5.0,
        carbs_g=16.0,
        fat_g=2.5,
        fiber_g=3.5,
        aliases=("sambar", "sambhar"),
    ),
    "coconut_chutney": NutritionEntry(
        key="coconut_chutney",
        name="Coconut Chutney",
        category="Condiment",
        default_unit="tbsp",
        serving_grams=30.0,
        calories_est=65.0,
        protein_g=1.0,
        carbs_g=3.0,
        fat_g=5.5,
        fiber_g=1.2,
        aliases=("coconut chutney", "chutney"),
    ),
    "poha": NutritionEntry(
        key="poha",
        name="Vegetable Poha (Flattened Rice)",
        category="Indian Breakfast",
        default_unit="bowl",
        serving_grams=160.0,
        calories_est=210.0,
        protein_g=4.5,
        carbs_g=36.0,
        fat_g=5.0,
        fiber_g=2.4,
        aliases=("poha", "kanda poha", "vegetable poha"),
    ),
    "upma": NutritionEntry(
        key="upma",
        name="Rava Upma",
        category="Indian Breakfast",
        default_unit="bowl",
        serving_grams=160.0,
        calories_est=220.0,
        protein_g=5.2,
        carbs_g=35.0,
        fat_g=6.0,
        fiber_g=2.2,
        aliases=("upma", "rava upma", "suji upma"),
    ),
    "roti": NutritionEntry(
        key="roti",
        name="Whole Wheat Roti / Chapati",
        category="Indian Bread",
        default_unit="piece",
        serving_grams=35.0,
        calories_est=85.0,
        protein_g=3.0,
        carbs_g=17.0,
        fat_g=0.6,
        fiber_g=2.2,
        aliases=("roti", "rotis", "chapati", "chapatis", "chapatti", "phulka"),
    ),
    "paratha": NutritionEntry(
        key="paratha",
        name="Whole Wheat Paratha",
        category="Indian Bread",
        default_unit="piece",
        serving_grams=70.0,
        calories_est=190.0,
        protein_g=4.5,
        carbs_g=27.0,
        fat_g=7.0,
        fiber_g=2.8,
        aliases=("paratha", "parathas", "aloo paratha", "plain paratha"),
    ),
    "rice": NutritionEntry(
        key="rice",
        name="Steamed White Rice",
        category="Grain",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=195.0,
        protein_g=4.0,
        carbs_g=42.0,
        fat_g=0.4,
        fiber_g=0.6,
        aliases=("rice", "white rice", "steamed rice", "chawal"),
    ),
    "brown_rice": NutritionEntry(
        key="brown_rice",
        name="Steamed Brown Rice",
        category="Grain",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=185.0,
        protein_g=4.5,
        carbs_g=38.0,
        fat_g=1.4,
        fiber_g=2.7,
        aliases=("brown rice",),
    ),
    "dal": NutritionEntry(
        key="dal",
        name="Cooked Dal (Lentil Curry)",
        category="Indian Dish",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=150.0,
        protein_g=8.5,
        carbs_g=21.0,
        fat_g=3.2,
        fiber_g=4.5,
        aliases=("dal", "daal", "lentils", "toor dal", "moong dal", "masoor dal", "dal tadka"),
    ),
    "paneer": NutritionEntry(
        key="paneer",
        name="Paneer (Cottage Cheese Dish)",
        category="Protein",
        default_unit="serving",
        serving_grams=100.0,
        calories_est=245.0,
        protein_g=14.0,
        carbs_g=5.0,
        fat_g=18.5,
        fiber_g=0.5,
        aliases=("paneer", "palak paneer", "paneer bhurji", "paneer curry", "paneer tikka"),
    ),
    "rajma": NutritionEntry(
        key="rajma",
        name="Rajma (Kidney Bean Curry)",
        category="Indian Dish",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=180.0,
        protein_g=9.0,
        carbs_g=27.0,
        fat_g=3.8,
        fiber_g=6.5,
        aliases=("rajma", "kidney beans"),
    ),
    "chole": NutritionEntry(
        key="chole",
        name="Chole (Chickpea Curry)",
        category="Indian Dish",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=210.0,
        protein_g=9.5,
        carbs_g=29.0,
        fat_g=6.0,
        fiber_g=7.0,
        aliases=("chole", "chana masala", "chickpeas"),
    ),
    "khichdi": NutritionEntry(
        key="khichdi",
        name="Moong Dal Khichdi",
        category="Indian Dish",
        default_unit="bowl",
        serving_grams=200.0,
        calories_est=230.0,
        protein_g=8.5,
        carbs_g=38.0,
        fat_g=4.5,
        fiber_g=4.0,
        aliases=("khichdi", "dal khichdi"),
    ),
    "curd": NutritionEntry(
        key="curd",
        name="Plain Curd / Yogurt",
        category="Dairy",
        default_unit="bowl",
        serving_grams=120.0,
        calories_est=75.0,
        protein_g=4.2,
        carbs_g=5.5,
        fat_g=3.8,
        fiber_g=0.0,
        aliases=("curd", "yogurt", "dahi", "raita"),
    ),
    "oats": NutritionEntry(
        key="oats",
        name="Cooked Oatmeal / Porridge",
        category="Breakfast",
        default_unit="bowl",
        serving_grams=200.0,
        calories_est=155.0,
        protein_g=5.5,
        carbs_g=27.0,
        fat_g=2.8,
        fiber_g=4.0,
        aliases=("oats", "oatmeal", "porridge"),
    ),
    "eggs": NutritionEntry(
        key="eggs",
        name="Boiled / Scrambled Egg",
        category="Protein",
        default_unit="egg",
        serving_grams=50.0,
        calories_est=75.0,
        protein_g=6.3,
        carbs_g=0.6,
        fat_g=5.0,
        fiber_g=0.0,
        aliases=("egg", "eggs", "boiled egg", "omelette"),
    ),
    "banana": NutritionEntry(
        key="banana",
        name="Banana",
        category="Fruit",
        default_unit="piece",
        serving_grams=115.0,
        calories_est=105.0,
        protein_g=1.3,
        carbs_g=27.0,
        fat_g=0.3,
        fiber_g=3.1,
        aliases=("banana", "bananas"),
    ),
    "apple": NutritionEntry(
        key="apple",
        name="Apple",
        category="Fruit",
        default_unit="piece",
        serving_grams=160.0,
        calories_est=85.0,
        protein_g=0.4,
        carbs_g=22.0,
        fat_g=0.3,
        fiber_g=4.0,
        aliases=("apple", "apples"),
    ),
    "orange": NutritionEntry(
        key="orange",
        name="Orange / Citrus Fruit",
        category="Fruit",
        default_unit="piece",
        serving_grams=130.0,
        calories_est=62.0,
        protein_g=1.2,
        carbs_g=15.4,
        fat_g=0.2,
        fiber_g=3.1,
        aliases=("orange", "oranges", "mosambi"),
    ),
    "mixed_vegetables": NutritionEntry(
        key="mixed_vegetables",
        name="Mixed Cooked Vegetables (Sabzi)",
        category="Vegetables",
        default_unit="bowl",
        serving_grams=140.0,
        calories_est=115.0,
        protein_g=3.5,
        carbs_g=14.0,
        fat_g=5.0,
        fiber_g=4.5,
        aliases=("sabzi", "vegetables", "mixed vegetables", "veggies", "bhindi", "gobi"),
    ),
    "salad": NutritionEntry(
        key="salad",
        name="Fresh Vegetable Salad",
        category="Vegetables",
        default_unit="bowl",
        serving_grams=150.0,
        calories_est=55.0,
        protein_g=2.0,
        carbs_g=10.0,
        fat_g=0.8,
        fiber_g=3.5,
        aliases=("salad", "green salad", "kachumber"),
    ),
    "tea": NutritionEntry(
        key="tea",
        name="Chai / Milk Tea",
        category="Beverage",
        default_unit="cup",
        serving_grams=150.0,
        calories_est=75.0,
        protein_g=2.2,
        carbs_g=10.0,
        fat_g=2.5,
        fiber_g=0.0,
        aliases=("tea", "chai", "masala chai", "milk tea"),
    ),
    "coffee": NutritionEntry(
        key="coffee",
        name="Filter / Milk Coffee",
        category="Beverage",
        default_unit="cup",
        serving_grams=150.0,
        calories_est=80.0,
        protein_g=2.5,
        carbs_g=10.5,
        fat_g=2.8,
        fiber_g=0.0,
        aliases=("coffee", "filter coffee", "latte"),
    ),
    "buttermilk": NutritionEntry(
        key="buttermilk",
        name="Buttermilk / Chaas",
        category="Beverage",
        default_unit="glass",
        serving_grams=200.0,
        calories_est=45.0,
        protein_g=2.2,
        carbs_g=4.5,
        fat_g=1.8,
        fiber_g=0.0,
        aliases=("buttermilk", "chaas", "lassi"),
    ),
    "almonds": NutritionEntry(
        key="almonds",
        name="Almonds / Mixed Nuts",
        category="Snack",
        default_unit="handful",
        serving_grams=20.0,
        calories_est=116.0,
        protein_g=4.2,
        carbs_g=4.0,
        fat_g=10.0,
        fiber_g=2.4,
        aliases=("almonds", "nuts", "badam", "walnuts"),
    ),
    "chicken_breast": NutritionEntry(
        key="chicken_breast",
        name="Grilled Chicken",
        category="Protein",
        default_unit="serving",
        serving_grams=120.0,
        calories_est=195.0,
        protein_g=35.0,
        carbs_g=0.0,
        fat_g=4.5,
        fiber_g=0.0,
        aliases=("chicken", "grilled chicken", "chicken breast", "chicken curry"),
    ),
    "sandwich": NutritionEntry(
        key="sandwich",
        name="Vegetable Sandwich",
        category="Snack",
        default_unit="piece",
        serving_grams=130.0,
        calories_est=220.0,
        protein_g=7.0,
        carbs_g=33.0,
        fat_g=6.5,
        fiber_g=3.2,
        aliases=("sandwich", "veg sandwich", "toast"),
    ),
}


def match_food_entry(food_name: str, matched_key: Optional[str] = None) -> Optional[NutritionEntry]:
    """Find the best matching NutritionEntry by explicit key or food name."""
    if matched_key and matched_key in NUTRITION_DB:
        return NUTRITION_DB[matched_key]

    cleaned = food_name.strip().lower()
    if not cleaned:
        return None

    # Exact alias match first
    for entry in NUTRITION_DB.values():
        if cleaned in entry.aliases or cleaned == entry.name.lower():
            return entry

    # Substring match (prefer longest alias match)
    best_entry: Optional[NutritionEntry] = None
    best_len = 0
    for entry in NUTRITION_DB.values():
        for alias in entry.aliases:
            if alias in cleaned and len(alias) > best_len:
                best_entry = entry
                best_len = len(alias)
    return best_entry


def calculate_nutrition(
    food_name: str,
    quantity: float = 1.0,
    matched_key: Optional[str] = None,
    serving_unit: Optional[str] = None,
) -> Dict:
    """Calculate approximate nutritional values using the curated nutrition database."""
    qty = max(0.1, float(quantity))
    entry = match_food_entry(food_name, matched_key=matched_key)

    if entry:
        return {
            "matched_food_key": entry.key,
            "serving_unit": serving_unit or entry.default_unit,
            "serving_grams": round(entry.serving_grams * qty, 1),
            "calories_est": round(entry.calories_est * qty, 1),
            "protein_g": round(entry.protein_g * qty, 1),
            "carbs_g": round(entry.carbs_g * qty, 1),
            "fat_g": round(entry.fat_g * qty, 1),
            "fiber_g": round(entry.fiber_g * qty, 1),
            "nutrition_source": "curated_db",
            "uncertainty_note": f"Approximate estimate ({entry.source}); actual values vary by recipe and portion.",
        }

    # Honest fallback when food is not in curated DB — never invent precision
    return {
        "matched_food_key": None,
        "serving_unit": serving_unit or "serving",
        "serving_grams": round(120.0 * qty, 1),
        "calories_est": round(150.0 * qty, 1),
        "protein_g": round(5.0 * qty, 1),
        "carbs_g": round(22.0 * qty, 1),
        "fat_g": round(4.5 * qty, 1),
        "fiber_g": round(2.0 * qty, 1),
        "nutrition_source": "approximate_fallback",
        "uncertainty_note": "Rough generic estimate — food not yet in curated database. You can match a similar item or edit serving size.",
    }


def search_foods(query: str = "") -> List[Dict]:
    """Search the curated nutrition database for autocomplete and user correction."""
    q = query.strip().lower()
    results = []
    for entry in NUTRITION_DB.values():
        if not q or q in entry.name.lower() or any(q in a for a in entry.aliases) or q in entry.category.lower():
            results.append(
                {
                    "key": entry.key,
                    "name": entry.name,
                    "category": entry.category,
                    "default_unit": entry.default_unit,
                    "serving_grams": entry.serving_grams,
                    "calories_est": entry.calories_est,
                    "protein_g": entry.protein_g,
                    "carbs_g": entry.carbs_g,
                    "fat_g": entry.fat_g,
                    "fiber_g": entry.fiber_g,
                    "source": entry.source,
                    "uncertainty_note": "Approximate nutritional estimate per standard serving.",
                }
            )
    return results
