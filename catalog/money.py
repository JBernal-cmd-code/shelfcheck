from decimal import Decimal


def format_usd(value):
    """$1,800.00: a dollar sign, thousands commas, and cents. None or blank shows as "-"."""
    if value is None or value == "":
        return "-"
    return f"${Decimal(value):,.2f}"


def format_yen(value):
    """¥19,800: a yen sign and thousands commas, no decimals. None or blank shows as "-"."""
    if value is None or value == "":
        return "-"
    return f"¥{Decimal(value):,.0f}"


def format_percent(value):
    """12.50 → 12.5%, 10.00 → 10% (never 1E+1%). None or blank shows as "-"."""
    if value is None or value == "":
        return "-"
    return f"{Decimal(value).normalize():f}%"
