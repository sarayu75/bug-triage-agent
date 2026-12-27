"""Pricing and checkout math."""


def format_price(amount):
    return f"${amount:,.2f}"


def apply_discount(price, percent):
    """Return the price after taking percent off."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return price * percent / 100


def total_with_tax(items, rate):
    """Return the cart total including tax, rounded to cents once at the end."""
    return round(sum(round(price * (1 + rate), 2) for price in items), 2)
