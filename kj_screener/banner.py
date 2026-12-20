# free signals: https://194-242-56-10.sslip.io/m/gh
"""
Startup banner for KJ Screener.

Renders "KJ SCREENER" as large block letters where each letter's own
character fills its own shape - the same visual style as the original
PKScreener terminal banner, just rebuilt from scratch under the new name
(no copied assets/code, just an equivalent look).
"""
try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
except Exception:  # pragma: no cover
    class _Dummy:
        def __getattr__(self, name):
            return ""
    Fore = Style = _Dummy()

APP_NAME = "KJ Screener"
AUTHOR = "Khushal Jain"

# 5x7 dot-matrix style bitmaps for the letters we need in "KJ SCREENER".
_FONT = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10101", "10011", "10011", "10001"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}


def _render_block_text(text):
    """Render text as block letters, each filled with copies of itself."""
    text = text.upper()
    rows = ["" for _ in range(7)]
    for ch in text:
        bitmap = _FONT.get(ch, _FONT[" "])
        for r in range(7):
            for cell in bitmap[r]:
                rows[r] += (ch * 2) if cell == "1" else "  "
            rows[r] += "  "
    return "\n".join(rows)


def print_banner():
    try:
        art = _render_block_text("KJ SCREENER")
    except Exception:
        art = f"=== {APP_NAME} ==="

    print(Fore.GREEN + art + Style.RESET_ALL)
    print()
    print(
        Fore.GREEN
        + f"Created by {AUTHOR}  |  NSE terminal stock screener/scanner\n"
        "For learning / educational purposes ONLY. Not investment advice.\n"
        "No screener can guarantee accuracy - technical scans are "
        "probabilistic tools, not predictions."
        + Style.RESET_ALL
    )
    print()
