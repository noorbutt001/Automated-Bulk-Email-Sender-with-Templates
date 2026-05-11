# ============================================================
#  config.py — Configuration & Constants
# ============================================================

import os

# ── SMTP Providers ──────────────────────────────────────────
SMTP_PROVIDERS = {
    "gmail":   {"host": "smtp.gmail.com",     "port": 587},
    "outlook": {"host": "smtp.office365.com", "port": 587},
    "yahoo":   {"host": "smtp.mail.yahoo.com", "port": 587},
    "custom":  {"host": "",                   "port": 587},
}

# ── Retry Settings ───────────────────────────────────────────
MAX_RETRIES     = 3
RETRY_DELAY_SEC = 5   # seconds between retries

# ── File Paths ───────────────────────────────────────────────
BASE_DIR         = os.path.dirname(os.path.abspath(__file__))
DATA_DIR         = os.path.join(BASE_DIR, "data")
TEMPLATES_DIR    = os.path.join(BASE_DIR, "templates")
HISTORY_FILE     = os.path.join(DATA_DIR, "history.json")
ATTACHMENTS_DIR  = os.path.join(DATA_DIR, "attachments")

# ── Colours (ANSI) ────────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    WHITE  = "\033[97m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

# Create necessary directories on import
os.makedirs(DATA_DIR,        exist_ok=True)
os.makedirs(TEMPLATES_DIR,   exist_ok=True)
os.makedirs(ATTACHMENTS_DIR, exist_ok=True)