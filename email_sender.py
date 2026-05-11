# ============================================================
#  email_sender.py — Core SMTP Email Engine
# ============================================================

import smtplib
import time
import os
import mimetypes
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.base      import MIMEBase
from email              import encoders
from config import SMTP_PROVIDERS, MAX_RETRIES, RETRY_DELAY_SEC, C


class EmailSender:
    """Handles SMTP connections and email dispatch with retry logic."""

    def __init__(self, provider: str = "gmail"):
        self.provider    = provider.lower()
        self.smtp_host   = ""
        self.smtp_port   = 587
        self.sender_email = ""
        self.password    = ""
        self._connection = None
        self._configure_provider()

    # ── Provider config ──────────────────────────────────────
    def _configure_provider(self):
        cfg = SMTP_PROVIDERS.get(self.provider, SMTP_PROVIDERS["gmail"])
        self.smtp_host = cfg["host"]
        self.smtp_port = cfg["port"]

    # ── Login prompt ─────────────────────────────────────────
    def configure_credentials(self):
        import getpass
        print(f"\n{C.CYAN}{'─'*45}")
        print("       EMAIL CREDENTIALS")
        print(f"{'─'*45}{C.RESET}")
        print(f"Provider: {C.BOLD}{self.provider.upper()}{C.RESET}")
        if self.provider == "custom":
            self.smtp_host = input("SMTP Host: ").strip()
            self.smtp_port = int(input("SMTP Port [587]: ").strip() or 587)
        self.sender_email = input("Your Email: ").strip().lower()
        self.password     = getpass.getpass("App Password: ")

    # ── Test connection ──────────────────────────────────────
    def test_connection(self) -> bool:
        try:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10)
            server.starttls()
            server.login(self.sender_email, self.password)
            server.quit()
            print(f"{C.GREEN}✔ Connection successful!{C.RESET}")
            return True
        except smtplib.SMTPAuthenticationError:
            print(f"{C.RED}✘ Authentication failed. Check credentials / app password.{C.RESET}")
        except smtplib.SMTPConnectError as e:
            print(f"{C.RED}✘ Connection error: {e}{C.RESET}")
        except Exception as e:
            print(f"{C.RED}✘ Error: {e}{C.RESET}")
        return False

    # ── Build MIME message ───────────────────────────────────
    def _build_message(self, *, to_email: str, subject: str,
                       body: str, html: bool = False,
                       attachments: list[str] | None = None) -> MIMEMultipart:
        msg = MIMEMultipart("mixed")
        msg["From"]    = self.sender_email
        msg["To"]      = to_email
        msg["Subject"] = subject

        mime_type = "html" if html else "plain"
        msg.attach(MIMEText(body, mime_type, "utf-8"))

        # ── Attachments ──────────────────────────────────────
        for filepath in (attachments or []):
            if not os.path.exists(filepath):
                print(f"  {C.YELLOW}⚠ Attachment not found: {filepath}{C.RESET}")
                continue
            ctype, _ = mimetypes.guess_type(filepath)
            maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
            with open(filepath, "rb") as f:
                part = MIMEBase(maintype, subtype)
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={os.path.basename(filepath)}",
            )
            msg.attach(part)

        return msg

    # ── Send single email (with retries) ─────────────────────
    def send(self, *, to_email: str, subject: str, body: str,
             html: bool = False,
             attachments: list[str] | None = None) -> tuple[bool, str]:
        """
        Returns (success: bool, error_message: str)
        """
        msg = self._build_message(
            to_email=to_email, subject=subject,
            body=body, html=html, attachments=attachments,
        )

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=15)
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.sender_email, self.password)
                server.sendmail(self.sender_email, to_email, msg.as_string())
                server.quit()
                return True, ""
            except smtplib.SMTPRecipientsRefused:
                return False, "Recipient refused by server."
            except smtplib.SMTPAuthenticationError:
                return False, "Authentication failed."
            except smtplib.SMTPDataError as e:
                return False, f"SMTP data error: {e}"
            except Exception as e:
                err = str(e)
                if attempt < MAX_RETRIES:
                    print(f"  {C.YELLOW}⚠ Attempt {attempt} failed: {err}. "
                          f"Retrying in {RETRY_DELAY_SEC}s…{C.RESET}")
                    time.sleep(RETRY_DELAY_SEC)
                else:
                    return False, err

        return False, "Max retries exceeded."