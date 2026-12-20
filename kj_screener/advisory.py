# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
Transparent, rules-based Buy/Sell/Hold advisory for KJ Screener's Live
Dashboard. Combines:
  - ADX / +DI / -DI (trend strength + direction)
  - RSI (momentum)
  - Camarilla pivots (intraday breakout/reversal zones)
  - Fibonacci pivots (broader support/resistance context)

This is NOT a prediction engine and carries NO accuracy guarantee - it's a
readable, auditable scorer so you can see exactly why it leans Buy/Sell/Hold
and decide for yourself whether you agree. Every rule is visible below.
"""


def generate_recommendation(ltp, rsi, adx, plus_di, minus_di, camarilla, fib):
    reasons = []
    score = 0

    # --- Trend strength & direction (ADX / DI) ---
    if adx >= 25:
        if plus_di > minus_di:
            score += 2
            reasons.append(f"ADX {adx:.0f} (>=25) shows a strong trend; +DI {plus_di:.0f} > -DI {minus_di:.0f} -> bullish direction")
        elif minus_di > plus_di:
            score -= 2
            reasons.append(f"ADX {adx:.0f} (>=25) shows a strong trend; -DI {minus_di:.0f} > +DI {plus_di:.0f} -> bearish direction")
    else:
        reasons.append(f"ADX {adx:.0f} (<25): trend is weak/range-bound, directional signals are less reliable here")

    # --- Momentum (RSI) ---
    if rsi >= 60:
        score += 1
        reasons.append(f"RSI {rsi:.0f} shows bullish momentum")
    elif rsi <= 40:
        score -= 1
        reasons.append(f"RSI {rsi:.0f} shows bearish momentum")
    else:
        reasons.append(f"RSI {rsi:.0f} is neutral (40-60 range)")

    # --- Camarilla breakout/reversal read ---
    if ltp > camarilla["R3"]:
        score += 2
        reasons.append(f"Price {ltp:.2f} is above Camarilla R3 ({camarilla['R3']}) - breakout buy zone")
    elif ltp < camarilla["S3"]:
        score -= 2
        reasons.append(f"Price {ltp:.2f} is below Camarilla S3 ({camarilla['S3']}) - breakdown sell zone")
    elif ltp > camarilla["PP"]:
        score += 1
        reasons.append(f"Price {ltp:.2f} is above Camarilla Pivot ({camarilla['PP']}) - mildly bullish")
    else:
        score -= 1
        reasons.append(f"Price {ltp:.2f} is below Camarilla Pivot ({camarilla['PP']}) - mildly bearish")

    # --- Fibonacci context ---
    if ltp > fib["R1"]:
        score += 1
        reasons.append(f"Price {ltp:.2f} is above Fibonacci R1 ({fib['R1']})")
    elif ltp < fib["S1"]:
        score -= 1
        reasons.append(f"Price {ltp:.2f} is below Fibonacci S1 ({fib['S1']})")

    if score >= 3:
        rec = "BUY"
    elif score <= -3:
        rec = "SELL"
    else:
        rec = "HOLD / WAIT"

    return rec, score, reasons


def generate_narrative(name, ltp, pct_chng, rsi, adx, plus_di, minus_di, trend, camarilla, rec):
    """
    Builds a plain-English analysis paragraph in the style of a trading-desk
    note: overall bias, momentum readout, then today's pivot/breakout/
    reversal/support levels. Purely descriptive of the numbers already
    computed elsewhere - not a new prediction source.
    """
    pp, r3, r4, s3, s4 = camarilla["PP"], camarilla["R3"], camarilla["R4"], camarilla["S3"], camarilla["S4"]

    # --- Sentence 1: overall positioning ---
    above_pivot = ltp >= pp
    if above_pivot:
        position = f"holding above the pivot ({pp})"
    else:
        position = f"trading below the pivot ({pp})"

    if pct_chng >= 0 and trend in ("Weak Down", "Strong Down"):
        move = "a strong bullish rebound after the dip"
    elif pct_chng >= 0:
        move = "continued upward momentum"
    elif trend in ("Weak Up", "Strong Up"):
        move = "a pullback within an otherwise positive trend"
    else:
        move = "continued downward pressure"

    if above_pivot and ltp < r3:
        zone = "moving toward the breakout zone"
    elif ltp >= r3:
        zone = "already extending past the breakout zone"
    elif ltp > s3:
        zone = "drifting toward the buy-reversal zone"
    else:
        zone = "slipping below the reversal zone toward key support"

    if rec == "BUY":
        bias = "positive"
    elif rec == "SELL":
        bias = "negative"
    else:
        bias = "mixed/neutral"

    sentence1 = (
        f"{name} is showing {move}, with price {position} and {zone}, "
        f"so the short-term bias is {bias}."
    )

    # --- Sentence 2: momentum readout ---
    if rsi >= 70:
        rsi_note = "which shows strong momentum but also an overbought reading, so some consolidation is possible"
    elif rsi <= 30:
        rsi_note = "which shows weak momentum and an oversold reading, so a bounce is possible"
    elif rsi >= 55:
        rsi_note = "which shows firm bullish momentum without an extreme reading yet"
    elif rsi <= 45:
        rsi_note = "which shows soft bearish momentum without an extreme reading yet"
    else:
        rsi_note = "which is fairly neutral with no strong momentum bias either way"

    sentence2 = (
        f"ADX is {adx:.2f}, DI+ is {plus_di:.2f}, DI- is {minus_di:.2f}, "
        f"and RSI is {rsi:.2f}, {rsi_note}."
    )

    # --- Sentence 3: today's levels ---
    sentence3 = (
        f"For today, {pp} is the pivot, {r3} is the breakout level, and {s3} is the "
        f"buy-reversal zone; above {r3} the next targets are {r4} and "
        f"{round(r4 + (r4 - r3), 2)}, while {s4} is the key support."
    )

    return f"{sentence1} {sentence2} {sentence3}"


def support_resistance_summary(camarilla, fib, classic):
    """A simple consolidated support/resistance readout from all three pivot sets."""
    resistances = sorted({camarilla["R1"], camarilla["R2"], fib["R1"], fib["R2"], classic["R1"]})
    supports = sorted({camarilla["S1"], camarilla["S2"], fib["S1"], fib["S2"], classic["S1"]}, reverse=True)
    return {
        "nearest_resistance": resistances[0] if resistances else None,
        "next_resistance": resistances[1] if len(resistances) > 1 else None,
        "nearest_support": supports[0] if supports else None,
        "next_support": supports[1] if len(supports) > 1 else None,
    }
