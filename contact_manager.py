# ============================================================
#  contact_manager.py — Load & Validate Contacts
# ============================================================

import csv
import json
import re
import os
from config import DATA_DIR, C


EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-.]+$")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email.strip()))


class ContactManager:
    """Loads, validates, and manages recipient contacts."""

    def __init__(self):
        self.contacts: list[dict] = []

    # ── Load from CSV ────────────────────────────────────────
    def load_csv(self, filepath: str) -> int:
        loaded, skipped = [], 0
        try:
            with open(filepath, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                # Normalise keys to lowercase
                for row in reader:
                    normalised = {k.strip().lower(): v.strip() for k, v in row.items()}
                    email = normalised.get("email", "")
                    if is_valid_email(email):
                        normalised["email"] = email.lower()
                        loaded.append(normalised)
                    else:
                        print(f"  {C.YELLOW}⚠ Skipped invalid email: '{email}'{C.RESET}")
                        skipped += 1
            self.contacts = loaded
            print(f"{C.GREEN}✔ Loaded {len(loaded)} contacts ({skipped} skipped).{C.RESET}")
            return len(loaded)
        except FileNotFoundError:
            print(f"{C.RED}✘ File not found: {filepath}{C.RESET}")
            return 0
        except Exception as e:
            print(f"{C.RED}✘ Error loading CSV: {e}{C.RESET}")
            return 0

    # ── Load from JSON ───────────────────────────────────────
    def load_json(self, filepath: str) -> int:
        loaded, skipped = [], 0
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):           # single contact
                data = [data]
            for item in data:
                normalised = {k.strip().lower(): str(v).strip() for k, v in item.items()}
                email = normalised.get("email", "")
                if is_valid_email(email):
                    normalised["email"] = email.lower()
                    loaded.append(normalised)
                else:
                    print(f"  {C.YELLOW}⚠ Skipped invalid email: '{email}'{C.RESET}")
                    skipped += 1
            self.contacts = loaded
            print(f"{C.GREEN}✔ Loaded {len(loaded)} contacts ({skipped} skipped).{C.RESET}")
            return len(loaded)
        except FileNotFoundError:
            print(f"{C.RED}✘ File not found: {filepath}{C.RESET}")
            return 0
        except Exception as e:
            print(f"{C.RED}✘ Error loading JSON: {e}{C.RESET}")
            return 0

    # ── Add single contact manually ──────────────────────────
    def add_manual(self):
        print(f"\n{C.CYAN}Add Contact Manually{C.RESET}")
        email = input("Email: ").strip().lower()
        if not is_valid_email(email):
            print(f"{C.RED}✘ Invalid email address.{C.RESET}")
            return
        name    = input("Name: ").strip()
        company = input("Company (optional): ").strip()
        self.contacts.append({"email": email, "name": name, "company": company})
        print(f"{C.GREEN}✔ Contact added.{C.RESET}")

    # ── Show loaded contacts ─────────────────────────────────
    def show_contacts(self):
        if not self.contacts:
            print(f"{C.YELLOW}No contacts loaded.{C.RESET}")
            return
        print(f"\n{C.CYAN}Loaded Contacts ({len(self.contacts)}):{C.RESET}")
        print(f"  {'#':<4} {'Email':<35} {'Name':<20} {'Company'}")
        print(f"  {'─'*4} {'─'*35} {'─'*20} {'─'*20}")
        for i, c in enumerate(self.contacts, 1):
            print(f"  {i:<4} {c.get('email',''):<35} {c.get('name',''):<20} {c.get('company','')}")

    # ── Generate sample files ────────────────────────────────
    def generate_samples(self):
        csv_path  = os.path.join(DATA_DIR, "contacts.csv")
        json_path = os.path.join(DATA_DIR, "contacts.json")

        sample = [
            {"email": "ali@example.com",    "name": "Ali",    "company": "HK Academy",  "month": "July", "event": "Webinar", "date": "2025-08-01", "location": "Online"},
            {"email": "sara@example.com",   "name": "Sara",   "company": "TechCorp",    "month": "July", "event": "Webinar", "date": "2025-08-01", "location": "Online"},
            {"email": "john@example.com",   "name": "John",   "company": "DevHub",      "month": "July", "event": "Webinar", "date": "2025-08-01", "location": "Online"},
            {"email": "fatima@example.com", "name": "Fatima", "company": "HK Academy",  "month": "July", "event": "Webinar", "date": "2025-08-01", "location": "Online"},
        ]

        # CSV
        if not os.path.exists(csv_path):
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(sample[0].keys()))
                writer.writeheader()
                writer.writerows(sample)
            print(f"{C.GREEN}✔ Sample CSV created: {csv_path}{C.RESET}")

        # JSON
        if not os.path.exists(json_path):
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(sample, f, indent=2)
            print(f"{C.GREEN}✔ Sample JSON created: {json_path}{C.RESET}")