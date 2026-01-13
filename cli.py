import click
from commands.category import category

from commands.list_cmd import list_cmd
from commands.mealplan import cmd_mealplan
from commands.vegan_random_cmd import run as run_vegan_random


@click.group(context_settings=dict(help_option_names=["-h", "--help"]))
def cli():
    """commadline for seaching book from Open Library API"""
    pass

# register the subcommand
cli.add_command(list_cmd)
cli.add_command(cmd_mealplan)
cli.add_command(category)

@cli.command(name="vegan-random")
def vegan_random():
    """Show 10 random vegan products from a selected category."""
    run_vegan_random()

if __name__ == "__main__":
    cli()