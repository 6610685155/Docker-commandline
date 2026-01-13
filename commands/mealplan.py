"""
mealplan CLI command

Usage (example):
  python cli.py mealplan
  python cli.py mealplan --seed 42 --target 2200 --pool-size 150
  python cli.py mealplan --queries "rice,bread" --pool-size 100
"""

import sys
import os
import random
from typing import List, Dict, Optional

import click

# --- make imports robust to project layout (root, src, utils) ---
HERE = os.path.dirname(os.path.abspath(__file__))     # .../commands
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, ".."))  # project root
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
UTILS_DIR = os.path.join(PROJECT_ROOT, "utils")

for p in (PROJECT_ROOT, SRC_DIR, UTILS_DIR):
    if p and p not in sys.path:
        sys.path.insert(0, p)

# Try importing search_products from likely locations
search_products = None
_import_errors = []
try:
    from utils.api import search_products  # preferred if utils/api.py exists
except Exception as e:
    _import_errors.append(("utils.api", e))
    try:
        from api import search_products
    except Exception as e2:
        _import_errors.append(("api", e2))
        try:
            from src.api import search_products
        except Exception as e3:
            _import_errors.append(("src.api", e3))
            search_products = None
else:
    # if import succeeded, ensure variable is set
    from utils.api import search_products  # type: ignore

if search_products is None and 'search_products' not in globals():
    # If imports failed, raise informative error on module import
    err_msg = "Could not import search_products from utils.api, api, or src.api.\n"
    err_msg += "Import attempts:\n"
    for name, exc in _import_errors:
        err_msg += f" - {name}: {repr(exc)}\n"
    raise ImportError(err_msg)


# --- helpers ---
def extract_energy_kcal_per_100g(product: Dict) -> Optional[float]:
    """Extract kcal per 100g from product.nutriments (support kJ -> kcal conversion)."""
    nutriments = product.get("nutriments") or {}
    # common keys
    # energy-kcal_100g is direct kcal per 100g
    try:
        if "energy-kcal_100g" in nutriments:
            return float(nutriments["energy-kcal_100g"])
    except Exception:
        pass

    # energy_100g sometimes in kJ; convert if large
    try:
        if "energy_100g" in nutriments:
            val = float(nutriments["energy_100g"])
            # heuristic: >700 probably kJ -> convert to kcal
            if val > 700:
                return val / 4.184
            return val
    except Exception:
        pass

    # other possible keys
    for k, v in nutriments.items():
        if isinstance(k, str) and "kcal" in k and "100g" in k:
            try:
                return float(v)
            except Exception:
                pass
    return None


DEFAULT_QUERIES = [
    "bread", "rice", "pasta", "chicken", "beef", "fish", "egg", "milk",
    "cheese", "yogurt", "salad", "banana", "apple", "orange", "cereal",
    "oatmeal", "potato", "vegetables", "nuts", "chocolate", "cookie",
    "snack", "soup", "sandwich", "pizza"
]


def build_food_pool(page_size=50, queries=None, max_items=300) -> List[Dict]:
    """
    Build a candidate pool of products that include kcal info.
    Returns list of dicts with keys: code, product_name, brands, kcal_100g, nutriments
    """
    if queries is None:
        queries = DEFAULT_QUERIES
    pool: List[Dict] = []
    seen_codes = set()

    total_queries = len(queries)
    for idx, q in enumerate(queries, start=1):
        try:
            resp = search_products(q, page=1, page_size=page_size)
        except Exception:
            # network / wrapper error: treat as zero results for this query
            resp = None

        found = 0
        if resp and isinstance(resp, dict):
            products = resp.get("products") or []
            for p in products:
                code = p.get("code")
                if not code or code in seen_codes:
                    continue
                kcal100 = extract_energy_kcal_per_100g(p)
                if kcal100 and kcal100 > 10:  # filter out nonsense entries
                    pool.append({
                        "code": code,
                        "product_name": p.get("product_name") or p.get("generic_name") or "Unknown",
                        "brands": p.get("brands"),
                        "kcal_100g": kcal100,
                        "nutriments": p.get("nutriments", {})
                    })
                    seen_codes.add(code)
                    found += 1
                    if len(pool) >= max_items:
                        return pool
        # print status progress
        click.echo(f"   Searching '{q}' ({idx}/{total_queries}) ... found {found}")
    return pool


