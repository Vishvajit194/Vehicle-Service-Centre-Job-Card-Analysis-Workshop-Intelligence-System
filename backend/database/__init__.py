"""
Database module for Workshop Intelligence System.
Provides database connectivity and query utilities.
"""

from .connection import get_engine, get_session, test_connection
from .queries import DatabaseQueries

__all__ = ['get_engine', 'get_session', 'test_connection', 'DatabaseQueries']
