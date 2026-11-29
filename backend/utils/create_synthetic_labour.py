"""
Create synthetic unlinked labour entries for demonstration.

This script creates demonstration records to showcase the labour matching workflow.
All synthetic records are flagged with is_synthetic=1 for easy identification.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from backend.database.connection import get_session
from datetime import datetime, timedelta
import random

def create_synthetic_labour_entries():
    """Create synthetic unlinked labour entries for demonstration."""
    
    session = get_session()
    
    try:
        # Sample data for synthetic entries
        operation_codes = ['BRKPAD', 'OILCHG', 'TYREROT', 'DIAGN', 'BATTCHK', 'ALIGNMENT', 'CLUTCH']
        service_types = ['Scheduled Service', 'Brakes', 'Tyres and Wheels', 'Diagnostics', 'Battery and Electrics', 'Clutch and Gearbox']
        operation_descriptions = [
            'Replace brake pads front',
            'Engine oil change with filter',
            'Rotate tyres and balance',
            'Diagnostic scan for fault codes',
            'Battery health check and terminal cleaning',
            'Four wheel alignment',
            'Clutch plate replacement'
        ]
        
        # Get some valid technician IDs from existing data
        technician_result = session.execute(
            text("SELECT DISTINCT mechanic_id FROM repair_orders WHERE mechanic_id IS NOT NULL LIMIT 5")
        ).fetchall()
        technician_ids = [row[0] for row in technician_result] if technician_result else [1, 2, 3, 4, 5]
        
        synthetic_entries = []
        
        for i in range(12):
            entry = {
                'technician_id': random.choice(technician_ids),
                'operation_code': random.choice(operation_codes),
                'service_type': random.choice(service_types),
                'operation_description': random.choice(operation_descriptions),
                'hours_worked': round(random.uniform(0.5, 4.0), 2),
                'standard_hours': round(random.uniform(0.5, 3.5), 2),
                'hourly_rate': random.choice([50, 60, 70, 80]),
                'repair_order_id': None,  # Unlinked
                'is_synthetic': 1,
                'record_source': 'synthetic_unlinked_demo'
            }
            # Calculate labour cost
            entry['labour_cost'] = round(entry['hours_worked'] * entry['hourly_rate'], 2)
            synthetic_entries.append(entry)
        
        # Insert synthetic entries
        insert_count = 0
        for entry in synthetic_entries:
            result = session.execute(
                text("""
                    INSERT INTO labour_entries 
                    (technician_id, operation_code, service_type, operation_description, 
                     hours_worked, standard_hours, hourly_rate, labour_cost,
                     repair_order_id, is_synthetic, record_source)
                    VALUES 
                    (:technician_id, :operation_code, :service_type, :operation_description,
                     :hours_worked, :standard_hours, :hourly_rate, :labour_cost,
                     :repair_order_id, :is_synthetic, :record_source)
                """),
                entry
            )
            insert_count += 1
        
        session.commit()
        
        # Verify creation
        verify_result = session.execute(
            text("SELECT COUNT(*) FROM labour_entries WHERE is_synthetic = 1 AND repair_order_id IS NULL")
        ).scalar()
        
        print(f"✅ Successfully created {insert_count} synthetic unlinked labour entries")
        print(f"✅ Verification: {verify_result} synthetic unlinked entries in database")
        print(f"ℹ️  All synthetic entries are flagged with is_synthetic=1")
        
        return True
        
    except Exception as e:
        session.rollback()
        print(f"❌ Error creating synthetic labour entries: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        session.close()


if __name__ == '__main__':
    print("=== Creating Synthetic Unlinked Labour Entries ===\n")
    print("This script creates demonstration records for the labour matching workflow.")
    print("All records are clearly marked with is_synthetic=1.\n")
    
    success = create_synthetic_labour_entries()
    
    if success:
        print("\n✅ Synthetic data creation complete")
        print("You can now test the labour reconciliation workflow")
    else:
        print("\n❌ Synthetic data creation failed")
