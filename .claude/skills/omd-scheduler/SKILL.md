---
name: omd-scheduler
description: >
  Scheduled automation for OMD reconciliation. Run reconciliation automatically at specific
  times (daily, weekly, hourly) or manually on-demand. Supports both Python-based scheduling
  (APScheduler) and native Windows Task Scheduler. Use when the user needs to: (1) Schedule
  automatic reconciliation runs, (2) Set up daily/weekly reconciliation jobs, (3) Run
  reconciliation manually via command line, (4) Create Windows scheduled tasks for reconciliation,
  (5) Automate inventory checks at specific times. Triggers: "schedule reconciliation",
  "automate reconciliation", "run reconciliation automatically", "daily reconciliation",
  "scheduled inventory check", "cron job for reconciliation", "windows task scheduler".
---

# OMD Reconciliation Scheduler

Automate OMD reconciliation to run at scheduled times or manually on-demand.

## Quick Start

### 1. Configure the scheduler

```bash
python scripts/scheduler.py config \
  --orders path/to/orders.xlsx \
  --inventory path/to/inventory.xlsx \
  --script path/to/reconcile.py \
  --output ./results
```

### 2. Run manually

```bash
python scripts/scheduler.py run
```

### 3. Enable scheduled runs

```bash
# Set schedule (daily at 8 AM)
python scripts/scheduler.py config --cron "0 8 * * *" --enable-schedule

# Start scheduler
python scripts/scheduler.py start
```

## Commands

| Command | Description |
|---------|-------------|
| `config` | Configure files, schedule, and options |
| `run` | Run reconciliation immediately |
| `start` | Start scheduled execution (uses APScheduler) |
| `status` | Show current configuration |

## Configuration Options

```bash
# Set input/output files
python scripts/scheduler.py config \
  --orders orders.xlsx \
  --inventory inventory.xlsx \
  --script reconcile.py \
  --output ./results

# Set cron schedule
python scripts/scheduler.py config --cron "0 8 * * 1-5"  # Weekdays 8 AM

# Enable/disable scheduling
python scripts/scheduler.py config --enable-schedule
python scripts/scheduler.py config --disable-schedule
```

## Cron Format

Format: `minute hour day month weekday`

| Expression | Meaning |
|------------|---------|
| `0 8 * * *` | Daily at 8:00 AM |
| `0 8 * * 1-5` | Weekdays at 8:00 AM |
| `0 */2 * * *` | Every 2 hours |
| `30 7 1 * *` | 1st of month at 7:30 AM |
| `0 6,18 * * *` | 6 AM and 6 PM daily |

## Windows Task Scheduler

For native Windows scheduling without keeping Python running:

```bash
# Create daily task at 8 AM
python scripts/windows_task.py create \
  --script scripts/scheduler.py \
  --config scheduler_config.json \
  --time 08:00

# Create weekday task
python scripts/windows_task.py create \
  --script scripts/scheduler.py \
  --config scheduler_config.json \
  --schedule WEEKLY \
  --days MON,TUE,WED,THU,FRI \
  --time 08:00

# Run task now
python scripts/windows_task.py run

# Delete task
python scripts/windows_task.py delete

# List OMD tasks
python scripts/windows_task.py list
```

## Configuration File

The scheduler stores settings in `scheduler_config.json`:

```json
{
  "orders_file": "path/to/orders.xlsx",
  "inventory_file": "path/to/inventory.xlsx",
  "output_dir": "./results",
  "reconcile_script": "path/to/reconcile.py",
  "schedule": {
    "enabled": true,
    "cron": "0 8 * * *",
    "timezone": "UTC"
  },
  "notifications": {
    "enabled": false,
    "on_success": true,
    "on_failure": true
  }
}
```

## Output

Results are saved to the output directory with timestamps:

```
results/
├── reconciliation_20260112_080000.xlsx
├── reconciliation_20260113_080000.xlsx
└── logs/
    └── scheduler_20260112.log
```

## Dependencies

```bash
# Required for scheduled execution
pip install apscheduler

# Already required by omd-reconciliation
pip install pandas openpyxl
```

## Workflow Options

### Option 1: Python Scheduler (Cross-platform)

Keep Python running to execute on schedule:

```bash
python scripts/scheduler.py start
```

- Works on Windows, Mac, Linux
- Requires Python process running
- Use with `nohup` or as a service

### Option 2: Windows Task Scheduler (Windows only)

Create native Windows task:

```bash
python scripts/windows_task.py create --script scheduler.py --config config.json
```

- No Python process needed
- Survives reboots
- Use Task Scheduler GUI to manage

### Option 3: Manual Execution

Run on-demand:

```bash
python scripts/scheduler.py run
```

## Integration with omd-reconciliation

This scheduler calls the `reconcile.py` script from the omd-reconciliation skill. Ensure the path is correctly configured:

```bash
python scripts/scheduler.py config \
  --script /path/to/.claude/skills/omd-reconciliation/scripts/reconcile.py
```
