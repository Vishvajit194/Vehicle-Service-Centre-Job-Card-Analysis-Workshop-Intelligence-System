"""
Unit tests for services/bay_analysis.py
Tests BayAnalysisService with mocked database.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import pandas as pd
from unittest.mock import patch
from services.bay_analysis import BayAnalysisService
import config


def test_should_calculate_utilization_percent():
    """Test utilization percentage calculation."""
    service = BayAnalysisService()
    
    # 1 bay with 40 occupied hours over 7 days
    # Available: (7/7) * 5 days * 8 hours = 40 hours
    # Utilization: 40/40 = 100%
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 40.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.calculate_bay_utilization(
            start_date='2024-01-01',
            end_date='2024-01-07'
        )
        
        assert len(result) == 1
        assert result.iloc[0]['utilization_percent'] == 100.0


def test_should_return_zero_utilization_for_no_assignments():
    """Test zero utilization for empty assignments."""
    service = BayAnalysisService()
    
    with patch.object(service.db, 'get_bay_assignments', return_value=pd.DataFrame()):
        result = service.calculate_bay_utilization()
        
        assert len(result) == 0


def test_should_sort_busiest_bays_descending():
    """Test bays sorted by utilization descending."""
    service = BayAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 20.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-14'),
        },
        {
            'bay_id': 2,
            'bay_name': 'Bay B',
            'bay_type': 'Diagnostic',
            'occupied_hours': 60.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-14'),
        },
        {
            'bay_id': 3,
            'bay_name': 'Bay C',
            'bay_type': 'Standard',
            'occupied_hours': 40.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-14'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.get_busiest_bays()
        
        # Should be sorted descending by utilization
        assert len(result) == 3
        assert result.iloc[0]['bay_name'] == 'Bay B'  # Highest utilization
        assert result.iloc[2]['bay_name'] == 'Bay A'  # Lowest utilization


def test_should_use_config_operating_hours():
    """Test that config operating hours are used."""
    service = BayAnalysisService()
    
    # 14 days: (14/7) * 5 days/week * 8 hours/day = 80 available hours
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 40.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-14'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.calculate_bay_utilization(
            start_date='2024-01-01',
            end_date='2024-01-14'
        )
        
        # Available hours should be 80
        assert result.iloc[0]['available_hours'] == 80.0
        # Utilization should be 40/80 = 50%
        assert result.iloc[0]['utilization_percent'] == 50.0


def test_should_cap_utilization_calculation():
    """Test utilization calculation with partial occupancy."""
    service = BayAnalysisService()
    
    # 20 occupied out of 40 available = 50%
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 20.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.calculate_bay_utilization(
            start_date='2024-01-01',
            end_date='2024-01-07'
        )
        
        assert result.iloc[0]['utilization_percent'] == 50.0


def test_should_include_bay_name_and_type_in_result():
    """Test that bay name and type are included in results."""
    service = BayAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 10.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.calculate_bay_utilization()
        
        assert 'bay_name' in result.columns
        assert 'bay_type' in result.columns
        assert result.iloc[0]['bay_name'] == 'Bay A'
        assert result.iloc[0]['bay_type'] == 'Standard'


def test_should_handle_multiple_assignments_per_bay():
    """Test that multiple assignments per bay are summed."""
    service = BayAnalysisService()
    
    # Bay A has 3 assignments: 10 + 15 + 15 = 40 hours
    mock_data = pd.DataFrame([
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 10.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        },
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 15.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        },
        {
            'bay_id': 1,
            'bay_name': 'Bay A',
            'bay_type': 'Standard',
            'occupied_hours': 15.0,
            'bay_entry_at': pd.Timestamp('2024-01-01'),
            'bay_exit_at': pd.Timestamp('2024-01-07'),
        }
    ])
    
    with patch.object(service.db, 'get_bay_assignments', return_value=mock_data):
        result = service.calculate_bay_utilization(
            start_date='2024-01-01',
            end_date='2024-01-07'
        )
        
        # Should have single row with summed hours
        assert len(result) == 1
        assert result.iloc[0]['total_occupied_hours'] == 40.0
