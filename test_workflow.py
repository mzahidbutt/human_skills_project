#!/usr/bin/env python3
"""
Human Into Skills - Full Workflow Test Script
Tests all three skills: omd-reconciliation, omd-scheduler, omd-email-alerts
"""

import subprocess
import sys
from pathlib import Path
from datetime import datetime


def run_command(description: str, cmd: list, cwd: Path = None) -> bool:
    """Run a command and report results"""
    print(f"\n{'='*60}")
    print(f"TEST: {description}")
    print(f"{'='*60}")
    print(f"Command: {' '.join(cmd)}\n")

    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.stdout:
            print(result.stdout)

        if result.returncode == 0:
            print(f"\n[PASS] {description}")
            return True
        else:
            print(f"\n[FAIL] {description}")
            if result.stderr:
                print(f"Error: {result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print(f"\n[FAIL] {description} - Timeout")
        return False
    except Exception as e:
        print(f"\n[FAIL] {description} - {str(e)}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("HUMAN INTO SKILLS - FULL WORKFLOW TEST")
    print("=" * 60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Set paths
    project_root = Path(__file__).parent
    skills_dir = project_root / ".claude" / "skills"
    test_dir = project_root / "test"
    data_dir = test_dir / "data"
    results_dir = test_dir / "results"

    # Ensure directories exist
    data_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    # Copy sample data if not exists
    sample_orders = skills_dir / "omd-reconciliation" / "assets" / "orders.xlsx"
    sample_inventory = skills_dir / "omd-reconciliation" / "assets" / "inventory_onhand.xlsx"

    if sample_orders.exists() and not (data_dir / "orders.xlsx").exists():
        import shutil
        shutil.copy(sample_orders, data_dir / "orders.xlsx")
        print(f"[INFO] Copied sample orders.xlsx to test/data/")

    if sample_inventory.exists() and not (data_dir / "inventory_onhand.xlsx").exists():
        import shutil
        shutil.copy(sample_inventory, data_dir / "inventory_onhand.xlsx")
        print(f"[INFO] Copied sample inventory_onhand.xlsx to test/data/")

    results = []

    # Test 1: Direct Reconciliation
    test1 = run_command(
        "Step 1: omd-reconciliation - Direct reconciliation",
        [
            "uv", "run", "python",
            str(skills_dir / "omd-reconciliation" / "scripts" / "reconcile.py"),
            str(data_dir / "orders.xlsx"),
            str(data_dir / "inventory_onhand.xlsx"),
            str(results_dir / "step1_direct_reconciliation.xlsx")
        ],
        cwd=project_root
    )
    results.append(("omd-reconciliation (direct)", test1))

    # Test 2: Scheduler Configuration
    test2 = run_command(
        "Step 2: omd-scheduler - Configure scheduler",
        [
            "uv", "run", "python",
            str(skills_dir / "omd-scheduler" / "scripts" / "scheduler.py"),
            "config",
            "--orders", str(data_dir / "orders.xlsx"),
            "--inventory", str(data_dir / "inventory_onhand.xlsx"),
            "--script", str(skills_dir / "omd-reconciliation" / "scripts" / "reconcile.py"),
            "--output", str(results_dir)
        ],
        cwd=project_root
    )
    results.append(("omd-scheduler (config)", test2))

    # Test 3: Scheduler Manual Run
    test3 = run_command(
        "Step 3: omd-scheduler - Manual run",
        [
            "uv", "run", "python",
            str(skills_dir / "omd-scheduler" / "scripts" / "scheduler.py"),
            "run"
        ],
        cwd=project_root
    )
    results.append(("omd-scheduler (run)", test3))

    # Test 4: Email Alerts Status
    test4 = run_command(
        "Step 4: omd-email-alerts - Check status",
        [
            "uv", "run", "python",
            str(skills_dir / "omd-email-alerts" / "scripts" / "email_notifier.py"),
            "status"
        ],
        cwd=project_root
    )
    results.append(("omd-email-alerts (status)", test4))

    # Test 5: Email Alerts Process Results
    # Find the most recent reconciliation file
    result_files = list(results_dir.glob("*.xlsx"))
    if result_files:
        latest_result = max(result_files, key=lambda p: p.stat().st_mtime)
        test5 = run_command(
            "Step 5: omd-email-alerts - Process results (no SMTP)",
            [
                "uv", "run", "python",
                str(skills_dir / "omd-email-alerts" / "scripts" / "email_notifier.py"),
                "process",
                str(latest_result)
            ],
            cwd=project_root
        )
        results.append(("omd-email-alerts (process)", test5))
    else:
        print("\n[SKIP] No result files found for email processing test")
        results.append(("omd-email-alerts (process)", False))

    # Print Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = 0
    failed = 0

    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {name}")
        if result:
            passed += 1
        else:
            failed += 1

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed")
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # List generated files
    print("\nGenerated Files:")
    for f in sorted(results_dir.glob("*.xlsx")):
        print(f"  - {f.name}")

    print("\nConfiguration Files:")
    config_files = ["scheduler_config.json", "email_config.json"]
    for cf in config_files:
        if (project_root / cf).exists():
            print(f"  - {cf}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
