import click


@click.command("list")
def list_cmd():
    """
    List types of data / commands available in this application
    """
    click.echo("Available data & commands:\n")

    click.echo("1. vegan_random")
    click.echo("   - Random vegan products by category")
    click.echo("   - Data_output: product name, brand, country, barcode\n")

    click.echo("2. mealplan")
    click.echo("   - Generate random daily meal plan")
    click.echo("   - Data_output: 3 meals for 1 day, food in 1 meal, kcal per food and meal total in 1 day\n")

    click.echo("3. category")
    click.echo("   - Search random products by category and name as an option")
    click.echo("   - Data_output: product details such as name, brand, category\n")

    click.echo("Usage examples:")
    click.echo("  docker compose run --rm openfood-cli vegan-random")
    click.echo("  docker compose run --rm openfood-cli mealplan")
    click.echo("  docker compose run --rm openfood-cli category -c snacks --limit 5")