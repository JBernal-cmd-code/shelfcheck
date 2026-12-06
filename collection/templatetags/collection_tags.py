"""Template tags that let other apps' pages show collection data without importing
`collection` in their Python code (the one-way import rule)."""

from django import template

from collection.services import store_has_fee_warning

register = template.Library()


@register.simple_tag
def store_fee_warning(store):
    """BR13: True when the store keeps charging more than estimated. Only the flag is exposed,
    never the purchases behind it. Anything that isn't a saved store gives False."""
    if not getattr(store, "pk", None):
        return False
    return store_has_fee_warning(store)
