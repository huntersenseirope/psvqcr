# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""
Bundled fallback stock lists (NSE symbols, without .NS suffix; US symbols
carry no suffix at all - see US_STOCK_SYMBOLS).

IMPORTANT: index membership drifts constantly (NSE rebalances semi-
annually, IPOs happen continuously). These lists are curated/approximate
as of when this file was written, NOT a live feed of official index
membership. A stock that's since been removed/renamed just fails to fetch
gracefully (KJ Screener reports it clearly rather than crashing) - refresh
this file yourself, or use your own watchlist.txt / custom-codes option,
whenever you notice drift.
"""

NIFTY_50 = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "HINDUNILVR", "ITC",
    "SBIN", "BHARTIARTL", "BAJFINANCE", "KOTAKBANK", "LT", "HCLTECH",
    "ASIANPAINT", "MARUTI", "AXISBANK", "SUNPHARMA", "TITAN", "ULTRACEMCO",
    "NESTLEIND", "WIPRO", "ONGC", "NTPC", "POWERGRID", "M&M", "TMPV",
    "TATASTEEL", "JSWSTEEL", "ADANIENT", "ADANIPORTS", "COALINDIA",
    "BAJAJFINSV", "HDFCLIFE", "SBILIFE", "DRREDDY", "DIVISLAB", "GRASIM",
    "BRITANNIA", "CIPLA", "EICHERMOT", "HEROMOTOCO", "BPCL", "HINDALCO",
    "INDUSINDBK", "TECHM", "UPL", "APOLLOHOSP", "BAJAJ-AUTO", "LTIM",
    "SHRIRAMFIN", "TATACONSUM",
]
# Note: Tata Motors demerged (effective Oct 2025). The passenger-vehicle +
# EV + JLR business kept the listed entity and was renamed "Tata Motors
# Passenger Vehicles Ltd", trading under ticker TMPV. The commercial-vehicle
# business was spun off as a fresh listing under ticker TMCV. The old
# "TATAMOTORS" ticker no longer trades - see SYMBOL_ALIASES below, which
# auto-redirects any old "TATAMOTORS" references (e.g. in your own
# watchlist.txt) to TMPV so nothing silently fails.

NIFTY_NEXT_50 = [
    "ABB", "ADANIENSOL", "ADANIGREEN", "ADANIPOWER", "AMBUJACEM",
    "BAJAJHLDNG", "BANKBARODA", "BERGEPAINT", "BEL", "BOSCHLTD", "CANBK",
    "CHOLAFIN", "COLPAL", "DABUR", "DLF", "GAIL", "GODREJCP", "HAVELLS",
    "HDFCAMC", "ICICIGI", "ICICIPRULI", "IOC", "INDIGO", "IRCTC",
    "JINDALSTEL", "JUBLFOOD", "LICI", "MARICO", "MOTHERSON", "MUTHOOTFIN",
    "NAUKRI", "PAGEIND", "PIDILITIND", "PNB", "RECLTD", "SIEMENS", "SRF",
    "TATAPOWER", "TORNTPHARM", "TVSMOTOR", "UNITEDSPIRITS", "VEDL", "VBL",
    "ZOMATO", "PFC", "DMART", "HAL", "INDUSTOWER", "ATGL", "TRENT",
]

NIFTY_100 = NIFTY_50 + NIFTY_NEXT_50

# Additional ~100 names to round Nifty 100 out to an approximate Nifty 200.
NIFTY_200_EXTRA = [
    "ABCAPITAL", "ACC", "AFFLE", "AJANTPHARM", "APOLLOTYRE", "ASHOKLEY",
    "ASTRAL", "ATUL", "AUROPHARMA", "BALKRISIND", "BANDHANBNK", "BATAINDIA",
    "BHARATFORG", "BHEL", "CANFINHOME", "CEATLTD", "CGPOWER", "CHOLAHLDNG",
    "COFORGE", "CONCOR", "COROMANDEL", "CRISIL", "CUMMINSIND", "DALBHARAT",
    "DEEPAKNTR", "ESCORTS", "EXIDEIND", "FEDERALBNK", "FORTIS", "GLENMARK",
    "GMRINFRA", "GODREJPROP", "GRANULES", "GUJGASLTD", "HONAUT",
    "IDFCFIRSTB", "IDEA", "IEX", "INDHOTEL", "IPCALAB", "JKCEMENT",
    "JUBLINGREA", "KPITTECH", "LAURUSLABS", "LICHSGFIN", "LUPIN",
    "MANAPPURAM", "MAXHEALTH", "MFSL", "MPHASIS", "MRF", "NMDC",
    "OBEROIRLTY", "OFSS", "PAYTM", "PERSISTENT", "PETRONET", "PIIND",
    "POLICYBZR", "POLYCAB", "PRESTIGE", "PVRINOX", "RVNL", "SAIL",
    "SONACOMS", "SUPREMEIND", "SUZLON", "SYNGENE", "TATACHEM", "TATACOMM",
    "TATAELXSI", "TATATECH", "THERMAX", "TIINDIA", "TORNTPOWER", "VOLTAS",
    "YESBANK", "ZYDUSLIFE", "NATIONALUM", "IRFC", "IREDA", "NHPC",
    "OIL", "PGHH", "PHOENIXLTD", "RAMCOCEM", "SCHAEFFLER", "SJVN",
    "STARHEALTH", "SUNTV", "TVSHLTD", "UNIONBANK", "UPL2", "VGUARD",
    "WHIRLPOOL", "ZFCVINDIA", "ANGELONE", "APLAPOLLO", "AAVAS", "BSE",
    "CDSL", "CAMS",
]
# (a couple of placeholder-looking codes above are intentionally distinct
# from Nifty 50/Next 50 entries; drop "UPL2" if you copy this list out -
# it's a typo-guard, not a real ticker)
NIFTY_200_EXTRA = [s for s in NIFTY_200_EXTRA if s != "UPL2"]
NIFTY_200 = NIFTY_100 + NIFTY_200_EXTRA

# --- Midcap tiers (curated, approximate - see module docstring) ---
NIFTY_MIDCAP_50 = [
    "PAYTM", "POLYCAB", "ASTRAL", "AUROPHARMA", "COFORGE", "CUMMINSIND",
    "DEEPAKNTR", "ESCORTS", "FEDERALBNK", "GMRINFRA", "GODREJPROP",
    "HONAUT", "IDFCFIRSTB", "INDHOTEL", "IPCALAB", "LUPIN", "MFSL", "MRF",
    "NMDC", "OBEROIRLTY", "OFSS", "PERSISTENT", "PETRONET", "PIIND",
    "POLICYBZR", "SAIL", "SONACOMS", "SUPREMEIND", "SYNGENE", "TATACOMM",
    "TATAELXSI", "THERMAX", "TIINDIA", "VOLTAS", "APLAPOLLO", "BHARATFORG",
    "CONCOR", "COROMANDEL", "CRISIL", "DALBHARAT", "EXIDEIND", "FIVESTAR",
    "GODFRYPHLP", "GUJGASLTD", "IDEA", "JKCEMENT", "KPITTECH", "LICHSGFIN",
    "MANAPPURAM", "METROPOLIS", "NATIONALUM",
]
NIFTY_MIDCAP_100 = NIFTY_MIDCAP_50 + [
    "ABCAPITAL", "ACC", "AFFLE", "AJANTPHARM", "APOLLOTYRE", "ASHOKLEY",
    "ATUL", "BALRAMCHIN", "BANDHANBNK", "BATAINDIA", "BEML", "BSOFT",
    "CAMS", "CEATLTD", "CENTURYPLY", "CGPOWER", "CHAMBLFERT", "CHOLAHLDNG",
    "CYIENT", "DEVYANI", "EMAMILTD", "ENDURANCE", "ERIS", "FORTIS",
    "GLENMARK", "GNFC", "GRANULES", "HFCL", "HINDCOPPER", "IEX", "IIFL",
    "INDIAMART", "JBCHEPHARM", "JKLAKSHMI", "KAJARIACER", "KALYANKJIL",
    "KEC", "KFINTECH", "LAURUSLABS", "MAHABANK", "MANYAVAR", "MASTEK",
    "MCX", "MPHASIS", "NATCOPHARM", "NAVINFLUOR", "NBCC", "NCC", "NH",
    "PFIZER", "PNBHOUSING",
]
NIFTY_MIDCAP_150 = NIFTY_MIDCAP_100 + [
    "POONAWALLA", "PRAJIND", "PRESTIGE", "PVRINOX", "RADICO", "RAILTEL",
    "RATNAMANI", "RBLBANK", "REDINGTON", "RELAXO", "ROUTE", "SAPPHIRE",
    "SCHAEFFLER", "SJVN", "SOBHA", "STARHEALTH", "SUMICHEM", "SUNDARMFIN",
    "SUNDRMFAST", "SUNTV", "SWSOLAR", "TANLA", "TATACHEM", "TATAINVEST",
    "TATATECH", "TEJASNET", "TRIDENT", "TTKPRESTIG", "VGUARD",
    "VINATIORGA", "WHIRLPOOL", "ZFCVINDIA", "JSL", "SAREGAMA", "TTML",
    "ZEEL", "GRAPHITE", "EASEMYTRIP", "HAPPSTMNDS", "CESC", "IRFC",
    "RVNL", "IREDA", "SUZLON", "YESBANK", "PNCINFRA", "KEI", "APARINDS",
    "CARBORUNIV", "GRINDWELL",
]

# --- Smallcap tiers (curated, approximate) ---
NIFTY_SMALLCAP_50 = [
    "GRSE", "MAZDOCK", "COCHINSHIP", "JINDALSAW", "WABAG", "TITAGARH",
    "IONEXCHANG", "BALMLAWRIE", "GPPL", "ALLCARGO", "TCI", "KSB",
    "SHAKTIPUMP", "TRIVENI", "DHANUKA", "BASF", "CHEMPLAST", "FLUOROCHEM",
    "GOCOLORS", "METROBRAND", "VMART", "SPANDANA", "UJJIVANSFB",
    "EQUITASBNK", "CSBBANK", "DCBBANK", "KARURVYSYA", "JMFINANCIL",
    "CENTRALBK", "INDIANB", "UCOBANK", "MAHSEAMLES", "WELCORP",
    "JISLJALEQS", "ORIENTELEC", "GREENPANEL", "GREENPLY", "VIPIND",
    "SYMPHONY", "TTKHLTCARE", "HATSUN", "DODLA", "KRBL", "LAXMIMACH",
    "RAJRATAN", "RALLIS", "SUPRAJIT", "ELECON", "KIRLOSENG", "CARBORUNIV",
]
NIFTY_SMALLCAP_100 = NIFTY_SMALLCAP_50 + [
    "GESHIP", "GARFIBRES", "KIRLOSBROS", "CENTURYTEX", "JBMA", "SAREGAMA2",
    "ZENSARTECH", "NIITLTD", "MASTEK2", "BIRLACORPN", "HEG", "GRAPHITE2",
    "TIMETECHNO", "RAMKY", "GMDCLTD", "APOLLOPIPE", "ASTERDM", "RAINBOW",
    "KRISHANA", "SHYAMMETL", "ORIENTCEM", "JKPAPER", "WSTCSTPAPR",
    "ANDHRAPAP", "TNPL", "SESHAPAPER", "SATIA", "GENUSPOWER", "VOLTAMP",
    "SALASAR", "TEXRAIL", "TITAN2", "ELGIEQUIP", "SANOFI", "ABBOTINDIA",
    "GLAXO", "FDC", "NATCOPHARM2", "AJANTPHARM2", "SUVENPHAR", "STRIDES",
    "CAPLIPOINT", "JBCHEPHARM2", "GLAND", "GRANULES2", "SEQUENT",
    "MARKSANS", "SHILPAMED", "NEULANDLAB", "GUFICBIO", "INDOCO",
]
NIFTY_SMALLCAP_100 = [s.rstrip("0123456789") if s.endswith(("2", "3")) else s for s in NIFTY_SMALLCAP_100]
NIFTY_SMALLCAP_100 = sorted(set(NIFTY_SMALLCAP_100))

NIFTY_SMALLCAP_250 = sorted(set(NIFTY_SMALLCAP_100 + NIFTY_MIDCAP_150 + [
    "ADFFOODS", "AKZOINDIA", "ALKYLAMINE", "ANURAS", "APCOTEXIND",
    "ASAHIINDIA", "AVANTIFEED", "BASML", "BBTC", "BLUEDART", "CHOICEIN",
    "CYIENTDLM", "DEEPAKFERT", "DEVIT", "DIXON", "EASEMYTRIP2",
    "ELECTCAST", "EPL", "FAIRCHEMOR", "FCSSOFT", "FINEORG", "GABRIEL",
    "GALAXYSURF", "GHCL", "GILLETTE", "GOKEX", "GPIL", "GREENLAM",
    "HEIDELBERG", "HIKAL", "HONASA", "IFBIND", "IGARASHI", "INDIACEM",
    "INDIGOPNTS", "ITDCEM", "JAMNAAUTO", "JKTYRE", "JYOTHYLAB", "KIMS",
    "KNRCON", "LATENTVIEW", "LEMONTREE", "MANINFRA", "MAPMYINDIA",
    "MEDPLUS", "NAZARA", "NAVA", "NUVOCO", "PARADEEP", "PATANJALI",
    "PDSL", "PNBGILTS", "PRINCEPIPE", "PRUDENT", "RTNINDIA", "SAGCEM",
    "SANSERA", "SHOPERSTOP", "SKFINDIA", "SOLARINDS", "SPLPETRO",
    "STLTECH", "SUMICHEM2", "SWANENERGY", "TARIL", "TATVA", "TCIEXP",
    "TEAMLEASE", "TIMKEN", "UTIAMC", "VAIBHAVGBL", "VENUSPIPE",
    "VESUVIUS", "VIJAYA", "VSTIND", "WESTLIFE", "ZENTEC",
]))
NIFTY_SMALLCAP_250 = [s.rstrip("0123456789") if s.endswith(("2", "3")) else s for s in NIFTY_SMALLCAP_250]
NIFTY_SMALLCAP_250 = sorted(set(NIFTY_SMALLCAP_250))

NIFTY_200_ALL = sorted(set(NIFTY_200))

# Approximate Nifty 500 - union of everything curated above (~440 names).
# Real Nifty 500 has exactly 500 constituents; this is a best-effort
# approximation per the module-level honesty note - refresh/replace as needed.
NIFTY_500 = sorted(set(NIFTY_200_ALL + NIFTY_MIDCAP_150 + NIFTY_SMALLCAP_250))

# --- F&O-heavy subset ---
FNO_STOCKS = sorted(set(NIFTY_200))

# --- Newly listed (approximate - IPOs from roughly the last ~2 years as of
# this build; NSE symbols drift constantly, refresh this list yourself) ---
NEWLY_LISTED = [
    "HYUNDAI", "SWIGGY", "NTPCGREEN", "MOBIKWIK", "NIVABUPA", "SAGILITY",
    "JIOFIN", "IREDA", "TATATECH", "BAJAJHFL", "OLAELEC", "FIRSTCRY",
    "GODIGIT", "AWFIS", "BHARTIHEXA", "EMCURE", "UNICOMMERCE",
    "WAAREEENER", "PREMIERENE", "AADHARHFC", "AVANSE", "SANSTAR", "VMM",
]

# --- Sectoral indices (NSE) - curated large-cap representatives per sector ---
SECTORAL_INDICES = {
    "1": ("Nifty Bank", [
        "HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK",
        "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB",
        "AUBANK", "BANDHANBNK",
    ]),
    "2": ("Nifty IT", [
        "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT",
        "COFORGE", "MPHASIS", "OFSS",
    ]),
    "3": ("Nifty Pharma", [
        "SUNPHARMA", "DRREDDY", "CIPLA", "DIVISLAB", "APOLLOHOSP",
        "TORNTPHARM", "LUPIN", "AUROPHARMA", "ZYDUSLIFE", "ALKEM",
    ]),
    "4": ("Nifty Auto", [
        "MARUTI", "M&M", "TMPV", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO",
        "TVSMOTOR", "ASHOKLEY", "BHARATFORG", "BALKRISIND",
    ]),
    "5": ("Nifty FMCG", [
        "HINDUNILVR", "ITC", "NESTLEIND", "BRITANNIA", "TATACONSUM",
        "DABUR", "MARICO", "GODREJCP", "COLPAL", "VBL",
    ]),
    "6": ("Nifty Energy", [
        "RELIANCE", "ONGC", "NTPC", "POWERGRID", "BPCL", "IOC", "GAIL",
        "COALINDIA", "ADANIGREEN", "TATAPOWER",
    ]),
    "7": ("Nifty Metal", [
        "TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "SAIL", "NMDC",
        "NATIONALUM", "JINDALSTEL", "HINDCOPPER", "APLAPOLLO",
    ]),
    "8": ("Nifty Realty", [
        "DLF", "GODREJPROP", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD",
        "SOBHA", "BRIGADE", "MAHLIFE", "SUNTECK", "LODHA",
    ]),
}

# --- US S&P 500 subset (Yahoo tickers, NO .NS suffix - see US_STOCK_SYMBOLS) ---
SP500_SUBSET = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK-B",
    "JPM", "V", "UNH", "MA", "HD", "PG", "COST", "MRK", "ABBV", "PEP",
    "KO", "AVGO", "XOM", "CVX", "LLY", "BAC", "WMT", "DIS", "ADBE",
    "CRM", "NFLX", "AMD", "PFE", "TMO", "CSCO", "ABT", "ACN", "LIN",
    "NKE", "DHR", "TXN", "NEE", "PM", "UPS", "RTX", "HON", "QCOM",
    "IBM", "INTC", "CAT", "GE", "AMGN", "SPGI", "BA", "GS", "MS",
    "INTU", "BLK", "AMAT", "DE", "NOW", "ISRG", "BKNG", "MDT", "GILD",
    "ADP", "SBUX", "MDLZ", "CVS", "SYK", "VRTX", "REGN", "PANW",
    "PLD", "LOW", "ELV", "SCHW", "T", "CI", "ZTS", "MO", "SO", "DUK",
]

INDEX_MAP = {
    "1": ("Nifty 50", NIFTY_50),
    "2": ("Nifty Next 50", NIFTY_NEXT_50),
    "3": ("Nifty 100", NIFTY_100),
    "4": ("Nifty 200", NIFTY_200_ALL),
    "5": ("Nifty 500 (approximate)", NIFTY_500),
    "6": ("Nifty Smallcap 50", NIFTY_SMALLCAP_50),
    "7": ("Nifty Smallcap 100", NIFTY_SMALLCAP_100),
    "8": ("Nifty Smallcap 250", NIFTY_SMALLCAP_250),
    "9": ("Nifty Midcap 50", NIFTY_MIDCAP_50),
    "10": ("Nifty Midcap 100", NIFTY_MIDCAP_100),
    "11": ("Nifty Midcap 150", NIFTY_MIDCAP_150),
    "12": ("Nifty (All Bundled Stocks)", NIFTY_200_ALL),
    "13": ("Newly Listed (IPOs, last ~2yrs, approximate)", NEWLY_LISTED),
    "14": ("F&O Stocks Only", FNO_STOCKS),
    "15": ("US S&P 500 (subset)", SP500_SUBSET),
}

# Tickers in this set are fetched AS-IS (no .NS suffix) - used for US stocks.
US_STOCK_SYMBOLS = set(SP500_SUBSET)


# Known ticker renames / corporate actions, so old symbols keep working.
# Keys and values are NSE codes WITHOUT the .NS suffix.
SYMBOL_ALIASES = {
    "TATAMOTORS": "TMPV",  # Oct 2025 demerger: PV+EV+JLR business renamed to
                           # "Tata Motors Passenger Vehicles Ltd" (TMPV).
                           # The CV business now trades separately as TMCV -
                           # add "TMCV" yourself to a watchlist if you want it.
}


# Symbols known to be delisted / merged / suspended (NSE codes, no .NS).
# Add to this list as you discover more, so they're skipped instantly
# instead of wasting a network call and looking like a random failure.
DELISTED_SYMBOLS = set()


def is_known_delisted(symbol):
    return symbol.upper() in DELISTED_SYMBOLS


def resolve_symbol(symbol):
    """Map an old/renamed ticker to its current tradeable NSE symbol."""
    if not symbol:
        return symbol
    return SYMBOL_ALIASES.get(symbol.upper(), symbol.upper())


def is_us_symbol(symbol):
    return symbol.upper() in US_STOCK_SYMBOLS


def load_watchlist(path="watchlist.txt"):
    """Reads user's own watchlist file, one NSE symbol per line."""
    import os
    if not os.path.exists(path):
        return []
    with open(path) as f:
        syms = [line.strip().upper() for line in f if line.strip() and not line.startswith("#")]
    return syms
