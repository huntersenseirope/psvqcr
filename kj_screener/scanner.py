# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
Screening criteria for KJ Screener.

Each criterion is a function(snapshot, cfg) -> bool.
`snapshot` is produced by compute_snapshot() and holds both display-ready
rounded values and raw pandas Series needed for the logic.
"""
import numpy as np
from . import indicators as ind


def compute_snapshot(symbol, df, cfg):
    """Compute a single point-in-time technical snapshot for a stock."""
    if df is None or len(df) < 30:
        return None
    try:
        close = df["Close"]
        volume = df["Volume"]
        period = cfg.get("timeframe_days", 30)

        rsi_series = ind.rsi(close, 14)
        macd_line, signal_line, hist = ind.macd(close)
        cci_series = ind.cci(df, 20)
        aroon_up, aroon_down = ind.aroon(df, 14)
        vol_avg20 = volume.rolling(20, min_periods=1).mean()
        vol_ratio = float(volume.iloc[-1] / vol_avg20.iloc[-1]) if vol_avg20.iloc[-1] else 0.0
        trend = ind.trend_classification(close.values, period)
        cons_pct = ind.consolidation_range_pct(df, period)
        bo, resist = ind.breakout_levels(df, period)
        ma_sig = ind.ma_signal(df)
        pattern = ind.detect_candle_pattern(df)

        ltp = float(close.iloc[-1])
        prev_close = float(close.iloc[-2]) if len(close) > 1 else ltp
        pct_chng = (ltp - prev_close) / prev_close * 100 if prev_close else 0.0
        # 52-week H/L must come from the High/Low columns (intraday extremes),
        # NOT from Close - using Close-only was giving wrong 52wk levels.
        wk52_h = float(df["High"].iloc[-252:].max())
        wk52_l = float(df["Low"].iloc[-252:].min())

        snap = {
            "Stock": symbol,
            "LTP": round(ltp, 2),
            "52WkH": round(wk52_h, 2),
            "52WkL": round(wk52_l, 2),
            "%Chng": round(pct_chng, 2),
            "Volume": round(vol_ratio, 2),
            "MA-Signal": ma_sig,
            "RSI": int(round(rsi_series.iloc[-1], 0)),
            "Trend": trend,
            "CCI": int(round(cci_series.iloc[-1], 0)),
            "Consol%": round(cons_pct, 1),
            "BO": round(bo, 2),
            "Resist": round(resist, 2),
            "Pattern": pattern,
            "MACD_Hist": round(float(hist.iloc[-1]), 2),
            "MACD_Hist_Prev": round(float(hist.iloc[-2]), 2) if len(hist) > 1 else 0.0,
            "AroonUp": int(round(aroon_up.iloc[-1], 0)) if not np.isnan(aroon_up.iloc[-1]) else 0,
            "AroonDown": int(round(aroon_down.iloc[-1], 0)) if not np.isnan(aroon_down.iloc[-1]) else 0,
            "_rsi_series": rsi_series,
            "_close": close,
            "_volume": volume,
            "_df": df,
        }
        return snap
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Criteria functions: each returns True/False for whether the stock matches.
# ---------------------------------------------------------------------------

def crit_full(snap, cfg):
    return True


def crit_probable_breakout(snap, cfg):
    if snap["BO"] <= 0:
        return False
    return snap["LTP"] < snap["BO"] and (snap["BO"] - snap["LTP"]) / snap["BO"] * 100 <= 3


def crit_todays_breakout(snap, cfg):
    close = snap["_close"]
    if len(close) < 3:
        return False
    prior_df = snap["_df"].iloc[:-1]
    bo, _ = ind.breakout_levels(prior_df, cfg.get("timeframe_days", 30))
    if bo <= 0:
        return False
    return close.iloc[-2] <= bo and close.iloc[-1] > bo


def crit_consolidating(snap, cfg):
    return snap["Consol%"] <= cfg.get("consolidation_pct", 10)


def crit_lowest_volume_n(snap, cfg):
    vol = snap["_volume"]
    n = cfg.get("timeframe_days", 30)
    if len(vol) < n:
        return False
    seg = vol.iloc[-n:]
    return float(vol.iloc[-1]) == float(seg.min())


def crit_rsi_screen(snap, cfg):
    return cfg.get("rsi_min", 0) <= snap["RSI"] <= cfg.get("rsi_max", 100)


def crit_chart_patterns(snap, cfg):
    return snap["Pattern"] != ""


def crit_volume_gainers(snap, cfg):
    return snap["Volume"] >= cfg.get("volume_ratio", 2.5)


def crit_closing_2pct_up_3days(snap, cfg):
    close = snap["_close"]
    if len(close) < 4:
        return False
    c = close.iloc[-4:]
    return all((c.iloc[i] - c.iloc[i - 1]) / c.iloc[i - 1] * 100 >= 2 for i in range(1, 4))


def crit_nr4_today(snap, cfg):
    df = snap["_df"]
    if len(df) < 4:
        return False
    rng = df["High"] - df["Low"]
    return float(rng.iloc[-1]) == float(rng.iloc[-4:].min())


def crit_52wk_low_breakout(snap, cfg):
    return snap["LTP"] <= snap["52WkL"] * 1.01


def crit_52wk_high_breakout(snap, cfg):
    return snap["LTP"] >= snap["52WkH"] * 0.99


def crit_bullish_aroon_crossover(snap, cfg):
    return snap["AroonUp"] > snap["AroonDown"] and snap["AroonUp"] >= 70


def crit_macd_hist_below0(snap, cfg):
    return snap["MACD_Hist_Prev"] >= 0 > snap["MACD_Hist"]


def crit_bullish_next_day(snap, cfg):
    r = snap["_rsi_series"]
    if len(r) < 2:
        return False
    rising = r.iloc[-1] > r.iloc[-2]
    return 40 <= snap["RSI"] <= 65 and rising and snap["MA-Signal"] in (
        "Bullish", "BullCross-50MA", "50MA-Support",
    )


def crit_most_popular(snap, cfg):
    return snap["Volume"] >= 2.0


def crit_breaking_out_now(snap, cfg):
    return snap["LTP"] >= snap["BO"] > 0


def crit_higher_highs_lows_close(snap, cfg):
    df = snap["_df"]
    if len(df) < 3:
        return False
    h = df["High"].iloc[-3:]
    l = df["Low"].iloc[-3:]
    c = df["Close"].iloc[-3:]
    return h.is_monotonic_increasing and l.is_monotonic_increasing and c.is_monotonic_increasing


def crit_lower_highs_lows(snap, cfg):
    df = snap["_df"]
    if len(df) < 3:
        return False
    h = df["High"].iloc[-3:]
    l = df["Low"].iloc[-3:]
    return h.is_monotonic_decreasing and l.is_monotonic_decreasing


def crit_rsi_above30_price_above_psar(snap, cfg):
    # Simplified proxy for "price above PSAR": price above its 20 EMA & rising
    close = snap["_close"]
    ema20 = ind.ema(close, min(20, len(close)))
    return snap["RSI"] > 30 and close.iloc[-1] > ema20.iloc[-1]


def crit_intraday_momentum_buildup(snap, cfg):
    return snap["Volume"] >= 1.5 and snap["%Chng"] > 0 and snap["RSI"] > 55


def crit_extremely_bullish_close(snap, cfg):
    df = snap["_df"]
    if len(df) < 1:
        return False
    o, c, h, l = df["Open"].iloc[-1], df["Close"].iloc[-1], df["High"].iloc[-1], df["Low"].iloc[-1]
    rng = h - l
    if rng <= 0:
        return False
    return c > o and (c - l) / rng >= 0.85


def crit_rising_rsi(snap, cfg):
    r = snap["_rsi_series"]
    if len(r) < 3:
        return False
    return r.iloc[-1] > r.iloc[-2] > r.iloc[-3]


def crit_rsi_entering_bullish(snap, cfg):
    r = snap["_rsi_series"]
    if len(r) < 2:
        return False
    return r.iloc[-2] <= 60 < r.iloc[-1]


# --------------------------- Reversal Signals sub-menu ----------------------

def rev_buy_signal(snap, cfg):
    r = snap["_rsi_series"]
    close = snap["_close"]
    if len(r) < 2:
        return False
    return r.iloc[-2] < 30 <= r.iloc[-1] and close.iloc[-1] > close.iloc[-2]


def rev_sell_signal(snap, cfg):
    r = snap["_rsi_series"]
    close = snap["_close"]
    if len(r) < 2:
        return False
    return r.iloc[-2] > 70 >= r.iloc[-1] and close.iloc[-1] < close.iloc[-2]


def rev_momentum_gainer(snap, cfg):
    return crit_rising_rsi(snap, cfg) and snap["RSI"] > 50


def rev_ma_reversal(snap, cfg):
    return snap["MA-Signal"] in ("BullCross-50MA", "50MA-Support")


def rev_vsa(snap, cfg):
    df = snap["_df"]
    if len(df) < 21:
        return False
    rng = float(df["High"].iloc[-1] - df["Low"].iloc[-1])
    avg_rng = float((df["High"] - df["Low"]).rolling(20, min_periods=1).mean().iloc[-1])
    return snap["Volume"] >= 2.0 and avg_rng > 0 and rng < avg_rng * 0.7


def rev_narrow_range(snap, cfg):
    df = snap["_df"]
    n = cfg.get("nr_period", 4)
    if len(df) < n:
        return False
    rng = df["High"] - df["Low"]
    seg = rng.iloc[-n:]
    return float(rng.iloc[-1]) == float(seg.min())


def rev_lorentzian(snap, cfg):
    """
    Simplified proxy inspired by the "Lorentzian Classifier" concept: combine
    normalized RSI / CCI / Aroon-spread into a single momentum score and label
    Buy/Sell. This is NOT the original TradingView indicator, just a
    lightweight stand-in with the same buy/sell framing.
    """
    rsi_n = (snap["RSI"] - 50) / 50
    cci_n = float(np.clip(snap["CCI"] / 200, -1, 1))
    aroon_n = (snap["AroonUp"] - snap["AroonDown"]) / 100
    score = rsi_n + cci_n + aroon_n
    snap["_lorentzian_score"] = round(score, 2)
    snap["Pattern"] = "Lorentzian-Buy" if score > 0 else "Lorentzian-Sell"
    return abs(score) >= 0.3


REVERSAL_MENU = {
    "1": ("Buy Signals (Bullish Reversal)", rev_buy_signal),
    "2": ("Sell Signals (Bearish Reversal)", rev_sell_signal),
    "3": ("Momentum Gainers (Rising Bullish Momentum)", rev_momentum_gainer),
    "4": ("Reversal at Moving Average (Bullish Reversal)", rev_ma_reversal),
    "5": ("Volume Spread Analysis (Bullish VSA Reversal)", rev_vsa),
    "6": ("Narrow Range (NRx) Reversal", rev_narrow_range),
    "7": ("Lorentzian Classifier (Machine Learning based indicator)", rev_lorentzian),
}


CRITERIA_MENU = {
    "0": ("Full Screening (Shows Technical Parameters without any criterion)", crit_full),
    "1": ("Probable Breakouts", crit_probable_breakout),
    "2": ("Today's Breakouts", crit_todays_breakout),
    "3": ("Consolidating stocks", crit_consolidating),
    "4": ("Lowest Volume in last 'N'-days (Early Breakout Detection)", crit_lowest_volume_n),
    "5": ("RSI screening", crit_rsi_screen),
    "6": ("Reversal Signals", None),  # handled specially -> REVERSAL_MENU
    "7": ("Stocks making Chart Patterns", crit_chart_patterns),
    "9": ("Volume gainers", crit_volume_gainers),
    "10": ("Closing at least 2% up since last 3 days", crit_closing_2pct_up_3days),
    "14": ("NR4 Daily Today", crit_nr4_today),
    "15": ("52 week low breakout(today/1 wk)", crit_52wk_low_breakout),
    "17": ("52 week high breakout(today/1 wk)", crit_52wk_high_breakout),
    "18": ("Bullish Aroon(14) Crossover", crit_bullish_aroon_crossover),
    "19": ("MACD Histogram x below 0", crit_macd_hist_below0),
    "20": ("Bullish for next day", crit_bullish_next_day),
    "21": ("Most Popular Stocks", crit_most_popular),
    "23": ("Breaking out now", crit_breaking_out_now),
    "24": ("Higher Highs,Lows & Close", crit_higher_highs_lows_close),
    "25": ("Lower Highs,Lows (Watch for Reversal)", crit_lower_highs_lows),
    "26": ("RSI above 30 and price > psar (proxy)", crit_rsi_above30_price_above_psar),
    "27": ("Intraday Momentum Build-up", crit_intraday_momentum_buildup),
    "28": ("Extremely bullish daily close", crit_extremely_bullish_close),
    "29": ("Rising RSI", crit_rising_rsi),
    "30": ("RSI entering bullish territory", crit_rsi_entering_bullish),
}


def five_ema_cross_signal(df_intraday):
    """
    Checks the most recent intraday bar for a cross of price through its
    5-period EMA - a popular quick intraday momentum trigger. Returns
    "Bullish Cross", "Bearish Cross", or None (no fresh cross this bar).
    """
    if df_intraday is None or len(df_intraday) < 8:
        return None
    ema5 = ind.ema(df_intraday["Close"], 5)
    last_close = df_intraday["Close"].iloc[-1]
    prev_close = df_intraday["Close"].iloc[-2]
    last_ema = ema5.iloc[-1]
    prev_ema = ema5.iloc[-2]
    if prev_close <= prev_ema and last_close > last_ema:
        return "Bullish Cross"
    if prev_close >= prev_ema and last_close < last_ema:
        return "Bearish Cross"
    return None


def compute_bias(snap):
    """
    Combine several already-computed indicators into a single directional
    bias. This is a transparent, rules-based heuristic - NOT a prediction
    and NOT investment advice. Returns (bias_label, score) where score
    ranges roughly -5..+5.
    """
    score = 0
    if snap["RSI"] > 55:
        score += 1
    elif snap["RSI"] < 45:
        score -= 1

    if snap["MACD_Hist"] > 0:
        score += 1
    else:
        score -= 1

    if snap["MA-Signal"] in ("Bullish", "BullCross-50MA", "50MA-Support"):
        score += 1
    elif snap["MA-Signal"] in ("Bearish", "BearCross-50MA", "50MA-Resist"):
        score -= 1

    if snap["Trend"] in ("Strong Up", "Weak Up"):
        score += 1
    elif snap["Trend"] in ("Strong Down", "Weak Down"):
        score -= 1

    if snap["AroonUp"] > snap["AroonDown"]:
        score += 1
    elif snap["AroonDown"] > snap["AroonUp"]:
        score -= 1

    if score >= 2:
        return "Bullish", score
    elif score <= -2:
        return "Bearish", score
    return "Neutral", score


DISPLAY_COLUMNS = [
    "Stock", "LTP", "52WkH", "52WkL", "%Chng", "Volume", "MA-Signal",
    "RSI", "Trend", "Pattern", "CCI", "Consol%", "BO", "Resist",
]


def run_screen(stock_data, criterion_func, cfg, progress_cb=None):
    """
    stock_data: dict {symbol: dataframe}
    criterion_func: function(snapshot, cfg) -> bool
    Returns list of matching snapshot dicts (display-ready fields only).
    """
    matches = []
    symbols = list(stock_data.keys())
    for i, sym in enumerate(symbols):
        try:
            snap = compute_snapshot(sym, stock_data[sym], cfg)
            if snap is not None:
                is_match = criterion_func(snap, cfg) if criterion_func else True
                if is_match:
                    matches.append({k: v for k, v in snap.items() if not k.startswith("_")})
        except Exception:
            pass  # one bad stock should never kill the whole scan
        if progress_cb:
            try:
                progress_cb(i + 1, len(symbols))
            except Exception:
                pass
    return matches
