# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""
Live NSE option-chain, futures, and PCR/Max-Pain data.

Two backends, tried in this order:
  1) nsepython (preferred) - a community-maintained wrapper around NSE
     India's own website JSON endpoints, actively updated when NSE tweaks
     its anti-bot rules. Install with: pip install nsepython
  2) Built-in fallback - our own minimal session/cookie handling hitting
     the same NSE endpoints directly, used automatically if nsepython
     isn't installed or its call fails for any reason.

IMPORTANT - please read:
  - NSE has no official public API. Both backends above ultimately hit the
    SAME undocumented nseindia.com JSON endpoints your browser loads when
    you view the option-chain page there - there is no purely free source
    for this data that isn't, at some level, this. Free = fragile: NSE
    actively fights automated scraping (bot-detection, rate limits,
    occasional outright blocks - especially from datacenter/cloud IPs).
  - This module could NOT be tested against the live nseindia.com servers
    by the assistant that wrote it (that network was unreachable from the
    sandbox it was built in). The parsing logic was verified against
    realistic mock payloads matching NSE's well-documented schema, and
    every call is wrapped in retries + timeouts so a block/outage degrades
    to a clear error message instead of a crash - but real-world behaviour
    on your network needs your own test run.
  - Genuinely reliable/guaranteed live option data (no blocking, official
    support) generally requires a paid data vendor or broker API
    (Sensibull, Opstra, a Dhan/Upstox/Zerodha Kite API key, etc.) - exactly
    what you mentioned needing an account/payment for. This module is the
    best *free* approximation possible, not a replacement for those.
