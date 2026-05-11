#!/usr/bin/env python3
# ============================================================
#  main.py — Automated Bulk Email Sender with Templates
#  Author  : Your Name
#  Version : 2.0
# ============================================================

import os
import sys
import time
from config          import C, DATA_DIR, ATTACHMENTS_DIR, SMTP_PROVIDERS
from email_sender    import EmailSender
from template_manager import TemplateManager
from contact_manager  import ContactManager
from history_manager  import HistoryManager
from scheduler        import EmailScheduler


# ── ASCII Banner ─────────────────────────────────────────────
BANNER = f"""
{C.CYAN}{C.BOLD}
 ██████╗ ██╗   ██╗██╗     ██╗  ██╗    ███████╗███╗   ███╗ █████╗ ██╗██╗
 ██╔══██╗██║   ██║██║     ██║ ██╔╝    ██╔════╝████╗ ████║██╔══██╗██║██║
 ██████╔╝██║   ██║██║     █████╔╝     █████╗  ██╔████╔██║███████║██║██║
 ██╔══██╗██║   ██║██║     ██╔═██╗     ██╔══╝  ██║╚██╔╝██║██╔══██║██║██║
 ██████╔╝╚██████╔╝███████╗██║  ██╗    ███████╗██║ ╚═╝ ██║██║  ██║██║███████╗
 ╚═════╝  ╚═════╝ ╚══════╝╚═╝  ╚═╝    ╚══════╝╚═╝     ╚═╝╚═╝  ╚═╝╚═╝╚══════╝
{C.RESET}
{C.WHITE}       📧 Automated Bulk Email Sender v2.0  |  Python + SMTP{C.RESET}
"""


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    input(f"\n{C.WHITE}Press Enter to continue…{C.RESET}")


