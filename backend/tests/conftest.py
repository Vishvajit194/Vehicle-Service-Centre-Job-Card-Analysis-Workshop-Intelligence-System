"""
Pytest fixtures for Vehicle Service Centre Workshop Intelligence System tests.

Provides shared test data and mock objects.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import MagicMock


@pytest.fixture
def sample_parts_issue():
    """Returns a sample parts issue Series."""
    return pd.Series({
        'issue_id': 1,
        'vehicle_id': 1,
        'part_id': 101,
        'part_name': 'Brake Pad',
        'issued_at': pd.Timestamp('2024-01-05 10:00:00'),
        'technician_id': 5,
        'repair_order_id': None
    })


@pytest.fixture
def sample_job_card():
    """Returns a sample job card (repair order) Series."""
    return pd.Series({
        'id': 10,
        'vehicle_id': 1,
        'opened_on': pd.Timestamp('2024-01-01 09:00:00'),
        'closed_on': pd.Timestamp('2024-01-10 17:00:00'),
        'mechanic_id': 5,
        'work_type': 'Brakes',
        'mechanic_name': 'Alice Smith',
        'mechanic_grade': 'Senior'
    })


@pytest.fixture
def sample_repair_orders_df():
    """Returns a sample DataFrame of repair orders for the same vehicle."""
    return pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-03'),
            'mechanic_id': 5,
            'mechanic_name': 'Alice Smith',
            'work_type': 'Oil Change'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-10'),
            'mechanic_id': 5,
            'mechanic_name': 'Alice Smith',
            'work_type': 'Brakes'
        },
        {
            'id': 3,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-15'),
            'closed_on': pd.NaT,
            'mechanic_id': 6,
            'mechanic_name': 'Bob Jones',
            'work_type': 'Scheduled Service'
        }
    ])


@pytest.fixture
def sample_bay_assignments_df():
    """Returns a sample DataFrame of bay assignments."""
    return pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 10.5,
            'bay_entry_at': pd.Timestamp('2024-01-01 08:00:00'),
            'bay_exit_at': pd.Timestamp('2024-01-01 18:30:00'),
            'vehicle_id': 1
        },
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 8.0,
            'bay_entry_at': pd.Timestamp('2024-01-02 09:00:00'),
            'bay_exit_at': pd.Timestamp('2024-01-02 17:00:00'),
            'vehicle_id': 2
        },
        {
            'bay_id': 2,
            'bay_name': 'Bay B',
            'bay_type': 'Diagnostic',
            'occupied_hours': 15.0,
            'bay_entry_at': pd.Timestamp('2024-01-01 08:00:00'),
            'bay_exit_at': pd.Timestamp('2024-01-02 15:00:00'),
            'vehicle_id': 3
        }
    ])


@pytest.fixture
def sample_parts_issues_df():
    """Returns a sample DataFrame of unlinked parts issues."""
    return pd.DataFrame([
        {
            'issue_id': 1,
            'vehicle_id': 1,
            'part_id': 101,
            'part_name': 'Brake Pad',
            'issued_at': pd.Timestamp('2024-01-05 10:00:00'),
            'technician_id': 5,
            'repair_order_id': None
        },
        {
            'issue_id': 2,
            'vehicle_id': 2,
            'part_id': 102,
            'part_name': 'Oil Filter',
            'issued_at': pd.Timestamp('2024-01-06 11:00:00'),
            'technician_id': 6,
            'repair_order_id': None
        }
    ])


@pytest.fixture
def sample_vehicles_df():
    """Returns a sample DataFrame of vehicles."""
    return pd.DataFrame([
        {'id': 1, 'plate': 'ABC-123', 'make_model': 'Toyota Camry'},
        {'id': 2, 'plate': 'XYZ-789', 'make_model': 'Honda Accord'},
        {'id': 3, 'plate': 'DEF-456', 'make_model': 'Ford Focus'}
    ])


@pytest.fixture
def mock_db_queries():
    """Returns a MagicMock of DatabaseQueries with pre-configured return values."""
    mock = MagicMock()
    
    # Default return values
    mock.get_repair_orders.return_value = pd.DataFrame()
    mock.get_parts_issues.return_value = pd.DataFrame()
    mock.get_bay_assignments.return_value = pd.DataFrame()
    mock.get_vehicles.return_value = pd.DataFrame()
    
    return mock
