from django import template

from catalog.money import format_percent, format_usd, format_yen

register = template.Library()


@register.filter
def usd(value):
    """{{ figure.typical_price|usd }} → $1,800.00"""
    return format_usd(value)


@register.filter
def yen(value):
    """{{ store.default_shipping_yen|yen }} → ¥6,000"""
    return format_yen(value)


@register.filter
def percent(value):
    """{{ import_rate.rate_percent|percent }} → 12.5%"""
    return format_percent(value)
