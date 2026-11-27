"""
Unit tests for utils/calculations.py
Tests all pure calculation functions with valid inputs and edge cases.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime
from utils.calculations import (
    calculate_days_between,
    calculate_percentage,
    format_currency,
    format_hours,
    calculate_average,
    calculate_median
)


def test_should_calculate_days_between_valid_dates():
    """Test days calculation with valid string dates."""
    result = calculate_days_between('2024-01-01', '2024-01-11')
    assert result == 10


def test_should_return_none_for_none_dates():
    """Test None handling in days calculation."""
    assert calculate_days_between(None, '2024-01-10') is None
    assert calculate_days_between('2024-01-01', None) is None
    assert calculate_days_between(None, None) is None


def test_should_return_none_for_invalid_date_string():
    """Test invalid date string handling."""
    assert calculate_days_between('invalid', '2024-01-10') is None
    assert calculate_days_between('2024-01-01', 'not-a-date') is None


def test_should_calculate_percentage_normally():
    """Test normal percentage calculation."""
    result = calculate_percentage(25, 100)
    assert result == 25.0


def test_should_return_zero_percent_for_zero_total():
    """Test zero division handling in percentage."""
    result = calculate_percentage(5, 0)
    assert result == 0.0


def test_should_format_currency_positive():
    """Test currency formatting for positive amount."""
    result = format_currency(1234.56)
    assert result == '₹1,234.56'


def test_should_format_currency_zero():
    """Test currency formatting for zero."""
    result = format_currency(0)
    assert result == '₹0.00'


def test_should_format_currency_none():
    """Test currency formatting for None."""
    result = format_currency(None)
    assert result == '₹0.00'


def test_should_format_hours_whole():
    """Test hours formatting for whole number."""
    result = format_hours(2)
    assert result == '2h 0m'


def test_should_format_hours_fractional():
    """Test hours formatting for fractional value."""
    result = format_hours(2.5)
    assert result == '2h 30m'


def test_should_format_hours_none():
    """Test hours formatting for None."""
    result = format_hours(None)
    assert result == '0h 0m'


def test_should_format_hours_negative():
    """Test hours formatting for negative value."""
    result = format_hours(-1)
    assert result == '0h 0m'


def test_should_calculate_average_of_list():
    """Test average calculation for list of values."""
    result = calculate_average([1, 2, 3, 4, 5])
    assert result == 3.0


def test_should_calculate_average_ignoring_null_values():
    """Test that average calculation skips None values."""
    result = calculate_average([1, None, 3])
    assert result == 2.0


def test_should_return_zero_average_for_empty_list():
    """Test average calculation for empty list."""
    result = calculate_average([])
    assert result == 0.0


def test_should_calculate_median_odd_count():
    """Test median calculation for odd number of values."""
    result = calculate_median([1, 3, 5])
    assert result == 3.0


def test_should_calculate_median_even_count():
    """Test median calculation for even number of values."""
    result = calculate_median([1, 2, 3, 4])
    assert result == 2.5


def test_should_calculate_median_ignoring_null_values():
    """Test that median calculation skips None values."""
    result = calculate_median([1, None, 5])
    assert result == 3.0
