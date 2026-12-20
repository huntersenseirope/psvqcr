# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Technical indicator calculations used by KJ Screener."""
import numpy as np
import pandas as pd


def sma(series, period):
    return series.rolling(period, min_periods=1).mean()


def ema(series, period):
    return series.ewm(span=period, adjust=False).mean()


def rsi(series, period=14):
    """
    Wilder's RSI - uses Wilder's RMA smoothing (equivalent to an EWM with
    alpha=1/period), the same method TradingView and most brokers use.
    A plain rolling-mean (SMA) RSI, which this used to be, gives noticeably
    different values from what you'd see on TradingView/your broker.
    """
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi_val = 100 - (100 / (1 + rs))
    return rsi_val.fillna(50)


def macd(series, fast=12, slow=26, signal=9):
    ema_fast = ema(series, fast)
    ema_slow = ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def cci(df, period=20):
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    sma_tp = tp.rolling(period, min_periods=1).mean()
    mad = tp.rolling(period, min_periods=1).apply(
        lambda x: np.mean(np.abs(x - x.mean())), raw=True
    )
    cci_val = (tp - sma_tp) / (0.015 * mad.replace(0, np.nan))
    return cci_val.fillna(0)


def aroon(df, period=14):
    high = df["High"]
    low = df["Low"]

    def _up(x):
        return (np.argmax(x) / (len(x) - 1)) * 100 if len(x) > 1 else 0

    def _down(x):
        return (np.argmin(x) / (len(x) - 1)) * 100 if len(x) > 1 else 0

    aroon_up = high.rolling(period + 1, min_periods=2).apply(_up, raw=True)
    aroon_down = low.rolling(period + 1, min_periods=2).apply(_down, raw=True)
    return aroon_up.fillna(0), aroon_down.fillna(0)


def atr(df, period=14):
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close = (df["Low"] - df["Close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=1).mean()


def trend_classification(close_values, period=30):
    if len(close_values) < 5:
        return "Unknown"
    seg = np.asarray(close_values[-period:], dtype=float)
    if seg[0] == 0:
        return "Unknown"
    pct_change = (seg[-1] - seg[0]) / seg[0] * 100
    if pct_change > 8:
        return "Strong Up"
    elif pct_change > 2:
        return "Weak Up"
    elif pct_change < -8:
        return "Strong Down"
    elif pct_change < -2:
        return "Weak Down"
    else:
        return "Sideways"


def consolidation_range_pct(df, period=30):
    seg = df["Close"].iloc[-period:]
    if len(seg) == 0 or seg.min() == 0:
        return 0.0
    return float((seg.max() - seg.min()) / seg.min() * 100)


def breakout_levels(df, period=30):
    seg = df.iloc[-period:]
    if len(seg) == 0:
        return 0.0, 0.0
    bo = float(seg["High"].max())
    highs_sorted = seg["High"].sort_values(ascending=False)
    resist = float(highs_sorted.iloc[1]) if len(highs_sorted) > 1 else bo
    return bo, resist


def ma_signal(df):
    close = df["Close"]
    if len(close) < 20:
        return "Unknown"
    period50 = min(50, len(close))
    sma_series = sma(close, period50)
    ema20 = ema(close, min(20, len(close)))
    last = close.iloc[-1]
    prev = close.iloc[-2] if len(close) > 1 else last
    sma_last = sma_series.iloc[-1]
    sma_prev = sma_series.iloc[-2] if len(sma_series) > 1 else sma_last
    ema20_last = ema20.iloc[-1]

    if sma_last == 0:
        return "Unknown"

    if prev <= sma_prev and last > sma_last:
        return "BullCross-50MA"
    if prev >= sma_prev and last < sma_last:
        return "BearCross-50MA"
    if abs(last - sma_last) / sma_last < 0.01 and last >= sma_last:
        return "50MA-Support"
    if abs(last - sma_last) / sma_last < 0.01 and last < sma_last:
        return "50MA-Resist"
    if last > sma_last and last > ema20_last:
        return "Bullish"
    if last < sma_last and last < ema20_last:
        return "Bearish"
    return "Neutral"


def adx_di(df, period=14):
    """
    Average Directional Index + Directional Indicators (Wilder's method).
    Returns (adx, plus_di, minus_di) as pandas Series.
    """
    high = df["High"]
    low = df["Low"]
    close = df["Close"]

    up_move = high.diff()
    down_move = -low.diff()

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    atr = tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    plus_dm_s = pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    minus_dm_s = pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

    atr_safe = atr.replace(0, np.nan)
    plus_di = 100 * (plus_dm_s / atr_safe)
    minus_di = 100 * (minus_dm_s / atr_safe)

    di_sum = (plus_di + minus_di).replace(0, np.nan)
    dx = ((plus_di - minus_di).abs() / di_sum) * 100
    adx = dx.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

    return adx.fillna(0), plus_di.fillna(0), minus_di.fillna(0)


def detect_candle_pattern(df):
    if len(df) < 2:
        return ""
    o1, c1 = df["Open"].iloc[-2], df["Close"].iloc[-2]
    o2, c2 = df["Open"].iloc[-1], df["Close"].iloc[-1]
    h2, l2 = df["High"].iloc[-1], df["Low"].iloc[-1]

    if c1 < o1 and c2 > o2 and c2 >= o1 and o2 <= c1:
        return "Bullish Engulfing"
    if o1 < c1 and c2 < o2 and c2 <= o1 and o2 >= c1:
        return "Bearish Engulfing"
    rng = h2 - l2
    if rng > 0 and abs(c2 - o2) <= rng * 0.1:
        return "Doji"
    return ""
