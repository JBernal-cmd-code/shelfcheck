from django import template

from catalog.money import format_usd

register = template.Library()


@register.filter
def usd(value):
    """{{ figure.typical_price|usd }} → $1,800.00"""
    return format_usd(value)
