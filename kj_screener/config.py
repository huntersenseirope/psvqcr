# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Configuration handling for KJ Screener."""
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
INTRADAY_CONFIG_PATH = os.path.join(BASE_DIR, "config_intraday.json")
INTEGRATIONS_PATH = os.path.join(BASE_DIR, "config_integrations.json")

DEFAULT_CONFIG = {
    "period_days": 280,        # how many days of history to download
    "timeframe_days": 30,      # recent days window for breakout/consolidation
    "duration_days": 1,        # candle duration in days (1 = daily)
    "min_price": 20,
    "max_price": 50000,
    "volume_ratio": 2.5,       # volume multiple vs 20-day average to call it a "gainer"
    "consolidation_pct": 10,   # % range to call a stock "consolidating"
    "shuffle": False,
    "high_perf_mode": False,
    "stage2_only": False,
    "use_ema": False,
    "show_unknown_trend": True,
    "view_logs": False,
    "network_timeout": 6,
    "long_network_timeout": 12,
    "max_retries": 2,
    "backtest_days": 30,
    "min_volume": 100000,
    "rsi_min": 0,
    "rsi_max": 100,
    "nr_period": 4,
}

DEFAULT_INTRADAY_CONFIG = {
    **DEFAULT_CONFIG,
    "period_days": 30,
    "timeframe_days": 5,
}

# Integrations (WhatsApp/AI) are saved SEPARATELY from the long-term/intraday
# scan parameters above, and always merged back in regardless of which mode
# you're in - otherwise toggling "T" would make your AI/WhatsApp setup look
# like it vanished, since it'd only exist in whichever config file it was
# saved to. These are genuinely global settings, not per-scan-profile ones.
DEFAULT_INTEGRATIONS = {
    # --- WhatsApp alerts (see alerts.py + README for setup) ---
    "whatsapp_enabled": False,
    "whatsapp_method": "twilio",       # "twilio" or "pywhatkit"
    "twilio_account_sid": "",
    "twilio_auth_token": "",
    "twilio_whatsapp_from": "whatsapp:+14155238886",  # Twilio sandbox default
    "whatsapp_to": "whatsapp:+919982795020",
    "pywhatkit_phone": "+919982795020",
    "notify_interval_minutes": 15,

    # --- AI features - see ai_predictor.py + README for setup ---
    # ai_provider: "none" | "gemini" | "ollama" | "openai"
    "ai_provider": "none",
    "gemini_api_key": "",
    "gemini_model": "gemini-2.0-flash",
    "ollama_host": "http://localhost:11434",
    "ollama_model": "llama3.2",
    "openai_api_key": "",
    "openai_model": "gpt-4o-mini",
}


def _load(path, default):
    if os.path.exists(path):
        try:
            with open(path) as f:
                cfg = json.load(f)
            merged = default.copy()
            merged.update(cfg)
            return merged
        except Exception:
            return default.copy()
    return default.copy()


def load_integrations():
    return _load(INTEGRATIONS_PATH, DEFAULT_INTEGRATIONS)


def save_integrations(cfg):
    """Extracts just the integration keys from cfg and persists them globally."""
    integrations = {k: cfg.get(k, v) for k, v in DEFAULT_INTEGRATIONS.items()}
    try:
        with open(INTEGRATIONS_PATH, "w") as f:
            json.dump(integrations, f, indent=2)
        return True
    except Exception:
        return False


def load_config(intraday=False):
    base = _load(INTRADAY_CONFIG_PATH, DEFAULT_INTRADAY_CONFIG) if intraday else _load(CONFIG_PATH, DEFAULT_CONFIG)
    base.update(load_integrations())
    return base


def save_config(cfg, intraday=False):
    """
    Saves everything in `cfg`. Scan-profile keys go to the long-term/intraday
    file as before; integration keys (WhatsApp/AI) are ALSO mirrored into the
    shared integrations file so they survive a "T" toggle.
    """
    path = INTRADAY_CONFIG_PATH if intraday else CONFIG_PATH
    try:
        with open(path, "w") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        return False
    save_integrations(cfg)
    return True

