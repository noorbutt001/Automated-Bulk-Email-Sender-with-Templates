# ============================================================
#  scheduler.py — Schedule Emails for Later Delivery
# ============================================================

import json
import os
import time
import threading
from datetime import datetime
from config import DATA_DIR, C

SCHEDULE_FILE = os.path.join(DATA_DIR, "scheduled.json")


class EmailScheduler:
    """Simple file-backed email scheduler."""

    def __init__(self, send_callback):
        """
        send_callback: callable(to_email, subject, body, html, attachments)
        """
        self._callback = send_callback
        self._jobs: list[dict] = self._load()
        self._lock = threading.Lock()

    def _load(self) -> list[dict]:
        if os.path.exists(SCHEDULE_FILE):
            try:
                with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save(self):
        with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
            json.dump(self._jobs, f, indent=2)

    def schedule(self, *, to_email: str, subject: str, body: str,
                 html: bool, send_at: str,
                 attachments: list[str] | None = None):
        """
        send_at format: 'YYYY-MM-DD HH:MM'
        """
        try:
            dt = datetime.strptime(send_at, "%Y-%m-%d %H:%M")
        except ValueError:
            print(f"{C.RED}✘ Invalid date format. Use YYYY-MM-DD HH:MM{C.RESET}")
            return
        if dt <= datetime.now():
            print(f"{C.RED}✘ Scheduled time must be in the future.{C.RESET}")
            return
        job = {
            "to_email": to_email, "subject": subject,
            "body": body, "html": html,
            "send_at": send_at, "attachments": attachments or [],
            "status": "pending",
        }
        with self._lock:
            self._jobs.append(job)
            self._save()
        print(f"{C.GREEN}✔ Email scheduled for {send_at}{C.RESET}")

        # Start background thread
        delay = (dt - datetime.now()).total_seconds()
        t = threading.Timer(delay, self._fire, kwargs={"job": job})
        t.daemon = True
        t.start()

    def _fire(self, job: dict):
        print(f"\n{C.CYAN}[Scheduler] Sending scheduled email to {job['to_email']}…{C.RESET}")
        ok, err = self._callback(
            to_email    = job["to_email"],
            subject     = job["subject"],
            body        = job["body"],
            html        = job["html"],
            attachments = job["attachments"],
        )
        with self._lock:
            job["status"] = "sent" if ok else f"failed: {err}"
            self._save()

    def show_scheduled(self):
        pending = [j for j in self._jobs if j["status"] == "pending"]
        if not pending:
            print(f"{C.YELLOW}No pending scheduled emails.{C.RESET}")
            return
        print(f"\n{C.CYAN}Scheduled Emails:{C.RESET}")
        for i, j in enumerate(pending, 1):
            print(f"  {i}. [{j['send_at']}] → {j['to_email']} | {j['subject'][:40]}")