"""
import contextlib
import io
import time

try:
    import requests
except Exception:  # pragma: no cover
    requests = None

try:
    import nsepython
except Exception:  # pragma: no cover - optional, preferred when present
    nsepython = None

BASE_URL = "https://www.nseindia.com"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.nseindia.com/option-chain",
    "Connection": "keep-alive",
}

INDEX_SYMBOLS = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"}


@contextlib.contextmanager
def _quiet():
    """Swallow any stray print()/logging output from nsepython or requests."""
    buf_out, buf_err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
        yield


def _make_session(timeout=8):
    if requests is None:
        return None
    session = requests.Session()
    session.headers.update(_HEADERS)
    try:
        session.get(BASE_URL, timeout=timeout)
        session.get(BASE_URL + "/option-chain", timeout=timeout)
    except Exception:
        pass
    return session


# ---------------------------------------------------------------------------
# Raw fetch: try nsepython first, then our own fallback.
# ---------------------------------------------------------------------------

def fetch_option_chain_raw(symbol, is_index=True, timeout=8, retries=2):
    """Returns (json_dict_or_None, error_message_or_None)."""
    if nsepython is not None:
        try:
            with _quiet():
                raw = nsepython.nse_optionchain_scrapper(symbol)
            if raw and raw.get("records", {}).get("data"):
                return raw, None
        except Exception:
            pass  # fall through to our own implementation below

    if requests is None:
        return None, "Neither nsepython nor requests is installed."

    endpoint = "option-chain-indices" if is_index else "option-chain-equities"
    url = f"{BASE_URL}/api/{endpoint}?symbol={symbol}"
    last_err = None
    for attempt in range(retries + 1):
        try:
            session = _make_session(timeout)
            if session is None:
                return None, "requests package not installed"
            with _quiet():
                resp = session.get(url, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                if data and data.get("records", {}).get("data"):
                    return data, None
                last_err = "Got a 200 response but with no option data (likely blocked/CAPTCHA page)"
            else:
                last_err = f"HTTP {resp.status_code} (NSE may be rate-limiting/blocking this request)"
        except Exception as e:
            last_err = str(e)
        time.sleep(1.5 + attempt)
    return None, f"Option-chain fetch failed after {retries + 1} attempts: {last_err}"


def fetch_futures_quote_raw(symbol, timeout=8, retries=2):
    """Returns (json_dict_or_None, error_message_or_None) for the nearest-expiry future."""
    if nsepython is not None:
        try:
            with _quiet():
                raw = nsepython.quote_derivative(symbol)
            if raw and raw.get("stocks"):
                return raw, None
        except Exception:
            pass  # fall through to our own implementation below

    if requests is None:
        return None, "Neither nsepython nor requests is installed."

    url = f"{BASE_URL}/api/quote-derivative?symbol={symbol}"
    last_err = None
    for attempt in range(retries + 1):
        try:
            session = _make_session(timeout)
            if session is None:
                return None, "requests package not installed"
            with _quiet():
                resp = session.get(url, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                if data and data.get("stocks"):
                    return data, None
                last_err = "Got a 200 response but with no futures data (likely blocked/CAPTCHA page)"
            else:
                last_err = f"HTTP {resp.status_code} (NSE may be rate-limiting/blocking this request)"
        except Exception as e:
            last_err = str(e)
        time.sleep(1.5 + attempt)
    return None, f"Futures fetch failed after {retries + 1} attempts: {last_err}"


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def parse_option_chain(raw, num_strikes=5):
    """
    Parse NSE's option-chain JSON schema into a compact windowed dict:
      {"spot": float, "expiry": "DD-Mon-YYYY", "atm_strike": float,
       "rows": [ {Strike, CE_LTP, CE_OI, CE_ChgOI, CE_IV, PE_LTP, PE_OI,
       PE_ChgOI, PE_IV, ATM}, ... ]}
    Returns None if the schema doesn't match what we expect.
    """
    try:
        records = raw.get("records", {})
        spot = records.get("underlyingValue")
        data = records.get("data", [])
        expiries = records.get("expiryDates", [])
        if not data or spot is None:
            return None

        nearest_expiry = expiries[0] if expiries else None
        rows_for_expiry = [d for d in data if d.get("expiryDate") == nearest_expiry] if nearest_expiry else data
        if not rows_for_expiry:
            rows_for_expiry = data

        strikes = sorted({d["strikePrice"] for d in rows_for_expiry if "strikePrice" in d})
        if not strikes:
            return None
        atm = min(strikes, key=lambda x: abs(x - spot))
        idx = strikes.index(atm)
        lo = max(0, idx - num_strikes)
        hi = min(len(strikes), idx + num_strikes + 1)
        selected = strikes[lo:hi]

        out_rows = []
        for strike in selected:
            row = next((d for d in rows_for_expiry if d.get("strikePrice") == strike), None)
            if not row:
                continue
            ce = row.get("CE", {}) or {}
            pe = row.get("PE", {}) or {}
            out_rows.append({
                "Strike": strike,
                "CE_LTP": ce.get("lastPrice"),
                "CE_OI": ce.get("openInterest"),
                "CE_ChgOI": ce.get("changeinOpenInterest"),
                "CE_IV": ce.get("impliedVolatility"),
                "PE_LTP": pe.get("lastPrice"),
                "PE_OI": pe.get("openInterest"),
                "PE_ChgOI": pe.get("changeinOpenInterest"),
                "PE_IV": pe.get("impliedVolatility"),
                "ATM": strike == atm,
            })
        return {"spot": spot, "expiry": nearest_expiry, "atm_strike": atm, "rows": out_rows}
    except Exception:
        return None


def parse_futures_quote(raw):
    """Parse NSE's quote-derivative JSON schema for the nearest-expiry future."""
    try:
        stocks = raw.get("stocks", [])
        spot = raw.get("underlyingValue")
        if not stocks:
            return None
        nearest = stocks[0]
        meta = nearest.get("metadata", {}) or {}
        ltp = meta.get("lastPrice")
        basis = (ltp - spot) if (ltp is not None and spot is not None) else None
        return {
            "expiry": meta.get("expiryDate"),
            "ltp": ltp,
            "oi": meta.get("openInterest") or meta.get("numberOfContractsTraded"),
            "prev_close": meta.get("prevClose"),
            "spot": spot,
            "basis": round(basis, 2) if basis is not None else None,
        }
    except Exception:
        return None


