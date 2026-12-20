# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
AI-powered analysis for KJ Screener - multiple providers, so you're not
stuck needing a paid OpenAI key.

Supported providers (pick one via Main Menu > G > AI Setup):
  - "gemini" (recommended if you want a free hosted option) - Google's
    Gemini API has a genuinely free tier (no credit card needed) at
    https://aistudio.google.com/app/apikey - generous enough for casual use.
  - "ollama" (recommended if you want ZERO cost and no API key at all) -
    runs an open-source model (e.g. Llama 3.2) entirely on YOUR OWN
    computer via https://ollama.com - install it, run `ollama pull llama3.2`
    once, and KJ Screener talks to it locally. No internet needed for the
    AI call itself, no account, no key, no quota.
  - "openai" (if you already have a paid key) - kept as an option; this is
    the one that hit "insufficient_quota" if you're on a brand-new/no-billing
    account, since OpenAI's API is pay-as-you-go with no meaningful free tier.

IMPORTANT - what this is and isn't, regardless of provider:
  - This is an LLM reading the technical numbers KJ Screener already
    computed (RSI, ADX/DI, trend, pivots, volume, patterns) and writing a
    QUALITATIVE, natural-language assessment - Gap-Up/Gap-Down likelihood,
    whether a BTST/STBT setup looks favorable, and why.
  - It is NOT a separately-trained, backtested predictive model. An LLM
    has no special ability to predict market direction; it's reasoning
    over the same numbers you can already see on the dashboard, in plain
    English. Treat it as a fast "second opinion" summary, never a
    guarantee - no accuracy percentage is claimed or should be assumed.
  - Nothing is sent anywhere unless you configure a provider yourself
    (Main Menu > G > AI Setup). Without one, these features are simply
    unavailable and say so clearly.
"""
try:
    import requests
except Exception:  # pragma: no cover - optional dependency
    requests = None

try:
    import openai
except Exception:  # pragma: no cover - optional dependency
    openai = None

DEFAULT_MODEL = "gpt-4o-mini"           # OpenAI
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"
DEFAULT_OLLAMA_MODEL = "llama3.2"
DEFAULT_OLLAMA_HOST = "http://localhost:11434"


# ---------------------------------------------------------------------------
# Provider-specific calls. Each returns (text_or_None, error_or_None).
# ---------------------------------------------------------------------------

def _call_gemini(cfg, prompt, max_tokens=350):
    if requests is None:
        return None, "requests package not installed. Run: pip install requests"
    key = cfg.get("gemini_api_key")
    if not key:
        return None, "No Gemini API key configured. Get a free one at https://aistudio.google.com/app/apikey"
    model = cfg.get("gemini_model") or DEFAULT_GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.3},
    }
    try:
        resp = requests.post(url, json=body, timeout=30)
        if resp.status_code != 200:
            return None, f"Gemini request failed: HTTP {resp.status_code} - {resp.text[:200]}"
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return None, f"Gemini returned no candidates (possibly blocked by safety filters): {data}"
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        if not text:
            return None, "Gemini returned an empty response."
        return text.strip(), None
    except Exception as e:
        return None, f"Gemini request failed: {e}"


def _call_ollama(cfg, prompt, max_tokens=350):
    if requests is None:
        return None, "requests package not installed. Run: pip install requests"
    host = cfg.get("ollama_host") or DEFAULT_OLLAMA_HOST
    model = cfg.get("ollama_model") or DEFAULT_OLLAMA_MODEL
    url = f"{host.rstrip('/')}/api/generate"
    body = {"model": model, "prompt": prompt, "stream": False, "options": {"num_predict": max_tokens}}
    try:
        resp = requests.post(url, json=body, timeout=90)
        if resp.status_code != 200:
            return None, f"Ollama request failed: HTTP {resp.status_code} - {resp.text[:200]}"
        data = resp.json()
        text = data.get("response", "").strip()
        if not text:
            return None, "Ollama returned an empty response."
        return text, None
    except Exception as e:
        return None, (
            f"Ollama request failed: {e}. Is Ollama installed and running? "
            f"Try: 'ollama serve' in a terminal, and make sure you've run "
            f"'ollama pull {model}' at least once."
        )


def _get_openai_client(cfg):
    if openai is None or not cfg.get("openai_api_key"):
        return None
    try:
        return openai.OpenAI(api_key=cfg["openai_api_key"])
    except Exception:
        return None


def _call_openai(cfg, prompt, max_tokens=350):
    client = _get_openai_client(cfg)
    if client is None:
        if openai is None:
            return None, "openai package not installed. Run: pip install openai"
        return None, "No OpenAI API key configured yet."
    try:
        resp = client.chat.completions.create(
            model=cfg.get("openai_model") or DEFAULT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip(), None
    except Exception as e:
        return None, f"OpenAI request failed: {e}"


def _call_llm(cfg, prompt, max_tokens=350):
    provider = cfg.get("ai_provider", "none")
    if provider == "gemini":
        return _call_gemini(cfg, prompt, max_tokens)
    if provider == "ollama":
        return _call_ollama(cfg, prompt, max_tokens)
    if provider == "openai":
        return _call_openai(cfg, prompt, max_tokens)
    return None, "No AI provider configured yet. Set one via Main Menu > G > AI Setup (Gemini and Ollama are both free)."


def is_configured(cfg):
    provider = cfg.get("ai_provider", "none")
    if provider == "gemini":
        return bool(cfg.get("gemini_api_key"))
    if provider == "ollama":
        return bool(cfg.get("ollama_model")) and requests is not None
    if provider == "openai":
        return bool(cfg.get("openai_api_key")) and openai is not None
    return False


def provider_label(cfg):
    provider = cfg.get("ai_provider", "none")
    if provider == "gemini":
        return f"Gemini ({cfg.get('gemini_model') or DEFAULT_GEMINI_MODEL}, free tier)"
    if provider == "ollama":
        return f"Ollama ({cfg.get('ollama_model') or DEFAULT_OLLAMA_MODEL}, local, free)"
    if provider == "openai":
        return f"OpenAI ({cfg.get('openai_model') or DEFAULT_MODEL}, paid)"
    return "Not configured"


# ---------------------------------------------------------------------------
# Public analysis functions (provider-agnostic - callers don't need to care
# which backend is active).
# ---------------------------------------------------------------------------

def gap_and_btst_analysis(cfg, name, data_summary):
    """
    data_summary: a plain-text block of the already-computed technical
    numbers (RSI, ADX/DI, trend, pivots, volume, pattern, etc.) - the model
    reasons ONLY over what you give it here, nothing is fetched by the AI
    itself.
    Returns (analysis_text_or_None, error_or_None).
    """
    if not is_configured(cfg):
        return None, "No AI provider configured yet. Set one via Main Menu > G > AI Setup."

    prompt = f"""You are a technical-analysis assistant helping an Indian retail trader read their own indicator data. You are NOT a financial advisor and must not claim certainty.

