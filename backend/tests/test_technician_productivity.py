"""
Unit tests for services/technician_analysis.py
Tests TechnicianAnalysisService with mocked database.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import pandas as pd
from unittest.mock import patch
from services.technician_analysis import TechnicianAnalysisService


def test_empty_labour_data_returns_zero_efficiency():
    """Test that empty labour_entries results in zero labour efficiency for all technicians."""
    service = TechnicianAnalysisService()
    
    # Mock repair orders with technicians
    mock_repair_orders = pd.DataFrame([
        {
            'id': 1,
            'mechanic_id': 1,
            'mechanic_name': 'Alice Smith',
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'mechanic_id': 2,
            'mechanic_name': 'Bob Jones',
            'opened_on': pd.Timestamp('2024-01-02'),
            'closed_on': pd.Timestamp('2024-01-06'),
            'work_type': 'Oil Change'
        }
    ])
    
    # Mock empty labour entries
    mock_labour_entries = pd.DataFrame()
    
    # Mock empty customer feedback
    mock_feedback = pd.DataFrame()
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_repair_orders):
        with patch.object(service.db, 'get_labour_entries', return_value=mock_labour_entries):
            with patch.object(service.db, 'get_customer_feedback', return_value=mock_feedback):
                result = service.get_technician_productivity()
                
                # Should have 2 technicians
                assert len(result) == 2
                
                # Both should have zero labour efficiency
                assert result.iloc[0]['labour_efficiency_pct'] == 0
                assert result.iloc[1]['labour_efficiency_pct'] == 0
                
                # Both should have zero hours
                assert result.iloc[0]['actual_hours'] == 0
                assert result.iloc[1]['actual_hours'] == 0
                assert result.iloc[0]['standard_hours'] == 0
                assert result.iloc[1]['standard_hours'] == 0


def test_zero_actual_hours_returns_zero_efficiency():
    """Test that technicians with zero actual hours return zero efficiency without errors."""
    service = TechnicianAnalysisService()
    
    # Mock repair orders
    mock_repair_orders = pd.DataFrame([
        {
            'id': 1,
            'mechanic_id': 1,
            'mechanic_name': 'Alice Smith',
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        }
    ])
    
    # Mock labour entries with zero actual hours
    mock_labour_entries = pd.DataFrame([
        {
            'technician_id': 1,
            'hours_worked': 0.0,  # Zero actual hours
            'standard_hours': 10.0
        }
    ])
    
    # Mock empty customer feedback
    mock_feedback = pd.DataFrame()
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_repair_orders):
        with patch.object(service.db, 'get_labour_entries', return_value=mock_labour_entries):
            with patch.object(service.db, 'get_customer_feedback', return_value=mock_feedback):
                result = service.get_technician_productivity()
                
                # Should have 1 technician
                assert len(result) == 1
                
                # Should have zero efficiency (no division by zero error)
                assert result.iloc[0]['labour_efficiency_pct'] == 0
                assert result.iloc[0]['actual_hours'] == 0.0
                assert result.iloc[0]['standard_hours'] == 10.0


def test_technician_id_to_mechanic_id_join():
    """Test that labour entries join correctly with technician_id to mechanic_id."""
    service = TechnicianAnalysisService()
    
    # Mock repair orders
    mock_repair_orders = pd.DataFrame([
        {
            'id': 1,
            'mechanic_id': 5,
            'mechanic_name': 'Alice Smith',
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'mechanic_id': 6,
            'mechanic_name': 'Bob Jones',
            'opened_on': pd.Timestamp('2024-01-02'),
            'closed_on': pd.Timestamp('2024-01-06'),
            'work_type': 'Oil Change'
        }
    ])
    
    # Mock labour entries with matching technician_id
    mock_labour_entries = pd.DataFrame([
        {
            'technician_id': 5,
            'hours_worked': 8.0,
            'standard_hours': 10.0
        },
        {
            'technician_id': 6,
            'hours_worked': 12.0,
            'standard_hours': 10.0
        }
    ])
    
    # Mock empty customer feedback
    mock_feedback = pd.DataFrame()
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_repair_orders):
        with patch.object(service.db, 'get_labour_entries', return_value=mock_labour_entries):
            with patch.object(service.db, 'get_customer_feedback', return_value=mock_feedback):
                result = service.get_technician_productivity()
                
                # Should have 2 technicians
                assert len(result) == 2
                
                # Verify join succeeded and data is correct
                alice = result[result['mechanic_name'] == 'Alice Smith'].iloc[0]
                bob = result[result['mechanic_name'] == 'Bob Jones'].iloc[0]
                
                # Alice (mechanic_id=5, technician_id=5)
                assert alice['mechanic_id'] == 5
                assert alice['actual_hours'] == 8.0
                assert alice['standard_hours'] == 10.0
                # Efficiency: (10.0 / 8.0) * 100 = 125%
                assert alice['labour_efficiency_pct'] == 125.0
                
                # Bob (mechanic_id=6, technician_id=6)
                assert bob['mechanic_id'] == 6
                assert bob['actual_hours'] == 12.0
                assert bob['standard_hours'] == 10.0
                # Efficiency: (10.0 / 12.0) * 100 = 83.33...%
                assert round(bob['labour_efficiency_pct'], 2) == 83.33
