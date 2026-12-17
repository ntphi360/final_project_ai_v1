from math import isfinite


def money(value: float, *, compact: bool = False) -> str:
    if not isfinite(value):
        return "—"
    if compact:
        for scale, suffix in ((1e6, "M"), (1e3, "K")):
            if abs(value) >= scale:
                return f"{'-' if value < 0 else ''}${abs(value) / scale:.2f}{suffix}"
    return f"${value:,.2f}"


def quantity(value: float) -> str:
    return f"{value:,.0f}"


def percent(value: float) -> str:
    return f"{value:.1f}%" if isfinite(value) else "—"


def delta(current: float, previous: float, points: bool) -> str | int | None:
    if not isfinite(current) or not isfinite(previous) or (not points and not previous):
        return None
    diff = current - previous
    change = diff if points else 100 * diff / abs(previous)
    if round(change, 1) == 0:
        return 0
    return f"{change:+.1f}" + (" điểm %" if points else "%")
