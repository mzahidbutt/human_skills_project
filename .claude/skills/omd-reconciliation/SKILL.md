---
name: omd-reconciliation
description: >
  Automates reconciliation of OMD (Order Management) orders against inventory on-hand balances.
  Identifies discrepancies, shortfalls, and excess inventory in minutes instead of hours.
  Use when the user needs to: (1) Compare orders vs inventory by Item Code, (2) Identify items
  in orders but not in inventory, (3) Flag inventory shortfalls where on-hand < orders,
  (4) Detect excess inventory, (5) Generate Excel reconciliation reports, (6) Reconcile
  Oracle EBS OMD data. Triggers: "reconcile orders", "inventory reconciliation", "omd reconciliation",
  "orders vs inventory", "compare orders inventory", "inventory shortfall", "inventory excess".
---

# OMD Orders to Inventory On-Hand Reconciliation

Reconcile OMD orders against inventory on-hand balances to identify discrepancies.

## Quick Start

Run the reconciliation script with two Excel files:

```bash
python scripts/reconcile.py <orders.xlsx> <inventory_onhand.xlsx> [output.xlsx]
```

## Input Requirements

### Orders File (Excel)

Required columns (case-insensitive):
- Order Number
- Order Date
- Customer Code
- Customer Name
- Item Code
- Item Name
- Orders Qty

### Inventory On-Hand File (Excel)

Required columns (case-insensitive):
- Item Code
- Item Name
- Sub Inventory
- On-hand Qty

## Output

Multi-sheet Excel workbook with:

| Sheet | Description |
|-------|-------------|
| Summary | High-level metrics and counts |
| Missing in Inventory | Items ordered but not in inventory |
| Inventory Shortfall | Items where on-hand < orders |
| Inventory Excess | Items with >10% more inventory than orders |
| Perfect Match | Items where on-hand equals orders |
| All Items Reconciled | Complete item-by-item analysis |

## Workflow

1. Load and validate both Excel files
2. Aggregate orders by Item Code (sum quantities)
3. Aggregate inventory by Item Code (sum across subinventories)
4. Merge and calculate variances
5. Categorize discrepancies
6. Export results to Excel

## Variance Calculation

```
Variance = On-hand Qty - Orders Qty
Variance % = (Variance / Orders Qty) * 100
```

## Categorization Rules

- **Missing**: Item in orders but not in inventory data
- **Shortfall**: On-hand Qty < Orders Qty (negative variance)
- **Excess**: On-hand Qty > Orders Qty by more than 10%
- **Perfect Match**: On-hand Qty = Orders Qty (zero variance)

## Sample Files

Sample input/output files available in `assets/`:
- `assets/orders.xlsx` - Sample orders file
- `assets/inventory_onhand.xlsx` - Sample inventory file
- `assets/sample_results.xlsx` - Example output

## Dependencies

Install before first use:

```bash
pip install pandas>=2.0.0 openpyxl>=3.1.0
```

## Troubleshooting

**Missing column error**: Ensure Excel column names match exactly (case doesn't matter).

**Items not matching**: Item Codes must match exactly. Whitespace is auto-trimmed.

**Python not found**: Install Python 3.8+ and add to PATH.