def compute_pcr_and_max_pain(raw):
    """
    Put-Call Ratio (by OI) + Max Pain strike, computed over the FULL strike
    range for the nearest expiry (not just the display window), since both
    need the complete OI distribution to be meaningful.
    """
    try:
        records = raw.get("records", {})
        data = records.get("data", [])
        expiries = records.get("expiryDates", [])
        nearest_expiry = expiries[0] if expiries else None
        rows = [d for d in data if d.get("expiryDate") == nearest_expiry] if nearest_expiry else data
        if not rows:
            return None

        strikes = sorted({d["strikePrice"] for d in rows if "strikePrice" in d})
        if not strikes:
            return None

        ce_oi_by_strike = {}
        pe_oi_by_strike = {}
        total_ce_oi = 0
        total_pe_oi = 0
        for d in rows:
            k = d.get("strikePrice")
            ce_oi = (d.get("CE", {}) or {}).get("openInterest", 0) or 0
            pe_oi = (d.get("PE", {}) or {}).get("openInterest", 0) or 0
            ce_oi_by_strike[k] = ce_oi
            pe_oi_by_strike[k] = pe_oi
            total_ce_oi += ce_oi
            total_pe_oi += pe_oi

        pcr = round(total_pe_oi / total_ce_oi, 2) if total_ce_oi else None

        # Max Pain: strike where total option-writer payout is minimized.
        best_strike, best_loss = None, None
        for candidate in strikes:
            loss = 0
            for k in strikes:
                loss += ce_oi_by_strike.get(k, 0) * max(candidate - k, 0)
                loss += pe_oi_by_strike.get(k, 0) * max(k - candidate, 0)
            if best_loss is None or loss < best_loss:
                best_loss = loss
                best_strike = candidate

        return {
            "pcr": pcr,
            "total_ce_oi": total_ce_oi,
            "total_pe_oi": total_pe_oi,
            "max_pain": best_strike,
            "expiry": nearest_expiry,
        }
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Demo/offline synthetic data, so the whole dashboard pipeline (parsing +
# rendering) can be exercised and verified with zero network access.
# ---------------------------------------------------------------------------

def _synthetic_option_chain(spot, step=50, num_strikes=5):
    atm = round(spot / step) * step
    rows = []
    for i in range(-num_strikes, num_strikes + 1):
        strike = atm + i * step
        moneyness = abs(strike - spot)
        ce_ltp = max(spot - strike, 0) + max(50 - moneyness * 0.1, 2)
        pe_ltp = max(strike - spot, 0) + max(50 - moneyness * 0.1, 2)
        rows.append({
            "Strike": strike,
            "CE_LTP": round(ce_ltp, 2),
            "CE_OI": int(50000 - moneyness * 20),
            "CE_ChgOI": int(1000 - moneyness),
            "CE_IV": round(14 + moneyness * 0.01, 2),
            "PE_LTP": round(pe_ltp, 2),
            "PE_OI": int(48000 - moneyness * 18),
            "PE_ChgOI": int(900 - moneyness),
            "PE_IV": round(14.5 + moneyness * 0.01, 2),
            "ATM": strike == atm,
        })
    return {"spot": spot, "expiry": "DEMO-EXPIRY", "atm_strike": atm, "rows": rows}


def _synthetic_futures(spot):
    return {
        "expiry": "DEMO-EXPIRY",
        "ltp": round(spot * 1.0015, 2),
        "oi": 875000,
        "prev_close": round(spot * 0.998, 2),
        "spot": spot,
        "basis": round(spot * 0.0015, 2),
    }


def _synthetic_pcr_max_pain(spot, step=50):
    atm = round(spot / step) * step
    return {
        "pcr": 1.08,
        "total_ce_oi": 4_250_000,
        "total_pe_oi": 4_590_000,
        "max_pain": atm - step,
        "expiry": "DEMO-EXPIRY",
    }


def get_option_chain(symbol, spot_hint=None, is_index=True, demo=False, num_strikes=5):
    """High-level helper: returns (parsed_dict_or_None, error_or_None, raw_or_None)."""
    if demo:
        step = 50 if symbol in ("NIFTY", "FINNIFTY") else 100
        spot = spot_hint or 24000
        return _synthetic_option_chain(spot, step=step, num_strikes=num_strikes), None, None
    raw, err = fetch_option_chain_raw(symbol, is_index=is_index)
    if raw is None:
        return None, err, None
    parsed = parse_option_chain(raw, num_strikes=num_strikes)
    if parsed is None:
        return None, "Received a response from NSE but couldn't parse it (schema may have changed).", raw
    return parsed, None, raw


def get_futures_quote(symbol, spot_hint=None, demo=False):
    """High-level helper: returns (parsed_dict_or_None, error_or_None)."""
    if demo:
        return _synthetic_futures(spot_hint or 24000), None
    raw, err = fetch_futures_quote_raw(symbol)
    if raw is None:
        return None, err
    parsed = parse_futures_quote(raw)
    if parsed is None:
        return None, "Received a response from NSE but couldn't parse it (schema may have changed).", raw
    return parsed, None


def get_pcr_and_max_pain(symbol, spot_hint=None, demo=False, raw=None):
    """High-level helper: returns (parsed_dict_or_None, error_or_None). Reuses `raw` if already fetched."""
    if demo:
        step = 50 if symbol in ("NIFTY", "FINNIFTY") else 100
        return _synthetic_pcr_max_pain(spot_hint or 24000, step=step), None
    if raw is None:
        raw, err = fetch_option_chain_raw(symbol, is_index=True)
        if raw is None:
            return None, err
    parsed = compute_pcr_and_max_pain(raw)
    if parsed is None:
        return None, "Couldn't compute PCR/Max Pain from the option chain data."
    return parsed, None
