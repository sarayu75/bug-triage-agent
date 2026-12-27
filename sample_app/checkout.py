"""Checkout totals."""
import pricing
import settings


def checkout_total(items):
    """Return the amount to charge for the cart, including sales tax."""
    rate = settings.get_setting("tax_rate", 0.0)
    return pricing.total_with_tax(items, rate)