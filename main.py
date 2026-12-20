#!/usr/bin/env python3
# free signals: https://194-242-56-10.sslip.io/m/gh
"""
KJ Screener - a terminal-based NSE stock screener/scanner.
Author: Khushal Jain

Run:
    python main.py            # live mode (needs internet + yfinance)
    python main.py --demo     # offline demo mode with synthetic data

For learning / educational purposes only. This is NOT investment advice,
and past-performance backtests here do not guarantee future results.
"""
import argparse
import csv
import os
import random
import sys
import time

from kj_screener import (
    banner, config as cfgmod, stocklists, data, scanner as scn, backtest as bt,
    ui, alerts, instruments, pivots, advisory, indicators as ind,
    ai_predictor as ai,
)

RESULTS_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "last_scan_results.csv")


def get_index_stocks(choice, cfg):
    if choice == "W":
        syms = stocklists.load_watchlist()
        if not syms:
            ui.warn("watchlist.txt not found or empty. Add NSE symbols (one per line) and retry.")
        return "My Watchlist", syms
    if choice == "0":
        raw = ui.prompt("Enter comma-separated NSE stock codes (e.g. TCS,INFY,RELIANCE)")
        syms = [s.strip().upper() for s in (raw or "").split(",") if s.strip()]
        return "Custom Stocks", syms
    if choice in stocklists.INDEX_MAP:
        name, syms = stocklists.INDEX_MAP[choice]
        return name, syms
    return None, []


