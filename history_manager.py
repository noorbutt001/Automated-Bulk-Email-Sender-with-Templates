# ============================================================
#  history_manager.py — Track Sent Email History
# ============================================================

import json
import os
import csv
from datetime import datetime
from config import HISTORY_FILE, C


class HistoryManager:
    """Persists and displays email send history."""

    def __init__(self):
        self._records: list[dict] = self._load()

    # ── Internal: load existing history ─────────────────────
    def _load(self) -> list[dict]:
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    # ── Internal: save to disk ───────────────────────────────
    def _save(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self._records, f, indent=2, ensure_ascii=False)

    # ── Record a send event ──────────────────────────────────
    def record(self, *, email: str, subject: str,
               status: str, error: str = ""):
        entry = {
            "email":     email.lower(),
            "subject":   subject,
            "status":    status,          # "Sent" | "Failed"
            "error":     error,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self._records.append(entry)
        self._save()

    # ── Display history ──────────────────────────────────────
    def show(self, limit: int = 50):
        if not self._records:
            print(f"{C.YELLOW}No email history found.{C.RESET}")
            return
        records = self._records[-limit:]
        print(f"\n{C.CYAN}Email History (last {len(records)} records):{C.RESET}")
        print(f"  {'#':<4} {'Timestamp':<22} {'Status':<8} {'Email':<30} Subject")
        print(f"  {'─'*4} {'─'*22} {'─'*8} {'─'*30} {'─'*30}")
        for i, r in enumerate(reversed(records), 1):
            status_col = C.GREEN if r["status"] == "Sent" else C.RED
            print(
                f"  {i:<4} {r['timestamp']:<22} "
                f"{status_col}{r['status']:<8}{C.RESET} "
                f"{r['email']:<30} {r['subject'][:40]}"
            )

    # ── Statistics ───────────────────────────────────────────
    def stats(self):
        total  = len(self._records)
        sent   = sum(1 for r in self._records if r["status"] == "Sent")
        failed = total - sent
        print(f"\n{C.CYAN}📊 Email Statistics:{C.RESET}")
        print(f"  Total Sent  : {C.GREEN}{sent}{C.RESET}")
        print(f"  Total Failed: {C.RED}{failed}{C.RESET}")
        print(f"  Grand Total : {total}")

    # ── Export history to CSV ────────────────────────────────
    def export_csv(self, path: str = "history_export.csv"):
        if not self._records:
            print(f"{C.YELLOW}Nothing to export.{C.RESET}")
            return
        keys = ["timestamp", "email", "subject", "status", "error"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(self._records)
        print(f"{C.GREEN}✔ History exported to: {path}{C.RESET}")

    # ── Clear history ────────────────────────────────────────
    def clear(self):
        confirm = input(f"{C.YELLOW}Clear all history? (yes/no): {C.RESET}").strip().lower()
        if confirm == "yes":
            self._records = []
            self._save()
            print(f"{C.GREEN}✔ History cleared.{C.RESET}")
        else:
            print("Cancelled.")