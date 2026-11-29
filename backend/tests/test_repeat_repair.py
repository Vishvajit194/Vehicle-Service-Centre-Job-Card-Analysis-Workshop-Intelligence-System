"""
Unit tests for services/repeat_repair.py
Tests RepeatRepairService with mocked database.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import pandas as pd
from unittest.mock import patch
from services.repeat_repair import RepeatRepairService


def test_should_classify_same_work_type():
    """Test classification of same work types."""
    service = RepeatRepairService()
    
    result = service.classify_repeat_type('Scheduled Service', 'Scheduled Service')
    assert result == 'Same'


def test_should_classify_related_work_type():
    """Test classification of related work types using fuzzy matching."""
    service = RepeatRepairService()
    
    # Test with strings that have high similarity (above 70% threshold)
    # 'Brake Service' and 'Brake Service Routine' have token_sort_ratio of 94
    result = service.classify_repeat_type('Brake Service', 'Brake Service Routine')
    
    # Should classify as Related (similarity is 94, well above 70% threshold)
    assert result == 'Related'


def test_should_classify_different_work_type():
    """Test classification of different work types."""
    service = RepeatRepairService()
    
    result = service.classify_repeat_type('Battery Replacement', 'Oil Change')
    assert result == 'Different'


def test_should_classify_empty_string_as_different():
    """Test that empty strings are classified as different."""
    service = RepeatRepairService()
    
    assert service.classify_repeat_type('', 'Oil Change') == 'Different'
    assert service.classify_repeat_type('Oil Change', '') == 'Different'
    assert service.classify_repeat_type(None, 'Oil Change') == 'Different'


def test_should_not_detect_negative_gap():
    """Test that overlapping jobs (followup opened before prior closed) are not detected as repeats."""
    service = RepeatRepairService()
    
    # Followup opened 1 day before prior closed
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-10'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-09'),  # Before prior closed
            'closed_on': pd.Timestamp('2024-01-12'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs()
        
        # Should not detect repeat with negative gap
        assert len(result) == 0


def test_should_detect_repeat_within_window():
    """Test detection of repeat repairs within window."""
    service = RepeatRepairService()
    
    # Two repairs 20 days apart
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-25'),
            'closed_on': pd.Timestamp('2024-01-28'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs(days_window=30)
        
        # Should detect 1 repeat
        assert len(result) == 1
        assert result.iloc[0]['gap_days'] == 20


def test_should_not_detect_repeat_outside_window():
    """Test that repeats outside window are not detected."""
    service = RepeatRepairService()
    
    # Two repairs 40 days apart
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-02-15'),
            'closed_on': pd.Timestamp('2024-02-18'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs(days_window=30)
        
        # Should not detect any repeats
        assert len(result) == 0


def test_should_detect_repeat_at_exact_window_boundary():
    """Test detection at exact window boundary."""
    service = RepeatRepairService()
    
    # Two repairs exactly 30 days apart
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-02-04'),
            'closed_on': pd.Timestamp('2024-02-08'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs(days_window=30)
        
        # Should detect 1 repeat (gap = 30 days exactly)
        assert len(result) == 1
        assert result.iloc[0]['gap_days'] == 30


def test_should_not_detect_for_single_visit_vehicle():
    """Test no repeats detected for vehicle with single visit."""
    service = RepeatRepairService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs()
        
        # Should return empty DataFrame
        assert len(result) == 0


def test_should_detect_repeat_using_prior_job_close_date():
    """Test that gap is calculated from prior job's close date when available."""
    service = RepeatRepairService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-10'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-15'),
            'closed_on': pd.Timestamp('2024-01-18'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs()
        
        # Gap should be from closed_on (2024-01-10) to opened_on (2024-01-15) = 5 days
        assert len(result) == 1
        assert result.iloc[0]['gap_days'] == 5


def test_should_detect_repeat_using_prior_job_open_date_when_not_closed():
    """Test that gap is calculated from prior job's open date when not closed."""
    service = RepeatRepairService()
    
    mock_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.NaT,
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-10'),
            'closed_on': pd.Timestamp('2024-01-15'),
            'work_type': 'Brakes'
        }
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_data):
        result = service.detect_repeat_repairs()
        
        # Gap should be from opened_on (2024-01-01) to opened_on (2024-01-10) = 9 days
        assert len(result) == 1
        assert result.iloc[0]['gap_days'] == 9


def test_should_count_affected_vehicles_in_summary():
    """Test that affected vehicles are counted correctly."""
    service = RepeatRepairService()
    
    # 2 vehicles with repeats
    mock_repair_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-20'),
            'closed_on': pd.Timestamp('2024-01-25'),
            'work_type': 'Brakes'
        },
        {
            'id': 3,
            'vehicle_id': 2,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Oil Change'
        },
        {
            'id': 4,
            'vehicle_id': 2,
            'opened_on': pd.Timestamp('2024-01-18'),
            'closed_on': pd.Timestamp('2024-01-22'),
            'work_type': 'Oil Change'
        }
    ])
    
    mock_vehicles_data = pd.DataFrame([
        {'id': 1}, {'id': 2}, {'id': 3}, {'id': 4}, {'id': 5}
    ])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_repair_data):
        with patch.object(service.db, 'get_vehicles', return_value=mock_vehicles_data):
            result = service.get_repeat_repair_summary()
            
            # Should have 2 affected vehicles out of 5 total
            assert result['affected_vehicles'] == 2
            assert result['repeat_rate_percent'] == 40.0


def test_should_categorize_by_type_in_summary():
    """Test that summary categorizes by repeat type."""
    service = RepeatRepairService()
    
    mock_repair_data = pd.DataFrame([
        {
            'id': 1,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Brakes'
        },
        {
            'id': 2,
            'vehicle_id': 1,
            'opened_on': pd.Timestamp('2024-01-20'),
            'closed_on': pd.Timestamp('2024-01-25'),
            'work_type': 'Brakes'
        },
        {
            'id': 3,
            'vehicle_id': 2,
            'opened_on': pd.Timestamp('2024-01-01'),
            'closed_on': pd.Timestamp('2024-01-05'),
            'work_type': 'Oil Change'
        },
        {
            'id': 4,
            'vehicle_id': 2,
            'opened_on': pd.Timestamp('2024-01-18'),
            'closed_on': pd.Timestamp('2024-01-22'),
            'work_type': 'Battery Replacement'
        }
    ])
    
    mock_vehicles_data = pd.DataFrame([{'id': 1}, {'id': 2}])
    
    with patch.object(service.db, 'get_repair_orders', return_value=mock_repair_data):
        with patch.object(service.db, 'get_vehicles', return_value=mock_vehicles_data):
            result = service.get_repeat_repair_summary()
            
            # Should have both Same and Different types
            assert 'Same' in result['by_type']
            assert 'Different' in result['by_type']
            assert result['by_type']['Same'] == 1
            assert result['by_type']['Different'] == 1
