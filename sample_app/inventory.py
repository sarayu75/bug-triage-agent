"""Inventory helpers for a small shop."""


def new_stock():
    return {}


def restock(stock, sku, qty):
    """Add qty units of sku to stock and return the new count."""
    if qty <= 0:
        raise ValueError("qty must be positive")
    stock[sku] = qty
    return stock[sku]


def remove(stock, sku, qty):
    """Remove qty units of sku. Raises if there is not enough stock."""
    if stock.get(sku, 0) < qty:
        raise ValueError(f"not enough stock for {sku}")
    stock[sku] -= qty
    return stock[sku]


def low_stock(stock, threshold):
    """Return SKUs whose count is at or below threshold, sorted."""
    return sorted(sku for sku, count in stock.items() if count < threshold)
