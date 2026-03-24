"""
Edge calculation: (Model Projection - Market Line) / Market Line.
"""


def calculate_edge(projection: float, market_line: float) -> float | None:
    """
    Returns the relative edge as a decimal fraction.

    Positive → model projects over the line.
    Negative → model projects under.
    Returns None when market_line is zero.
    """
    if market_line == 0:
        return None
    return (projection - market_line) / market_line
