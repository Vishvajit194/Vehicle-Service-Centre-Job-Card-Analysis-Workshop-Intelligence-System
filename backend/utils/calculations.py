"""
Calculation utilities for Vehicle Service Centre Analytics.
Provides reusable calculation functions with error handling.
"""

import logging
from datetime import datetime
from typing import Optional, Union, List

logger = logging.getLogger(__name__)


def calculate_days_between(
    date1: Optional[Union[datetime, str]], 
    date2: Optional[Union[datetime, str]]
) -> Optional[int]:
    """
    Calculate the number of days between two dates.
    
    Args:
        date1: First date (datetime object or YYYY-MM-DD string)
        date2: Second date (datetime object or YYYY-MM-DD string)
    
    Returns:
        Number of days between dates, or None if either input is None or unparseable
    """
    try:
        if date1 is None or date2 is None:
            return None
        
        # Convert strings to datetime if needed
        if isinstance(date1, str):
            date1 = datetime.strptime(date1, '%Y-%m-%d')
        if isinstance(date2, str):
            date2 = datetime.strptime(date2, '%Y-%m-%d')
        
        delta = abs((date2 - date1).days)
        return delta
    except (ValueError, TypeError) as e:
        logger.warning(f"Failed to calculate days between dates: {e}")
        return None


def calculate_percentage(
    part: Union[int, float], 
    total: Union[int, float], 
    decimals: int = 2
) -> float:
    """
    Calculate percentage with safe zero-division handling.
    
    Args:
        part: Part value
        total: Total value
        decimals: Number of decimal places (default 2)
    
    Returns:
        Percentage value, or 0.0 if total is 0
    """
    try:
        if total == 0:
            return 0.0
        percentage = (part / total) * 100
        return round(percentage, decimals)
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to calculate percentage: {e}")
        return 0.0


def format_currency(
    amount: Optional[Union[int, float]], 
    currency_symbol: str = '₹'
) -> str:
    """
    Format amount as currency with Indian Rupee symbol.
    
    Args:
        amount: Amount to format
        currency_symbol: Currency symbol (default '₹')
    
    Returns:
        Formatted currency string (e.g. '₹1,234.56'), or '₹0.00' for None/invalid input
    """
    try:
        if amount is None:
            return f"{currency_symbol}0.00"
        
        amount = float(amount)
        return f"{currency_symbol}{amount:,.2f}"
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to format currency: {e}")
        return f"{currency_symbol}0.00"


def format_hours(hours: Optional[Union[int, float]]) -> str:
    """
    Format hours as human-readable time (e.g. '2h 30m').
    
    Args:
        hours: Number of hours
    
    Returns:
        Formatted time string, or '0h 0m' for None/negative values
    """
    try:
        if hours is None or hours < 0:
            return '0h 0m'
        
        hours = float(hours)
        h = int(hours)
        m = int((hours - h) * 60)
        
        if h == 0:
            return f"{m}m"
        else:
            return f"{h}h {m}m"
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to format hours: {e}")
        return '0h 0m'


def calculate_average(values: List[Optional[Union[int, float]]]) -> float:
    """
    Calculate average of values, skipping None entries.
    
    Args:
        values: List of numeric values
    
    Returns:
        Average value, or 0.0 for empty/all-None list
    """
    try:
        # Filter out None values
        valid_values = [v for v in values if v is not None]
        
        if not valid_values:
            return 0.0
        
        return sum(valid_values) / len(valid_values)
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to calculate average: {e}")
        return 0.0


def calculate_median(values: List[Optional[Union[int, float]]]) -> float:
    """
    Calculate median of values, skipping None entries.
    
    Args:
        values: List of numeric values
    
    Returns:
        Median value, or 0.0 for empty/all-None list
    """
    try:
        # Filter out None values
        valid_values = [v for v in values if v is not None]
        
        if not valid_values:
            return 0.0
        
        sorted_values = sorted(valid_values)
        n = len(sorted_values)
        
        if n % 2 == 0:
            # Even number of values - average of middle two
            return (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
        else:
            # Odd number of values - middle value
            return sorted_values[n // 2]
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to calculate median: {e}")
        return 0.0


def calculate_labour_efficiency(
    standard_hours: Union[int, float], 
    actual_hours: Union[int, float]
) -> float:
    """
    Calculate labour efficiency percentage.
    
    Labour efficiency = (standard_hours / actual_hours) * 100
    
    Interpretation:
    - 100%: Work completed at standard pace
    - >100%: Work completed faster than standard (more efficient)
    - <100%: Work took longer than standard (less efficient)
    
    Args:
        standard_hours: Standard (expected) hours for the work
        actual_hours: Actual hours worked
    
    Returns:
        Efficiency percentage, or 0.0 if actual_hours is 0 or invalid
    
    Examples:
        >>> calculate_labour_efficiency(8, 10)  # Took longer than standard
        80.0
        >>> calculate_labour_efficiency(11, 10)  # Faster than standard
        110.0
        >>> calculate_labour_efficiency(10, 0)  # Zero actual hours
        0.0
    """
    try:
        if actual_hours <= 0:
            return 0.0
        
        efficiency = (standard_hours / actual_hours) * 100
        return round(efficiency, 2)
    except (TypeError, ValueError, ZeroDivisionError) as e:
        logger.warning(f"Failed to calculate labour efficiency: {e}")
        return 0.0
