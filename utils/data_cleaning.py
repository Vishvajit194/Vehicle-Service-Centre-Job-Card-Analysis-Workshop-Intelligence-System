"""
Data cleaning and validation utilities for Vehicle Service Centre Analytics.
Provides functions for parsing, cleaning, and validating data.
"""

import logging
from datetime import datetime
from typing import Optional, Union, Any
import pandas as pd

logger = logging.getLogger(__name__)


def parse_datetime(date_str: Optional[Union[str, datetime]]) -> Optional[datetime]:
    """
    Parse TEXT dates from SQLite database (YYYY-MM-DD format).
    
    Args:
        date_str: Date string in YYYY-MM-DD format or datetime object
    
    Returns:
        datetime object or None on failure
    """
    try:
        if date_str is None:
            return None
        
        # If already a datetime object, return as-is
        if isinstance(date_str, datetime):
            return date_str
        
        # Parse string
        return datetime.strptime(str(date_str), '%Y-%m-%d')
    except (ValueError, TypeError) as e:
        logger.warning(f"Failed to parse datetime '{date_str}': {e}")
        return None


def handle_null_dates(
    df: pd.DataFrame, 
    column: str, 
    default: Optional[Any] = None
) -> pd.DataFrame:
    """
    Replace NULL/None dates in a pandas DataFrame column.
    
    Args:
        df: DataFrame to modify
        column: Column name
        default: Default value to use (if None, leave as None)
    
    Returns:
        Modified DataFrame
    """
    try:
        if default is None:
            # Leave as None
            return df
        else:
            # Fill with default value
            df[column] = df[column].fillna(default)
            return df
    except Exception as e:
        logger.error(f"Failed to handle null dates in column '{column}': {e}")
        return df


def validate_numeric(
    value: Any, 
    default: Union[int, float] = 0
) -> Union[int, float]:
    """
    Type-safe numeric conversion with fallback.
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
    
    Returns:
        Numeric value or default
    """
    try:
        if value is None:
            return default
        
        # Try to convert to float, then to int if it's a whole number
        num_value = float(value)
        if num_value.is_integer():
            return int(num_value)
        return num_value
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to validate numeric value '{value}': {e}")
        return default


def clean_text(text: Optional[str]) -> str:
    """
    Strip whitespace and handle None values.
    
    Args:
        text: Text to clean
    
    Returns:
        Cleaned text string (empty string if None)
    """
    try:
        if text is None:
            return ''
        
        # Convert to string, strip leading/trailing whitespace
        text = str(text).strip()
        
        # Strip internal extra whitespace (multiple spaces -> single space)
        text = ' '.join(text.split())
        
        return text
    except Exception as e:
        logger.warning(f"Failed to clean text: {e}")
        return ''


def normalize_work_type(work_type: Optional[str]) -> str:
    """
    Standardize work type names (title case + strip).
    
    Args:
        work_type: Work type string
    
    Returns:
        Normalized work type (empty string if None)
    """
    try:
        if work_type is None:
            return ''
        
        # Strip and convert to title case
        return str(work_type).strip().title()
    except Exception as e:
        logger.warning(f"Failed to normalize work type: {e}")
        return ''


def validate_rating(rating: Any) -> Optional[int]:
    """
    Ensure rating is an integer between 1 and 5 inclusive.
    
    Args:
        rating: Rating value to validate
    
    Returns:
        Valid rating (1-5) or None if outside range or not convertible
    """
    try:
        if rating is None:
            return None
        
        # Convert to integer
        rating_int = int(float(rating))
        
        # Validate range
        if 1 <= rating_int <= 5:
            return rating_int
        else:
            logger.warning(f"Rating {rating_int} outside valid range (1-5)")
            return None
    except (TypeError, ValueError) as e:
        logger.warning(f"Failed to validate rating '{rating}': {e}")
        return None
