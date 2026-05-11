# ============================================================
#  template_manager.py — Email Template Management
# ============================================================

import os
import json
from config import TEMPLATES_DIR, C

# ── Built-in default templates ───────────────────────────────
DEFAULT_TEMPLATES = {
    "welcome": {
        "subject": "Welcome to {company}, {name}!",
        "body": (
            "Dear {name},\n\n"
            "Welcome to {company}! We're thrilled to have you on board.\n\n"
            "Your account has been created successfully.\n"
            "Feel free to reach out if you need any assistance.\n\n"
            "Best regards,\n"
            "The {company} Team"
        ),
        "html": False,
    },
    "newsletter": {
        "subject": "{company} Monthly Newsletter — {month}",
        "body": (
            "<html><body style='font-family:Arial,sans-serif;color:#333'>"
            "<h2 style='color:#2c7be5'>Hello {name} 👋</h2>"
            "<p>Here's what's new at <strong>{company}</strong> this <em>{month}</em>:</p>"
            "<ul>"
            "  <li>🚀 New features launched</li>"
            "  <li>📊 Performance improvements</li>"
            "  <li>🎉 Community highlights</li>"
            "</ul>"
            "<p>Stay tuned for more updates!</p>"
            "<hr/>"
            "<p style='font-size:12px;color:#888'>You received this because you're subscribed to {company}.</p>"
            "</body></html>"
        ),
        "html": True,
    },
    "reminder": {
        "subject": "Reminder: {event} on {date}",
        "body": (
            "Hi {name},\n\n"
            "Just a friendly reminder about: {event}\n"
            "📅 Date: {date}\n"
            "📍 Location: {location}\n\n"
            "Please confirm your attendance.\n\n"
            "Regards,\n{company}"
        ),
        "html": False,
    },
    "invoice": {
        "subject": "Invoice #{invoice_no} from {company}",
        "body": (
            "<html><body style='font-family:Arial,sans-serif'>"
            "<h2>Invoice #{invoice_no}</h2>"
            "<p>Dear {name},</p>"
            "<p>Please find your invoice details below:</p>"
            "<table border='1' cellpadding='8' style='border-collapse:collapse'>"
            "  <tr><th>Item</th><th>Amount</th></tr>"
            "  <tr><td>{item}</td><td>{amount}</td></tr>"
            "  <tr><td><strong>Total</strong></td><td><strong>{amount}</strong></td></tr>"
            "</table>"
            "<p>Due date: {due_date}</p>"
            "<p>Thank you for your business!</p>"
            "<p>{company}</p>"
            "</body></html>"
        ),
        "html": True,
    },
}


class TemplateManager:
    """Manages email templates (built-in + file-based)."""

    def __init__(self):
        self._seed_default_files()

    # ── Seed default template files ──────────────────────────
    def _seed_default_files(self):
        for name, tpl in DEFAULT_TEMPLATES.items():
            ext  = ".html" if tpl["html"] else ".txt"
            path = os.path.join(TEMPLATES_DIR, f"{name}{ext}")
            if not os.path.exists(path):
                meta_path = os.path.join(TEMPLATES_DIR, f"{name}.json")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(tpl["body"])
                with open(meta_path, "w", encoding="utf-8") as f:
                    json.dump({"subject": tpl["subject"], "html": tpl["html"]}, f, indent=2)

    # ── List available templates ─────────────────────────────
    def list_templates(self) -> list[str]:
        names = set()
        for fname in os.listdir(TEMPLATES_DIR):
            base, ext = os.path.splitext(fname)
            if ext in (".txt", ".html"):
                names.add(base)
        return sorted(names)

    # ── Load a template ──────────────────────────────────────
    def load_template(self, name: str) -> dict | None:
        """Returns dict with keys: subject, body, html — or None."""
        # Try .html first, then .txt
        for ext in (".html", ".txt"):
            body_path = os.path.join(TEMPLATES_DIR, f"{name}{ext}")
            if os.path.exists(body_path):
                meta_path = os.path.join(TEMPLATES_DIR, f"{name}.json")
                with open(body_path, "r", encoding="utf-8") as f:
                    body = f.read()
                subject = f"Email from template: {name}"
                is_html = ext == ".html"
                if os.path.exists(meta_path):
                    with open(meta_path, "r", encoding="utf-8") as f:
                        meta    = json.load(f)
                        subject = meta.get("subject", subject)
                        is_html = meta.get("html", is_html)
                return {"name": name, "subject": subject, "body": body, "html": is_html}
        return None

    # ── Fill placeholders ────────────────────────────────────
    @staticmethod
    def personalize(template: dict, contact: dict) -> dict:
        """Replace {placeholder} tokens with contact data."""
        subject = template["subject"]
        body    = template["body"]
        for key, value in contact.items():
            token   = "{" + key + "}"
            subject = subject.replace(token, str(value))
            body    = body.replace(token, str(value))
        return {**template, "subject": subject, "body": body}

    # ── Create a new template interactively ──────────────────
    def create_template(self):
        print(f"\n{C.CYAN}{'─'*45}")
        print("       CREATE NEW TEMPLATE")
        print(f"{'─'*45}{C.RESET}")
        name    = input("Template name (no spaces): ").strip().lower().replace(" ", "_")
        subject = input("Subject line (use {placeholders}): ").strip()
        is_html = input("HTML template? (y/n): ").strip().lower() == "y"
        print("Enter body (use {name}, {company}, etc.).")
        print("Type END on a new line to finish:")
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        body = "\n".join(lines)
        ext  = ".html" if is_html else ".txt"
        body_path = os.path.join(TEMPLATES_DIR, f"{name}{ext}")
        meta_path = os.path.join(TEMPLATES_DIR, f"{name}.json")
        with open(body_path, "w", encoding="utf-8") as f:
            f.write(body)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({"subject": subject, "html": is_html}, f, indent=2)
        print(f"{C.GREEN}✔ Template '{name}' saved!{C.RESET}")

    # ── Display template list ────────────────────────────────
    def show_templates(self):
        templates = self.list_templates()
        if not templates:
            print(f"{C.YELLOW}No templates found.{C.RESET}")
            return
        print(f"\n{C.CYAN}Available Templates:{C.RESET}")
        for i, name in enumerate(templates, 1):
            tpl = self.load_template(name)
            kind = "HTML" if tpl["html"] else "TEXT"
            print(f"  {C.WHITE}{i:>2}. {C.BOLD}{name:<20}{C.RESET} [{kind}]  Subject: {tpl['subject'][:50]}")