#!/usr/bin/env python3
"""
OMD Reconciliation with Email Alerts Integration
Runs reconciliation and automatically sends email alerts for shortfalls
"""

import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime
import json

# Import email notifier
from email_notifier import EmailNotifier


def run_reconciliation(reconcile_script: Path, orders_file: Path,
                       inventory_file: Path, output_file: Path) -> bool:
    """Run the reconciliation script"""
    print("=" * 60)
    print("Running OMD Reconciliation...")
    print("=" * 60)

    cmd = [
        sys.executable,
        str(reconcile_script),
        str(orders_file),
        str(inventory_file),
        str(output_file)
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.stdout:
            print(result.stdout)

        if result.returncode == 0:
            print(f"Reconciliation completed: {output_file}")
            return True
        else:
            print(f"Reconciliation failed: {result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print("Reconciliation timed out")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False


def send_alerts(email_config: Path, results_file: Path) -> bool:
    """Send email alerts based on reconciliation results"""
    print("\n" + "=" * 60)
    print("Processing Email Alerts...")
    print("=" * 60)

    notifier = EmailNotifier(email_config)
    return notifier.process_reconciliation_results(results_file)


def main():
    parser = argparse.ArgumentParser(
        description='Run OMD Reconciliation with Email Alerts',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run reconciliation with alerts
  python reconcile_with_alerts.py \\
    --reconcile-script ../omd-reconciliation/scripts/reconcile.py \\
    --orders orders.xlsx \\
    --inventory inventory.xlsx \\
    --email-config email_config.json

  # Specify output directory
  python reconcile_with_alerts.py \\
    --reconcile-script reconcile.py \\
    --orders orders.xlsx \\
    --inventory inventory.xlsx \\
    --output-dir ./results \\
    --email-config email_config.json
        """
    )

    parser.add_argument('--reconcile-script', '-r', type=Path, required=True,
                        help='Path to reconcile.py script')
    parser.add_argument('--orders', '-o', type=Path, required=True,
                        help='Path to orders Excel file')
    parser.add_argument('--inventory', '-i', type=Path, required=True,
                        help='Path to inventory Excel file')
    parser.add_argument('--output-dir', '-d', type=Path, default=Path('./results'),
                        help='Output directory for results')
    parser.add_argument('--email-config', '-e', type=Path,
                        help='Path to email configuration file')
    parser.add_argument('--skip-alerts', action='store_true',
                        help='Skip sending email alerts')

    args = parser.parse_args()

    # Validate inputs
    if not args.reconcile_script.exists():
        print(f"Error: Reconcile script not found: {args.reconcile_script}")
        sys.exit(1)

    if not args.orders.exists():
        print(f"Error: Orders file not found: {args.orders}")
        sys.exit(1)

    if not args.inventory.exists():
        print(f"Error: Inventory file not found: {args.inventory}")
        sys.exit(1)

    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Generate output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = args.output_dir / f"reconciliation_{timestamp}.xlsx"

    # Run reconciliation
    recon_success = run_reconciliation(
        args.reconcile_script,
        args.orders,
        args.inventory,
        output_file
    )

    if not recon_success:
        print("\nReconciliation failed. Email alerts not sent.")
        sys.exit(1)

    # Send alerts
    if not args.skip_alerts:
        if args.email_config and args.email_config.exists():
            alert_success = send_alerts(args.email_config, output_file)
            if alert_success:
                print("\nEmail alerts sent successfully!")
            else:
                print("\nWarning: Some email alerts may have failed")
        else:
            print("\nNo email configuration found. Skipping alerts.")
            print("Configure with: python email_notifier.py config ...")

    print("\n" + "=" * 60)
    print("COMPLETE")
    print(f"Results: {output_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
