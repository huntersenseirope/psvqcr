# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""
Data fetching for KJ Screener.

Live mode uses yfinance (Yahoo Finance) to pull NSE OHLCV data (symbol.NS).
Demo mode generates synthetic random-walk OHLCV data locally so the entire
tool (menus, indicators, screening, backtests) can be run and verified with
zero internet access - useful for testing / offline demos.
"""
import contextlib
import io
import json
import logging
import os
import time
import numpy as np
import pandas as pd

from . import stocklists

try:
    import yfinance as yf
except Exception:  # pragma: no cover - optional dependency
    yf = None

# yfinance (and the libraries under it) print/log directly to the console on
# every failed lookup - e.g. "$UNITEDSPIRITS.NS: possibly delisted; no price
# data found" and "1 Failed download:" - even though we already catch and
# handle that failure ourselves. Silence those so only OUR clean messages
# show up.
for _noisy_logger in ("yfinance", "urllib3", "requests", "peewee"):
    logging.getLogger(_noisy_logger).setLevel(logging.CRITICAL)


@contextlib.contextmanager
def _quiet():
    """Temporarily swallow stdout/stderr chatter from third-party libraries."""
    buf_out, buf_err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            yield
    finally:
        pass  # intentionally discard buf_out/buf_err - we report our own errors

_CACHE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bad_symbols_cache.json")
_CACHE_TTL_SECONDS = 7 * 24 * 3600  # re-try a "bad" symbol after 7 days, in case it was temporary


def _load_bad_cache():
    if not os.path.exists(_CACHE_PATH):
        return {}
    try:
        with open(_CACHE_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def _save_bad_cache(cache):
    try:
        with open(_CACHE_PATH, "w") as f:
            json.dump(cache, f, indent=2)
    except Exception:
        pass  # caching is a nice-to-have, never let it break a scan


def _mark_bad(symbol, reason):
    cache = _load_bad_cache()
    cache[symbol.upper()] = {"reason": reason, "last_failed": time.time()}
    _save_bad_cache(cache)


def _is_recently_bad(symbol):
    cache = _load_bad_cache()
    entry = cache.get(symbol.upper())
    if not entry:
        return False, None
    age = time.time() - entry.get("last_failed", 0)
    if age < _CACHE_TTL_SECONDS:
        return True, entry.get("reason", "previously failed")
    return False, None


_KNOWN_BASE_PRICES = {
    # Rough, realistic starting levels so --demo mode output looks sane
    # (actual live values will of course come from real market data).
    "^NSEI": 24500,
    "^NSEBANK": 52000,
    "^BSESN": 80500,
    "^CNXFIN": 23500,
    "CL=F": 68,
    "NG=F": 3.2,
    "USDINR=X": 86.5,
}


def _synthetic_ohlcv(symbol, days=300, seed=None):
    """Generate a plausible-looking synthetic daily OHLCV series."""
    # Build the business-day index FIRST and size everything off its actual
    # length: pd.bdate_range(periods=N) can return N-1 dates when `end`
    # lands on a weekend (it anchors on the last business day), so sizing
    # arrays off the requested `days` instead of len(idx) causes a
    # length-mismatch crash on weekends.
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    n = len(idx)

    rng = np.random.default_rng(seed if seed is not None else (abs(hash(symbol)) % (2**32)))
    resolved = stocklists.resolve_symbol(symbol) if symbol else symbol
    base_price = _KNOWN_BASE_PRICES.get(resolved, 50 + (abs(hash(symbol)) % 2000) / 10.0)
    day_vol = max(base_price * 0.008, 0.05)  # ~0.8% daily vol, scaled to instrument's price level
    steps = rng.normal(0, day_vol, n).cumsum()
    close = np.clip(base_price + steps, base_price * 0.5, None)
    daily_range = np.abs(rng.normal(day_vol, day_vol * 0.5, n)) + day_vol * 0.2
    high = close + daily_range
    low = np.clip(close - daily_range, base_price * 0.4, None)
    open_ = low + (high - low) * rng.random(n)
    volume = rng.integers(20000, 800000, n).astype(float)
    # occasional volume spikes to make "volume gainer" style scans meaningful
    spike_idx = rng.choice(n, size=max(1, n // 25), replace=False)
    volume[spike_idx] *= rng.uniform(2.5, 6, size=len(spike_idx))

    df = pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=idx,
    )
    return df


def fetch_stock_data(symbol, demo=False, retries=2, timeout=6):
    """Fetch ~1y of daily OHLCV for a single NSE symbol. Returns df or None."""
    df, _reason = fetch_stock_data_with_reason(symbol, demo=demo, retries=retries, timeout=timeout)
    return df


def fetch_stock_data_with_reason(symbol, demo=False, retries=2, timeout=6):
    """
    Same as fetch_stock_data, but also returns a human-readable reason when
    the fetch fails, distinguishing "known delisted/renamed - skipped
    instantly" from "no data after retries (network hiccup or new issue)".
    """
    if demo or yf is None:
        return _synthetic_ohlcv(symbol, days=280), None

    if stocklists.is_known_delisted(symbol):
        return None, "known delisted/suspended - skipped"

    recently_bad, reason = _is_recently_bad(symbol)
    if recently_bad:
        return None, f"skipped (recent failure: {reason})"

    resolved = stocklists.resolve_symbol(symbol)
    if resolved.startswith("^") or resolved.endswith(("=F", "=X")) or resolved.endswith((".NS", ".BO")) or stocklists.is_us_symbol(resolved):
        ticker = resolved  # already a full/raw yfinance ticker (index, future, etc.)
    else:
        ticker = f"{resolved}.NS"
    last_err = None
    for attempt in range(retries + 1):
        try:
            with _quiet():
                df = yf.download(
                    ticker,
                    period="1y",
                    interval="1d",
                    progress=False,
                    timeout=timeout,
                    auto_adjust=False,  # IMPORTANT: True silently dividend/split-
                    # adjusts historical High/Low/Close away from the actual
                    # traded prices, which is what was causing 52-week H/L and
                    # RSI/ADX/DI to mismatch TradingView/broker values. False
                    # gives the real traded OHLC that matches what you'd see
                    # on an exchange/broker screen.
                )
            if df is None or df.empty:
                last_err = "empty data (possibly delisted, renamed, or wrong symbol)"
                time.sleep(1 + attempt)
                continue
            # yfinance sometimes returns MultiIndex columns for a single ticker
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [c[0] for c in df.columns]
            df = df.rename(columns=str.title)
            keep = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
            df = df[keep].dropna()
            if df.empty:
                last_err = "empty data (possibly delisted, renamed, or wrong symbol)"
                time.sleep(1 + attempt)
                continue
            return df, None
        except Exception as e:  # network hiccup, rate limit, etc.
            last_err = str(e)
            time.sleep(1 + attempt)

    reason = f"no data after {retries + 1} attempts ({last_err})"
    _mark_bad(symbol, reason)
    return None, reason


def fetch_bulk(symbols, demo=False, progress_cb=None):
    """
    Fetch data for many symbols, skipping any that fail, so a handful of bad
    symbols/network errors never crash the whole scan.
    Returns (results, failures):
        results: dict {symbol: dataframe}
        failures: dict {symbol: reason string}
    """
    results = {}
    failures = {}
    total = len(symbols)
    for i, sym in enumerate(symbols):
        try:
            df, reason = fetch_stock_data_with_reason(sym, demo=demo)
            if df is not None and len(df) >= 30:
                results[sym] = df
            else:
                failures[sym] = reason or "unknown error"
        except Exception as e:
            failures[sym] = f"unexpected error: {e}"
        if progress_cb:
            try:
                progress_cb(i + 1, total)
            except Exception:
                pass
    return results, failures


def _synthetic_intraday(symbol, bars=200, interval_minutes=5, seed=None):
    """Synthetic intraday bars for demo/offline testing of the 5m/15m timeframe."""
    rng = np.random.default_rng(seed if seed is not None else (abs(hash(symbol)) % (2**32)))
    resolved = stocklists.resolve_symbol(symbol) if symbol else symbol
    base_price = _KNOWN_BASE_PRICES.get(resolved, 50 + (abs(hash(symbol)) % 2000) / 10.0)
    bar_vol = max(base_price * 0.0015, 0.02)
    steps = rng.normal(0, bar_vol, bars).cumsum()
    close = np.clip(base_price + steps, base_price * 0.7, None)
    bar_range = np.abs(rng.normal(bar_vol, bar_vol * 0.5, bars)) + bar_vol * 0.2
    high = close + bar_range
    low = np.clip(close - bar_range, base_price * 0.5, None)
    open_ = low + (high - low) * rng.random(bars)
    volume = rng.integers(500, 20000, bars).astype(float)
    idx = pd.date_range(end=pd.Timestamp.now(), periods=bars, freq=f"{interval_minutes}min")
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume}, index=idx)


def fetch_intraday_data(symbol, interval="5m", period="5d", demo=False, retries=2, timeout=6):
    """
    Fetch recent intraday OHLCV (5-minute or 15-minute bars) for live/near-
    live RSI, ADX, +DI, -DI on a shorter timeframe. Yahoo Finance keeps
    5m/15m history for about 60 days, so `period='5d'` gives a solid,
    fast-loading sample for indicator warmup (RSI/ADX need ~14-30 bars).
    Returns (df_or_None, error_or_None).
    """
    if demo or yf is None:
        bars = 200 if interval == "5m" else 130
        mins = 5 if interval == "5m" else 15
        return _synthetic_intraday(symbol, bars=bars, interval_minutes=mins), None

    resolved = stocklists.resolve_symbol(symbol)
    if resolved.startswith("^") or resolved.endswith(("=F", "=X")) or resolved.endswith((".NS", ".BO")) or stocklists.is_us_symbol(resolved):
        ticker = resolved
    else:
        ticker = f"{resolved}.NS"

    last_err = None
    for attempt in range(retries + 1):
        try:
            with _quiet():
                df = yf.download(
                    ticker, period=period, interval=interval,
                    progress=False, timeout=timeout, auto_adjust=False,
                )
            if df is None or df.empty:
                last_err = "empty intraday data (market may be closed, or symbol unsupported intraday)"
                time.sleep(1 + attempt)
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [c[0] for c in df.columns]
            df = df.rename(columns=str.title)
            keep = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
            df = df[keep].dropna()
            if df.empty:
                last_err = "empty intraday data (market may be closed, or symbol unsupported intraday)"
                time.sleep(1 + attempt)
                continue
            return df, None
        except Exception as e:
            last_err = str(e)
            time.sleep(1 + attempt)
    return None, f"Intraday fetch failed after {retries + 1} attempts: {last_err}"
