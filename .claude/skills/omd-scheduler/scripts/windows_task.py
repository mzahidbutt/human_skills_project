#!/usr/bin/env python3
"""
Windows Task Scheduler Helper
Creates/manages Windows scheduled tasks for OMD reconciliation
"""

import subprocess
import sys
import argparse
from pathlib import Path
from datetime import datetime
import os


def check_admin():
    """Check if running with admin privileges"""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False


def create_task(task_name: str, script_path: str, config_path: str,
                schedule_type: str = "DAILY", time: str = "08:00",
                days: str = None):
    """
    Create a Windows scheduled task

    Args:
        task_name: Name for the scheduled task
        script_path: Path to scheduler.py
        config_path: Path to scheduler_config.json
        schedule_type: DAILY, WEEKLY, MONTHLY, HOURLY
        time: Time to run (HH:MM format)
        days: Days to run (for WEEKLY: MON,TUE,WED,THU,FRI)
    """
    python_exe = sys.executable
    script_path = Path(script_path).resolve()
    config_path = Path(config_path).resolve()

    # Build the command to run
    run_command = f'"{python_exe}" "{script_path}" run --config "{config_path}"'

    # Build schtasks command
    cmd = [
        "schtasks", "/create",
        "/tn", task_name,
        "/tr", run_command,
        "/sc", schedule_type,
        "/st", time,
        "/f"  # Force overwrite if exists
    ]

    # Add days for weekly schedule
    if schedule_type == "WEEKLY" and days:
        cmd.extend(["/d", days])

    print(f"\nCreating scheduled task: {task_name}")
    print(f"Schedule: {schedule_type} at {time}")
    print(f"Command: {run_command}\n")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"Task '{task_name}' created successfully!")
            print("\nTo view the task:")
            print(f"  schtasks /query /tn \"{task_name}\"")
            print("\nTo run the task now:")
            print(f"  schtasks /run /tn \"{task_name}\"")
            print("\nTo delete the task:")
            print(f"  schtasks /delete /tn \"{task_name}\" /f")
            return True
        else:
            print(f"Error creating task: {result.stderr}")
            if "Access is denied" in result.stderr:
                print("\nTip: Run this script as Administrator")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def delete_task(task_name: str):
    """Delete a Windows scheduled task"""
    cmd = ["schtasks", "/delete", "/tn", task_name, "/f"]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"Task '{task_name}' deleted successfully!")
            return True
        else:
            print(f"Error deleting task: {result.stderr}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def run_task(task_name: str):
    """Run a Windows scheduled task immediately"""
    cmd = ["schtasks", "/run", "/tn", task_name]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"Task '{task_name}' started!")
            return True
        else:
            print(f"Error running task: {result.stderr}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def list_tasks(filter_name: str = "OMD"):
    """List scheduled tasks matching filter"""
    cmd = ["schtasks", "/query", "/fo", "TABLE"]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print("\nScheduled Tasks:")
            print("-" * 60)
            for line in result.stdout.split('\n'):
                if filter_name.lower() in line.lower():
                    print(line)
            print("-" * 60)
            return True
        else:
            print(f"Error listing tasks: {result.stderr}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Windows Task Scheduler Helper for OMD Reconciliation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create daily task at 8 AM
  python windows_task.py create --script scheduler.py --config config.json --time 08:00

  # Create weekly task (Mon-Fri at 8 AM)
  python windows_task.py create --script scheduler.py --config config.json --schedule WEEKLY --time 08:00 --days MON,TUE,WED,THU,FRI

  # Run task immediately
  python windows_task.py run

  # Delete task
  python windows_task.py delete

  # List OMD tasks
  python windows_task.py list
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Create command
    create_parser = subparsers.add_parser('create', help='Create scheduled task')
    create_parser.add_argument('--name', default='OMD_Reconciliation', help='Task name')
    create_parser.add_argument('--script', required=True, help='Path to scheduler.py')
    create_parser.add_argument('--config', required=True, help='Path to config file')
    create_parser.add_argument('--schedule', default='DAILY',
                               choices=['DAILY', 'WEEKLY', 'MONTHLY', 'HOURLY'],
                               help='Schedule type')
    create_parser.add_argument('--time', default='08:00', help='Time to run (HH:MM)')
    create_parser.add_argument('--days', help='Days for weekly (e.g., MON,TUE,WED,THU,FRI)')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete scheduled task')
    delete_parser.add_argument('--name', default='OMD_Reconciliation', help='Task name')

    # Run command
    run_parser = subparsers.add_parser('run', help='Run task immediately')
    run_parser.add_argument('--name', default='OMD_Reconciliation', help='Task name')

    # List command
    list_parser = subparsers.add_parser('list', help='List scheduled tasks')
    list_parser.add_argument('--filter', default='OMD', help='Filter by name')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Check for Windows
    if sys.platform != 'win32':
        print("This script is for Windows only.")
        print("Use 'crontab' on Linux/Mac or the scheduler.py with APScheduler.")
        sys.exit(1)

    if args.command == 'create':
        create_task(
            task_name=args.name,
            script_path=args.script,
            config_path=args.config,
            schedule_type=args.schedule,
            time=args.time,
            days=args.days
        )

    elif args.command == 'delete':
        delete_task(args.name)

    elif args.command == 'run':
        run_task(args.name)

    elif args.command == 'list':
        list_tasks(args.filter)


if __name__ == "__main__":
    main()
