from django import template

register = template.Library()

@register.filter
def format_currency(value):
    """
    Format numbers into full currency format with commas like ₹52,340,000
    """
    try:
        if hasattr(value, '__float__'):
            num = float(value)
        else:
            num = float(value)
        return f"₹{num:,.0f}"
    except (ValueError, TypeError):
        return value

@register.filter
def split(value, arg):
    """
    Split a string by a separator and return a list.
    """
    return value.split(arg)
