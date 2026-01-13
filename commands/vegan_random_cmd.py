import random
import time
import requests

BASE_URL = "https://world.openfoodfacts.org"

HEADERS = {
    "User-Agent": "CN330-CLI/1.0 (student project)"
}


def fetch_json(url, params=None, retries=3, wait=1.5):
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=20)
            r.raise_for_status()

            # Sometimes OFF returns HTML instead of JSON
            if not r.text.strip().startswith("{"):
                time.sleep(wait)
                continue

            return r.json()

        except Exception:
            if attempt < retries - 1:
                time.sleep(wait)
            else:
                return None


def get_all_categories(page_size=5000):
    """
    Load categories list from OFF categories endpoint.
    Returns list of dict: {id, name, count}
    """
    url = f"{BASE_URL}/categories.json"
    data = fetch_json(url, params={"page_size": page_size}, retries=4, wait=2)
    if not data:
        return None

    tags = data.get("tags", [])
    categories = []
    for t in tags:
        cid = t.get("id")
        name = t.get("name")
        count = t.get("products", 0)
        if cid and name:
            categories.append(
                {"id": cid, "name": name, "count": int(count)}
            )
    return categories


def top_categories(categories, n=20):
    return sorted(categories, key=lambda x: x["count"], reverse=True)[:n]


def search_categories(categories, keyword, limit=20):
    kw = (keyword or "").strip().lower()
    if not kw:
        return top_categories(categories, n=limit)

    matches = []
    for c in categories:
        name = c["name"].lower()
        cid = c["id"].lower()
        if kw in name or kw in cid:
            matches.append(c)

    # sort matches by product count desc (more useful)
    matches.sort(key=lambda x: x["count"], reverse=True)
    return matches[:limit]


def choose_category_flow(all_categories, show_limit=20):
    """
    Ask user keyword -> show matched categories -> choose number.
    Empty keyword = show Top N categories.
    """
    while True:
        print(f"Search category keyword (e.g., snacks, beverages):")
        keyword = input("> ").strip()

        results = search_categories(all_categories, keyword, limit=show_limit)

        if not results:
            print("No categories found. Try another keyword.\n")
            continue

        print("\nSelect a food category\n")
        for i, c in enumerate(results, start=1):
            print(f"{i}) {c['name']} ({c['count']:,} products)")

        while True:
            choice = input(f"\nSelect a number (1-{len(results)}): ").strip()
            if choice.isdigit():
                idx = int(choice)
                if 1 <= idx <= len(results):
                    return results[idx - 1]
            print(f"Invalid input. Please enter a number from 1 to {len(results)}.")


def normalize_country(p):
    countries = (p.get("countries") or "").strip()
    if countries:
        return countries

    tags = p.get("countries_tags") or []
    if tags:
        first = str(tags[0])  # e.g., "en:france"
        return first.split(":", 1)[-1].replace("-", " ").title()

    return "-"


def fetch_vegan_products(category_id, pool_size=250):
    """
    Fetch vegan products from selected category using labels filter = vegan.
    Include barcode via 'code'
    """
    url = f"{BASE_URL}/cgi/search.pl"
    params = {
        "action": "process",
        "json": 1,
        "page_size": pool_size,

        # category filter
        "tagtype_0": "categories",
        "tag_contains_0": "contains",
        "tag_0": category_id,

        # vegan label filter
        "tagtype_1": "labels",
        "tag_contains_1": "contains",
        "tag_1": "vegan",

        # fields we need
        "fields": "code,product_name,brands,countries,countries_tags",
    }

    data = fetch_json(url, params=params, retries=4, wait=2)
    if not data:
        return None
    return data.get("products", [])


def run():
    all_categories = get_all_categories(page_size=5000)
    if not all_categories:
        print("Could not load categories. Please try again.")
        return

    while True:
        selected = choose_category_flow(all_categories, show_limit=20)

        print(f"\nCategory: {selected['name']}")
        print("Fetching vegan products...\n")

        products = fetch_vegan_products(selected["id"], pool_size=250)
        if products is None:
            print("Could not fetch data from OpenFoodFacts. Please try again.")
            return

        items = []
        seen = set()

        for p in products:
            name = (p.get("product_name") or "").strip()
            brand = (p.get("brands") or "").strip()
            barcode = (p.get("code") or "").strip()
            country = normalize_country(p)

            if not name:
                continue

            key = (name.lower(), brand.lower(), barcode)
            if key in seen:
                continue
            seen.add(key)

            items.append(
                {
                    "name": name,
                    "brand": brand if brand else "-",
                    "country": country,
                    "barcode": barcode if barcode else "-",
                }
            )

        if not items:
            print("No vegan products found in this category.")
        else:
            sample_size = min(10, len(items))
            picks = random.sample(items, k=sample_size)

            print("Random vegan products (maximum 10 items, depends on availability) \n")
            print("No.  Product | Brand | Country | Barcode")
            print("-" * 95)

            for i, item in enumerate(picks, start=1):
                print(
                    f"{i:<4} {item['name']} | {item['brand']} | {item['country']} | {item['barcode']}"
                )

        while True:
            choice = input("\n[R] Search/choose another category  |  [Q] Quit : ").strip().lower()
            if choice == "r":
                print()
                break
            elif choice == "q":
                print("\nGoodbye.")
                return
            else:
                print("Invalid input. Please enter R or Q.")