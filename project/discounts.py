"""Discount calculation for the Example shop."""


def discount(amount: float, loyal: bool = False) -> float:
    """Discount granted on an order, in euros."""
    if amount < 0:
        raise ValueError("negative amount")
    rate = 0.05 if amount >= 1000 else 0.0
    if loyal:
        rate += 0.02
    return round(amount * rate, 2)


def final_price(amount: float, loyal: bool = False) -> float:
    """Amount to pay after discount."""
    return round(amount - discount(amount, loyal), 2)
