from decimal import Decimal


def format_usd(value):
    """$1,800.00: a dollar sign, thousands commas, and cents. None or blank shows as "-"."""
    if value is None or value == "":
        return "-"
    return f"${Decimal(value):,.2f}"
