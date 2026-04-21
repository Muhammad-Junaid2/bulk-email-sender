#!/usr/bin/env python3
"""
Automated Bulk Email Sender with Templates
A CLI-based system to send personalized bulk emails using SMTP.
"""

import smtplib
import ssl
import json
import csv
import os
import sys
import time
import re
import logging
import schedule
import threading
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from colorama import init, Fore, Style, Back

# Initialize colorama for cross-platform colored output
init(autoreset=True)

# ─────────────────────────────────────────────
# Configuration & Paths
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "templates"
DATA_DIR = BASE_DIR / "data"
HISTORY_DIR = BASE_DIR / "history"
ATTACHMENTS_DIR = BASE_DIR / "attachments"
HISTORY_FILE = HISTORY_DIR / "email_history.json"
CONFIG_FILE = BASE_DIR / "config.json"

# Ensure directories exist
for d in [TEMPLATES_DIR, DATA_DIR, HISTORY_DIR, ATTACHMENTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Logging setup
logging.basicConfig(
    filename=BASE_DIR / "email_sender.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ─────────────────────────────────────────────
# Utility Functions
# ─────────────────────────────────────────────
def banner():
    print(f"""
{Fore.CYAN}{Style.BRIGHT}╔══════════════════════════════════════════════════════╗
║        📧  Bulk Email Sender Pro  v1.0                ║
║        Automated | Personalized | Tracked             ║
╚══════════════════════════════════════════════════════╝{Style.RESET_ALL}
""")

def print_success(msg): print(f"{Fore.GREEN}✅ {msg}{Style.RESET_ALL}")
def print_error(msg):   print(f"{Fore.RED}❌ {msg}{Style.RESET_ALL}")
def print_info(msg):    print(f"{Fore.CYAN}ℹ️  {msg}{Style.RESET_ALL}")
def print_warn(msg):    print(f"{Fore.YELLOW}⚠️  {msg}{Style.RESET_ALL}")

def is_valid_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))

def load_history() -> list:
    """Load email history from JSON file."""
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_history(record: dict):
    """Append a record to email history."""
    history = load_history()
    history.append(record)
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)

