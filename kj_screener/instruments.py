# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
Index & Commodity instrument list for KJ Screener's live technical-bias
scanner (Nifty, Bank Nifty, Sensex, Crude Oil, Natural Gas, ...).

IMPORTANT - read this before wiring up "buy/sell" style features:
  - These are Yahoo Finance SPOT/FUTURES tickers, not NSE option-chain data.
    Free Yahoo Finance does not provide live Indian (NSE/BSE/MCX) option
    premiums, open interest, IV, or Greeks - so this tool can only ever
    offer a spot-based technical bias + a nearest-ATM-strike reference
    number, never a live option premium or a guaranteed trade call.
  - Crude Oil / Natural Gas tickers here are the global USD futures (WTI /
    Henry Hub via CME), used as a directional proxy - NOT MCX INR contracts,
    which trade at different prices/units.
"""

# key -> (display name, yfinance ticker, kind)
INSTRUMENTS = {
    "1": ("NIFTY 50", "^NSEI", "index"),
    "2": ("NIFTY BANK", "^NSEBANK", "index"),
    "3": ("SENSEX", "^BSESN", "index"),
    "4": ("NIFTY FIN SERVICE", "^CNXFIN", "index"),
    "5": ("CRUDE OIL (WTI Futures, USD - proxy only, not MCX)", "CL=F", "commodity"),
    "6": ("NATURAL GAS (Henry Hub Futures, USD - proxy only, not MCX)", "NG=F", "commodity"),
}

# Standard NSE options strike intervals, used only to compute a reference
# "nearest ATM strike" number - NOT a live option chain / premium.
STRIKE_STEP = {
    "^NSEI": 50,
    "^NSEBANK": 100,
    "^BSESN": 100,       # BSE doesn't trade Sensex options in the same way,
                          # kept here only as a rough reference step.
    "^CNXFIN": 50,
}


def suggest_atm_strike(ltp, ticker):
    step = STRIKE_STEP.get(ticker)
    if not step or not ltp:
        return None
    return int(round(ltp / step) * step)


# For the Live Dashboard: maps a menu key to
# (display name, yfinance ticker, kind, mcx_unit_label)
# kind: "index" | "commodity" | "stock"
# mcx_unit_label: unit MCX quotes in, for commodities only (e.g. "per barrel")
DASHBOARD_INSTRUMENTS = {
    "1": ("NIFTY 50", "^NSEI", "index", None),
    "2": ("NIFTY BANK", "^NSEBANK", "index", None),
    "3": ("NIFTY FIN SERVICE", "^CNXFIN", "index", None),
    "4": ("CRUDE OIL", "CL=F", "commodity", "per barrel"),
    "5": ("NATURAL GAS", "NG=F", "commodity", "per mmBtu"),
}

# MCX lot sizes, used only to show the standard contract size alongside the
# MCX-equivalent price - NOT live MCX exchange data (see nse_api removal
# note in README: MCX has no free public API, so this is a transparent
# USD-price x USD/INR forex-rate conversion, clearly labeled as such).
MCX_LOT_SIZE = {
    "CL=F": 100,     # MCX Crude Oil: 100 barrels/lot
    "NG=F": 1250,    # MCX Natural Gas: 1250 mmBtu/lot
}

USDINR_TICKER = "USDINR=X"


