#!/usr/bin/env python3
"""
OMD Orders to Inventory On-Hand Reconciliation Tool
Compares orders against inventory and identifies discrepancies
"""

import pandas as pd
import sys
from pathlib import Path
from datetime import datetime


class OMDInventoryReconciler:
    """Reconciles OMD orders against inventory on-hand balances"""
    
    def __init__(self, orders_file, onhand_file):
        self.orders_file = Path(orders_file)
        self.onhand_file = Path(onhand_file)
        self.orders_df = None
        self.onhand_df = None
        self.results = {}
        
    def load_data(self):
        """Load Excel files and validate structure"""
        print("📊 Loading data files...")
        
        try:
            # Load Orders sheet
            self.orders_df = pd.read_excel(self.orders_file)
            required_orders_cols = ['Order Number', 'Order Date', 'Customer Code', 
                                   'Customer Name', 'Item Code', 'Item Name', 'Orders Qty']
            
            # Check if columns exist (case-insensitive)
            orders_cols = {col.lower().strip(): col for col in self.orders_df.columns}
            for req_col in required_orders_cols:
                if req_col.lower() not in orders_cols:
                    raise ValueError(f"Missing column in Orders sheet: {req_col}")
            
            # Standardize column names
            self.orders_df.columns = [col.strip() for col in self.orders_df.columns]
            
            # Load On-Hand sheet
            self.onhand_df = pd.read_excel(self.onhand_file)
            required_onhand_cols = ['Item Code', 'Item Name', 'Sub Inventory', 'On-hand Qty']
            
            onhand_cols = {col.lower().strip(): col for col in self.onhand_df.columns}
            for req_col in required_onhand_cols:
                if req_col.lower() not in onhand_cols:
                    raise ValueError(f"Missing column in On-Hand sheet: {req_col}")
            
            self.onhand_df.columns = [col.strip() for col in self.onhand_df.columns]
            
            print(f"✅ Loaded {len(self.orders_df)} order lines")
            print(f"✅ Loaded {len(self.onhand_df)} inventory records")
            
        except Exception as e:
            print(f"❌ Error loading files: {str(e)}")
            sys.exit(1)
    
    def prepare_data(self):
        """Clean and prepare data for reconciliation"""
        print("\n🔧 Preparing data...")
        
        # Convert Item Code to string and strip whitespace
        self.orders_df['Item Code'] = self.orders_df['Item Code'].astype(str).str.strip()
        self.onhand_df['Item Code'] = self.onhand_df['Item Code'].astype(str).str.strip()
        
        # Convert quantities to numeric
        self.orders_df['Orders Qty'] = pd.to_numeric(self.orders_df['Orders Qty'], errors='coerce').fillna(0)
        self.onhand_df['On-hand Qty'] = pd.to_numeric(self.onhand_df['On-hand Qty'], errors='coerce').fillna(0)
        
        # Aggregate orders by Item Code (sum quantities for same item)
        self.orders_summary = self.orders_df.groupby(['Item Code', 'Item Name']).agg({
            'Orders Qty': 'sum',
            'Order Number': 'count'
        }).rename(columns={'Order Number': 'Order Count'}).reset_index()
        
        # Aggregate on-hand by Item Code (sum across subinventories)
        self.onhand_summary = self.onhand_df.groupby(['Item Code', 'Item Name']).agg({
            'On-hand Qty': 'sum',
            'Sub Inventory': 'count'
        }).rename(columns={'Sub Inventory': 'Subinv Count'}).reset_index()
        
        print(f"✅ Aggregated to {len(self.orders_summary)} unique items in orders")
        print(f"✅ Aggregated to {len(self.onhand_summary)} unique items in inventory")
    
    def reconcile(self):
        """Perform reconciliation and identify discrepancies"""
        print("\n🔍 Performing reconciliation...\n")
        
        # Merge orders with on-hand
        merged = pd.merge(
            self.orders_summary,
            self.onhand_summary,
            on='Item Code',
            how='outer',
            suffixes=('_Orders', '_OnHand'),
            indicator=True
        )
        
        # Calculate variance
        merged['Orders Qty'] = merged['Orders Qty'].fillna(0)
        merged['On-hand Qty'] = merged['On-hand Qty'].fillna(0)
        merged['Variance'] = merged['On-hand Qty'] - merged['Orders Qty']
        merged['Variance %'] = ((merged['Variance'] / merged['Orders Qty']) * 100).replace([float('inf'), -float('inf')], 0)
        
        # Categorize discrepancies
        self.results['items_in_orders_not_in_inventory'] = merged[merged['_merge'] == 'left_only'].copy()
        self.results['items_in_inventory_not_in_orders'] = merged[merged['_merge'] == 'right_only'].copy()
        self.results['matched_items'] = merged[merged['_merge'] == 'both'].copy()
        
        # Flag inventory shortfalls (on-hand < orders)
        matched = self.results['matched_items']
        self.results['inventory_shortfall'] = matched[matched['Variance'] < 0].copy()
        
        # Flag inventory excess (on-hand > orders significantly)
        self.results['inventory_excess'] = matched[matched['Variance'] > matched['Orders Qty'] * 0.1].copy()
        
        # Perfect matches
        self.results['perfect_match'] = matched[matched['Variance'] == 0].copy()
        
        # Generate summary statistics
        self.generate_summary()
    
    def generate_summary(self):
        """Generate reconciliation summary"""
        summary = {
            'Total Items in Orders': len(self.orders_summary),
            'Total Items in Inventory': len(self.onhand_summary),
            'Items Matched': len(self.results['matched_items']),
            'Items in Orders NOT in Inventory': len(self.results['items_in_orders_not_in_inventory']),
            'Items in Inventory NOT in Orders': len(self.results['items_in_inventory_not_in_orders']),
            'Inventory Shortfall (On-hand < Orders)': len(self.results['inventory_shortfall']),
            'Inventory Excess (On-hand >> Orders)': len(self.results['inventory_excess']),
            'Perfect Match (On-hand = Orders)': len(self.results['perfect_match']),
        }
        
        self.results['summary'] = summary
    
    def print_summary(self):
        """Print summary to console"""
        print("=" * 70)
        print("📋 RECONCILIATION SUMMARY")
        print("=" * 70)
        
        for key, value in self.results['summary'].items():
            print(f"{key:.<50} {value:>5}")
        
        print("\n" + "=" * 70)
        print("🚨 CRITICAL ISSUES")
        print("=" * 70)
        
        # Show items in orders but not in inventory
        if len(self.results['items_in_orders_not_in_inventory']) > 0:
            print("\n⚠️  Items in ORDERS but NOT in INVENTORY:")
            missing = self.results['items_in_orders_not_in_inventory'][['Item Code', 'Item Name_Orders', 'Orders Qty', 'Order Count']]
            print(missing.to_string(index=False))
        
        # Show inventory shortfall
        if len(self.results['inventory_shortfall']) > 0:
            print("\n⚠️  INVENTORY SHORTFALL (On-hand < Orders):")
            shortfall = self.results['inventory_shortfall'][['Item Code', 'Item Name_Orders', 'Orders Qty', 'On-hand Qty', 'Variance']].head(10)
            print(shortfall.to_string(index=False))
            if len(self.results['inventory_shortfall']) > 10:
                print(f"\n... and {len(self.results['inventory_shortfall']) - 10} more items")
        
        print("\n" + "=" * 70)
    
    def export_results(self, output_file='reconciliation_results.xlsx'):
        """Export detailed results to Excel"""
        print(f"\n💾 Exporting results to {output_file}...")
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Summary sheet
            summary_df = pd.DataFrame(list(self.results['summary'].items()), 
                                     columns=['Metric', 'Count'])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Items in orders but not in inventory
            if len(self.results['items_in_orders_not_in_inventory']) > 0:
                missing = self.results['items_in_orders_not_in_inventory'][
                    ['Item Code', 'Item Name_Orders', 'Orders Qty', 'Order Count']
                ].rename(columns={'Item Name_Orders': 'Item Name'})
                missing.to_excel(writer, sheet_name='Missing in Inventory', index=False)
            
            # Inventory shortfall
            if len(self.results['inventory_shortfall']) > 0:
                shortfall = self.results['inventory_shortfall'][
                    ['Item Code', 'Item Name_Orders', 'Orders Qty', 'On-hand Qty', 'Variance', 'Variance %']
                ].rename(columns={'Item Name_Orders': 'Item Name'})
                shortfall.to_excel(writer, sheet_name='Inventory Shortfall', index=False)
            
            # Inventory excess
            if len(self.results['inventory_excess']) > 0:
                excess = self.results['inventory_excess'][
                    ['Item Code', 'Item Name_Orders', 'Orders Qty', 'On-hand Qty', 'Variance', 'Variance %']
                ].rename(columns={'Item Name_Orders': 'Item Name'})
                excess.to_excel(writer, sheet_name='Inventory Excess', index=False)
            
            # Perfect matches
            if len(self.results['perfect_match']) > 0:
                perfect = self.results['perfect_match'][
                    ['Item Code', 'Item Name_Orders', 'Orders Qty', 'On-hand Qty']
                ].rename(columns={'Item Name_Orders': 'Item Name'})
                perfect.to_excel(writer, sheet_name='Perfect Match', index=False)
            
            # Detailed reconciliation
            all_items = self.results['matched_items'][
                ['Item Code', 'Item Name_Orders', 'Orders Qty', 'On-hand Qty', 'Variance', 'Variance %']
            ].rename(columns={'Item Name_Orders': 'Item Name'})
            all_items.to_excel(writer, sheet_name='All Items Reconciled', index=False)
        
        print(f"✅ Results exported successfully!")
        return output_file


