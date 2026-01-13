import requests

BASE = "https://world.openfoodfacts.org"


def search_products(query, page=1, page_size=50, max_pages=2):
    url = f"{BASE}/cgi/search.pl"

    all_products = []
    last_resp = None

    for p in range(page, page + max_pages):
        params = {
            "search_terms": query,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page": p,
            "page_size": page_size,
        }

        # timeout = (connect_timeout, read_timeout)
        # Connect timeout = รอเชื่อมต่อเซิร์ฟเวอร์ไม่เกิน xx วินาที
        # Read timeout = หลังเชื่อมต่อแล้ว รอรับข้อมูลไม่เกิน xx วินาที
        r = requests.get(url, params=params, timeout=(20, 100))
        r.raise_for_status()
        data = r.json()
        last_resp = data

        products = data.get("products") or []
        if not products:
            break  # ไม่มีข้อมูลแล้ว → หยุด

        all_products.extend(products)

    # products รวมหลายหน้า
    if last_resp is None:
        return {"products": []}

    last_resp["products"] = all_products
    return last_resp