def save_results_csv(rows, columns):
    if not rows:
        return
    try:
        with open(RESULTS_CSV, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            for r in rows:
                writer.writerow({c: r.get(c, "") for c in columns})
        ui.info(f"Results saved to {RESULTS_CSV}")
    except Exception as e:
        ui.error(f"Could not save results: {e}")


def load_last_results():
    if not os.path.exists(RESULTS_CSV):
        return None, None
    try:
        with open(RESULTS_CSV, newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            columns = reader.fieldnames or []
        return rows, columns
    except Exception:
        return None, None


def do_fetch(symbols, demo):
    ui.info(f"Getting stock data for {len(symbols)} stocks...")
    if not demo and data.yf is None:
        ui.warn("yfinance not installed - falling back to demo/synthetic data.")
        demo = True

    def cb(i, total):
        ui.progress_bar(i, total, prefix="Downloading")

    stock_data, failures = data.fetch_bulk(symbols, demo=demo, progress_cb=cb)
    ui.info(f"Fetched usable data for {len(stock_data)}/{len(symbols)} stocks.")

    if failures:
        delisted = [s for s, r in failures.items() if "delisted" in r or "skipped" in r]
        other = [s for s in failures if s not in delisted]
        if delisted:
            shown = ", ".join(delisted[:15])
            more = f" (+{len(delisted) - 15} more)" if len(delisted) > 15 else ""
            ui.warn(f"Delisted/renamed/known-bad - skipped: {shown}{more}")
        if other:
            shown = ", ".join(other[:15])
            more = f" (+{len(other) - 15} more)" if len(other) > 15 else ""
            ui.warn(f"No data after retries (network/temporary or new issue): {shown}{more}")
            ui.warn(
                "If a symbol keeps failing, check kj_screener/stocklists.py "
                "SYMBOL_ALIASES/DELISTED_SYMBOLS, or it may just be a renamed/"
                "delisted ticker not yet added there."
            )
    return stock_data


def run_scan_flow(cfg, demo):
    ui.header("You chose: Scanners")
    print()
    print("    W > Screen stocks from my own Watchlist")
    print("    N > Nifty Prediction using AI (Gap-Up/Gap-Down/BTST/STBT)")
    print("    E > Live Index Scan : 5 EMA for Intraday")
    print()
    print("    0 > Screen stocks by the stock names (NSE Stock Code)")
    print("    1 > Nifty 50              2 > Nifty Next 50        3 > Nifty 100")
    print("    4 > Nifty 200             5 > Nifty 500            6 > Nifty Smallcap 50")
    print("    7 > Nifty Smallcap 100    8 > Nifty Smallcap 250   9 > Nifty Midcap 50")
    print("   10 > Nifty Midcap 100     11 > Nifty Midcap 150")
    print("   13 > Newly Listed (IPOs in last 2 Year)")
    print("   14 > F&O Stocks Only")
    print("   Enter > All Stocks (default)")
    print()
    print("    M > Back to the Top/Main menu")
    idx_choice = ui.select_option("Select an Index for Screening")
    if idx_choice.strip() == "":
        idx_choice = "12"  # blank Enter = All Stocks, matching the screenshot's "Enter > All Stocks (default)"
    elif idx_choice.upper() == "M":
        return

    upper_choice = idx_choice.upper()
    if upper_choice == "N":
        ai_prediction_flow(cfg, demo)
        return
    if upper_choice == "E":
        five_ema_intraday_scan_flow(cfg, demo)
        return

    idx_name, symbols = get_index_stocks(upper_choice, cfg)

    if not symbols:
        ui.error("No stocks found for that selection.")
        return

    if cfg.get("shuffle"):
        random.shuffle(symbols)

    ui.header(f"You chose: Scanners > {idx_name}")
    print()
    for key, (label, _) in scn.CRITERIA_MENU.items():
        print(f"   {key:>3} > {label}")
    print()
    print("   42 > Show Last Screened Results")
    print("    M > Back to the Top/Main menu")
    crit_choice = ui.select_option("Select a Criterion for Stock Screening")

    if crit_choice in ("M", "m", ""):
        return

    if crit_choice == "42":
        rows, columns = load_last_results()
        if rows:
            ui.print_table(rows, columns or scn.DISPLAY_COLUMNS)
        else:
            ui.warn("No previous scan results found yet.")
        return

    if crit_choice not in scn.CRITERIA_MENU:
        ui.error("Invalid option.")
        return

    label, criterion_func = scn.CRITERIA_MENU[crit_choice]

    if crit_choice == "6":  # Reversal Signals -> sub menu
        print()
        for key, (sub_label, _) in scn.REVERSAL_MENU.items():
            print(f"    {key} > {sub_label}")
        print()
        print("    0 > Cancel")
        sub_choice = ui.select_option("Select Option")
        if sub_choice == "0" or sub_choice not in scn.REVERSAL_MENU:
            return
        label, criterion_func = scn.REVERSAL_MENU[sub_choice]

    if crit_choice == "5":  # RSI screening needs bounds
        cfg["rsi_min"] = int(ui.prompt("Enter minimum RSI", cfg.get("rsi_min", 0)))
        cfg["rsi_max"] = int(ui.prompt("Enter maximum RSI", cfg.get("rsi_max", 100)))

    stock_data = do_fetch(symbols, demo)
    if not stock_data:
        ui.error("No data available to screen (check internet connection or try --demo mode).")
        return

    ui.info(f"Starting Stock Screening for: {label}")

    def cb(i, total):
        ui.progress_bar(i, total, prefix="Screening")

    matches = scn.run_screen(stock_data, criterion_func, cfg, progress_cb=cb)
    ui.header(f"Scan results for Scanners > {idx_name} > {label}:")
    ui.print_table(matches, scn.DISPLAY_COLUMNS)
    save_results_csv(matches, scn.DISPLAY_COLUMNS)
    offer_whatsapp_alert(f"{idx_name} > {label}", matches, cfg)


def offer_whatsapp_alert(scan_label, matches, cfg, columns=("Stock", "LTP", "%Chng", "MA-Signal")):
    if not matches:
        return
    send = ui.prompt("Send this result as a WhatsApp alert? (Y/N)", "N")
    if str(send).upper().startswith("Y"):
        if not cfg.get("whatsapp_enabled"):
            ui.warn("WhatsApp isn't set up yet - configure it via 'A > Alerts Setup' from the main menu.")
            return
        msg = alerts.format_scan_alert(scan_label, matches, columns=columns)
        ok, info_msg = alerts.send_alert(msg, cfg)
        (ui.info if ok else ui.error)(info_msg)


def run_backtest_flow(cfg, demo):
    ui.header("You chose: Backtests")
    print()
    print("    1 > Nifty 50            2 > Nifty Next 50       3 > Nifty 100")
    print("    M > Back to the Top/Main menu")
    idx_choice = ui.select_option("Select an Index for Backtest")
    if idx_choice in ("M", "m", ""):
        return
    idx_name, symbols = get_index_stocks(idx_choice, cfg)
    if not symbols:
        ui.error("No stocks found for that selection.")
        return

    print()
    for key, (lbl, _) in scn.CRITERIA_MENU.items():
        if key == "6":
            continue
        print(f"   {key:>3} > {lbl}")
    print()
    for key, (lbl, _) in scn.REVERSAL_MENU.items():
        print(f"   R{key} > (Reversal) {lbl}")
    crit_choice = ui.select_option("Select a Criterion to Backtest")

    if crit_choice.startswith("R") and crit_choice[1:] in scn.REVERSAL_MENU:
        label, criterion_func = scn.REVERSAL_MENU[crit_choice[1:]]
    elif crit_choice in scn.CRITERIA_MENU and crit_choice != "6":
        label, criterion_func = scn.CRITERIA_MENU[crit_choice]
        if crit_choice == "5":
            cfg["rsi_min"] = int(ui.prompt("Enter minimum RSI", cfg.get("rsi_min", 0)))
            cfg["rsi_max"] = int(ui.prompt("Enter maximum RSI", cfg.get("rsi_max", 100)))
    else:
        ui.error("Invalid option.")
        return

    stock_data = do_fetch(symbols, demo)
    if not stock_data:
        ui.error("No data available to backtest.")
        return

    ui.info(f"Running historical backtest for: {label} (this scans each stock's full history)")

    def cb(i, total):
        ui.progress_bar(i, total, prefix="Backtesting")

    matches = bt.run_backtest(stock_data, criterion_func, cfg, step=3, progress_cb=cb)
    if not matches:
        ui.warn("No historical matches found for this criterion in the fetched window.")
        return

    columns = ["Stock", "Date"] + [f"{p}-Pd" for p in bt.FORWARD_PERIODS]
    ui.header(
        "For chosen scan, summary of correctness from past: "
        "[e.g. 55% of (100) under 1-Pd means out of 100 matches, 55% gained the next day]"
    )
    summary = bt.summarize(matches)
    ui.print_table([summary] + matches[:60], columns)

    g = bt.growth_of_10k(matches, period=30)
    if g:
        print()
        ui.info(f"Growth of 10k (30-Pd, {g['num_matches']} matches, avg return {g['avg_return_pct']}%):")
        ui.info(f"  Start: Rs {g['start_value']}  ->  End: Rs {g['end_value']}  (Rs {g['growth']:+})")

    offer_whatsapp_alert(f"[Backtest] {idx_name} > {label}", matches[:10], cfg)


def alerts_setup_flow(cfg):
    ui.header("KJ Screener - WhatsApp Alerts Setup")
    print()
    print("    1 > Twilio WhatsApp API (recommended - works headless)")
    print("    2 > pywhatkit (uses WhatsApp Web in your own browser)")
    print("    0 > Disable WhatsApp alerts")
    choice = ui.select_option("Choose alert method")

    if choice == "0":
        cfg["whatsapp_enabled"] = False
        cfgmod.save_config(cfg)
        ui.info("WhatsApp alerts disabled.")
        return

    if choice == "1":
        print()
        print("    Need a free Twilio account + WhatsApp Sandbox:")
        print("    1. Sign up at https://www.twilio.com/try-twilio")
        print("    2. Console > Messaging > Try it out > Send a WhatsApp message")
        print("    3. Join the sandbox by messaging the given code from YOUR WhatsApp")
        print("    4. Copy your Account SID + Auth Token from the Twilio Console home")
        print()
        cfg["whatsapp_method"] = "twilio"
        cfg["twilio_account_sid"] = ui.prompt("Twilio Account SID", cfg.get("twilio_account_sid", ""))
        cfg["twilio_auth_token"] = ui.prompt("Twilio Auth Token", cfg.get("twilio_auth_token", ""))
        cfg["twilio_whatsapp_from"] = ui.prompt(
            "Twilio WhatsApp 'from' number", cfg.get("twilio_whatsapp_from", "whatsapp:+14155238886")
        )
        cfg["whatsapp_to"] = ui.prompt(
            "Your WhatsApp number to receive alerts (e.g. whatsapp:+91XXXXXXXXXX)",
            cfg.get("whatsapp_to", ""),
        )
        cfg["whatsapp_enabled"] = True
    elif choice == "2":
        print()
        print("    pywhatkit needs a desktop browser already logged into web.whatsapp.com")
        print("    It will briefly open/steal focus in your browser to send each message.")
        print()
        cfg["whatsapp_method"] = "pywhatkit"
        cfg["pywhatkit_phone"] = ui.prompt(
            "Your WhatsApp number with country code (e.g. +91XXXXXXXXXX)",
            cfg.get("pywhatkit_phone", ""),
        )
        cfg["whatsapp_enabled"] = True
    else:
        ui.error("Invalid option.")
        return

    cfgmod.save_config(cfg)
    ui.info("WhatsApp alert settings saved.")
    test = ui.prompt("Send a test message now? (Y/N)", "Y")
    if str(test).upper().startswith("Y"):
        ok, msg = alerts.send_alert(
            "KJ Screener test alert - if you see this, WhatsApp alerts are working! (Test only, not a trade signal.)",
            cfg,
        )
        (ui.info if ok else ui.error)(msg)


def notify_mode_flow(cfg, demo):
    ui.header("Notify Mode: auto-scan on a timer + WhatsApp alert on NEW matches only")
    print()
    print("    1 > Nifty 50            2 > Nifty Next 50       3 > Nifty 100")
    print("    M > Back to the Top/Main menu")
    idx_choice = ui.select_option("Select an Index to watch")
    if idx_choice in ("M", "m", ""):
        return
    idx_name, symbols = get_index_stocks(idx_choice, cfg)
    if not symbols:
        ui.error("No stocks found for that selection.")
        return

    print()
    for key, (lbl, _) in scn.CRITERIA_MENU.items():
        if key == "6":
            continue
        print(f"   {key:>3} > {lbl}")
    crit_choice = ui.select_option("Select a Criterion to watch for")
    if crit_choice not in scn.CRITERIA_MENU or crit_choice == "6":
        ui.error("Invalid option (Reversal Signals sub-menu isn't supported in Notify Mode yet).")
        return
    label, criterion_func = scn.CRITERIA_MENU[crit_choice]

    if not cfg.get("whatsapp_enabled"):
        ui.warn("WhatsApp alerts aren't set up yet. Go to 'A > Alerts Setup' first, then come back here.")
        return

    interval = int(ui.prompt("Scan interval in minutes", cfg.get("notify_interval_minutes", 15)))
    ui.info(f"Watching '{label}' on {idx_name} every {interval} min. Press Ctrl+C to stop.")

    seen_stocks = set()
    round_num = 0
    try:
        while True:
            round_num += 1
            ui.info(f"--- Round {round_num} ---")
            stock_data = do_fetch(symbols, demo)
            matches = scn.run_screen(stock_data, criterion_func, cfg)
            new_matches = [m for m in matches if m["Stock"] not in seen_stocks]
            seen_stocks.update(m["Stock"] for m in matches)

            if new_matches:
                ui.info(f"{len(new_matches)} NEW match(es) found! Sending WhatsApp alert...")
                ui.print_table(new_matches, scn.DISPLAY_COLUMNS)
                msg = alerts.format_scan_alert(f"{idx_name} > {label} (NEW)", new_matches)
                ok, info_msg = alerts.send_alert(msg, cfg)
                (ui.info if ok else ui.error)(info_msg)
            else:
                ui.info("No new matches this round (already-seen stocks aren't re-alerted).")

            ui.info(f"Sleeping {interval} min... (Ctrl+C to stop Notify Mode)")
            time.sleep(interval * 60)
    except KeyboardInterrupt:
        ui.info("\nNotify Mode stopped.")


def instrument_scan_flow(cfg, demo):
    ui.header("Index & Commodity Scanner (live technical bias)")
    print()
    for key, (name, ticker, kind) in instruments.INSTRUMENTS.items():
        print(f"    {key} > {name}")
    print()
    print("    M > Back to the Top/Main menu")
    choice = ui.select_option("Select an instrument")
    if choice in ("M", "m", ""):
        return
    if choice not in instruments.INSTRUMENTS:
        ui.error("Invalid option.")
        return

    name, ticker, kind = instruments.INSTRUMENTS[choice]
    ui.info(f"Fetching live data for {name} ({ticker})...")
    stock_data = do_fetch([ticker], demo)
    df = stock_data.get(ticker)
    if df is None:
        ui.error(f"Could not fetch live data for {name} right now. Try again shortly.")
        return

    snap = scn.compute_snapshot(ticker, df, cfg)
    if snap is None:
        ui.error("Not enough historical data yet to compute indicators.")
        return

    bias, score = scn.compute_bias(snap)
    bias_color = ui.Fore.GREEN if bias == "Bullish" else (ui.Fore.RED if bias == "Bearish" else ui.Fore.YELLOW)

    ui.header(f"{name} - LTP {snap['LTP']}  ({snap['%Chng']:+}%)")
    print(
        f"    RSI: {snap['RSI']}   MACD Hist: {snap['MACD_Hist']}   "
        f"Trend: {snap['Trend']}   MA-Signal: {snap['MA-Signal']}   "
        f"Aroon Up/Down: {snap['AroonUp']}/{snap['AroonDown']}"
    )
    print(f"    Technical Bias: {bias_color}{bias}{ui.Style.RESET_ALL}  (rules-based score: {score:+d}, range -5 to +5)")

    if kind == "index" and ticker in instruments.STRIKE_STEP:
        atm = instruments.suggest_atm_strike(snap["LTP"], ticker)
        opt_hint = {"Bullish": "CE (Call)", "Bearish": "PE (Put)", "Neutral": "ATM straddle / stay out"}[bias]
        print(f"    Nearest ATM strike (reference only): {atm}  ->  bias points toward {opt_hint}")
        ui.warn(
            "This strike number is just spot-price rounded to the standard strike "
            "interval - NOT a live option premium, IV, OI, or Greeks (Yahoo Finance "
            "doesn't provide NSE option-chain data). Check your broker terminal for "
            "actual premiums before placing any trade."
        )

    ui.warn(
        "Technical Bias above is a transparent rules-based heuristic (RSI + MACD + "
        "MA + Trend + Aroon), NOT a prediction or guaranteed buy/sell call. No "
        "screener - including this one - can guarantee trading accuracy. Use your "
        "own risk management and position sizing."
    )

    result_row = {k: v for k, v in snap.items() if not k.startswith("_")}
    result_row["Bias"] = bias
    offer_whatsapp_alert(f"{name} Technical Bias", [result_row], cfg)


def live_dashboard_flow(cfg, demo):
    ui.header("Live Dashboard: Pivots + ADX/DI + Recommendation + Analysis")
    print()
    for key, (name, yf_ticker, kind, mcx_unit) in instruments.DASHBOARD_INSTRUMENTS.items():
        print(f"    {key} > {name}")
    print("    0 > Custom F&O stock (enter NSE code)")
    print()
    print("    M > Back to the Top/Main menu")
    choice = ui.select_option("Select an instrument")
    if choice in ("M", "m", ""):
        return

    if choice == "0":
        raw = ui.prompt("Enter NSE F&O stock code (e.g. RELIANCE)")
        sym = (raw or "").strip().upper()
        if not sym:
            ui.error("No symbol entered.")
            return
        name, yf_ticker, kind, mcx_unit = sym, f"{sym}.NS", "stock", None
    elif choice in instruments.DASHBOARD_INSTRUMENTS:
        name, yf_ticker, kind, mcx_unit = instruments.DASHBOARD_INSTRUMENTS[choice]
    else:
        ui.error("Invalid option.")
        return

    print()
    print("    1 > 5 Minute   2 > 15 Minute   3 > Daily (default)")
    tf_choice = ui.select_option("Timeframe for RSI/ADX/DI")
    if tf_choice == "1":
        timeframe_label, interval, period = "5-Minute", "5m", "5d"
    elif tf_choice == "2":
        timeframe_label, interval, period = "15-Minute", "15m", "15d"
    else:
        timeframe_label, interval, period = "Daily", None, None

    ui.info(f"Fetching live daily data for {name} ({yf_ticker})...")
    stock_data = do_fetch([yf_ticker], demo)
    df = stock_data.get(yf_ticker)
    if df is None or len(df) < 30:
        ui.error(f"Could not fetch enough historical data for {name}. Try again shortly.")
        return

    snap = scn.compute_snapshot(yf_ticker, df, cfg)
    if snap is None:
        ui.error("Not enough data to compute indicators yet.")
        return

    # --- RSI/ADX/DI on the chosen timeframe (fixes the "daily vs 5-min chart
    # mismatch" you were seeing - a daily RSI/ADX will never match what your
    # broker shows on a 5-min or 15-min intraday chart, since they're
    # measuring completely different windows of price action) ---
    live_ltp = snap["LTP"]
    if interval:
        ui.info(f"Fetching {timeframe_label} intraday data for RSI/ADX/DI...")
        intraday_df, intraday_err = data.fetch_intraday_data(yf_ticker, interval=interval, period=period, demo=demo)
        if intraday_df is not None and len(intraday_df) >= 20:
            rsi_series = ind.rsi(intraday_df["Close"], 14)
            adx_series, plus_di_series, minus_di_series = ind.adx_di(intraday_df, 14)
            rsi_val = float(rsi_series.iloc[-1])
            adx = float(adx_series.iloc[-1])
            plus_di = float(plus_di_series.iloc[-1])
            minus_di = float(minus_di_series.iloc[-1])
            live_ltp = float(intraday_df["Close"].iloc[-1])
        else:
            ui.warn(f"Intraday data unavailable ({intraday_err}); falling back to Daily for RSI/ADX/DI.")
            timeframe_label = "Daily (fallback)"
            rsi_val = snap["RSI"]
            adx_series, plus_di_series, minus_di_series = ind.adx_di(df, 14)
            adx = float(adx_series.iloc[-1])
            plus_di = float(plus_di_series.iloc[-1])
            minus_di = float(minus_di_series.iloc[-1])
    else:
        rsi_val = snap["RSI"]
        adx_series, plus_di_series, minus_di_series = ind.adx_di(df, 14)
        adx = float(adx_series.iloc[-1])
        plus_di = float(plus_di_series.iloc[-1])
        minus_di = float(minus_di_series.iloc[-1])

    # --- Pivots always come from the previous COMPLETED DAY's OHLC - this is
    # the standard convention regardless of which timeframe RSI/ADX use ---
    if len(df) < 2:
        ui.error("Not enough data to compute pivot levels yet.")
        return
    prev_high = df["High"].iloc[-2]
    prev_low = df["Low"].iloc[-2]
    prev_close = df["Close"].iloc[-2]

    cam = pivots.camarilla_pivots(prev_high, prev_low, prev_close)
    fib = pivots.fibonacci_pivots(prev_high, prev_low, prev_close)
    classic = pivots.classic_pivots(prev_high, prev_low, prev_close)

    rec, score, reasons = advisory.generate_recommendation(
        ltp=live_ltp, rsi=rsi_val, adx=adx, plus_di=plus_di, minus_di=minus_di,
        camarilla=cam, fib=fib,
    )
    sr = advisory.support_resistance_summary(cam, fib, classic)
    narrative = advisory.generate_narrative(
        name=name, ltp=live_ltp, pct_chng=snap["%Chng"], rsi=rsi_val, adx=adx,
        plus_di=plus_di, minus_di=minus_di, trend=snap["Trend"], camarilla=cam, rec=rec,
    )

    # --- Render ---
    ui.print_dashboard_header(name, live_ltp, snap["%Chng"])
    ui.print_section(f"MOMENTUM & TREND ({timeframe_label} RSI/ADX/DI)")
    ui.print_kv_row([
        ("RSI(14)", round(rsi_val, 1)), ("ADX(14)", round(adx, 1)),
        ("+DI", round(plus_di, 1)), ("-DI", round(minus_di, 1)),
        ("MACD Hist", snap["MACD_Hist"]), ("Trend", snap["Trend"]), ("MA-Signal", snap["MA-Signal"]),
    ])

    # --- Commodities: MCX-equivalent (INR) alongside the global USD price ---
    if kind == "commodity":
        usdinr_data = do_fetch([instruments.USDINR_TICKER], demo)
        usdinr_df = usdinr_data.get(instruments.USDINR_TICKER)
        if usdinr_df is not None and len(usdinr_df) > 0:
            usdinr_rate = float(usdinr_df["Close"].iloc[-1])
            lot = instruments.MCX_LOT_SIZE.get(yf_ticker)
            mcx_price = live_ltp * usdinr_rate
            ui.print_section("MCX (INR) vs GLOBAL (USD)")
            ui.print_kv_row([
                ("Global USD price", f"${live_ltp:.2f} {mcx_unit}"),
                ("USD/INR rate", round(usdinr_rate, 2)),
                ("MCX-equivalent (approx)", f"Rs {mcx_price:,.2f} {mcx_unit}"),
                ("MCX lot size", f"{lot} {mcx_unit.replace('per ', '')}(s)" if lot else "N/A"),
            ])
            ui.warn(
                "MCX-equivalent = USD price x USD/INR forex rate - an approximation, "
                "NOT the live MCX exchange-traded price (MCX has no free public data "
                "feed). Check your broker/MCX terminal for the exact live contract price."
            )
        else:
            ui.warn("Could not fetch USD/INR rate for MCX-equivalent conversion.")

    ui.print_pivot_table("CAMARILLA PIVOTS", cam)
    ui.print_pivot_table("FIBONACCI PIVOTS", fib)
    ui.print_pivot_table("CLASSIC PIVOTS", classic)
    ui.print_section("SUPPORT / RESISTANCE SUMMARY")
    ui.print_kv_row([
        ("Nearest Resistance", sr["nearest_resistance"]), ("Next Resistance", sr["next_resistance"]),
        ("Nearest Support", sr["nearest_support"]), ("Next Support", sr["next_support"]),
    ])
    ui.print_recommendation(rec, score, reasons)

    ui.print_section("ANALYSIS")
    print(f"  {narrative}")

    ui.warn(
        "This dashboard combines transparent technical rules (ADX/DI, RSI, Camarilla, "
        "Fibonacci) - it is NOT a guaranteed buy/sell signal and no tool can promise "
        "trading accuracy. Verify live prices on your broker terminal before any trade."
    )

    full_message = (
        f"*{name} Live Dashboard* ({timeframe_label})\n"
        f"LTP: {live_ltp}  ({snap['%Chng']:+.2f}%)\n"
        f"RSI: {round(rsi_val,1)}  ADX: {round(adx,1)}  +DI: {round(plus_di,1)}  -DI: {round(minus_di,1)}\n"
        f"Recommendation: {rec} (score {score:+d})\n\n"
        f"{narrative}\n\n"
        "(Not investment advice - verify on your broker terminal)"
    )

    send = ui.prompt("Send this FULL dashboard as a WhatsApp alert? (Y/N)", "N")
    if str(send).upper().startswith("Y"):
        if not cfg.get("whatsapp_enabled"):
            ui.warn("WhatsApp isn't set up yet - configure it via 'A > Alerts Setup' from the main menu.")
        else:
            ok, info_msg = alerts.send_alert(full_message, cfg)
            (ui.info if ok else ui.error)(info_msg)


def ai_prediction_flow(cfg, demo):
    ui.header("Nifty Prediction using AI (Gap-Up/Gap-Down/BTST/STBT)")
    if not ai.is_configured(cfg):
        ui.warn("AI isn't set up yet. Configure a free provider via Main Menu > G > AI Setup.")
        return

    print()
    print("    1 > NIFTY 50   2 > NIFTY BANK   3 > NIFTY FIN SERVICE")
    print("    0 > Custom stock code")
    choice = ui.select_option("Select an instrument for AI analysis")
    idx_map = {"1": ("NIFTY 50", "^NSEI"), "2": ("NIFTY BANK", "^NSEBANK"), "3": ("NIFTY FIN SERVICE", "^CNXFIN")}
    if choice == "0":
        raw = ui.prompt("Enter NSE stock code (e.g. RELIANCE)")
        sym = (raw or "").strip().upper()
        if not sym:
            ui.error("No symbol entered.")
            return
        name, yf_ticker = sym, f"{sym}.NS"
    elif choice in idx_map:
        name, yf_ticker = idx_map[choice]
    else:
        ui.error("Invalid option.")
        return

    stock_data = do_fetch([yf_ticker], demo)
    df = stock_data.get(yf_ticker)
    if df is None or len(df) < 30:
        ui.error(f"Could not fetch enough data for {name}.")
        return

    snap = scn.compute_snapshot(yf_ticker, df, cfg)
    if snap is None:
        ui.error("Not enough data to compute indicators yet.")
        return
    adx_series, plus_di_series, minus_di_series = ind.adx_di(df, 14)
    adx, plus_di, minus_di = float(adx_series.iloc[-1]), float(plus_di_series.iloc[-1]), float(minus_di_series.iloc[-1])
    prev_high, prev_low, prev_close = df["High"].iloc[-2], df["Low"].iloc[-2], df["Close"].iloc[-2]
    cam = pivots.camarilla_pivots(prev_high, prev_low, prev_close)

    summary = ai.build_data_summary(snap, adx=adx, plus_di=plus_di, minus_di=minus_di, cam=cam)
    ui.info("Asking the AI to read this data (LLM-generated commentary, not a validated model)...")
    result, err = ai.gap_and_btst_analysis(cfg, name, summary)
    if result:
        ui.print_section(f"AI ANALYSIS: {name}")
        print(f"  {result}")
        offer_whatsapp_alert(f"{name} AI Analysis", [{"Stock": name, "LTP": snap["LTP"], "%Chng": snap["%Chng"], "MA-Signal": result[:200]}], cfg)
    else:
        ui.error(f"AI analysis unavailable: {err}")


def five_ema_intraday_scan_flow(cfg, demo):
    ui.header("Live Index Scan: 5 EMA for Intraday")
    print()
    print("    1 > Nifty 50 (recommended for speed)   3 > Nifty 100")
    print("    M > Back")
    choice = ui.select_option("Select an Index to scan")
    if choice in ("M", "m", ""):
        return
    idx_name, symbols = get_index_stocks(choice, cfg)
    if not symbols:
        ui.error("No stocks found for that selection.")
        return

    ui.info(f"Fetching 5-minute intraday bars for {len(symbols)} stocks (this uses more calls than a daily scan)...")
    matches = []
    total = len(symbols)
    for i, sym in enumerate(symbols):
        ui.progress_bar(i + 1, total, prefix="5-EMA Scan")
        df_intraday, _err = data.fetch_intraday_data(sym, interval="5m", period="5d", demo=demo)
        signal = scn.five_ema_cross_signal(df_intraday)
        if signal:
            ltp = round(float(df_intraday["Close"].iloc[-1]), 2)
            matches.append({"Stock": sym, "LTP": ltp, "%Chng": "", "MA-Signal": signal})
    ui.header(f"5 EMA Intraday Cross - {idx_name}")
    ui.print_table(matches, ["Stock", "LTP", "MA-Signal"])
    save_results_csv(matches, ["Stock", "LTP", "MA-Signal"])
    offer_whatsapp_alert(f"{idx_name} 5-EMA Intraday Cross", matches, cfg)


def ai_setup_flow(cfg):
    ui.header("KJ Screener - AI Setup")
    print()
    print(f"    Current provider: {ai.provider_label(cfg)}")
    print()
    print("    1 > Gemini (Google) - FREE API key, no credit card needed")
    print("    2 > Ollama - runs a free open-source model on YOUR OWN computer, no key at all")
    print("    3 > OpenAI - if you already have a paid key")
    print("    0 > Disable AI features")
    choice = ui.select_option("Choose AI provider")

    if choice == "0":
        cfg["ai_provider"] = "none"
        cfgmod.save_config(cfg)
        ui.info("AI features disabled.")
        return

    if choice == "1":
        print()
        print("    Get a free key (no card needed) at https://aistudio.google.com/app/apikey")
        print()
        cfg["ai_provider"] = "gemini"
        cfg["gemini_api_key"] = ui.prompt("Gemini API key", cfg.get("gemini_api_key", "") or "(not set)")
        cfg["gemini_model"] = ui.prompt("Model", cfg.get("gemini_model") or ai.DEFAULT_GEMINI_MODEL)
    elif choice == "2":
        print()
        print("    1. Install Ollama from https://ollama.com (free, runs locally)")
        print("    2. In a terminal, run:  ollama pull llama3.2   (one-time download)")
        print("    3. Make sure Ollama is running (it usually starts automatically, or run 'ollama serve')")
        print()
        cfg["ai_provider"] = "ollama"
        cfg["ollama_host"] = ui.prompt("Ollama host", cfg.get("ollama_host") or ai.DEFAULT_OLLAMA_HOST)
        cfg["ollama_model"] = ui.prompt("Model", cfg.get("ollama_model") or ai.DEFAULT_OLLAMA_MODEL)
    elif choice == "3":
        print()
        print("    Get a key at https://platform.openai.com/api-keys (pay-as-you-go, no free tier)")
        print()
        cfg["ai_provider"] = "openai"
        cfg["openai_api_key"] = ui.prompt("OpenAI API key", cfg.get("openai_api_key", "") or "(not set)")
        cfg["openai_model"] = ui.prompt("Model", cfg.get("openai_model") or ai.DEFAULT_MODEL)
    else:
        ui.error("Invalid option.")
        return

    cfgmod.save_config(cfg)
    ui.info("AI settings saved.")
    test = ui.prompt("Test the connection now? (Y/N)", "Y")
    if str(test).upper().startswith("Y"):
        ok, msg = ai.test_connection(cfg)
        (ui.info if ok else ui.error)(msg)


def edit_config_flow(cfg, intraday):
    ui.header("KJ Screener User Configuration:")
    cfg["period_days"] = int(ui.prompt("Days of history to download", cfg["period_days"]))
    cfg["timeframe_days"] = int(ui.prompt("Recent-days window for breakout/consolidation", cfg["timeframe_days"]))
    cfg["min_price"] = float(ui.prompt("Minimum price of stock to buy (Rs)", cfg["min_price"]))
    cfg["max_price"] = float(ui.prompt("Maximum price of stock to buy (Rs)", cfg["max_price"]))
    cfg["volume_ratio"] = float(ui.prompt("Volume multiple vs avg to call it a 'gainer'", cfg["volume_ratio"]))
    cfg["consolidation_pct"] = float(ui.prompt("% range to call a stock 'consolidating'", cfg["consolidation_pct"]))
    shuffle_in = ui.prompt("Shuffle stocks instead of alphabetical? (Y/N)", "Y" if cfg["shuffle"] else "N")
    cfg["shuffle"] = str(shuffle_in).upper().startswith("Y")
    cfgmod.save_config(cfg, intraday=intraday)
    ui.info("User configuration saved.")


def view_config_flow(cfg):
    ui.header("Current KJ Screener Configuration:")
    for k, v in cfg.items():
        print(f"    {k}: {v}")


def main():
    parser = argparse.ArgumentParser(description="KJ Screener")
    parser.add_argument("--demo", action="store_true", help="Run with synthetic offline data (no internet needed)")
    parser.add_argument("--script", type=str, default=None, help="Path to a file of newline-separated inputs (for automated testing)")
    args = parser.parse_args()

    scripted_inputs = None
    if args.script:
        with open(args.script) as f:
            scripted_inputs = [line.rstrip("\n") for line in f]

    if scripted_inputs is not None:
        it = iter(scripted_inputs)

        def scripted_input(prompt_str=""):
            try:
                val = next(it)
            except StopIteration:
                raise EOFError
            return val

        import builtins
        builtins.input = scripted_input

    banner.print_banner()
    intraday_mode = False
    cfg = cfgmod.load_config(intraday=intraday_mode)

    if args.demo:
        ui.warn("Running in DEMO mode with synthetic data (no internet used).")

    while True:
        ui.header("Select a menu option:")
        print()
        print("    X > Scanners")
        print("    I > Index & Commodity Scanner (Nifty/BankNifty/Sensex/Crude/NatGas)")
        print("    O > Live Dashboard (Pivots + ADX/DI + Analysis, incl. Crude/NatGas)")
        print("    B > Backtests (Growth of 10k)")
        print("    N > Notify Mode (auto-scan on a timer + WhatsApp alerts)")
        print()
        wa_status = "ON" if cfg.get("whatsapp_enabled") else "OFF"
        print(f"    A > Alerts Setup (WhatsApp) [Current: {wa_status}]")
        ai_status = ai.provider_label(cfg) if ai.is_configured(cfg) else "OFF"
        print(f"    G > AI Setup [Current: {ai_status}]")
        print()
        mode_label = "Intraday" if intraday_mode else "Long-term (Default)"
        print(f"    T > Toggle config mode [Current: {mode_label}]")
        print()
        print("    E > Edit user configuration")
        print("    Y > View your user configuration")
        print()
        print("    Q > Quit")
        choice = ui.select_option("Select option")
        choice = (choice or "").upper()

        try:
            if choice == "X":
                run_scan_flow(cfg, args.demo)
            elif choice == "I":
                instrument_scan_flow(cfg, args.demo)
            elif choice == "O":
                live_dashboard_flow(cfg, args.demo)
            elif choice == "B":
                run_backtest_flow(cfg, args.demo)
            elif choice == "N":
                notify_mode_flow(cfg, args.demo)
            elif choice == "A":
                alerts_setup_flow(cfg)
            elif choice == "G":
                ai_setup_flow(cfg)
            elif choice == "T":
                intraday_mode = not intraday_mode
                cfg = cfgmod.load_config(intraday=intraday_mode)
                ui.info(f"Switched to {'Intraday' if intraday_mode else 'Long-term'} configuration.")
            elif choice == "E":
                edit_config_flow(cfg, intraday_mode)
            elif choice == "Y":
                view_config_flow(cfg)
            elif choice in ("Q", "Z", ""):
                ui.info("Bye! Happy (paper) trading.")
                break
            else:
                ui.error("Invalid option, try again.")
        except EOFError:
            ui.info("Input stream ended. Exiting.")
            break
        except KeyboardInterrupt:
            ui.info("\nInterrupted by user. Exiting.")
            break
        except Exception as e:
            ui.error(f"Unexpected error (scan continues, nothing crashed): {e}")

        print()


if __name__ == "__main__":
    main()
