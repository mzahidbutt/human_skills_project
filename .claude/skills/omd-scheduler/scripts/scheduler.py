#!/usr/bin/env python3
"""
OMD Reconciliation Scheduler
Automates running reconciliation at scheduled times or on-demand
"""

import json
import sys
import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
import subprocess
import argparse

try:
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False


# Setup logging
def setup_logging(log_dir: Path) -> logging.Logger:
    """Configure logging to file and console"""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"scheduler_{datetime.now().strftime('%Y%m%d')}.log"

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


class ReconciliationScheduler:
    """Manages scheduled and manual reconciliation runs"""

    DEFAULT_CONFIG = {
        "orders_file": "",
        "inventory_file": "",
        "output_dir": "./results",
        "reconcile_script": "",
        "schedule": {
            "enabled": False,
            "cron": "0 8 * * *",  # Daily at 8 AM
            "timezone": "UTC"
        },
        "notifications": {
            "enabled": False,
            "email_config": "",  # Path to email_config.json
            "on_success": True,
            "on_failure": True
        }
    }

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("scheduler_config.json")
        self.config = self.load_config()
        self.log_dir = Path(self.config.get("output_dir", "./results")) / "logs"
        self.logger = setup_logging(self.log_dir)
        self.scheduler = None

    def load_config(self) -> dict:
        """Load configuration from JSON file"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                # Merge with defaults
                merged = self.DEFAULT_CONFIG.copy()
                merged.update(config)
                return merged
        return self.DEFAULT_CONFIG.copy()

    def save_config(self):
        """Save current configuration to JSON file"""
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        self.logger.info(f"Configuration saved to {self.config_path}")

    def configure(self, orders_file: str = None, inventory_file: str = None,
                  output_dir: str = None, reconcile_script: str = None,
                  cron: str = None, enable_schedule: bool = None,
                  email_config: str = None, enable_notifications: bool = None):
        """Update configuration settings"""
        if orders_file:
            self.config["orders_file"] = orders_file
        if inventory_file:
            self.config["inventory_file"] = inventory_file
        if output_dir:
            self.config["output_dir"] = output_dir
        if reconcile_script:
            self.config["reconcile_script"] = reconcile_script
        if cron:
            self.config["schedule"]["cron"] = cron
        if enable_schedule is not None:
            self.config["schedule"]["enabled"] = enable_schedule
        if email_config:
            self.config["notifications"]["email_config"] = email_config
        if enable_notifications is not None:
            self.config["notifications"]["enabled"] = enable_notifications
        self.save_config()

    def validate_config(self) -> bool:
        """Validate that required configuration is present"""
        errors = []

        if not self.config.get("orders_file"):
            errors.append("orders_file not configured")
        elif not Path(self.config["orders_file"]).exists():
            errors.append(f"Orders file not found: {self.config['orders_file']}")

        if not self.config.get("inventory_file"):
            errors.append("inventory_file not configured")
        elif not Path(self.config["inventory_file"]).exists():
            errors.append(f"Inventory file not found: {self.config['inventory_file']}")

        if not self.config.get("reconcile_script"):
            errors.append("reconcile_script not configured")
        elif not Path(self.config["reconcile_script"]).exists():
            errors.append(f"Reconcile script not found: {self.config['reconcile_script']}")

        if errors:
            for error in errors:
                self.logger.error(error)
            return False
        return True

    def run_reconciliation(self) -> bool:
        """Execute the reconciliation script"""
        self.logger.info("=" * 60)
        self.logger.info("Starting reconciliation run")
        self.logger.info("=" * 60)

        if not self.validate_config():
            self.logger.error("Configuration validation failed")
            return False

        # Prepare output file with timestamp
        output_dir = Path(self.config["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"reconciliation_{timestamp}.xlsx"

        # Build command
        cmd = [
            sys.executable,
            self.config["reconcile_script"],
            self.config["orders_file"],
            self.config["inventory_file"],
            str(output_file)
        ]

        self.logger.info(f"Orders file: {self.config['orders_file']}")
        self.logger.info(f"Inventory file: {self.config['inventory_file']}")
        self.logger.info(f"Output file: {output_file}")

        try:
            # Run reconciliation
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            # Log output
            if result.stdout:
                for line in result.stdout.strip().split('\n'):
                    self.logger.info(f"[RECONCILE] {line}")

            if result.returncode == 0:
                self.logger.info(f"Reconciliation completed successfully")
                self.logger.info(f"Results saved to: {output_file}")
                self._on_success(output_file)
                return True
            else:
                self.logger.error(f"Reconciliation failed with code {result.returncode}")
                if result.stderr:
                    self.logger.error(f"Error: {result.stderr}")
                self._on_failure(result.stderr)
                return False

        except subprocess.TimeoutExpired:
            self.logger.error("Reconciliation timed out after 5 minutes")
            self._on_failure("Timeout")
            return False
        except Exception as e:
            self.logger.error(f"Error running reconciliation: {str(e)}")
            self._on_failure(str(e))
            return False

    def _on_success(self, output_file: Path):
        """Handle successful reconciliation"""
        if self.config["notifications"]["enabled"] and self.config["notifications"]["on_success"]:
            self.logger.info("Notification: Reconciliation completed successfully")
            self._send_email_alerts(output_file)

    def _on_failure(self, error: str):
        """Handle failed reconciliation"""
        if self.config["notifications"]["enabled"] and self.config["notifications"]["on_failure"]:
            self.logger.warning(f"Notification: Reconciliation failed - {error}")
            self._send_failure_notification(error)

    def _send_email_alerts(self, output_file: Path):
        """Send email alerts for reconciliation results"""
        email_config = self.config["notifications"].get("email_config", "")
        if not email_config:
            self.logger.info("Email config not set. Skipping email alerts.")
            return

        email_config_path = Path(email_config)
        if not email_config_path.exists():
            self.logger.warning(f"Email config not found: {email_config}")
            return

        try:
            # Try to import and use email notifier
            sys.path.insert(0, str(Path(__file__).parent.parent.parent / "omd-email-alerts" / "scripts"))
            from email_notifier import EmailNotifier

            notifier = EmailNotifier(email_config_path)
            success = notifier.process_reconciliation_results(output_file)
            if success:
                self.logger.info("Email alerts sent successfully")
            else:
                self.logger.warning("Some email alerts may have failed")
        except ImportError:
            self.logger.warning("Email notifier not available. Install omd-email-alerts skill.")
        except Exception as e:
            self.logger.error(f"Error sending email alerts: {str(e)}")

    def _send_failure_notification(self, error: str):
        """Send email notification for failed reconciliation"""
        email_config = self.config["notifications"].get("email_config", "")
        if not email_config:
            return

        email_config_path = Path(email_config)
        if not email_config_path.exists():
            return

        try:
            sys.path.insert(0, str(Path(__file__).parent.parent.parent / "omd-email-alerts" / "scripts"))
            from email_notifier import EmailNotifier

            notifier = EmailNotifier(email_config_path)
            recipients = notifier.get_recipients("all_alerts")
            if recipients:
                subject = "Reconciliation FAILED"
                html_body = f"""
                <html><body>
                <h1 style="color: red;">Reconciliation Failed</h1>
                <p>The scheduled reconciliation failed with the following error:</p>
                <pre style="background: #f5f5f5; padding: 10px;">{error}</pre>
                <p>Please check the logs for more details.</p>
                </body></html>
                """
                notifier.send_email(recipients, subject, html_body, error)
        except Exception as e:
            self.logger.error(f"Error sending failure notification: {str(e)}")

    def start_scheduler(self):
        """Start the scheduled execution"""
        if not SCHEDULER_AVAILABLE:
            self.logger.error("APScheduler not installed. Run: pip install apscheduler")
            return False

        if not self.config["schedule"]["enabled"]:
            self.logger.warning("Scheduling is disabled in configuration")
            return False

        if not self.validate_config():
            return False

        self.scheduler = BlockingScheduler()

        # Parse cron expression
        cron_expr = self.config["schedule"]["cron"]
        try:
            trigger = CronTrigger.from_crontab(cron_expr)
        except ValueError as e:
            self.logger.error(f"Invalid cron expression '{cron_expr}': {e}")
            return False

        self.scheduler.add_job(
            self.run_reconciliation,
            trigger=trigger,
            id='reconciliation_job',
            name='OMD Reconciliation'
        )

        self.logger.info(f"Scheduler started with cron: {cron_expr}")
        self.logger.info("Press Ctrl+C to stop")

        try:
            self.scheduler.start()
        except KeyboardInterrupt:
            self.logger.info("Scheduler stopped by user")
            self.scheduler.shutdown()

        return True

    def stop_scheduler(self):
        """Stop the scheduler"""
        if self.scheduler:
            self.scheduler.shutdown()
            self.logger.info("Scheduler stopped")

    def show_status(self):
        """Display current configuration and status"""
        print("\n" + "=" * 60)
        print("OMD RECONCILIATION SCHEDULER STATUS")
        print("=" * 60)
        print(f"\nConfiguration file: {self.config_path}")
        print(f"\nFiles:")
        print(f"  Orders file:     {self.config.get('orders_file', 'Not configured')}")
        print(f"  Inventory file:  {self.config.get('inventory_file', 'Not configured')}")
        print(f"  Reconcile script:{self.config.get('reconcile_script', 'Not configured')}")
        print(f"  Output directory:{self.config.get('output_dir', './results')}")
        print(f"\nSchedule:")
        print(f"  Enabled:         {self.config['schedule']['enabled']}")
        print(f"  Cron expression: {self.config['schedule']['cron']}")
        print(f"  Timezone:        {self.config['schedule'].get('timezone', 'UTC')}")
        print(f"\nEmail Notifications:")
        print(f"  Enabled:         {self.config['notifications']['enabled']}")
        print(f"  Email config:    {self.config['notifications'].get('email_config', 'Not configured')}")
        print(f"  On success:      {self.config['notifications']['on_success']}")
        print(f"  On failure:      {self.config['notifications']['on_failure']}")
        print(f"\nCron Examples:")
        print(f"  '0 8 * * *'      - Daily at 8:00 AM")
        print(f"  '0 8 * * 1-5'    - Weekdays at 8:00 AM")
        print(f"  '0 */2 * * *'    - Every 2 hours")
        print(f"  '30 7 1 * *'     - 1st of month at 7:30 AM")
        print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='OMD Reconciliation Scheduler',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run reconciliation now (manual)
  python scheduler.py run

  # Configure the scheduler
  python scheduler.py config --orders orders.xlsx --inventory inventory.xlsx --script reconcile.py

  # Set schedule (cron format)
  python scheduler.py config --cron "0 8 * * *" --enable-schedule

  # Start scheduled execution
  python scheduler.py start

  # Show current status
  python scheduler.py status

Cron Format: minute hour day month weekday
  0 8 * * *     = Daily at 8:00 AM
  0 8 * * 1-5   = Weekdays at 8:00 AM
  0 */4 * * *   = Every 4 hours
  30 7 1 * *    = 1st of month at 7:30 AM
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Run command
    run_parser = subparsers.add_parser('run', help='Run reconciliation now')
    run_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Config command
    config_parser = subparsers.add_parser('config', help='Configure scheduler')
    config_parser.add_argument('--config', '-c', type=Path, help='Config file path')
    config_parser.add_argument('--orders', help='Path to orders Excel file')
    config_parser.add_argument('--inventory', help='Path to inventory Excel file')
    config_parser.add_argument('--script', help='Path to reconcile.py script')
    config_parser.add_argument('--output', help='Output directory for results')
    config_parser.add_argument('--cron', help='Cron expression for schedule')
    config_parser.add_argument('--enable-schedule', action='store_true', help='Enable scheduled execution')
    config_parser.add_argument('--disable-schedule', action='store_true', help='Disable scheduled execution')
    config_parser.add_argument('--email-config', help='Path to email_config.json for alerts')
    config_parser.add_argument('--enable-notifications', action='store_true', help='Enable email notifications')
    config_parser.add_argument('--disable-notifications', action='store_true', help='Disable email notifications')

    # Start command
    start_parser = subparsers.add_parser('start', help='Start scheduler')
    start_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    # Status command
    status_parser = subparsers.add_parser('status', help='Show current status')
    status_parser.add_argument('--config', '-c', type=Path, help='Config file path')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Get config path
    config_path = getattr(args, 'config', None)
    scheduler = ReconciliationScheduler(config_path)

    if args.command == 'run':
        success = scheduler.run_reconciliation()
        sys.exit(0 if success else 1)

    elif args.command == 'config':
        enable_schedule = None
        if args.enable_schedule:
            enable_schedule = True
        elif args.disable_schedule:
            enable_schedule = False

        enable_notifications = None
        if args.enable_notifications:
            enable_notifications = True
        elif args.disable_notifications:
            enable_notifications = False

        scheduler.configure(
            orders_file=args.orders,
            inventory_file=args.inventory,
            output_dir=args.output,
            reconcile_script=args.script,
            cron=args.cron,
            enable_schedule=enable_schedule,
            email_config=args.email_config,
            enable_notifications=enable_notifications
        )
        scheduler.show_status()

    elif args.command == 'start':
        if not SCHEDULER_AVAILABLE:
            print("Error: APScheduler not installed")
            print("Install with: pip install apscheduler")
            sys.exit(1)
        scheduler.start_scheduler()

    elif args.command == 'status':
        scheduler.show_status()


if __name__ == "__main__":
    main()
