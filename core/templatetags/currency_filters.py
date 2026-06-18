from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


def format_decimal(value, places=2):
    try:
        return f"{Decimal(value):,.{places}f}"
    except (InvalidOperation, TypeError, ValueError):
        return value


@register.filter
def convert_currency(value, rate):
    try:
        amount = Decimal(value)
        rate_decimal = Decimal(rate)
        return format_decimal(amount * rate_decimal)
    except (InvalidOperation, TypeError, ValueError):
        return value


@register.filter
def currency_display(value, symbol):
    return f"{symbol}{value}"