Based ONLY on the data below for {name}, provide:
1. Gap-Up / Gap-Down likelihood for the next session's open (state: Gap-Up likely / Gap-Down likely / Flat open likely, with a short reason)
2. BTST (Buy Today Sell Tomorrow) or STBT (Sell Today Buy Tomorrow) read - does either setup look favorable here, or neither?
3. A 2-3 sentence plain-English reasoning tying it together

Data for {name}:
{data_summary}

Keep the whole response under 150 words. End with: "Not investment advice - verify independently."
"""
    return _call_llm(cfg, prompt, max_tokens=350)


def explain_pattern(cfg, name, pattern_name, data_summary):
    """Ask the model to explain what a detected chart pattern typically implies, grounded in the given data."""
    if not is_configured(cfg):
        return None, "No AI provider configured yet. Set one via Main Menu > G > AI Setup."

    prompt = f"""A technical scan flagged "{pattern_name}" for {name}. Using ONLY the data below,
explain in 2-3 sentences what this pattern typically suggests and whether the surrounding
indicators (RSI/trend/volume) support or contradict it. Do not claim certainty.

Data for {name}:
{data_summary}

End with: "Not investment advice - verify independently."
"""
    return _call_llm(cfg, prompt, max_tokens=250)


def test_connection(cfg):
    """Quick sanity call used by the AI Setup menu to confirm the provider works."""
    if not is_configured(cfg):
        return False, "No AI provider configured yet."
    return _call_llm(cfg, "Reply with exactly: KJ Screener AI is connected.", max_tokens=20)


def build_data_summary(snap, adx=None, plus_di=None, minus_di=None, cam=None, extra_pattern=None):
    """Formats a compact technical-data block to feed the model (kept small and structured)."""
    lines = [
        f"LTP: {snap.get('LTP')}  %Chng: {snap.get('%Chng')}",
        f"RSI(14): {snap.get('RSI')}",
        f"Trend: {snap.get('Trend')}   MA-Signal: {snap.get('MA-Signal')}",
        f"Volume (x avg): {snap.get('Volume')}",
        f"52WkH: {snap.get('52WkH')}   52WkL: {snap.get('52WkL')}",
    ]
    if adx is not None:
        lines.append(f"ADX(14): {round(adx,1)}   +DI: {round(plus_di,1)}   -DI: {round(minus_di,1)}")
    if cam:
        lines.append(f"Camarilla Pivot: {cam.get('PP')}  R1:{cam.get('R1')}  S1:{cam.get('S1')}")
    if extra_pattern:
        lines.append(f"Detected pattern: {extra_pattern}")
    return "\n".join(lines)
