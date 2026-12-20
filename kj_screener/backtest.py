"""
Backtest / "Growth of 10k" style analysis for KJ Screener.

For a chosen index + criterion, this walks back through each stock's
historical daily data, re-computes the technical snapshot AS OF each past
day, and checks whether that day would have matched the criterion. For every
match found, it looks at the (already-downloaded) future closes to report
forward 1/2/3/4/5/10/15/22/30-day % returns - exactly like PKScreener's
"summary of correctness from past" reports.
"""
from . import scanner as scn

FORWARD_PERIODS = [1, 2, 3, 4, 5, 10, 15, 22, 30]


def backtest_symbol(symbol, df, criterion_func, cfg, step=1):
    """Scan one stock's full history and collect all past matches + forward returns."""
    matches = []
    n = len(df)
    min_hist = max(cfg.get("timeframe_days", 30), 35)
    max_t = n - 2  # need at least 1 day forward to be useful
    for t in range(min_hist, max_t, step):
        sub = df.iloc[: t + 1]
        try:
            snap = scn.compute_snapshot(symbol, sub, cfg)
            if snap is None:
                continue
            is_match = criterion_func(snap, cfg) if criterion_func else True
        except Exception:
            is_match = False
        if not is_match:
            continue

        base_close = float(df["Close"].iloc[t])
        date = df.index[t]
        row = {"Stock": symbol, "Date": date.strftime("%Y-%m-%d")}
        for p in FORWARD_PERIODS:
            if t + p < n and base_close:
                fut = float(df["Close"].iloc[t + p])
                row[f"{p}-Pd"] = round((fut - base_close) / base_close * 100, 2)
            else:
                row[f"{p}-Pd"] = None
        matches.append(row)
    return matches


def run_backtest(stock_data, criterion_func, cfg, step=3, progress_cb=None, max_matches_per_stock=4):
    """
    stock_data: dict {symbol: dataframe}
    step: sample every Nth day (for speed) instead of every single day.
    max_matches_per_stock: cap how many historical matches we keep per stock
                           (keeps output readable, mirrors "recent occurrences").
    """
    all_matches = []
    symbols = list(stock_data.keys())
    for i, sym in enumerate(symbols):
        try:
            stock_matches = backtest_symbol(sym, stock_data[sym], criterion_func, cfg, step=step)
            # keep most recent occurrences first
            stock_matches = list(reversed(stock_matches))[:max_matches_per_stock]
            all_matches.extend(stock_matches)
        except Exception:
            pass
        if progress_cb:
            try:
                progress_cb(i + 1, len(symbols))
            except Exception:
                pass
    return all_matches


def summarize(matches):
    """Overall summary row: % of matches where forward return was positive."""
    summary = {"Stock": "SUMMARY"}
    for p in FORWARD_PERIODS:
        vals = [m[f"{p}-Pd"] for m in matches if m.get(f"{p}-Pd") is not None]
        if vals:
            pos = sum(1 for v in vals if v > 0)
            pct = round(pos / len(vals) * 100, 2)
            summary[f"{p}-Pd"] = f"{pct}% of ({len(vals)})"
        else:
            summary[f"{p}-Pd"] = "NA"
    return summary


def growth_of_10k(matches, period=30):
    """
    Simulate buying 1 unit of each matched stock at match-date close and
    holding for `period` days; report combined portfolio growth, similar to
    PKScreener's "Growth of 10k" table.
    """
    col = f"{period}-Pd"
    valid = [m for m in matches if m.get(col) is not None]
    if not valid:
        return None
    avg_return_pct = sum(m[col] for m in valid) / len(valid)
    start_value = 10000.0
    end_value = start_value * (1 + avg_return_pct / 100)
    return {
        "num_matches": len(valid),
        "avg_return_pct": round(avg_return_pct, 2),
        "start_value": round(start_value, 2),
        "end_value": round(end_value, 2),
        "growth": round(end_value - start_value, 2),
    }
