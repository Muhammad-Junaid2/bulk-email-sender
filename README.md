# 📧 Bulk Email Sender Pro

A powerful Python CLI application for sending personalized bulk emails using SMTP with HTML templates, contact management, and full history tracking.

---

## 🚀 Features

| Feature | Description |
|---|---|
| ✅ Bulk Sending | Send to hundreds of contacts from CSV or JSON |
| ✅ HTML Templates | Beautiful styled email templates with placeholders |
| ✅ Personalization | Dynamic `{name}`, `{company}`, `{discount}` fields |
| ✅ Multi-Provider | Gmail, Outlook, Yahoo, or custom SMTP |
| ✅ Retry Logic | Auto-retry failed emails up to 3 times |
| ✅ History Tracking | JSON history with sent/failed status + timestamps |
| ✅ File Attachments | Attach PDFs, images, or any file |
| ✅ Email Scheduling | Send now or schedule for a future time |
| ✅ Error Handling | Validates emails, handles disconnections gracefully |
| ✅ Colored CLI | Beautiful terminal UI with status indicators |

---

## 📁 Project Structure

```
bulk_email_sender/
├── email_sender.py          # Main application
├── requirements.txt         # Python dependencies
├── config.json              # Saved SMTP config (auto-generated)
├── email_sender.log         # Application logs
│
├── templates/               # Email templates (JSON)
│   ├── welcome.json
│   ├── newsletter.json
│   └── promo.json
│
├── data/                    # Contact lists
│   ├── contacts_sample.csv
│   └── contacts_sample.json
│
├── history/                 # Sent email records
│   └── email_history.json
│
└── attachments/             # Files to attach
    └── (place files here)
```

---

## ⚙️ Setup & Installation

### 1. Prerequisites

- Python 3.8 or higher
- pip package manager

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
python email_sender.py
```

---

## 📮 SMTP Configuration Guide

### Gmail Setup (Recommended)

Gmail requires an **App Password** (not your regular password).

**Step 1:** Enable 2-Factor Authentication
- Go to [myaccount.google.com](https://myaccount.google.com)
- Security → 2-Step Verification → Turn On

**Step 2:** Generate App Password
- Go to: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
- Select App: **Mail**
- Select Device: **Windows/Mac/Other**
- Click **Generate** → Copy the 16-character password

**Step 3:** Enter in the app
```
Email: your.email@gmail.com
App Password: xxxx xxxx xxxx xxxx  (16 chars, spaces optional)
```

### Outlook / Hotmail Setup

```
SMTP Host: smtp.office365.com
Port: 587
Email: your.email@outlook.com
Password: Your account password (or App Password if 2FA enabled)
```

### Yahoo Mail Setup

**Enable App Password:**
- Yahoo Account Security → Generate App Password → Mail

```
SMTP Host: smtp.mail.yahoo.com
Port: 587
Email: your.email@yahoo.com
App Password: Generated 16-char password
```

### Custom SMTP Server

Select "Custom" in the provider menu and enter:
- SMTP Host (e.g., `mail.yourdomain.com`)
- Port (usually `587` for TLS, `465` for SSL)

---

## 📄 Template Placeholders

Templates use `{placeholder}` syntax for personalization:

| Placeholder | Example Value |
|---|---|
| `{name}` | Ali Hassan |
| `{company}` | HK Academy |
| `{month}` | January |
| `{discount}` | 20 |
| `{code}` | ALI20 |
| `{expiry}` | 2025-02-28 |
| `{role}` | Student |

### Example Template JSON

```json
{
  "name": "My Template",
  "subject": "Hello {name} from {company}!",
  "body_text": "Dear {name},\n\nWelcome to {company}!\n\nBest,\nThe Team",
  "body_html": "<h1>Hello {name}!</h1><p>Welcome to <b>{company}</b>!</p>",
  "placeholders": ["{name}", "{company}"]
}
```

---

## 📊 CSV Contact Format

```csv
name,email,company,month,discount,code,expiry
Ali Hassan,ali@gmail.com,HK Academy,January,20,ALI20,2025-02-28
Sara Khan,sara@gmail.com,TechCorp,January,15,SARA15,2025-02-28
```

**Rules:**
- First row must be headers
- `email` column is required
- Emails are auto-lowercased
- Invalid emails are skipped with a warning

---

## 📊 JSON Contact Format

```json
[
  {
    "name": "Ali Hassan",
    "email": "ali@gmail.com",
    "company": "HK Academy",
    "discount": "20",
    "code": "ALI20"
  }
]
```

---

## 🔧 Menu Options

```
1. ⚙️  Configure SMTP      — Set up email provider & credentials
2. 📂  Load Contacts       — Import CSV or JSON contact list
3. 📄  Manage Templates    — View, select, or create email templates
4. 📎  Add Attachments     — Attach PDFs, images to emails
5. 📨  Send Single Email   — Send to one recipient
6. 📤  Send Bulk Emails    — Send to all loaded contacts
7. 📜  View Email History  — See sent/failed records, export CSV
8. 🚪  Exit
```

---

## 📎 Adding Attachments

Place files in the `attachments/` folder, then select option 4 from the menu.

Supported file types: PDF, DOCX, XLSX, PNG, JPG, ZIP, and any other file type.

---

## ⏰ Scheduling Emails

When sending bulk emails, choose option 2 (Schedule) to:
- **Send after X minutes** — delays by specified minutes
- **Send at HH:MM** — schedules for a specific time (24-hour format)

Scheduled sends run in a background thread, so you can continue using the menu.

---

## 📜 Email History

History is saved to `history/email_history.json` with:

```json
{
  "email": "ali@example.com",
  "name": "Ali Hassan",
  "subject": "Welcome to HK Academy!",
  "status": "Sent",
  "timestamp": "2025-01-15T10:32:11",
  "template": "Welcome Email"
}
```

Export history to CSV anytime via the History menu.

---

## 🔒 Security Notes

- **Never hardcode passwords** in scripts
- Use **App Passwords** (not your main account password)
- The config file saves your email but NOT your password
- Your password is only held in memory during the session
- Enable 2FA on your email account for maximum security

---

## 🐛 Troubleshooting

| Error | Solution |
|---|---|
| Authentication failed | Use App Password, not regular password |
| Connection refused | Check host/port; try port 465 or 587 |
| Rate limit / blocked | Increase delay between emails (2–3 seconds) |
| Email bounced | Verify recipient email is valid |
| SSL error | Ensure port 587 with STARTTLS is used |

Check `email_sender.log` for detailed error information.

---

## 📦 Dependencies

```
colorama   — Colored terminal output
schedule   — Email scheduling support
smtplib    — Built-in Python SMTP (no install needed)
ssl        — Built-in Python SSL (no install needed)
```

---

## 👨‍💻 Author

Built with ❤️ using Python 3 | Bulk Email Sender Pro v1.0

---

## 📄 License

MIT License — Free to use and modify.
