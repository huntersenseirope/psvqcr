# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""
WhatsApp alerting for KJ Screener.

Two supported backends - pick whichever suits you:

  1) Twilio WhatsApp API (recommended) - works headless (server/cron/cloud),
     needs a free Twilio account + WhatsApp Sandbox (or an approved WhatsApp
     Business number later). Setup:
       a. Sign up free at https://www.twilio.com/try-twilio
       b. Go to Messaging > Try it out > Send a WhatsApp message, join your
          sandbox by sending the given code to the Twilio sandbox number
          from YOUR WhatsApp.
       c. Copy your Account SID + Auth Token from the Twilio Console home.
       d. In KJ Screener: Main Menu > A > Alerts Setup > 1 (Twilio), paste
          those in, plus your own WhatsApp number as "whatsapp:+91XXXXXXXXXX".

  2) pywhatkit (quick & dirty, no API account) - uses YOUR OWN WhatsApp Web
     session in a browser on the SAME machine. Needs a desktop with a
     browser already logged into web.whatsapp.com, and will briefly steal
     focus/open a browser tab to send each message. Not suitable for
     headless servers, but fine for a laptop you leave running.

Both are entirely optional - if the relevant package/credentials aren't set
up, the screener just tells you why and moves on. Alerts NEVER crash a scan.
"""

try:
    from twilio.rest import Client as TwilioClient
except Exception:  # pragma: no cover - optional dependency
    TwilioClient = None

try:
    import pywhatkit
except Exception:  # pragma: no cover - optional dependency
    pywhatkit = None


def send_via_twilio(message, cfg):
    if TwilioClient is None:
        return False, "twilio package not installed. Run: pip install twilio"
    sid = cfg.get("twilio_account_sid")
    token = cfg.get("twilio_auth_token")
    from_number = cfg.get("twilio_whatsapp_from")
    to_number = cfg.get("whatsapp_to")
    if not all([sid, token, from_number, to_number]):
        return False, "Twilio credentials missing/incomplete. Configure via 'A > Alerts Setup'."
    try:
        client = TwilioClient(sid, token)
        client.messages.create(body=message, from_=from_number, to=to_number)
        return True, "WhatsApp alert sent via Twilio."
    except Exception as e:
        return False, f"Twilio send failed: {e}"


def send_via_pywhatkit(message, cfg):
    if pywhatkit is None:
        return False, "pywhatkit package not installed. Run: pip install pywhatkit"
    phone = cfg.get("pywhatkit_phone") or cfg.get("whatsapp_to")
    if not phone:
        return False, "No phone number configured. Set it via 'A > Alerts Setup'."
    try:
        pywhatkit.sendwhatmsg_instantly(
            phone_no=phone, message=message, wait_time=15, tab_close=True
        )
        return True, "WhatsApp alert sent via pywhatkit (WhatsApp Web)."
    except Exception as e:
        return False, f"pywhatkit send failed: {e}"


def send_alert(message, cfg):
    """Dispatch to whichever backend is configured. Designed to never raise."""
    if not cfg.get("whatsapp_enabled"):
        return False, "WhatsApp alerts are disabled. Enable via 'A > Alerts Setup'."
    method = cfg.get("whatsapp_method", "twilio")
    try:
        if method == "pywhatkit":
            return send_via_pywhatkit(message, cfg)
        return send_via_twilio(message, cfg)
    except Exception as e:  # belt-and-braces: alerts must never crash a scan
        return False, f"Unexpected alert error (scan continues normally): {e}"


def format_scan_alert(scan_label, matches, columns=("Stock", "LTP", "%Chng", "MA-Signal"), max_rows=10):
    """Build a compact WhatsApp-friendly message from scan results."""
    if not matches:
        return f"KJ Screener: '{scan_label}' found 0 matches."
    lines = ["*KJ Screener Alert*", f"Scan: {scan_label}", f"Matches: {len(matches)}", ""]
    for m in matches[:max_rows]:
        parts = [str(m.get(c, "")) for c in columns]
        lines.append(" | ".join(parts))
    if len(matches) > max_rows:
        lines.append(f"...and {len(matches) - max_rows} more. Check the app for full results.")
    return "\n".join(lines)
