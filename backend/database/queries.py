"""
Reusable database query functions.

This module provides clean, reusable query functions for all tables.
All queries return pandas DataFrames for easy analysis and visualization.
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
from sqlalchemy import text
from typing import Optional
from datetime import datetime
from backend import config
from backend.database.connection import get_session


class DatabaseQueries:
    """
    Collection of reusable database query methods.
    All methods return pandas DataFrames.
    """
    
    @staticmethod
    def get_customers(customer_id: Optional[int] = None) -> pd.DataFrame:
        """Get customer records."""
        query = "SELECT * FROM customers"
        if customer_id:
            query += f" WHERE id = {customer_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_vehicles(vehicle_id: Optional[int] = None) -> pd.DataFrame:
        """Get vehicle records."""
        query = "SELECT * FROM vehicles"
        if vehicle_id:
            query += f" WHERE id = {vehicle_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_mechanics(mechanic_id: Optional[int] = None) -> pd.DataFrame:
        """Get mechanic records."""
        query = "SELECT * FROM mechanics"
        if mechanic_id:
            query += f" WHERE id = {mechanic_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_parts(part_id: Optional[int] = None) -> pd.DataFrame:
        """Get parts catalog."""
        query = "SELECT * FROM parts"
        if part_id:
            query += f" WHERE id = {part_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_repair_orders(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        mechanic_id: Optional[int] = None,
        work_type: Optional[str] = None,
        vehicle_id: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get repair orders with optional filters.
        
        Args:
            start_date: Filter by opened_on >= start_date (YYYY-MM-DD)
            end_date: Filter by opened_on <= end_date (YYYY-MM-DD)
            mechanic_id: Filter by mechanic
            work_type: Filter by work type
            vehicle_id: Filter by vehicle
        """
        query = """
            SELECT 
                ro.*,
                v.plate as vehicle_plate,
                v.make_model,
                c.first_name || ' ' || c.last_name as customer_name,
                c.phone as customer_phone,
                m.first_name || ' ' || m.last_name as mechanic_name,
                m.grade as mechanic_grade
            FROM repair_orders ro
            LEFT JOIN vehicles v ON ro.vehicle_id = v.id
            LEFT JOIN customers c ON ro.customer_id = c.id
            LEFT JOIN mechanics m ON ro.mechanic_id = m.id
            WHERE 1=1
        """
        
        if start_date:
            query += f" AND date(ro.opened_on) >= date('{start_date}')"
        if end_date:
            query += f" AND date(ro.opened_on) <= date('{end_date}')"
        if mechanic_id:
            query += f" AND ro.mechanic_id = {mechanic_id}"
        if work_type:
            query += f" AND ro.work_type = '{work_type}'"
        if vehicle_id:
            query += f" AND ro.vehicle_id = {vehicle_id}"
        
        query += " ORDER BY ro.opened_on DESC"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            # Parse dates
            if not df.empty:
                df['opened_on'] = pd.to_datetime(df['opened_on'], errors='coerce')
                df['closed_on'] = pd.to_datetime(df['closed_on'], errors='coerce')
            return df
    
    @staticmethod
    def get_order_parts(repair_order_id: Optional[int] = None) -> pd.DataFrame:
        """Get parts used in repair orders."""
        query = """
            SELECT 
                op.*,
                p.name as part_name,
                p.part_no
            FROM order_parts op
            LEFT JOIN parts p ON op.part_id = p.id
        """
        
        if repair_order_id:
            query += f" WHERE op.repair_order_id = {repair_order_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_invoices(repair_order_id: Optional[int] = None) -> pd.DataFrame:
        """Get invoice records."""
        query = "SELECT * FROM invoices"
        if repair_order_id:
            query += f" WHERE repair_order_id = {repair_order_id}"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            if not df.empty:
                df['issued_on'] = pd.to_datetime(df['issued_on'], errors='coerce')
                df['paid_on'] = pd.to_datetime(df['paid_on'], errors='coerce')
            return df
    
    @staticmethod
    def get_bays() -> pd.DataFrame:
        """Get workshop bay information."""
        with get_session() as session:
            return pd.read_sql("SELECT * FROM bays", session.bind)
    
    @staticmethod
    def get_bay_assignments(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        bay_id: Optional[int] = None
    ) -> pd.DataFrame:
        """Get bay assignment records with optional filters."""
        query = """
            SELECT 
                ba.*,
                b.bay_name,
                b.bay_type,
                v.plate as vehicle_plate,
                m.first_name || ' ' || m.last_name as mechanic_name
            FROM bay_assignments ba
            LEFT JOIN bays b ON ba.bay_id = b.bay_id
            LEFT JOIN vehicles v ON ba.vehicle_id = v.id
            LEFT JOIN mechanics m ON ba.technician_id = m.id
            WHERE 1=1
        """
        
        if start_date:
            query += f" AND date(ba.bay_entry_at) >= date('{start_date}')"
        if end_date:
            query += f" AND date(ba.bay_exit_at) <= date('{end_date}')"
        if bay_id:
            query += f" AND ba.bay_id = {bay_id}"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            if not df.empty:
                df['bay_entry_at'] = pd.to_datetime(df['bay_entry_at'], errors='coerce')
                df['bay_exit_at'] = pd.to_datetime(df['bay_exit_at'], errors='coerce')
            return df
    
    @staticmethod
    def get_labour_entries(
        repair_order_id: Optional[int] = None,
        technician_id: Optional[int] = None
    ) -> pd.DataFrame:
        """Get labour entry records."""
        query = """
            SELECT 
                le.*,
                m.first_name || ' ' || m.last_name as mechanic_name,
                ro.work_type as job_work_type
            FROM labour_entries le
            LEFT JOIN mechanics m ON le.technician_id = m.id
            LEFT JOIN repair_orders ro ON le.repair_order_id = ro.id
            WHERE 1=1
        """
        
        if repair_order_id:
            query += f" AND le.repair_order_id = {repair_order_id}"
        if technician_id:
            query += f" AND le.technician_id = {technician_id}"
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_parts_issues(
        unlinked_only: bool = False,
        vehicle_id: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get parts issue records.
        
        Args:
            unlinked_only: If True, only return parts issues without repair_order_id
            vehicle_id: Filter by vehicle
        """
        query = """
            SELECT 
                pi.*,
                p.name as part_name,
                p.part_no,
                v.plate as vehicle_plate,
                m.first_name || ' ' || m.last_name as mechanic_name
            FROM parts_issues pi
            LEFT JOIN parts p ON pi.part_id = p.id
            LEFT JOIN vehicles v ON pi.vehicle_id = v.id
            LEFT JOIN mechanics m ON pi.technician_id = m.id
            WHERE 1=1
        """
        
        if unlinked_only:
            query += " AND pi.repair_order_id IS NULL"
        if vehicle_id:
            query += f" AND pi.vehicle_id = {vehicle_id}"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            if not df.empty:
                df['issued_at'] = pd.to_datetime(df['issued_at'], errors='coerce')
            return df
    
    @staticmethod
    def get_customer_feedback(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        min_rating: Optional[int] = None,
        max_rating: Optional[int] = None
    ) -> pd.DataFrame:
        """Get customer feedback records with optional filters."""
        query = """
            SELECT 
                cf.*,
                v.plate as vehicle_plate,
                c.first_name || ' ' || c.last_name as customer_name
            FROM customer_feedback cf
            LEFT JOIN vehicles v ON cf.vehicle_id = v.id
            LEFT JOIN customers c ON cf.customer_id = c.id
            WHERE 1=1
        """
        
        if start_date:
            query += f" AND date(cf.feedback_date) >= date('{start_date}')"
        if end_date:
            query += f" AND date(cf.feedback_date) <= date('{end_date}')"
        if min_rating:
            query += f" AND cf.rating >= {min_rating}"
        if max_rating:
            query += f" AND cf.rating <= {max_rating}"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            if not df.empty:
                df['feedback_date'] = pd.to_datetime(df['feedback_date'], errors='coerce')
            return df
    
    @staticmethod
    def get_repeat_repair_cases() -> pd.DataFrame:
        """
        Get ground-truth repeat repair cases.
        
        Note: This is for validation only. Do NOT use as input to 
        repeat repair detection algorithm.
        """
        query = """
            SELECT 
                rrc.*,
                v.plate as vehicle_plate,
                v.make_model
            FROM repeat_repair_cases rrc
            LEFT JOIN vehicles v ON rrc.vehicle_id = v.id
        """
        
        with get_session() as session:
            return pd.read_sql(query, session.bind)
    
    @staticmethod
    def get_work_types() -> list[str]:
        """Get list of unique work types from repair orders."""
        query = "SELECT DISTINCT work_type FROM repair_orders ORDER BY work_type"
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            return df['work_type'].tolist()
    
    @staticmethod
    def get_date_range() -> tuple[datetime, datetime]:
        """
        Get the date range of repair orders in the database.
        
        Returns:
            tuple: (min_date, max_date)
        """
        query = """
            SELECT 
                MIN(date(opened_on)) as min_date,
                MAX(date(opened_on)) as max_date
            FROM repair_orders
        """
        
        with get_session() as session:
            df = pd.read_sql(query, session.bind)
            min_date = pd.to_datetime(df['min_date'].iloc[0])
            max_date = pd.to_datetime(df['max_date'].iloc[0])
            return min_date, max_date


if __name__ == '__main__':
    # Test queries when run directly
    print("Testing database queries...\n")
    
    db = DatabaseQueries()
    
    # Test each query
    print(f"Customers: {len(db.get_customers())} records")
    print(f"Vehicles: {len(db.get_vehicles())} records")
    print(f"Mechanics: {len(db.get_mechanics())} records")
    print(f"Parts: {len(db.get_parts())} records")
    print(f"Repair Orders: {len(db.get_repair_orders())} records")
    print(f"Unlinked Parts Issues: {len(db.get_parts_issues(unlinked_only=True))} records")
    print(f"Customer Feedback: {len(db.get_customer_feedback())} records")
    
    min_date, max_date = db.get_date_range()
    print(f"\nDate range: {min_date.date()} to {max_date.date()}")
    
    work_types = db.get_work_types()
    print(f"\nWork types ({len(work_types)}):")
    for wt in work_types:
        print(f"  - {wt}")
