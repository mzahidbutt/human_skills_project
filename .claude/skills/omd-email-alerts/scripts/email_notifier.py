#!/usr/bin/env python3
"""
OMD Email Alert Notifier
Sends email notifications for inventory shortfalls and reconciliation summaries
"""

import smtplib
import ssl
import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional
import logging

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


def setup_logging(log_file: Optional[Path] = None) -> logging.Logger:
    """Configure logging"""
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
    return logging.getLogger(__name__)


class EmailNotifier:
    """Handles email notifications for OMD reconciliation alerts"""

    DEFAULT_CONFIG = {
        "smtp": {
            "server": "smtp.gmail.com",
            "port": 587,
            "use_tls": True,
            "username": "",
            "password": ""
        },
        "sender": {
            "email": "",
            "name": "OMD Reconciliation System"
        },
        "recipients": {
            "shortfall_alerts": [],
            "excess_alerts": [],
            "summary_reports": [],
            "all_alerts": []
        },
        "thresholds": {
            "critical_shortfall_percent": -20,
            "warning_shortfall_percent": -10,
            "excess_percent": 50
        },
        "templates": {
            "subject_prefix": "[OMD Alert]"
        }
    }

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("email_config.json")
        self.config = self.load_config()
        self.logger = setup_logging()

    def load_config(self) -> dict:
        """Load configuration from JSON file"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                merged = self.DEFAULT_CONFIG.copy()
                self._deep_merge(merged, config)
                return merged
        return self.DEFAULT_CONFIG.copy()

    def _deep_merge(self, base: dict, override: dict):
        """Deep merge override into base"""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def save_config(self):
        """Save current configuration to JSON file"""
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        self.logger.info(f"Configuration saved to {self.config_path}")

    def configure_smtp(self, server: str = None, port: int = None,
                       username: str = None, password: str = None,
                       sender_email: str = None, sender_name: str = None):
        """Configure SMTP settings"""
        if server:
            self.config["smtp"]["server"] = server
        if port:
            self.config["smtp"]["port"] = port
        if username:
            self.config["smtp"]["username"] = username
        if password:
            self.config["smtp"]["password"] = password
        if sender_email:
            self.config["sender"]["email"] = sender_email
        if sender_name:
            self.config["sender"]["name"] = sender_name
        self.save_config()

    def add_recipient(self, email: str, alert_type: str = "all_alerts"):
        """Add a recipient for alerts"""
        if alert_type in self.config["recipients"]:
            if email not in self.config["recipients"][alert_type]:
                self.config["recipients"][alert_type].append(email)
                self.save_config()
                self.logger.info(f"Added {email} to {alert_type}")
        else:
            self.logger.error(f"Invalid alert type: {alert_type}")

    def remove_recipient(self, email: str, alert_type: str = None):
        """Remove a recipient from alerts"""
        if alert_type:
            if email in self.config["recipients"].get(alert_type, []):
                self.config["recipients"][alert_type].remove(email)
                self.save_config()
        else:
            for key in self.config["recipients"]:
                if email in self.config["recipients"][key]:
                    self.config["recipients"][key].remove(email)
            self.save_config()

    def get_recipients(self, alert_type: str) -> List[str]:
        """Get recipients for a specific alert type"""
        recipients = set(self.config["recipients"].get(alert_type, []))
        recipients.update(self.config["recipients"].get("all_alerts", []))
        return list(recipients)

    def _create_connection(self):
        """Create SMTP connection"""
        smtp_config = self.config["smtp"]

        if smtp_config["use_tls"]:
            context = ssl.create_default_context()
            server = smtplib.SMTP(smtp_config["server"], smtp_config["port"])
            server.starttls(context=context)
        else:
            server = smtplib.SMTP(smtp_config["server"], smtp_config["port"])

        if smtp_config["username"] and smtp_config["password"]:
            server.login(smtp_config["username"], smtp_config["password"])

        return server

    def send_email(self, to_emails: List[str], subject: str, html_body: str,
                   text_body: str = None, attachments: List[Path] = None) -> bool:
        """Send an email"""
        if not to_emails:
            self.logger.warning("No recipients specified")
            return False

        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"{self.config['templates']['subject_prefix']} {subject}"
            msg['From'] = f"{self.config['sender']['name']} <{self.config['sender']['email']}>"
            msg['To'] = ', '.join(to_emails)

            # Add text and HTML parts
            if text_body:
                msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))

            # Add attachments
            if attachments:
                for file_path in attachments:
                    if file_path.exists():
                        with open(file_path, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                            encoders.encode_base64(part)
                            part.add_header('Content-Disposition',
                                            f'attachment; filename="{file_path.name}"')
                            msg.attach(part)

            # Send email
            with self._create_connection() as server:
                server.sendmail(
                    self.config['sender']['email'],
                    to_emails,
                    msg.as_string()
                )

            self.logger.info(f"Email sent to {len(to_emails)} recipients")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send email: {str(e)}")
            return False

    def send_shortfall_alert(self, shortfall_data: List[Dict],
                             report_file: Path = None) -> bool:
        """Send alert for inventory shortfalls"""
        recipients = self.get_recipients("shortfall_alerts")
        if not recipients:
            self.logger.warning("No recipients configured for shortfall alerts")
            return False

        # Categorize shortfalls
        critical = []
        warning = []
        thresholds = self.config["thresholds"]

        for item in shortfall_data:
            variance_pct = item.get("Variance %", item.get("variance_percent", 0))
            if variance_pct <= thresholds["critical_shortfall_percent"]:
                critical.append(item)
            elif variance_pct <= thresholds["warning_shortfall_percent"]:
                warning.append(item)

        subject = f"Inventory Shortfall Alert - {len(shortfall_data)} Items"
        if critical:
            subject = f"CRITICAL: {subject}"

        html_body = self._generate_shortfall_html(shortfall_data, critical, warning)
        text_body = self._generate_shortfall_text(shortfall_data, critical, warning)

        attachments = [report_file] if report_file and report_file.exists() else None

        return self.send_email(recipients, subject, html_body, text_body, attachments)

    def _generate_shortfall_html(self, all_items: List[Dict],
                                  critical: List[Dict], warning: List[Dict]) -> str:
        """Generate HTML content for shortfall alert"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1 {{ color: #d32f2f; }}
                h2 {{ color: #f57c00; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #1976d2; color: white; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .critical {{ background-color: #ffebee; }}
                .warning {{ background-color: #fff3e0; }}
                .summary {{ background-color: #e3f2fd; padding: 15px; border-radius: 5px; }}
                .footer {{ margin-top: 30px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <h1>Inventory Shortfall Alert</h1>
            <p>Generated: {timestamp}</p>

            <div class="summary">
                <h3>Summary</h3>
                <ul>
                    <li><strong>Total Shortfall Items:</strong> {len(all_items)}</li>
                    <li><strong style="color: #d32f2f;">Critical (>{abs(self.config['thresholds']['critical_shortfall_percent'])}% short):</strong> {len(critical)}</li>
                    <li><strong style="color: #f57c00;">Warning (>{abs(self.config['thresholds']['warning_shortfall_percent'])}% short):</strong> {len(warning)}</li>
                </ul>
            </div>
        """

        if critical:
            html += """
            <h2 style="color: #d32f2f;">Critical Shortfalls</h2>
            <table>
                <tr>
                    <th>Item Code</th>
                    <th>Item Name</th>
                    <th>Orders Qty</th>
                    <th>On-hand Qty</th>
                    <th>Variance</th>
                    <th>Variance %</th>
                </tr>
            """
            for item in critical:
                html += f"""
                <tr class="critical">
                    <td>{item.get('Item Code', 'N/A')}</td>
                    <td>{item.get('Item Name', item.get('Item Name_Orders', 'N/A'))}</td>
                    <td>{item.get('Orders Qty', 0):,.0f}</td>
                    <td>{item.get('On-hand Qty', 0):,.0f}</td>
                    <td>{item.get('Variance', 0):,.0f}</td>
                    <td>{item.get('Variance %', item.get('variance_percent', 0)):.1f}%</td>
                </tr>
                """
            html += "</table>"

        if warning:
            html += """
            <h2 style="color: #f57c00;">Warning Shortfalls</h2>
            <table>
                <tr>
                    <th>Item Code</th>
                    <th>Item Name</th>
                    <th>Orders Qty</th>
                    <th>On-hand Qty</th>
                    <th>Variance</th>
                    <th>Variance %</th>
                </tr>
            """
            for item in warning[:10]:  # Limit to 10
                html += f"""
                <tr class="warning">
                    <td>{item.get('Item Code', 'N/A')}</td>
                    <td>{item.get('Item Name', item.get('Item Name_Orders', 'N/A'))}</td>
                    <td>{item.get('Orders Qty', 0):,.0f}</td>
                    <td>{item.get('On-hand Qty', 0):,.0f}</td>
                    <td>{item.get('Variance', 0):,.0f}</td>
                    <td>{item.get('Variance %', item.get('variance_percent', 0)):.1f}%</td>
                </tr>
                """
            if len(warning) > 10:
                html += f"<tr><td colspan='6'>... and {len(warning) - 10} more items</td></tr>"
            html += "</table>"

        html += """
            <div class="footer">
                <p>This is an automated alert from OMD Reconciliation System.</p>
                <p>Please review the attached report for complete details.</p>
            </div>
        </body>
        </html>
        """
        return html

    def _generate_shortfall_text(self, all_items: List[Dict],
                                  critical: List[Dict], warning: List[Dict]) -> str:
        """Generate plain text content for shortfall alert"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        text = f"""
INVENTORY SHORTFALL ALERT
Generated: {timestamp}

SUMMARY
-------
Total Shortfall Items: {len(all_items)}
Critical: {len(critical)}
Warning: {len(warning)}

"""
        if critical:
            text += "CRITICAL SHORTFALLS\n" + "-" * 40 + "\n"
            for item in critical:
                text += f"- {item.get('Item Code', 'N/A')}: {item.get('Item Name', 'N/A')}\n"
                text += f"  Orders: {item.get('Orders Qty', 0):,.0f}, On-hand: {item.get('On-hand Qty', 0):,.0f}\n"
                text += f"  Variance: {item.get('Variance', 0):,.0f} ({item.get('Variance %', 0):.1f}%)\n\n"

        text += "\nThis is an automated alert from OMD Reconciliation System.\n"
        return text

    def send_summary_report(self, summary_data: Dict, report_file: Path = None) -> bool:
        """Send daily/weekly summary report"""
        recipients = self.get_recipients("summary_reports")
        if not recipients:
            self.logger.warning("No recipients configured for summary reports")
            return False

        subject = f"Inventory Reconciliation Summary - {datetime.now().strftime('%Y-%m-%d')}"
        html_body = self._generate_summary_html(summary_data)
        text_body = self._generate_summary_text(summary_data)

        attachments = [report_file] if report_file and report_file.exists() else None

        return self.send_email(recipients, subject, html_body, text_body, attachments)

    def _generate_summary_html(self, summary: Dict) -> str:
        """Generate HTML content for summary report"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1 {{ color: #1976d2; }}
                table {{ border-collapse: collapse; width: 100%; max-width: 600px; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #1976d2; color: white; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .good {{ color: #388e3c; }}
                .bad {{ color: #d32f2f; }}
                .footer {{ margin-top: 30px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <h1>Inventory Reconciliation Summary</h1>
            <p>Generated: {timestamp}</p>

            <table>
                <tr><th>Metric</th><th>Count</th></tr>
        """

        for key, value in summary.items():
            css_class = ""
            if "shortfall" in key.lower() or "not in" in key.lower():
                css_class = "bad"
            elif "perfect" in key.lower() or "matched" in key.lower():
                css_class = "good"

            html += f'<tr><td>{key}</td><td class="{css_class}">{value}</td></tr>'

        html += """
            </table>

            <div class="footer">
                <p>This is an automated report from OMD Reconciliation System.</p>
            </div>
        </body>
        </html>
        """
        return html

    def _generate_summary_text(self, summary: Dict) -> str:
        """Generate plain text content for summary report"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        text = f"""
INVENTORY RECONCILIATION SUMMARY
Generated: {timestamp}

"""
        for key, value in summary.items():
            text += f"{key}: {value}\n"

        text += "\nThis is an automated report from OMD Reconciliation System.\n"
        return text

    def send_excess_alert(self, excess_data: List[Dict], report_file: Path = None) -> bool:
        """Send alert for excess inventory"""
        recipients = self.get_recipients("excess_alerts")
        if not recipients:
            self.logger.warning("No recipients configured for excess alerts")
            return False

        subject = f"Inventory Excess Alert - {len(excess_data)} Items"
        html_body = self._generate_excess_html(excess_data)
        text_body = f"Excess inventory detected for {len(excess_data)} items. See attached report."

        attachments = [report_file] if report_file and report_file.exists() else None

        return self.send_email(recipients, subject, html_body, text_body, attachments)

    def _generate_excess_html(self, excess_items: List[Dict]) -> str:
        """Generate HTML content for excess alert"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1 {{ color: #f57c00; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #f57c00; color: white; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .footer {{ margin-top: 30px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <h1>Inventory Excess Alert</h1>
            <p>Generated: {timestamp}</p>
            <p>The following items have significantly more inventory than current orders:</p>

            <table>
                <tr>
                    <th>Item Code</th>
                    <th>Item Name</th>
                    <th>Orders Qty</th>
                    <th>On-hand Qty</th>
                    <th>Excess</th>
                    <th>Excess %</th>
                </tr>
        """

        for item in excess_items[:20]:
            html += f"""
            <tr>
                <td>{item.get('Item Code', 'N/A')}</td>
                <td>{item.get('Item Name', item.get('Item Name_Orders', 'N/A'))}</td>
                <td>{item.get('Orders Qty', 0):,.0f}</td>
                <td>{item.get('On-hand Qty', 0):,.0f}</td>
                <td>{item.get('Variance', 0):,.0f}</td>
                <td>{item.get('Variance %', 0):.1f}%</td>
            </tr>
            """

        if len(excess_items) > 20:
            html += f"<tr><td colspan='6'>... and {len(excess_items) - 20} more items</td></tr>"

        html += """
            </table>
            <div class="footer">
                <p>This is an automated alert from OMD Reconciliation System.</p>
            </div>
        </body>
        </html>
        """
        return html

    def process_reconciliation_results(self, results_file: Path) -> bool:
        """Process reconciliation results and send appropriate alerts"""
        if not PANDAS_AVAILABLE:
            self.logger.error("pandas required. Install with: pip install pandas")
            return False

        if not results_file.exists():
            self.logger.error(f"Results file not found: {results_file}")
            return False

        self.logger.info(f"Processing results from: {results_file}")

        try:
            # Read Excel file
            xlsx = pd.ExcelFile(results_file)

            # Get summary
            if 'Summary' in xlsx.sheet_names:
                summary_df = pd.read_excel(xlsx, sheet_name='Summary')
                summary_dict = dict(zip(summary_df['Metric'], summary_df['Count']))
                self.send_summary_report(summary_dict, results_file)

            # Get shortfalls
            if 'Inventory Shortfall' in xlsx.sheet_names:
                shortfall_df = pd.read_excel(xlsx, sheet_name='Inventory Shortfall')
                if not shortfall_df.empty:
                    shortfall_data = shortfall_df.to_dict('records')
                    self.send_shortfall_alert(shortfall_data, results_file)

            # Get excess
            if 'Inventory Excess' in xlsx.sheet_names:
                excess_df = pd.read_excel(xlsx, sheet_name='Inventory Excess')
                if not excess_df.empty:
                    excess_data = excess_df.to_dict('records')
                    self.send_excess_alert(excess_data, results_file)

            return True

        except Exception as e:
            self.logger.error(f"Error processing results: {str(e)}")
            return False

    def test_connection(self) -> bool:
        """Test SMTP connection"""
        try:
            with self._create_connection() as server:
                self.logger.info("SMTP connection successful!")
                return True
        except Exception as e:
            self.logger.error(f"SMTP connection failed: {str(e)}")
            return False

    def show_status(self):
        """Display current configuration"""
        print("\n" + "=" * 60)
        print("OMD EMAIL ALERTS CONFIGURATION")
        print("=" * 60)
        print(f"\nConfiguration file: {self.config_path}")
        print(f"\nSMTP Settings:")
        print(f"  Server: {self.config['smtp']['server']}:{self.config['smtp']['port']}")
        print(f"  TLS: {self.config['smtp']['use_tls']}")
        print(f"  Username: {self.config['smtp']['username'] or 'Not configured'}")
        print(f"  Password: {'***' if self.config['smtp']['password'] else 'Not configured'}")
        print(f"\nSender:")
        print(f"  Email: {self.config['sender']['email'] or 'Not configured'}")
        print(f"  Name: {self.config['sender']['name']}")
        print(f"\nRecipients:")
        for alert_type, emails in self.config['recipients'].items():
            print(f"  {alert_type}: {', '.join(emails) if emails else 'None'}")
        print(f"\nThresholds:")
        print(f"  Critical shortfall: {self.config['thresholds']['critical_shortfall_percent']}%")
        print(f"  Warning shortfall: {self.config['thresholds']['warning_shortfall_percent']}%")
        print(f"  Excess threshold: {self.config['thresholds']['excess_percent']}%")
        print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='OMD Email Alert Notifier',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Configure SMTP (Gmail example)
  python email_notifier.py config --server smtp.gmail.com --port 587 \\
    --username your@gmail.com --password "app-password" \\
    --sender-email your@gmail.com

  # Add recipients
  python email_notifier.py add-recipient manager@company.com --type shortfall_alerts
  python email_notifier.py add-recipient team@company.com --type all_alerts

  # Test connection
  python email_notifier.py test

  # Process reconciliation results and send alerts
  python email_notifier.py process results/reconciliation_20260112.xlsx

  # Show configuration
  python email_notifier.py status
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Config command
    config_parser = subparsers.add_parser('config', help='Configure SMTP settings')
    config_parser.add_argument('--config', '-c', type=Path, help='Config file path')
    config_parser.add_argument('--server', help='SMTP server')
    config_parser.add_argument('--port', type=int, help='SMTP port')
    config_parser.add_argument('--username', help='SMTP username')
    config_parser.add_argument('--password', help='SMTP password')
    config_parser.add_argument('--sender-email', help='Sender email address')
    config_parser.add_argument('--sender-name', help='Sender display name')

    # Add recipient command
    add_parser = subparsers.add_parser('add-recipient', help='Add email recipient')
    add_parser.add_argument('email', help='Email address to add')
    add_parser.add_argument('--type', default='all_alerts',
                           choices=['shortfall_alerts', 'excess_alerts', 'summary_reports', 'all_alerts'],
                           help='Alert type')
    add_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Remove recipient command
    remove_parser = subparsers.add_parser('remove-recipient', help='Remove email recipient')
    remove_parser.add_argument('email', help='Email address to remove')
    remove_parser.add_argument('--type', help='Alert type (or all if not specified)')
    remove_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Test command
    test_parser = subparsers.add_parser('test', help='Test SMTP connection')
    test_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Process command
    process_parser = subparsers.add_parser('process', help='Process results and send alerts')
    process_parser.add_argument('results_file', type=Path, help='Reconciliation results Excel file')
    process_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Status command
    status_parser = subparsers.add_parser('status', help='Show configuration')
    status_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    config_path = getattr(args, 'config', None)
    notifier = EmailNotifier(config_path)

    if args.command == 'config':
        notifier.configure_smtp(
            server=args.server,
            port=args.port,
            username=args.username,
            password=args.password,
            sender_email=args.sender_email,
            sender_name=args.sender_name
        )
        notifier.show_status()

    elif args.command == 'add-recipient':
        notifier.add_recipient(args.email, args.type)
        notifier.show_status()

    elif args.command == 'remove-recipient':
        notifier.remove_recipient(args.email, args.type)
        notifier.show_status()

    elif args.command == 'test':
        notifier.test_connection()

    elif args.command == 'process':
        success = notifier.process_reconciliation_results(args.results_file)
        sys.exit(0 if success else 1)

    elif args.command == 'status':
        notifier.show_status()


if __name__ == "__main__":
    main()
