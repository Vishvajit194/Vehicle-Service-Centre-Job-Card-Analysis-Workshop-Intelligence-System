"""
Create Synthetic Labour Entries

This script creates a small set of synthetic unlinked labour entries 
for demonstration and testing of the labour reconciliation workflow.

Synthetic records are marked with is_synthetic=1 for clear distinction
from production data.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import logging
from sqlalchemy import text
from backend.database.connection import get_session

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_synthetic_labour_entries():
    """
    Create synthetic unlinked labour entries for demonstration.
    
    Returns:
        Number of records created
    """
    session = get_session()
    
    try:
        # First, check if is_synthetic column exists, add if not
        result = session.execute(text("PRAGMA table_info(labour_entries)"))
        columns = [row[1] for row in result.fetchall()]
        
        if 'is_synthetic' not in columns:
            logger.info("Adding is_synthetic column to labour_entries table...")
            session.execute(text(
                "ALTER TABLE labour_entries ADD COLUMN is_synthetic INTEGER DEFAULT 0"
            ))
            session.commit()
            logger.info("✓ Added is_synthetic column")
        
        # Check how many synthetic entries already exist
        existing = session.execute(
            text("SELECT COUNT(*) FROM labour_entries WHERE is_synthetic = 1")
        ).fetchone()[0]
        
        if existing > 0:
            logger.info(f"Found {existing} existing synthetic labour entries")
            user_input = input(f"Delete existing {existing} synthetic entries and recreate? (y/n): ")
            if user_input.lower() == 'y':
                session.execute(text("DELETE FROM labour_entries WHERE is_synthetic = 1"))
                session.commit()
                logger.info(f"✓ Deleted {existing} synthetic entries")
            else:
                logger.info("Keeping existing synthetic entries")
                return existing
        
        # Get available technician IDs
        technicians = session.execute(text("SELECT id FROM technicians LIMIT 5")).fetchall()
        technician_ids = [t[0] for t in technicians]
        
        if not technician_ids:
            logger.error("No technicians found in database")
            return 0
        
        # Define synthetic labour entries
        synthetic_entries = [
            {
                'technician_id': technician_ids[0] if len(technician_ids) > 0 else 1,
                'operation_code': 'BRKPAD',
                'operation_description': 'Replace front brake pads',
                'service_type': 'brakes',
                'hours_worked': 1.5,
                'standard_hours': 1.0,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[1] if len(technician_ids) > 1 else 1,
                'operation_code': 'OILCHG',
                'operation_description': 'Engine oil and filter change',
                'service_type': 'scheduled_service',
                'hours_worked': 0.5,
                'standard_hours': 0.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[0] if len(technician_ids) > 0 else 1,
                'operation_code': 'TYRE',
                'operation_description': 'Replace rear tyres',
                'service_type': 'tyres_and_wheels',
                'hours_worked': 1.0,
                'standard_hours': 0.75,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[2] if len(technician_ids) > 2 else 1,
                'operation_code': 'DIAGN',
                'operation_description': 'Engine diagnostic check',
                'service_type': 'diagnostics',
                'hours_worked': 1.5,
                'standard_hours': 1.0,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[1] if len(technician_ids) > 1 else 1,
                'operation_code': 'CLUTCH',
                'operation_description': 'Clutch replacement',
                'service_type': 'clutch_and_gearbox',
                'hours_worked': 4.0,
                'standard_hours': 3.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[3] if len(technician_ids) > 3 else 1,
                'operation_code': 'COOLANT',
                'operation_description': 'Coolant system flush',
                'service_type': 'cooling_system',
                'hours_worked': 1.0,
                'standard_hours': 1.0,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[0] if len(technician_ids) > 0 else 1,
                'operation_code': 'BATTERY',
                'operation_description': 'Battery replacement',
                'service_type': 'battery_and_electrics',
                'hours_worked': 0.5,
                'standard_hours': 0.25,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[4] if len(technician_ids) > 4 else 1,
                'operation_code': 'EXHAUST',
                'operation_description': 'Exhaust system repair',
                'service_type': 'exhaust',
                'hours_worked': 2.0,
                'standard_hours': 1.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[2] if len(technician_ids) > 2 else 1,
                'operation_code': 'SUSPEN',
                'operation_description': 'Replace front shock absorbers',
                'service_type': 'suspension',
                'hours_worked': 2.5,
                'standard_hours': 2.0,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[1] if len(technician_ids) > 1 else 1,
                'operation_code': 'AIRFLT',
                'operation_description': 'Replace air and cabin filters',
                'service_type': 'scheduled_service',
                'hours_worked': 0.5,
                'standard_hours': 0.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[3] if len(technician_ids) > 3 else 1,
                'operation_code': 'BRKFLUID',
                'operation_description': 'Brake fluid replacement',
                'service_type': 'brakes',
                'hours_worked': 0.75,
                'standard_hours': 0.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
            {
                'technician_id': technician_ids[0] if len(technician_ids) > 0 else 1,
                'operation_code': 'BODYWORK',
                'operation_description': 'Replace front bumper',
                'service_type': 'bodywork',
                'hours_worked': 3.0,
                'standard_hours': 2.5,
                'repair_order_id': None,
                'is_synthetic': 1
            },
        ]
        
        # Insert synthetic entries
        insert_sql = text("""
            INSERT INTO labour_entries (
                technician_id, operation_code, operation_description, 
                service_type, hours_worked, standard_hours, 
                repair_order_id, is_synthetic
            ) VALUES (
                :technician_id, :operation_code, :operation_description,
                :service_type, :hours_worked, :standard_hours,
                :repair_order_id, :is_synthetic
            )
        """)
        
        for entry in synthetic_entries:
            session.execute(insert_sql, entry)
        
        session.commit()
        
        count = len(synthetic_entries)
        logger.info(f"✓ Created {count} synthetic labour entries")
        logger.info("These entries are marked with is_synthetic=1 for clear distinction")
        
        return count
        
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to create synthetic labour entries: {e}")
        return 0
    finally:
        session.close()


def delete_synthetic_labour_entries():
    """Delete all synthetic labour entries."""
    session = get_session()
    
    try:
        result = session.execute(text(
            "DELETE FROM labour_entries WHERE is_synthetic = 1"
        ))
        count = result.rowcount
        session.commit()
        logger.info(f"✓ Deleted {count} synthetic labour entries")
        return count
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to delete synthetic labour entries: {e}")
        return 0
    finally:
        session.close()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Manage synthetic labour entries')
    parser.add_argument(
        'action',
        choices=['create', 'delete', 'count'],
        help='Action to perform'
    )
    
    args = parser.parse_args()
    
    if args.action == 'create':
        count = create_synthetic_labour_entries()
        print(f"\n{'='*60}")
        print(f"Created {count} synthetic labour entries")
        print(f"These can be used to test the Labour Reconciliation workflow")
        print(f"To remove them later, run: python {__file__} delete")
        print(f"{'='*60}\n")
    
    elif args.action == 'delete':
        count = delete_synthetic_labour_entries()
        print(f"Deleted {count} synthetic labour entries")
    
    elif args.action == 'count':
        session = get_session()
        try:
            count = session.execute(
                text("SELECT COUNT(*) FROM labour_entries WHERE is_synthetic = 1")
            ).fetchone()[0]
            print(f"Found {count} synthetic labour entries")
        finally:
            session.close()
