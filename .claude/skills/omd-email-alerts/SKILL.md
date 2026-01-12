---
name: omd-email-alerts
description: >
  Email notification system for OMD inventory reconciliation. Sends automatic alerts for
  critical inventory shortfalls, excess inventory, and daily summary reports. Integrates
  with omd-reconciliation and omd-scheduler skills. Use when the user needs to: (1) Send
  email alerts for inventory shortfalls, (2) Notify stakeholders of critical inventory issues,
  (3) Email reconciliation summary reports, (4) Configure email recipients for different
  alert types, (5) Set up SMTP email settings, (6) Automate inventory notifications.
  Triggers: "email alerts", "send notifications", "notify shortfall", "email inventory report",
  "alert stakeholders", "smtp configuration", "inventory email", "reconciliation alerts".
---

# OMD Email Alerts

Automated email notifications for inventory shortfalls, excess inventory, and reconciliation summaries.

## Quick Start

### 1. Configure SMTP

```bash
# Gmail example (use App Password, not regular password)
python scripts/email_notifier.py config \
  --server smtp.gmail.com \
  --port 587 \
  --username your@gmail.com \
  --password "your-app-password" \
  --sender-email your@gmail.com \
  --sender-name "OMD Reconciliation"
```

### 2. Add Recipients

```bash
# Add recipients for shortfall alerts
python scripts/email_notifier.py add-recipient manager@company.com --type shortfall_alerts

# Add recipients for all alerts
python scripts/email_notifier.py add-recipient admin@company.com --type all_alerts

# Add recipients for summary reports
python scripts/email_notifier.py add-recipient finance@company.com --type summary_reports
```

### 3. Test Connection

```bash
python scripts/email_notifier.py test
```

### 4. Process Results and Send Alerts

```bash
python scripts/email_notifier.py process results/reconciliation_20260112.xlsx
```

## Commands

| Command | Description |
|---------|-------------|
| `config` | Configure SMTP server settings |
| `add-recipient` | Add email recipient for alert type |
| `remove-recipient` | Remove email recipient |
| `test` | Test SMTP connection |
| `process` | Process reconciliation results and send alerts |
| `status` | Show current configuration |

## Alert Types

| Type | Description | Triggered When |
|------|-------------|----------------|
| `shortfall_alerts` | Critical inventory shortages | On-hand < Orders |
| `excess_alerts` | Excess inventory warnings | On-hand >> Orders |
| `summary_reports` | Daily reconciliation summary | After each reconciliation |
| `all_alerts` | Receives all alert types | Always |

## Configuration File

Settings stored in `email_config.json`:

```json
{
  "smtp": {
    "server": "smtp.gmail.com",
    "port": 587,
    "use_tls": true,
    "username": "your@gmail.com",
    "password": "app-password"
  },
  "sender": {
    "email": "your@gmail.com",
    "name": "OMD Reconciliation System"
  },
  "recipients": {
    "shortfall_alerts": ["inventory@company.com"],
    "excess_alerts": ["inventory@company.com"],
    "summary_reports": ["management@company.com"],
    "all_alerts": ["admin@company.com"]
  },
  "thresholds": {
    "critical_shortfall_percent": -20,
    "warning_shortfall_percent": -10,
    "excess_percent": 50
  }
}
```

## Thresholds

| Threshold | Default | Description |
|-----------|---------|-------------|
| Critical shortfall | -20% | Items with >20% shortage (red alert) |
| Warning shortfall | -10% | Items with >10% shortage (orange alert) |
| Excess | 50% | Items with >50% excess inventory |

Customize thresholds:

```bash
# Edit email_config.json directly or use Python:
python -c "
import json
config = json.load(open('email_config.json'))
config['thresholds']['critical_shortfall_percent'] = -15
json.dump(config, open('email_config.json', 'w'), indent=2)
"
```

## Integration with omd-reconciliation

Run reconciliation and automatically send alerts:

```bash
python scripts/reconcile_with_alerts.py \
  --reconcile-script path/to/reconcile.py \
  --orders orders.xlsx \
  --inventory inventory.xlsx \
  --email-config email_config.json
```

## Integration with omd-scheduler

Update scheduler configuration to enable email alerts:

```json
{
  "orders_file": "orders.xlsx",
  "inventory_file": "inventory.xlsx",
  "reconcile_script": "reconcile.py",
  "notifications": {
    "enabled": true,
    "email_config": "email_config.json",
    "on_success": true,
    "on_failure": true
  }
}
```

## Email Providers

### Gmail

```bash
python scripts/email_notifier.py config \
  --server smtp.gmail.com --port 587 \
  --username your@gmail.com \
  --password "app-password"
```

**Note:** Use App Password, not regular password. Enable 2FA and create App Password at https://myaccount.google.com/apppasswords

### Outlook/Office 365

```bash
python scripts/email_notifier.py config \
  --server smtp.office365.com --port 587 \
  --username your@company.com \
  --password "your-password"
```

### Company SMTP

```bash
python scripts/email_notifier.py config \
  --server mail.company.com --port 25 \
  --username "service-account" \
  --password "password"
```

## Email Content

### Shortfall Alert

- Subject: `[OMD Alert] CRITICAL: Inventory Shortfall Alert - X Items`
- Contains:
  - Summary of shortfall counts
  - Critical items table (>20% short)
  - Warning items table (>10% short)
  - Attached reconciliation report

### Excess Alert

- Subject: `[OMD Alert] Inventory Excess Alert - X Items`
- Contains:
  - List of items with excess inventory
  - Excess quantity and percentage
  - Attached reconciliation report

### Summary Report

- Subject: `[OMD Alert] Inventory Reconciliation Summary - YYYY-MM-DD`
- Contains:
  - All reconciliation metrics
  - Items matched, missing, shortfall, excess counts
  - Attached reconciliation report

## Dependencies

```bash
pip install pandas openpyxl
```

## Sample Template

Copy the template configuration:

```bash
cp assets/email_config_template.json email_config.json
# Edit email_config.json with your settings
```

## Troubleshooting

**SMTP Connection Failed**
- Verify server/port settings
- Check username/password
- For Gmail: Use App Password, not regular password
- Check firewall/network allows SMTP port

**No Recipients**
- Add recipients using `add-recipient` command
- Check `email_config.json` has recipients listed

**Emails Not Sending**
- Run `test` command to verify connection
- Check spam/junk folder
- Verify sender email matches SMTP username
