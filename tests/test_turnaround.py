"""
Unit tests for services/turnaround_analysis.py
Tests TurnaroundAnalysisService with mocked database.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from services.turnaround_analysis import TurnaroundAnalysisService


def test_should_calculate_mean_days():
    """Test mean turnaround calculation."""
    service = TurnaroundAnalysisService()
    
    # Mock data with 1, 3, 5 day turnarounds
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # 1 day
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),  # 3 days
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),  # 5 days
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.calculate_turnaround_times()
        
        assert result['mean_days'] == 3.0


def test_should_calculate_median_days():
    """Test median turnaround calculation."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # 1 day
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),  # 3 days
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),  # 5 days
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.calculate_turnaround_times()
        
        assert result['median_days'] == 3.0


def test_should_calculate_min_max():
    """Test min and max turnaround calculation."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # 1 day
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),  # 3 days
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),  # 5 days
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.calculate_turnaround_times()
        
        assert result['min_days'] == 1.0
        assert result['max_days'] == 5.0


def test_should_exclude_jobs_without_closed_on():
    """Test that jobs without closed_on are excluded."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # Complete
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.NaT,  # Incomplete
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),  # Complete
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.calculate_turnaround_times()
        
        # Should only count 2 completed jobs
        assert result['total_jobs_analyzed'] == 2


def test_should_return_zero_stats_for_empty_dataframe():
    """Test zero stats returned for empty DataFrame."""
    service = TurnaroundAnalysisService()
    
    with patch.object(service.db, 'get_repair_orders', return_value=pd.DataFrame()):
        result = service.calculate_turnaround_times()
        
        assert result['mean_days'] == 0
        assert result['median_days'] == 0
        assert result['min_days'] == 0
        assert result['max_days'] == 0
        assert result['total_jobs_analyzed'] == 0


def test_should_identify_slow_jobs_above_threshold():
    """Test identification of slow jobs above threshold."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # 1 day
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),  # 3 days
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-20'),  # 10 days
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.get_slow_jobs(threshold_days=7.0)
        
        # Should return only job with 10 days
        assert len(result) == 1
        assert result.iloc[0]['id'] == 3


def test_should_return_no_slow_jobs_when_all_fast():
    """Test no slow jobs returned when all are fast."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),  # 1 day
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),  # 3 days
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),  # 5 days
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.get_slow_jobs(threshold_days=14.0)
        
        # Should return empty DataFrame
        assert len(result) == 0


def test_should_group_by_service_type():
    """Test grouping by service type."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'work_type': 'Brakes',
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-03'),
        },
        {
            'id': 2,
            'work_type': 'Brakes',
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-10'),
        },
        {
            'id': 3,
            'work_type': 'Oil Change',
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.get_turnaround_by_service_type()
        
        # Should have 2 groups
        assert len(result) == 2
        assert 'Brakes' in result['work_type'].values
        assert 'Oil Change' in result['work_type'].values


def test_should_group_by_technician():
    """Test grouping by technician."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'mechanic_name': 'Alice Smith',
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-03'),
        },
        {
            'id': 2,
            'mechanic_name': 'Bob Jones',
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-10'),
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.get_turnaround_by_technician()
        
        # Should have 2 rows
        assert len(result) == 2
        assert 'Alice Smith' in result['mechanic_name'].values
        assert 'Bob Jones' in result['mechanic_name'].values


def test_should_return_correct_total_jobs_analyzed():
    """Test total_jobs_analyzed count is correct."""
    service = TurnaroundAnalysisService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-02'),
        },
        {
            'id': 2,
            'opened_on': pd.Timestamp('2024-01-05'),
            'closed_on': pd.Timestamp('2024-01-08'),
        },
        {
            'id': 3,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.calculate_turnaround_times()
        
        assert result['total_jobs_analyzed'] == 3
