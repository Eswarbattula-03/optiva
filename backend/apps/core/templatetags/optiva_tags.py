from django import template

from apps.core.validators import format_inr

register = template.Library()


@register.filter(name="inr")
def inr_filter(value):
    return format_inr(value)


@register.filter(name="get_item")
def get_item(mapping, key):
    if isinstance(mapping, dict):
        return mapping.get(key, "")
    return ""


@register.filter(name="range_int")
def range_int(value):
    try:
        return range(int(value))
    except (TypeError, ValueError):
        return range(0)
