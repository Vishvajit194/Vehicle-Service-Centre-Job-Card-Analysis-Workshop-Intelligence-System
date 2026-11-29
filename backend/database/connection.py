"""
Database connection management using SQLAlchemy.

This module provides database connectivity for the SQLite database.
All database interactions should use the functions provided here.
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Optional
from backend import config

# Global engine instance (created once and reused)
_engine = None
_SessionLocal = None


def get_engine():
    """
    Get or create the SQLAlchemy engine.
    
    Returns:
        Engine: SQLAlchemy engine instance
    """
    global _engine
    
    if _engine is None:
        # Create SQLite engine with connection pooling
        database_url = f"sqlite:///{config.DATABASE_FULL_PATH}"
        
        # StaticPool keeps one connection open for SQLite
        # This avoids connection overhead and is safe for SQLite
        _engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},  # Allow multi-threaded access
            poolclass=StaticPool,
            echo=config.DEBUG  # Log SQL queries if debug mode is on
        )
        
        if config.DEBUG:
            print(f"✅ Database engine created: {database_url}")
    
    return _engine


def get_session() -> Session:
    """
    Get a new database session.
    
    Returns:
        Session: SQLAlchemy session for database operations
        
    Usage:
        with get_session() as session:
            result = session.execute(text("SELECT * FROM customers"))
    """
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    
    return _SessionLocal()


def test_connection() -> tuple[bool, str]:
    """
    Test the database connection and validate schema.
    
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        engine = get_engine()
        
        with engine.connect() as conn:
            # Test basic query
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
            
            # Check that required tables exist
            required_tables = [
                'customers', 'vehicles', 'mechanics', 'parts',
                'repair_orders', 'order_parts', 'invoices',
                'bays', 'bay_assignments', 'labour_entries',
                'parts_issues', 'customer_feedback', 'repeat_repair_cases'
            ]
            
            # Query SQLite master table to get list of tables
            result = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            )
            existing_tables = {row[0] for row in result}
            
            missing_tables = set(required_tables) - existing_tables
            
            if missing_tables:
                return False, f"Missing required tables: {', '.join(missing_tables)}"
            
            return True, f"✅ Connection successful. All {len(required_tables)} required tables found."
    
    except Exception as e:
        return False, f"❌ Connection failed: {str(e)}"


def execute_query(query: str, params: Optional[dict] = None):
    """
    Execute a raw SQL query and return results.
    
    Args:
        query: SQL query string
        params: Optional dictionary of parameters for the query
        
    Returns:
        Result proxy with query results
        
    Example:
        result = execute_query(
            "SELECT * FROM customers WHERE city = :city",
            {"city": "Charlotte"}
        )
    """
    try:
        with get_session() as session:
            if params:
                result = session.execute(text(query), params)
            else:
                result = session.execute(text(query))
            
            return result
    except Exception as e:
        if config.DEBUG:
            print(f"Query error: {e}")
        raise


def get_table_count(table_name: str) -> int:
    """
    Get the number of rows in a table.
    
    Args:
        table_name: Name of the table
        
    Returns:
        int: Number of rows in the table
    """
    try:
        with get_session() as session:
            result = session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.scalar()
            return count
    except Exception as e:
        if config.DEBUG:
            print(f"Error counting rows in {table_name}: {e}")
        return 0


if __name__ == '__main__':
    # Test database connection when run directly
    print("Testing database connection...")
    success, message = test_connection()
    print(message)
    
    if success:
        print("\nTable counts:")
        tables = [
            'customers', 'vehicles', 'mechanics', 'parts',
            'repair_orders', 'order_parts', 'invoices',
            'bays', 'bay_assignments', 'labour_entries',
            'parts_issues', 'customer_feedback', 'repeat_repair_cases'
        ]
        
        for table in tables:
            count = get_table_count(table)
            print(f"  {table}: {count} rows")
