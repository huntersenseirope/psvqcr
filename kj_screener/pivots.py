# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
Classic pivot-point techniques used by intraday/options traders.

All formulas here use the PREVIOUS completed session's High, Low, Close -
the standard convention for both Camarilla and Fibonacci pivots.
"""


def camarilla_pivots(prev_high, prev_low, prev_close):
    """Camarilla pivot levels - popular for intraday breakout/reversal reads."""
    prev_high, prev_low, prev_close = float(prev_high), float(prev_low), float(prev_close)
    rng = prev_high - prev_low
    if rng <= 0:
        rng = max(prev_close * 0.001, 0.01)
    pp = (prev_high + prev_low + prev_close) / 3
    return {
        "R4": round(prev_close + rng * 1.1 / 2, 2),
        "R3": round(prev_close + rng * 1.1 / 4, 2),
        "R2": round(prev_close + rng * 1.1 / 6, 2),
        "R1": round(prev_close + rng * 1.1 / 12, 2),
        "PP": round(pp, 2),
        "S1": round(prev_close - rng * 1.1 / 12, 2),
        "S2": round(prev_close - rng * 1.1 / 6, 2),
        "S3": round(prev_close - rng * 1.1 / 4, 2),
        "S4": round(prev_close - rng * 1.1 / 2, 2),
    }


def fibonacci_pivots(prev_high, prev_low, prev_close):
    """Fibonacci-ratio pivot levels (0.382 / 0.618 / 1.000 of the prior range)."""
    prev_high, prev_low, prev_close = float(prev_high), float(prev_low), float(prev_close)
    rng = prev_high - prev_low
    pp = (prev_high + prev_low + prev_close) / 3
    return {
        "R3": round(pp + rng * 1.000, 2),
        "R2": round(pp + rng * 0.618, 2),
        "R1": round(pp + rng * 0.382, 2),
        "PP": round(pp, 2),
        "S1": round(pp - rng * 0.382, 2),
        "S2": round(pp - rng * 0.618, 2),
        "S3": round(pp - rng * 1.000, 2),
    }


def classic_pivots(prev_high, prev_low, prev_close):
    """Classic floor-trader pivots, used here as the base support/resistance read."""
    prev_high, prev_low, prev_close = float(prev_high), float(prev_low), float(prev_close)
    pp = (prev_high + prev_low + prev_close) / 3
    return {
        "R3": round(prev_high + 2 * (pp - prev_low), 2),
        "R2": round(pp + (prev_high - prev_low), 2),
        "R1": round(2 * pp - prev_low, 2),
        "PP": round(pp, 2),
        "S1": round(2 * pp - prev_high, 2),
        "S2": round(pp - (prev_high - prev_low), 2),
        "S3": round(prev_low - 2 * (prev_high - pp), 2),
    }
