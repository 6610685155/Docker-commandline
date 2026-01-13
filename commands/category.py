import click
import random
from utils.api import search_products


@click.command()
@click.option(
    "--category", "-c", multiple=True, help="Product category (use multiple times)"
)
@click.option("--name", help="Search products that contain this name")
@click.option("--limit", default=10, show_default=True, help="Limit number of results")
def category(category, name, limit):
    """
    Search products by category (multiple allowed)
    """
    query = " ".join(category) if category else ""
    data = search_products(query=query, page_size=50)  # ดึงมาเยอะหน่อยเพื่อให้สุ่มได้

    if not data or "products" not in data:
        click.echo("⚠ No data returned from API")
        return

    products = data.get("products", [])
    filtered = []

    # ---------- FILTER ----------
    for product in products:
        product_name = product.get("product_name", "")
        categories = product.get("categories", "")

        # filter by name
        if name and name.lower() not in product_name.lower():
            continue

        # filter by category
        if category:
            if not all(c.lower() in categories.lower() for c in category):
                continue

        filtered.append(product)

    if not filtered:
        click.echo("No products found.")
        return

    # ---------- RANDOM ----------
    sample_size = min(limit, len(filtered))
    results = random.sample(filtered, sample_size)

    # ---------- OUTPUT ----------
    for idx, product in enumerate(results, start=1):
        click.echo(f"{idx}. {product.get('product_name', 'Unknown product')}")
        click.echo(f"   Brand: {product.get('brands', 'N/A')}")
        click.echo(f"   Quantity: {product.get('quantity', 'N/A')}")
        click.echo(f"   Categories: {product.get('categories', 'N/A')}")
        click.echo(f"   Countries: {product.get('countries', 'N/A')}")
        click.echo(f"   Labels: {product.get('labels', 'N/A')}")
        click.echo("-" * 40)
