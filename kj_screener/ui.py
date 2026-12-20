# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Small UI helpers: colored printing, tables, input prompts."""
try:
    from colorama import Fore, Style
except Exception:  # pragma: no cover
    class _Dummy:
        def __getattr__(self, name):
            return ""
    Fore = Style = _Dummy()

try:
    from tabulate import tabulate
except Exception:  # pragma: no cover
    tabulate = None


def info(msg):
    print(f"{Fore.GREEN}[+] {msg}{Style.RESET_ALL}")


def warn(msg):
    print(f"{Fore.YELLOW}[!] {msg}{Style.RESET_ALL}")


def error(msg):
    print(f"{Fore.RED}[x] {msg}{Style.RESET_ALL}")


def header(msg):
    print(f"{Fore.RED}[+] {msg}{Style.RESET_ALL}")


def prompt(msg, default=None):
    suffix = f" (default is {default})" if default is not None else ""
    try:
        val = input(f"{Fore.YELLOW}[+] {msg}{suffix} > {Style.RESET_ALL}").strip()
    except EOFError:
        val = ""
    return val if val else default


def select_option(msg="Select option"):
    try:
        return input(f"{Fore.RED}[+] {msg}: {Style.RESET_ALL}").strip()
    except EOFError:
        return ""


def _colorize_cell(col, val):
    if col in ("%Chng", "MACD_Hist", "Consol%") or col.endswith("-Pd"):
        try:
            v = float(str(val).replace("%", "").split(" ")[0])
            color = Fore.GREEN if v >= 0 else Fore.RED
            return f"{color}{val}{Style.RESET_ALL}"
        except (ValueError, TypeError):
            return val
    if col == "MA-Signal":
        if "Bull" in str(val):
            return f"{Fore.GREEN}{val}{Style.RESET_ALL}"
        if "Bear" in str(val):
            return f"{Fore.RED}{val}{Style.RESET_ALL}"
    if col == "Trend":
        if "Up" in str(val):
            return f"{Fore.GREEN}{val}{Style.RESET_ALL}"
        if "Down" in str(val):
            return f"{Fore.RED}{val}{Style.RESET_ALL}"
    return val


def print_table(rows, columns, colorize=True):
    if not rows:
        warn("No matching stocks found for this scan.")
        return
    table = []
    for r in rows:
        row = []
        for c in columns:
            val = r.get(c, "")
            row.append(_colorize_cell(c, val) if colorize else val)
        table.append(row)
    if tabulate:
        print(tabulate(table, headers=columns, tablefmt="grid"))
    else:
        print(" | ".join(columns))
        for row in table:
            print(" | ".join(str(x) for x in row))
    print(f"{Fore.GREEN}[+] Total matches: {len(rows)}{Style.RESET_ALL}")


def _hline(width=78, ch="-"):
    print(Fore.GREEN + ch * width + Style.RESET_ALL)


def print_dashboard_header(name, ltp, pct_chng):
    _hline()
    chng_color = Fore.GREEN if pct_chng >= 0 else Fore.RED
    print(f"{Fore.CYAN}{name}{Style.RESET_ALL}   LTP: {ltp}   Chng: {chng_color}{pct_chng:+.2f}%{Style.RESET_ALL}")
    _hline()


def print_section(title):
    print(f"{Fore.YELLOW}-- {title} {'-' * max(1, 74 - len(title))}{Style.RESET_ALL}")


def print_kv_row(pairs):
    """pairs: list of (label, value) tuples printed on one line."""
    parts = [f"{k}: {v}" for k, v in pairs]
    print("  " + "   ".join(parts))


def print_pivot_table(title, levels):
    print_section(title)
    order = [k for k in ["R4", "R3", "R2", "R1", "PP", "S1", "S2", "S3", "S4"] if k in levels]
    line = "  " + "   ".join(f"{k}:{levels[k]}" for k in order)
    print(line)


def print_recommendation(rec, score, reasons):
    print_section("RECOMMENDATION")
    color = Fore.GREEN if rec == "BUY" else (Fore.RED if rec == "SELL" else Fore.YELLOW)
    print(f"  {color}{rec}{Style.RESET_ALL}  (rules-based score: {score:+d})")
    for r in reasons:
        print(f"    - {r}")


def print_option_chain(parsed):
    print_section(f"OPTION CHAIN (Expiry: {parsed.get('expiry', '?')})")
    rows = parsed.get("rows", [])
    if not rows:
        warn("No option chain rows available.")
        return
    table = []
    for r in rows:
        marker = "*" if r.get("ATM") else " "
        table.append([
            f"{marker}{r['Strike']}",
            r.get("CE_LTP"), r.get("CE_OI"), r.get("CE_ChgOI"), r.get("CE_IV"),
            r.get("PE_LTP"), r.get("PE_OI"), r.get("PE_ChgOI"), r.get("PE_IV"),
        ])
    headers = ["Strike", "CE LTP", "CE OI", "CE ChgOI", "CE IV", "PE LTP", "PE OI", "PE ChgOI", "PE IV"]
    if tabulate:
        print(tabulate(table, headers=headers, tablefmt="grid"))
    else:
        print(" | ".join(headers))
        for row in table:
            print(" | ".join(str(x) for x in row))
    print("  (* = ATM strike)")


def print_futures(parsed):
    print_section("FUTURES")
    if not parsed:
        warn("Futures data unavailable.")
        return
    basis = parsed.get("basis")
    basis_str = f"{basis:+.2f}" if basis is not None else "NA"
    print(
        f"  LTP: {parsed.get('ltp')}   Spot: {parsed.get('spot')}   "
        f"Basis: {basis_str}   OI: {parsed.get('oi')}   Expiry: {parsed.get('expiry')}"
    )


def progress_bar(current, total, prefix="Screening"):
    if total == 0:
        return
    width = 30
    filled = int(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    pct = current / total * 100
    end = "\n" if current == total else "\r"
    print(f"{prefix} |{bar}| {current}/{total} ({pct:.0f}%)", end=end, flush=True)