def main():
    """Main execution function"""
    print("\n" + "=" * 70)
    print("🔄 OMD ORDERS TO INVENTORY ON-HAND RECONCILIATION")
    print("=" * 70 + "\n")
    
    if len(sys.argv) < 3:
        print("Usage: python reconcile.py <orders_file.xlsx> <onhand_file.xlsx> [output_file.xlsx]")
        print("\nExample:")
        print("  python reconcile.py orders.xlsx inventory_onhand.xlsx results.xlsx")
        sys.exit(1)
    
    orders_file = sys.argv[1]
    onhand_file = sys.argv[2]
    output_file = sys.argv[3] if len(sys.argv) > 3 else f"reconciliation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    # Validate files exist
    if not Path(orders_file).exists():
        print(f"❌ Orders file not found: {orders_file}")
        sys.exit(1)
    
    if not Path(onhand_file).exists():
        print(f"❌ On-hand file not found: {onhand_file}")
        sys.exit(1)
    
    # Run reconciliation
    reconciler = OMDInventoryReconciler(orders_file, onhand_file)
    reconciler.load_data()
    reconciler.prepare_data()
    reconciler.reconcile()
    reconciler.print_summary()
    result_file = reconciler.export_results(output_file)
    
    print("\n" + "=" * 70)
    print(f"✅ RECONCILIATION COMPLETE!")
    print(f"📄 Detailed report: {result_file}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