# ════════════════════════════════════════════════════════════
#  App Class
# ════════════════════════════════════════════════════════════
class BulkEmailApp:

    def __init__(self):
        self.sender    = None          # set after credentials
        self.provider  = "gmail"
        self.tpl_mgr   = TemplateManager()
        self.contact_mgr = ContactManager()
        self.history   = HistoryManager()
        self.scheduler = None          # initialised after sender

        # Generate sample data on first run
        self.contact_mgr.generate_samples()

    # ── Helpers ──────────────────────────────────────────────
    def _require_sender(self) -> bool:
        if self.sender and self.sender.sender_email:
            return True
        print(f"{C.YELLOW}⚠ Please configure email credentials first (Option 1).{C.RESET}")
        return False

    def _require_contacts(self) -> bool:
        if self.contact_mgr.contacts:
            return True
        print(f"{C.YELLOW}⚠ No contacts loaded. Please load contacts first (Option 3).{C.RESET}")
        return False

    def _print_separator(self, title: str = ""):
        print(f"\n{C.CYAN}{'═'*55}")
        if title:
            pad = (55 - len(title) - 2) // 2
            print(f"{'═'*pad} {title} {'═'*pad}")
        print(f"{'═'*55}{C.RESET}")

    # ════════════════════════════════════════════════════════
    #  1. Configure Credentials
    # ════════════════════════════════════════════════════════
    def configure_credentials(self):
        self._print_separator("CONFIGURE CREDENTIALS")
        print(f"\n{C.WHITE}Choose SMTP provider:{C.RESET}")
        providers = list(SMTP_PROVIDERS.keys())
        for i, p in enumerate(providers, 1):
            cfg = SMTP_PROVIDERS[p]
            print(f"  {i}. {p.upper():<12}  {cfg['host'] or '(custom)'}:{cfg['port']}")
        choice = input("\nProvider [1]: ").strip() or "1"
        try:
            self.provider = providers[int(choice) - 1]
        except (ValueError, IndexError):
            self.provider = "gmail"
        self.sender    = EmailSender(self.provider)
        self.scheduler = EmailScheduler(self.sender.send)
        self.sender.configure_credentials()
        print(f"\n{C.WHITE}Testing connection…{C.RESET}")
        self.sender.test_connection()

    # ════════════════════════════════════════════════════════
    #  2. Send Single Email
    # ════════════════════════════════════════════════════════
    def send_single_email(self):
        if not self._require_sender():
            return
        self._print_separator("SEND SINGLE EMAIL")

        to_email = input("To: ").strip().lower()
        subject  = input("Subject: ").strip()

        # Optional template
        use_tpl = input("Use a template? (y/n): ").strip().lower() == "y"
        if use_tpl:
            self.tpl_mgr.show_templates()
            tpl_name = input("Template name: ").strip()
            tpl = self.tpl_mgr.load_template(tpl_name)
            if not tpl:
                print(f"{C.RED}✘ Template not found.{C.RESET}")
                return
            # Collect placeholders
            import re
            tokens = set(re.findall(r"\{(\w+)\}", tpl["body"] + tpl["subject"]))
            tokens.discard("name"); tokens.discard("company")
            contact = {"name": input("Recipient name: ").strip(),
                       "company": input("Company: ").strip()}
            for t in tokens:
                contact[t] = input(f"Value for {{{t}}}: ").strip()
            personalised = self.tpl_mgr.personalize(tpl, contact)
            subject = personalised["subject"]
            body    = personalised["body"]
            is_html = personalised["html"]
        else:
            print("Message body (type END on new line to finish):")
            lines = []
            while True:
                line = input()
                if line.strip() == "END":
                    break
                lines.append(line)
            body    = "\n".join(lines)
            is_html = False

        # Optional attachment
        attachments = self._prompt_attachments()

        print(f"\n{C.WHITE}Sending to {to_email}…{C.RESET}")
        ok, err = self.sender.send(
            to_email=to_email, subject=subject,
            body=body, html=is_html, attachments=attachments,
        )
        if ok:
            print(f"{C.GREEN}✔ Email sent successfully!{C.RESET}")
        else:
            print(f"{C.RED}✘ Failed: {err}{C.RESET}")
        self.history.record(email=to_email, subject=subject,
                            status="Sent" if ok else "Failed", error=err)

    # ════════════════════════════════════════════════════════
    #  3. Load Contacts
    # ════════════════════════════════════════════════════════
    def load_contacts(self):
        self._print_separator("LOAD CONTACTS")
        print(f"\n{C.WHITE}Options:{C.RESET}")
        print("  1. Load from CSV file")
        print("  2. Load from JSON file")
        print("  3. Add single contact manually")
        print("  4. Show loaded contacts")
        print("  5. Use sample contacts")
        choice = input("\nChoice: ").strip()

        if choice == "1":
            path = input("CSV file path: ").strip().strip('"')
            self.contact_mgr.load_csv(path)
        elif choice == "2":
            path = input("JSON file path: ").strip().strip('"')
            self.contact_mgr.load_json(path)
        elif choice == "3":
            self.contact_mgr.add_manual()
        elif choice == "4":
            self.contact_mgr.show_contacts()
        elif choice == "5":
            csv_path = os.path.join(DATA_DIR, "contacts.csv")
            self.contact_mgr.load_csv(csv_path)

    # ════════════════════════════════════════════════════════
    #  4. Choose / Manage Templates
    # ════════════════════════════════════════════════════════
    def manage_templates(self):
        self._print_separator("TEMPLATES")
        print(f"\n{C.WHITE}Options:{C.RESET}")
        print("  1. View all templates")
        print("  2. Preview a template")
        print("  3. Create new template")
        choice = input("\nChoice: ").strip()

        if choice == "1":
            self.tpl_mgr.show_templates()
        elif choice == "2":
            self.tpl_mgr.show_templates()
            name = input("Template name to preview: ").strip()
            tpl  = self.tpl_mgr.load_template(name)
            if tpl:
                print(f"\n{C.CYAN}Subject:{C.RESET} {tpl['subject']}")
                print(f"{C.CYAN}Type   :{C.RESET} {'HTML' if tpl['html'] else 'Plain Text'}")
                print(f"{C.CYAN}Body   :{C.RESET}\n{tpl['body'][:500]}…")
            else:
                print(f"{C.RED}Template not found.{C.RESET}")
        elif choice == "3":
            self.tpl_mgr.create_template()

    # ════════════════════════════════════════════════════════
    #  5. Bulk Send
    # ════════════════════════════════════════════════════════
    def bulk_send(self):
        if not self._require_sender():
            return
        if not self._require_contacts():
            return

        self._print_separator("BULK SEND")

        # Pick template
        self.tpl_mgr.show_templates()
        tpl_name = input("\nTemplate name: ").strip()
        tpl = self.tpl_mgr.load_template(tpl_name)
        if not tpl:
            print(f"{C.RED}✘ Template not found.{C.RESET}")
            return

        # Optional attachments
        attachments = self._prompt_attachments()

        # Delay between sends
        delay = float(input("Delay between emails in seconds [1]: ").strip() or "1")

        contacts = self.contact_mgr.contacts
        print(f"\n{C.WHITE}Sending to {len(contacts)} contacts…{C.RESET}")
        print(f"{'─'*55}")

        sent_ok = 0
        sent_fail = 0

        for idx, contact in enumerate(contacts, 1):
            to_email = contact.get("email", "")
            personalised = self.tpl_mgr.personalize(tpl, contact)
            subject  = personalised["subject"]
            body     = personalised["body"]
            is_html  = personalised["html"]

            print(f"  [{idx:>3}/{len(contacts)}] {to_email:<35} ", end="", flush=True)
            ok, err = self.sender.send(
                to_email=to_email, subject=subject,
                body=body, html=is_html, attachments=attachments,
            )
            if ok:
                print(f"{C.GREEN}✔ Sent{C.RESET}")
                sent_ok += 1
            else:
                print(f"{C.RED}✘ Failed: {err}{C.RESET}")
                sent_fail += 1

            self.history.record(email=to_email, subject=subject,
                                status="Sent" if ok else "Failed", error=err)

            if idx < len(contacts):
                time.sleep(delay)

        print(f"\n{C.CYAN}{'─'*55}")
        print(f"  ✅ Sent: {C.GREEN}{sent_ok}{C.RESET}  |  ❌ Failed: {C.RED}{sent_fail}{C.RESET}")
        print(f"{C.CYAN}{'─'*55}{C.RESET}")

    # ════════════════════════════════════════════════════════
    #  6. View History
    # ════════════════════════════════════════════════════════
    def view_history(self):
        self._print_separator("EMAIL HISTORY")
        print(f"\n{C.WHITE}Options:{C.RESET}")
        print("  1. View recent history")
        print("  2. Show statistics")
        print("  3. Export history to CSV")
        print("  4. Clear history")
        choice = input("\nChoice: ").strip()

        if choice == "1":
            limit = input("How many records? [50]: ").strip()
            self.history.show(int(limit) if limit.isdigit() else 50)
        elif choice == "2":
            self.history.stats()
        elif choice == "3":
            path = input("Export path [history_export.csv]: ").strip() or "history_export.csv"
            self.history.export_csv(path)
        elif choice == "4":
            self.history.clear()

    # ════════════════════════════════════════════════════════
    #  7. Schedule Email (Bonus)
    # ════════════════════════════════════════════════════════
    def schedule_email(self):
        if not self._require_sender():
            return
        self._print_separator("SCHEDULE EMAIL")

        to_email = input("To: ").strip().lower()
        self.tpl_mgr.show_templates()
        tpl_name = input("Template name: ").strip()
        tpl = self.tpl_mgr.load_template(tpl_name)
        if not tpl:
            print(f"{C.RED}✘ Template not found.{C.RESET}")
            return

        contact = {
            "name":    input("Recipient name: ").strip(),
            "company": input("Company: ").strip(),
            "email":   to_email,
        }
        personalised = self.tpl_mgr.personalize(tpl, contact)
        send_at = input("Send at (YYYY-MM-DD HH:MM): ").strip()

        self.scheduler.schedule(
            to_email    = to_email,
            subject     = personalised["subject"],
            body        = personalised["body"],
            html        = personalised["html"],
            send_at     = send_at,
        )
        self.scheduler.show_scheduled()

    # ════════════════════════════════════════════════════════
    #  Attachment Helper
    # ════════════════════════════════════════════════════════
    def _prompt_attachments(self) -> list[str]:
        add_att = input("Attach files? (y/n): ").strip().lower() == "y"
        if not add_att:
            return []
        attachments = []
        print(f"  Files in attachments folder: "
              f"{', '.join(os.listdir(ATTACHMENTS_DIR)) or 'none'}")
        while True:
            path = input("  File path (or Enter to stop): ").strip().strip('"')
            if not path:
                break
            # Try relative to attachments dir first
            full = os.path.join(ATTACHMENTS_DIR, path) if not os.path.isabs(path) else path
            if os.path.exists(full):
                attachments.append(full)
                print(f"  {C.GREEN}✔ Added: {os.path.basename(full)}{C.RESET}")
            else:
                print(f"  {C.RED}✘ Not found: {full}{C.RESET}")
        return attachments

    # ════════════════════════════════════════════════════════
    #  Main Menu Loop
    # ════════════════════════════════════════════════════════
    def run(self):
        while True:
            clear()
            print(BANNER)

            # Status bar
            cred_status = (f"{C.GREEN}✔ {self.sender.sender_email}{C.RESET}"
                           if self.sender and self.sender.sender_email
                           else f"{C.RED}✘ Not configured{C.RESET}")
            cont_status = (f"{C.GREEN}✔ {len(self.contact_mgr.contacts)} contacts{C.RESET}"
                           if self.contact_mgr.contacts
                           else f"{C.YELLOW}✘ No contacts{C.RESET}")
            print(f"  📧 Account : {cred_status}   |   👥 Contacts : {cont_status}")
            print()

            print(f"{C.WHITE}{'─'*45}{C.RESET}")
            print(f"  {C.CYAN}1.{C.RESET} ⚙  Configure Email Credentials")
            print(f"  {C.CYAN}2.{C.RESET} ✉  Send Single Email")
            print(f"  {C.CYAN}3.{C.RESET} 👥 Load Contacts (CSV / JSON)")
            print(f"  {C.CYAN}4.{C.RESET} 📝 Manage Templates")
            print(f"  {C.CYAN}5.{C.RESET} 🚀 Bulk Send")
            print(f"  {C.CYAN}6.{C.RESET} 📊 View Email History")
            print(f"  {C.CYAN}7.{C.RESET} ⏰ Schedule Email (Bonus)")
            print(f"  {C.CYAN}8.{C.RESET} 🔍 Show Loaded Contacts")
            print(f"  {C.RED}0.{C.RESET} 🚪 Exit")
            print(f"{C.WHITE}{'─'*45}{C.RESET}")

            choice = input(f"\n{C.BOLD}Enter choice: {C.RESET}").strip()

            if   choice == "1": self.configure_credentials()
            elif choice == "2": self.send_single_email()
            elif choice == "3": self.load_contacts()
            elif choice == "4": self.manage_templates()
            elif choice == "5": self.bulk_send()
            elif choice == "6": self.view_history()
            elif choice == "7": self.schedule_email()
            elif choice == "8": self.contact_mgr.show_contacts()
            elif choice == "0":
                print(f"\n{C.CYAN}Goodbye! 👋{C.RESET}\n")
                sys.exit(0)
            else:
                print(f"{C.RED}✘ Invalid option.{C.RESET}")

            pause()


# ── Entry point ───────────────────────────────────────────────
if __name__ == "__main__":
    app = BulkEmailApp()
    app.run()