def load_config() -> dict:
    """Load saved SMTP configuration."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_config(config: dict):
    """Save SMTP configuration (excluding password)."""
    safe_config = {k: v for k, v in config.items() if k != 'password'}
    with open(CONFIG_FILE, 'w') as f:
        json.dump(safe_config, f, indent=2)

# ─────────────────────────────────────────────
# SMTP Connection Manager
# ─────────────────────────────────────────────
class SMTPManager:
    PROVIDERS = {
        "1": {"name": "Gmail",       "host": "smtp.gmail.com",      "port": 587},
        "2": {"name": "Outlook",     "host": "smtp.office365.com",  "port": 587},
        "3": {"name": "Yahoo",       "host": "smtp.mail.yahoo.com", "port": 587},
        "4": {"name": "Custom",      "host": "",                    "port": 587},
    }

    def __init__(self):
        self.config = {}
        self.server = None

    def configure(self):
        """Interactive SMTP configuration."""
        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  📮  SMTP Configuration")
        print(f"{'─'*50}{Style.RESET_ALL}")

        saved = load_config()
        if saved:
            print_info(f"Found saved config for: {saved.get('email', 'N/A')}")
            use_saved = input("  Use saved configuration? (y/n): ").strip().lower()
            if use_saved == 'y':
                self.config = saved
                self.config['password'] = input("  Enter your App Password: ").strip()
                return True

        print("\n  Select Email Provider:")
        for k, v in self.PROVIDERS.items():
            print(f"    {k}. {v['name']}")

        choice = input("\n  Choice [1]: ").strip() or "1"
        provider = self.PROVIDERS.get(choice, self.PROVIDERS["1"])

        self.config['smtp_host'] = provider['host']
        self.config['smtp_port'] = provider['port']

        if choice == "4":
            self.config['smtp_host'] = input("  SMTP Host: ").strip()
            self.config['smtp_port'] = int(input("  SMTP Port [587]: ").strip() or "587")

        self.config['email'] = input(f"\n  Sender Email: ").strip().lower()
        if not is_valid_email(self.config['email']):
            print_error("Invalid email address.")
            return False

        self.config['name'] = input("  Sender Name: ").strip()
        self.config['password'] = input("  App Password: ").strip()

        save_config(self.config)
        print_success("Configuration saved!")
        return True

    def connect(self) -> bool:
        """Establish SMTP connection."""
        try:
            context = ssl.create_default_context()
            self.server = smtplib.SMTP(self.config['smtp_host'], self.config['smtp_port'])
            self.server.ehlo()
            self.server.starttls(context=context)
            self.server.login(self.config['email'], self.config['password'])
            logging.info(f"SMTP connected as {self.config['email']}")
            return True
        except smtplib.SMTPAuthenticationError:
            print_error("Authentication failed. Check email/app password.")
            logging.error("SMTP auth failed")
            return False
        except smtplib.SMTPConnectError:
            print_error("Connection failed. Check host/port.")
            logging.error("SMTP connect error")
            return False
        except Exception as e:
            print_error(f"SMTP error: {e}")
            logging.error(f"SMTP error: {e}")
            return False

    def disconnect(self):
        """Close SMTP connection."""
        if self.server:
            try:
                self.server.quit()
            except:
                pass

    def is_connected(self) -> bool:
        """Check if SMTP connection is alive."""
        try:
            status = self.server.noop()[0]
            return status == 250
        except:
            return False

    def reconnect(self) -> bool:
        """Reconnect to SMTP server."""
        self.disconnect()
        return self.connect()

# ─────────────────────────────────────────────
# Template Manager
# ─────────────────────────────────────────────
class TemplateManager:
    def __init__(self):
        self.templates = {}
        self._create_sample_templates()
        self.load_all()

    def _create_sample_templates(self):
        """Create sample templates if none exist."""
        samples = {
            "welcome.json": {
                "name": "Welcome Email",
                "subject": "Welcome to {company}, {name}! 🎉",
                "body_text": "Dear {name},\n\nWelcome to {company}! We're thrilled to have you with us.\n\nYour account has been set up and you're all ready to go.\n\nBest regards,\nThe {company} Team",
                "body_html": """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><style>
  body {{ font-family: Arial, sans-serif; background: #f4f4f4; margin: 0; padding: 20px; }}
  .container {{ background: white; max-width: 600px; margin: auto; border-radius: 10px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
  .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 40px 30px; text-align: center; }}
  .header h1 {{ margin: 0; font-size: 28px; }}
  .body {{ padding: 30px; color: #333; line-height: 1.6; }}
  .body h2 {{ color: #667eea; }}
  .cta {{ background: #667eea; color: white; padding: 14px 28px; border-radius: 6px; text-decoration: none; display: inline-block; margin: 20px 0; font-weight: bold; }}
  .footer {{ background: #f9f9f9; padding: 20px; text-align: center; color: #999; font-size: 12px; border-top: 1px solid #eee; }}
</style></head>
<body>
  <div class="container">
    <div class="header">
      <h1>🎉 Welcome to {company}!</h1>
    </div>
    <div class="body">
      <h2>Hello, {name}!</h2>
      <p>We're absolutely thrilled to have you join us at <strong>{company}</strong>.</p>
      <p>Your account is ready and waiting for you. Here's what you can do next:</p>
      <ul>
        <li>✅ Complete your profile</li>
        <li>✅ Explore our features</li>
        <li>✅ Connect with the community</li>
      </ul>
      <a href="#" class="cta">Get Started Now →</a>
      <p>If you have any questions, don't hesitate to reach out. We're here to help!</p>
      <p>Warm regards,<br><strong>The {company} Team</strong></p>
    </div>
    <div class="footer">© 2025 {company}. All rights reserved.</div>
  </div>
</body></html>""",
                "placeholders": ["{name}", "{company}"]
            },
            "newsletter.json": {
                "name": "Newsletter",
                "subject": "{company} Monthly Newsletter — {month} Edition",
                "body_text": "Hi {name},\n\nHere's your monthly update from {company} for {month}.\n\n[CONTENT HERE]\n\nStay awesome!\n— {company} Team",
                "body_html": """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><style>
  body {{ font-family: Georgia, serif; background: #fff8f0; margin: 0; padding: 20px; }}
  .container {{ background: white; max-width: 600px; margin: auto; border-radius: 8px; overflow: hidden; border: 1px solid #e0e0e0; }}
  .header {{ background: #ff6b35; color: white; padding: 30px; text-align: center; }}
  .header h1 {{ margin: 0; font-size: 24px; letter-spacing: 2px; text-transform: uppercase; }}
  .body {{ padding: 30px; color: #444; line-height: 1.7; }}
  .divider {{ height: 3px; background: linear-gradient(to right, #ff6b35, #f7931e); margin: 20px 0; }}
  .footer {{ background: #333; color: #ccc; padding: 20px; text-align: center; font-size: 12px; }}
</style></head>
<body>
  <div class="container">
    <div class="header">
      <h1>📰 {company} Newsletter</h1>
      <p style="margin:5px 0 0; opacity:0.9;">{month} Edition</p>
    </div>
    <div class="body">
      <p>Hi <strong>{name}</strong>,</p>
      <p>Welcome to your monthly roundup from <strong>{company}</strong>!</p>
      <div class="divider"></div>
      <h3>🌟 This Month's Highlights</h3>
      <p>[Your newsletter content goes here...]</p>
      <div class="divider"></div>
      <p>Thanks for being part of our community!</p>
      <p>Best,<br><strong>The {company} Team</strong></p>
    </div>
    <div class="footer">© 2025 {company} | <a href="#" style="color:#ff6b35;">Unsubscribe</a></div>
  </div>
</body></html>""",
                "placeholders": ["{name}", "{company}", "{month}"]
            },
            "promo.json": {
                "name": "Promotional Offer",
                "subject": "🔥 Exclusive Offer for {name} — {discount}% OFF!",
                "body_text": "Hey {name},\n\nWe have an exclusive {discount}% discount just for you at {company}!\n\nUse code: {code}\nValid until: {expiry}\n\nDon't miss out!\n— {company}",
                "body_html": """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><style>
  body {{ font-family: Arial, sans-serif; background: #1a1a2e; margin: 0; padding: 20px; }}
  .container {{ max-width: 600px; margin: auto; border-radius: 12px; overflow: hidden; }}
  .header {{ background: linear-gradient(135deg, #f7971e, #ffd200); padding: 40px 30px; text-align: center; }}
  .header h1 {{ margin: 0; font-size: 48px; color: #1a1a2e; font-weight: 900; }}
  .header p {{ color: #333; font-size: 18px; margin: 5px 0 0; }}
  .body {{ background: white; padding: 30px; text-align: center; }}
  .code-box {{ background: #f0f0f0; border: 2px dashed #f7971e; border-radius: 8px; padding: 15px; margin: 20px auto; max-width: 200px; }}
  .code {{ font-size: 24px; font-weight: bold; color: #f7971e; letter-spacing: 3px; }}
  .expiry {{ color: #e74c3c; font-size: 13px; margin-top: 5px; }}
  .cta {{ background: #f7971e; color: white; padding: 16px 40px; border-radius: 50px; text-decoration: none; font-size: 18px; font-weight: bold; display: inline-block; margin: 20px 0; }}
  .footer {{ background: #1a1a2e; color: #666; padding: 15px; text-align: center; font-size: 11px; }}
</style></head>
<body>
  <div class="container">
    <div class="header">
      <h1>🔥 {discount}%<br>OFF</h1>
      <p>Exclusive deal just for you, {name}!</p>
    </div>
    <div class="body">
      <p>Hey <strong>{name}</strong>, <strong>{company}</strong> has a special deal for you!</p>
      <div class="code-box">
        <div class="code">{code}</div>
        <div class="expiry">⏰ Expires: {expiry}</div>
      </div>
      <a href="#" class="cta">Claim Your Discount →</a>
      <p style="color:#999; font-size:12px;">Offer available for a limited time only.</p>
    </div>
    <div class="footer">© 2025 {company}</div>
  </div>
</body></html>""",
                "placeholders": ["{name}", "{company}", "{discount}", "{code}", "{expiry}"]
            }
        }

        for filename, data in samples.items():
            path = TEMPLATES_DIR / filename
            if not path.exists():
                with open(path, 'w') as f:
                    json.dump(data, f, indent=2)

    def load_all(self):
        """Load all templates from directory."""
        self.templates = {}
        for file in TEMPLATES_DIR.glob("*.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.templates[file.stem] = data
            except json.JSONDecodeError:
                print_warn(f"Skipping invalid template: {file.name}")

    def list_templates(self):
        """Display all available templates."""
        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  📄  Available Templates")
        print(f"{'─'*50}{Style.RESET_ALL}")
        if not self.templates:
            print_warn("No templates found.")
            return

        for i, (key, tmpl) in enumerate(self.templates.items(), 1):
            placeholders = ', '.join(tmpl.get('placeholders', []))
            print(f"  {Fore.YELLOW}{i}.{Style.RESET_ALL} {tmpl['name']}")
            print(f"     Subject: {tmpl['subject'][:60]}...")
            print(f"     Fields : {placeholders or 'None'}")
            print()

    def select_template(self) -> Optional[dict]:
        """Let user select a template."""
        self.list_templates()
        if not self.templates:
            return None

        keys = list(self.templates.keys())
        try:
            idx = int(input("  Select template number: ").strip()) - 1
            if 0 <= idx < len(keys):
                return self.templates[keys[idx]]
            else:
                print_error("Invalid selection.")
                return None
        except ValueError:
            print_error("Please enter a number.")
            return None

    def create_template(self):
        """Interactively create a new template."""
        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  ✏️   Create New Template")
        print(f"{'─'*50}{Style.RESET_ALL}")

        name = input("  Template name: ").strip()
        subject = input("  Email subject (use {name}, {company}, etc.): ").strip()

        print(f"\n  {Fore.YELLOW}Enter email body (plain text).")
        print(f"  Type 'END' on a new line when done:{Style.RESET_ALL}")
        lines = []
        while True:
            line = input()
            if line.strip() == 'END':
                break
            lines.append(line)
        body_text = '\n'.join(lines)

        # Auto-detect placeholders
        placeholders = re.findall(r'\{[a-z_]+\}', subject + body_text)
        placeholders = list(set(placeholders))

        template_data = {
            "name": name,
            "subject": subject,
            "body_text": body_text,
            "body_html": f"<html><body><pre style='font-family:Arial'>{body_text}</pre></body></html>",
            "placeholders": placeholders
        }

        filename = re.sub(r'[^a-z0-9_]', '_', name.lower()) + ".json"
        filepath = TEMPLATES_DIR / filename

        with open(filepath, 'w') as f:
            json.dump(template_data, f, indent=2)

        self.load_all()
        print_success(f"Template '{name}' saved as {filename}")

    def personalize(self, template: dict, contact: dict) -> tuple:
        """Replace placeholders with contact data."""
        subject = template['subject']
        body_text = template['body_text']
        body_html = template.get('body_html', body_text)

        for key, value in contact.items():
            placeholder = f"{{{key}}}"
            subject = subject.replace(placeholder, str(value))
            body_text = body_text.replace(placeholder, str(value))
            body_html = body_html.replace(placeholder, str(value))

        return subject, body_text, body_html

# ─────────────────────────────────────────────
# Contact Manager
# ─────────────────────────────────────────────
class ContactManager:
    def __init__(self):
        self.contacts = []
        self._create_sample_files()

    def _create_sample_files(self):
        """Create sample CSV and JSON contact files."""
        csv_path = DATA_DIR / "contacts_sample.csv"
        json_path = DATA_DIR / "contacts_sample.json"

        if not csv_path.exists():
            with open(csv_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['name', 'email', 'company', 'month', 'discount', 'code', 'expiry'])
                writer.writeheader()
                writer.writerows([
                    {'name': 'Ali Hassan',    'email': 'ali@example.com',    'company': 'HK Academy', 'month': 'January', 'discount': '20', 'code': 'ALI20',    'expiry': '2025-02-28'},
                    {'name': 'Sara Khan',     'email': 'sara@example.com',   'company': 'HK Academy', 'month': 'January', 'discount': '15', 'code': 'SARA15',   'expiry': '2025-02-28'},
                    {'name': 'Bilal Ahmed',   'email': 'bilal@example.com',  'company': 'TechCorp',   'month': 'January', 'discount': '25', 'code': 'BILAL25',  'expiry': '2025-02-28'},
                    {'name': 'Fatima Zahra',  'email': 'fatima@example.com', 'company': 'HK Academy', 'month': 'January', 'discount': '10', 'code': 'FATIMA10', 'expiry': '2025-02-28'},
                    {'name': 'Omar Sheikh',   'email': 'omar@example.com',   'company': 'StartupXY',  'month': 'January', 'discount': '30', 'code': 'OMAR30',   'expiry': '2025-02-28'},
                ])

        if not json_path.exists():
            data = [
                {"name": "Ali Hassan",   "email": "ali@example.com",    "company": "HK Academy", "role": "Student"},
                {"name": "Sara Khan",    "email": "sara@example.com",   "company": "HK Academy", "role": "Instructor"},
                {"name": "Bilal Ahmed",  "email": "bilal@example.com",  "company": "TechCorp",   "role": "Manager"},
            ]
            with open(json_path, 'w') as f:
                json.dump(data, f, indent=2)

    def load_from_csv(self, filepath: str) -> list:
        """Load contacts from CSV file."""
        contacts = []
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Normalize email to lowercase
                    if 'email' in row:
                        row['email'] = row['email'].strip().lower()
                    if is_valid_email(row.get('email', '')):
                        contacts.append(dict(row))
                    else:
                        print_warn(f"Skipping invalid email: {row.get('email', 'N/A')}")
            print_success(f"Loaded {len(contacts)} contacts from CSV.")
        except FileNotFoundError:
            print_error(f"File not found: {filepath}")
        except Exception as e:
            print_error(f"Error reading CSV: {e}")
        return contacts

    def load_from_json(self, filepath: str) -> list:
        """Load contacts from JSON file."""
        contacts = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        if 'email' in item:
                            item['email'] = item['email'].strip().lower()
                        if is_valid_email(item.get('email', '')):
                            contacts.append(item)
                        else:
                            print_warn(f"Skipping invalid email: {item.get('email', 'N/A')}")
            print_success(f"Loaded {len(contacts)} contacts from JSON.")
        except FileNotFoundError:
            print_error(f"File not found: {filepath}")
        except Exception as e:
            print_error(f"Error reading JSON: {e}")
        return contacts

    def interactive_load(self) -> list:
        """Interactive contact loading menu."""
        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  📂  Load Contacts")
        print(f"{'─'*50}{Style.RESET_ALL}")

        # Show available files
        csv_files = list(DATA_DIR.glob("*.csv"))
        json_files = list(DATA_DIR.glob("*.json"))
        all_files = csv_files + json_files

        if all_files:
            print("  Available files in /data:")
            for i, f in enumerate(all_files, 1):
                print(f"    {i}. {f.name}")
            print()

        filepath = input("  Enter file path (or number from list above): ").strip()

        # Allow selecting by number
        try:
            idx = int(filepath) - 1
            if 0 <= idx < len(all_files):
                filepath = str(all_files[idx])
        except ValueError:
            pass

        if not os.path.exists(filepath):
            filepath = str(DATA_DIR / filepath)

        if filepath.lower().endswith('.csv'):
            return self.load_from_csv(filepath)
        elif filepath.lower().endswith('.json'):
            return self.load_from_json(filepath)
        else:
            print_error("Unsupported file format. Use CSV or JSON.")
            return []

# ─────────────────────────────────────────────
# Email Builder
# ─────────────────────────────────────────────
class EmailBuilder:
    def __init__(self, smtp_manager: SMTPManager):
        self.smtp = smtp_manager

    def build_message(self, to_email: str, to_name: str, subject: str,
                      body_text: str, body_html: str,
                      attachments: list = None) -> MIMEMultipart:
        """Build MIME email message."""
        msg = MIMEMultipart('alternative')
        msg['From'] = f"{self.smtp.config.get('name', '')} <{self.smtp.config['email']}>"
        msg['To'] = to_email
        msg['Subject'] = subject

        # Attach plain text and HTML parts
        msg.attach(MIMEText(body_text, 'plain', 'utf-8'))
        msg.attach(MIMEText(body_html, 'html', 'utf-8'))

        # Add attachments
        if attachments:
            msg_mixed = MIMEMultipart('mixed')
            msg_mixed['From'] = msg['From']
            msg_mixed['To'] = msg['To']
            msg_mixed['Subject'] = msg['Subject']
            msg_mixed.attach(msg)

            for filepath in attachments:
                try:
                    with open(filepath, 'rb') as f:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', 'attachment',
                                        filename=os.path.basename(filepath))
                        msg_mixed.attach(part)
                except FileNotFoundError:
                    print_warn(f"Attachment not found: {filepath}")

            return msg_mixed

        return msg

    def send_single(self, to_email: str, to_name: str, subject: str,
                    body_text: str, body_html: str,
                    attachments: list = None, retries: int = 3) -> bool:
        """Send a single email with retry logic."""
        for attempt in range(1, retries + 1):
            try:
                # Reconnect if needed
                if not self.smtp.is_connected():
                    print_info("Reconnecting to SMTP...")
                    if not self.smtp.reconnect():
                        return False

                msg = self.build_message(to_email, to_name, subject,
                                         body_text, body_html, attachments)
                self.smtp.server.sendmail(self.smtp.config['email'], to_email, msg.as_string())
                logging.info(f"Email sent to {to_email} | Subject: {subject}")
                return True

            except smtplib.SMTPRecipientsRefused:
                print_error(f"Recipient refused: {to_email}")
                logging.error(f"Recipient refused: {to_email}")
                return False
            except smtplib.SMTPServerDisconnected:
                print_warn(f"Disconnected. Retry {attempt}/{retries}...")
                self.smtp.reconnect()
                time.sleep(2 * attempt)
            except Exception as e:
                print_warn(f"Error sending to {to_email}: {e} (Attempt {attempt}/{retries})")
                logging.error(f"Send error for {to_email}: {e}")
                if attempt < retries:
                    time.sleep(2 * attempt)

        return False

# ─────────────────────────────────────────────
# Bulk Sender
# ─────────────────────────────────────────────
class BulkSender:
    def __init__(self, smtp_manager: SMTPManager, template_manager: TemplateManager):
        self.smtp = smtp_manager
        self.templates = template_manager
        self.builder = EmailBuilder(smtp_manager)

    def send_bulk(self, contacts: list, template: dict,
                  attachments: list = None, delay: float = 1.5):
        """Send bulk emails to all contacts."""
        if not contacts:
            print_error("No contacts loaded.")
            return

        print(f"\n{Fore.CYAN}{'─'*50}")
        print(f"  📤  Sending to {len(contacts)} recipients...")
        print(f"{'─'*50}{Style.RESET_ALL}\n")

        sent = 0
        failed = 0
        failed_list = []

        for i, contact in enumerate(contacts, 1):
            email = contact.get('email', '').strip().lower()
            name = contact.get('name', 'Friend')

            if not is_valid_email(email):
                print_error(f"[{i}/{len(contacts)}] Invalid email: {email}")
                failed += 1
                save_history({
                    "email": email, "name": name,
                    "subject": "N/A", "status": "Failed - Invalid Email",
                    "timestamp": datetime.now().isoformat()
                })
                continue

            subject, body_text, body_html = self.templates.personalize(template, contact)

            print(f"  [{i}/{len(contacts)}] Sending to {Fore.YELLOW}{name}{Style.RESET_ALL} <{email}>...", end=' ')
            success = self.builder.send_single(email, name, subject, body_text, body_html, attachments)

            if success:
                print(f"{Fore.GREEN}✅ Sent{Style.RESET_ALL}")
                sent += 1
                save_history({
                    "email": email, "name": name, "subject": subject,
                    "status": "Sent", "timestamp": datetime.now().isoformat(),
                    "template": template['name']
                })
            else:
                print(f"{Fore.RED}❌ Failed{Style.RESET_ALL}")
                failed += 1
                failed_list.append(contact)
                save_history({
                    "email": email, "name": name, "subject": subject,
                    "status": "Failed", "timestamp": datetime.now().isoformat(),
                    "template": template['name']
                })

            # Delay between emails to avoid rate limiting
            if i < len(contacts):
                time.sleep(delay)

        # Summary
        print(f"\n{Fore.CYAN}{'═'*50}")
        print(f"  📊  BULK SEND SUMMARY")
        print(f"{'═'*50}{Style.RESET_ALL}")
        print(f"  Total   : {len(contacts)}")
        print(f"  {Fore.GREEN}Sent    : {sent}{Style.RESET_ALL}")
        print(f"  {Fore.RED}Failed  : {failed}{Style.RESET_ALL}")

        # Retry failed
        if failed_list:
            retry = input(f"\n  Retry {failed} failed emails? (y/n): ").strip().lower()
            if retry == 'y':
                print_info("Retrying failed emails...")
                time.sleep(3)
                self.send_bulk(failed_list, template, attachments, delay)

    def schedule_send(self, contacts: list, template: dict,
                      attachments: list = None):
        """Schedule bulk email for later."""
        print(f"\n  Schedule Options:")
        print("  1. Send after X minutes")
        print("  2. Send at specific time (HH:MM)")
        choice = input("\n  Choice: ").strip()

        if choice == "1":
            minutes = int(input("  Send after how many minutes? ").strip())
            send_time = datetime.now() + timedelta(minutes=minutes)
            print_info(f"Emails scheduled to send at {send_time.strftime('%H:%M:%S')}")
            time.sleep(minutes * 60)
            self.send_bulk(contacts, template, attachments)

        elif choice == "2":
            time_str = input("  Enter time (HH:MM, 24h): ").strip()
            try:
                hour, minute = map(int, time_str.split(':'))
                now = datetime.now()
                send_time = now.replace(hour=hour, minute=minute, second=0)
                if send_time <= now:
                    send_time += timedelta(days=1)
                wait_secs = (send_time - now).total_seconds()
                print_info(f"Emails scheduled for {send_time.strftime('%Y-%m-%d %H:%M')} ({int(wait_secs//60)} min from now)")

                def run():
                    time.sleep(wait_secs)
                    self.send_bulk(contacts, template, attachments)

                t = threading.Thread(target=run, daemon=True)
                t.start()
                input("  Press Enter to return to menu (sending will continue in background)...")
            except ValueError:
                print_error("Invalid time format.")

# ─────────────────────────────────────────────
# History Viewer
# ─────────────────────────────────────────────
class HistoryViewer:
    def show(self, limit: int = 20):
        """Display email history."""
        history = load_history()

        print(f"\n{Fore.CYAN}{'─'*55}")
        print(f"  📜  Email History (last {min(limit, len(history))} records)")
        print(f"{'─'*55}{Style.RESET_ALL}")

        if not history:
            print_warn("No history found.")
            return

        # Show most recent first
        for record in reversed(history[-limit:]):
            status = record.get('status', 'Unknown')
            color = Fore.GREEN if status == 'Sent' else Fore.RED
            ts = record.get('timestamp', 'N/A')[:19].replace('T', ' ')
            print(f"  {color}●{Style.RESET_ALL} {ts}  |  {record.get('name','?'):<15}  |  {status:<8}  |  {record.get('subject','N/A')[:40]}")

        print(f"\n  Total records: {len(history)}")

        # Stats
        total = len(history)
        sent = sum(1 for r in history if r.get('status') == 'Sent')
        failed = total - sent
        print(f"  Success rate: {Fore.GREEN}{sent/total*100:.1f}%{Style.RESET_ALL} ({sent} sent, {Fore.RED}{failed} failed{Style.RESET_ALL})")

    def export_csv(self):
        """Export history to CSV."""
        history = load_history()
        if not history:
            print_warn("No history to export.")
            return
        out = HISTORY_DIR / f"history_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(out, 'w', newline='') as f:
            if history:
                writer = csv.DictWriter(f, fieldnames=history[0].keys())
                writer.writeheader()
                writer.writerows(history)
        print_success(f"Exported to {out}")

    def clear(self):
        """Clear all history."""
        confirm = input("  Clear ALL history? This cannot be undone. (yes/no): ").strip().lower()
        if confirm == 'yes':
            with open(HISTORY_FILE, 'w') as f:
                json.dump([], f)
            print_success("History cleared.")

# ─────────────────────────────────────────────
# Main Application
# ─────────────────────────────────────────────
class BulkEmailApp:
    def __init__(self):
        self.smtp = SMTPManager()
        self.templates = TemplateManager()
        self.contacts = ContactManager()
        self.bulk_sender = BulkSender(self.smtp, self.templates)
        self.history = HistoryViewer()
        self.loaded_contacts = []
        self.selected_template = None
        self.selected_attachments = []

    def check_connection(self) -> bool:
        """Ensure SMTP is configured and connected."""
        if not self.smtp.config:
            print_warn("No SMTP configuration. Please configure first.")
            if not self.smtp.configure():
                return False
        if not self.smtp.server or not self.smtp.is_connected():
            print_info("Connecting to SMTP server...")
            return self.smtp.connect()
        return True

    def menu_send_single(self):
        """Send a single email."""
        if not self.check_connection():
            return

        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  📨  Send Single Email")
        print(f"{'─'*50}{Style.RESET_ALL}")

        to_email = input("  To Email: ").strip().lower()
        if not is_valid_email(to_email):
            print_error("Invalid email address.")
            return

        to_name = input("  Recipient Name: ").strip() or "Friend"

        # Use template or manual input
        use_template = input("  Use a template? (y/n): ").strip().lower()
        if use_template == 'y' and self.selected_template:
            subject, body_text, body_html = self.templates.personalize(
                self.selected_template, {'name': to_name, 'email': to_email}
            )
            print_info(f"Using template: {self.selected_template['name']}")
        else:
            subject = input("  Subject: ").strip()
            print(f"  Message (type 'END' on new line to finish):")
            lines = []
            while True:
                line = input()
                if line.strip() == 'END':
                    break
                lines.append(line)
            body_text = '\n'.join(lines)
            body_html = f"<html><body><pre>{body_text}</pre></body></html>"

        builder = EmailBuilder(self.smtp)
        print(f"\n  Sending to {to_name} <{to_email}>...", end=' ')
        success = builder.send_single(to_email, to_name, subject, body_text, body_html,
                                       self.selected_attachments)
        if success:
            print_success("Email sent successfully!")
            save_history({"email": to_email, "name": to_name, "subject": subject,
                          "status": "Sent", "timestamp": datetime.now().isoformat()})
        else:
            print_error("Failed to send email.")

    def menu_bulk_send(self):
        """Send bulk emails."""
        if not self.check_connection():
            return

        if not self.loaded_contacts:
            print_warn("No contacts loaded. Loading contacts first...")
            self.loaded_contacts = self.contacts.interactive_load()
            if not self.loaded_contacts:
                return

        if not self.selected_template:
            print_warn("No template selected. Selecting template first...")
            self.selected_template = self.templates.select_template()
            if not self.selected_template:
                return

        print(f"\n  Ready to send '{self.selected_template['name']}' to {len(self.loaded_contacts)} contacts.")
        print(f"  Attachments: {len(self.selected_attachments)} file(s)")

        opt = input("\n  1. Send now\n  2. Schedule for later\n  Choice [1]: ").strip() or "1"
        if opt == "2":
            self.bulk_sender.schedule_send(self.loaded_contacts, self.selected_template,
                                           self.selected_attachments)
        else:
            delay = float(input("  Delay between emails (seconds) [1.5]: ").strip() or "1.5")
            self.bulk_sender.send_bulk(self.loaded_contacts, self.selected_template,
                                       self.selected_attachments, delay)

    def menu_manage_templates(self):
        """Template management sub-menu."""
        while True:
            print(f"\n{Fore.CYAN}{'─'*50}")
            print("  📄  Template Manager")
            print(f"{'─'*50}{Style.RESET_ALL}")
            print("  1. View all templates")
            print("  2. Select active template")
            print("  3. Create new template")
            print("  4. Back to main menu")

            choice = input("\n  Choice: ").strip()
            if choice == "1":
                self.templates.list_templates()
            elif choice == "2":
                self.selected_template = self.templates.select_template()
                if self.selected_template:
                    print_success(f"Active template: {self.selected_template['name']}")
            elif choice == "3":
                self.templates.create_template()
            elif choice == "4":
                break

    def menu_attachments(self):
        """Manage attachments."""
        print(f"\n{Fore.CYAN}{'─'*50}")
        print("  📎  Attachments")
        print(f"{'─'*50}{Style.RESET_ALL}")

        # List files in attachments folder
        files = list(ATTACHMENTS_DIR.iterdir())
        if files:
            print("  Files in /attachments:")
            for i, f in enumerate(files, 1):
                print(f"    {i}. {f.name} ({f.stat().st_size // 1024} KB)")

        self.selected_attachments = []
        print("\n  Enter file paths to attach (comma-separated, or press Enter to skip):")
        print(f"  (Place files in: {ATTACHMENTS_DIR})")
        paths = input("  Paths: ").strip()

        if paths:
            for p in paths.split(','):
                p = p.strip()
                if not os.path.exists(p):
                    p = str(ATTACHMENTS_DIR / p)
                if os.path.exists(p):
                    self.selected_attachments.append(p)
                    print_success(f"Added: {os.path.basename(p)}")
                else:
                    print_warn(f"File not found: {p}")

    def menu_history(self):
        """History sub-menu."""
        while True:
            print(f"\n{Fore.CYAN}{'─'*50}")
            print("  📜  Email History")
            print(f"{'─'*50}{Style.RESET_ALL}")
            print("  1. View recent history")
            print("  2. Export to CSV")
            print("  3. Clear history")
            print("  4. Back")

            choice = input("\n  Choice: ").strip()
            if choice == "1":
                limit = input("  How many records to show? [20]: ").strip()
                self.history.show(int(limit) if limit.isdigit() else 20)
            elif choice == "2":
                self.history.export_csv()
            elif choice == "3":
                self.history.clear()
            elif choice == "4":
                break

    def menu_configure(self):
        """Configure SMTP."""
        self.smtp.configure()
        if self.smtp.config.get('email'):
            print_info("Testing connection...")
            if self.smtp.connect():
                print_success("SMTP connection successful!")
            else:
                print_error("Connection test failed.")

    def status_bar(self):
        """Show current status."""
        email = self.smtp.config.get('email', 'Not configured')
        tmpl = self.selected_template['name'] if self.selected_template else 'None'
        contacts = len(self.loaded_contacts)
        conn = '🟢 Connected' if (self.smtp.server and self.smtp.is_connected()) else '🔴 Not connected'
        print(f"\n  {Fore.YELLOW}Status:{Style.RESET_ALL} {conn}  |  Account: {email}  |  Template: {tmpl}  |  Contacts: {contacts}")

    def run(self):
        """Main application loop."""
        banner()
        print_info("Welcome! Configure SMTP to get started.")

        # Auto-load config if exists
        saved = load_config()
        if saved:
            self.smtp.config = saved
            print_info(f"Loaded saved config for: {saved.get('email', 'N/A')}")

        while True:
            self.status_bar()
            print(f"\n{Fore.CYAN}{'═'*50}")
            print(f"  MAIN MENU")
            print(f"{'═'*50}{Style.RESET_ALL}")
            print("  1. ⚙️   Configure SMTP")
            print("  2. 📂  Load Contacts (CSV/JSON)")
            print("  3. 📄  Manage Templates")
            print("  4. 📎  Add Attachments")
            print("  5. 📨  Send Single Email")
            print("  6. 📤  Send Bulk Emails")
            print("  7. 📜  View Email History")
            print("  8. 🚪  Exit")

            choice = input(f"\n{Fore.CYAN}  ▶ Choice: {Style.RESET_ALL}").strip()

            if choice == "1":
                self.menu_configure()
            elif choice == "2":
                self.loaded_contacts = self.contacts.interactive_load()
            elif choice == "3":
                self.menu_manage_templates()
            elif choice == "4":
                self.menu_attachments()
            elif choice == "5":
                self.menu_send_single()
            elif choice == "6":
                self.menu_bulk_send()
            elif choice == "7":
                self.menu_history()
            elif choice == "8":
                self.smtp.disconnect()
                print(f"\n{Fore.CYAN}  👋  Thank you for using Bulk Email Sender Pro! Goodbye.{Style.RESET_ALL}\n")
                sys.exit(0)
            else:
                print_warn("Invalid choice. Please select 1-8.")


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = BulkEmailApp()
    app.run()