def plan_meal_for_target(pool: List[Dict], kcal_target: float, items_per_meal=(1, 3)) -> List[Dict]:
    """
    Pick 1..n items from pool and approximate grams such that item contributions sum ~kcal_target.
    Returns list of items with fields: product_name, brands, kcal_100g, grams, kcal
    """
    if not pool:
        return []

    n_items = random.randint(items_per_meal[0], items_per_meal[1])
    n_items = min(n_items, len(pool))
    choices = random.sample(pool, n_items)
    densities = [c["kcal_100g"] for c in choices]
    total_density = sum(densities) or 1.0

    meal_items = []
    for c, d in zip(choices, densities):
        frac = (d / total_density) if total_density > 0 else (1.0 / len(choices))
        kcal_for_item = kcal_target * frac
        grams = (kcal_for_item * 100.0) / d if d > 0 else 100.0
        grams = max(20.0, min(grams, 600.0))
        kcal_actual = d * (grams / 100.0)
        meal_items.append({
            "code": c["code"],
            "product_name": c["product_name"],
            "brands": c.get("brands"),
            "kcal_100g": round(d, 1),
            "grams": int(round(grams)),
            "kcal": round(kcal_actual, 1)
        })
    return meal_items


# --- Click command ---
@click.command("mealplan")
@click.option("--target", type=int, default=None, help="Manual daily kcal target override")
@click.option("--seed", type=int, default=None, help="Random seed (for reproducible plans)")
@click.option("--pool-size", type=int, default=200, help="Max candidate pool size")
@click.option("--page-size", type=int, default=24, help="Page size for each search API call")

def cmd_mealplan(target, seed, pool_size, page_size):
    """
    Generate a random meal plan for one day (3 meals) close to the energy target.
    Prompts for gender (ชาย/หญิง) to set default kcal target (2400 / 2000).
    """
    if seed is not None:
        random.seed(seed)

    gender = click.prompt("ระบุเพศ (ชาย/หญิง)", type=str, default="ชาย")
    gender = gender.strip().lower()
    if target is None:
        if gender.startswith("ช") or gender.startswith("m"):
            daily_target = 2400
        else:
            daily_target = 2000
    else:
        daily_target = int(target)

    click.echo(f"Daily kcal target: {daily_target} kcal")
    click.echo("Building food candidate pool from Open Food Facts... (this may take a few seconds)")
    click.echo(f"-> Starting pool build")
    pool = build_food_pool(page_size=page_size, max_items=pool_size)

    if not pool:
        click.secho("ไม่พบรายการอาหารที่มีข้อมูลพลังงานเพียงพอจาก API (หรือ timeout). ลองลด pool-size เพื่อจำกัดคำค้น", fg="red")
        return

    meal_defs = [
        ("Breakfast", 0.25),
        ("Lunch", 0.40),
        ("Dinner", 0.35)
    ]

    full_plan = []
    total_kcal = 0.0
    for meal_name, ratio in meal_defs:
        meal_target = daily_target * ratio
        items = plan_meal_for_target(pool, meal_target, items_per_meal=(1, 3))
        kcal_sum = sum(it["kcal"] for it in items)
        total_kcal += kcal_sum
        full_plan.append((meal_name, items, kcal_sum))

    click.echo("\n=== Meal Plan for Today ===")
    for meal_name, items, kcal_sum in full_plan:
        click.echo(f"\n{meal_name} (approx {int(kcal_sum)} kcal):")
        for it in items:
            click.echo(f" - {it['product_name']} ({it.get('brands')}) — {it['grams']} g — {it['kcal']} kcal")
    click.echo(f"\nTotal approx energy: {round(total_kcal)} kcal (target {daily_target} kcal)")

    diff = total_kcal - daily_target
    click.echo(f"Difference: {round(diff,1)} kcal ({'above' if diff>0 else 'below'})")
