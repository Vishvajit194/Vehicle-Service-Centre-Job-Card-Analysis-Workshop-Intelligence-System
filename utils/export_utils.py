"""
Export utilities for Vehicle Service Centre Analytics.
Provides functions for exporting data to various formats.
"""

import logging
from typing import Dict, Optional
from io import BytesIO
import pandas as pd

logger = logging.getLogger(__name__)


def export_to_csv(
    df: pd.DataFrame, 
    filename: str, 
    index: bool = False
) -> bool:
    """
    Export DataFrame to CSV file with error handling.
    
    Args:
        df: DataFrame to export
        filename: Output filename
        index: Include index column (default False)
    
    Returns:
        True on success, False on failure
    """
    try:
        df.to_csv(filename, index=index, encoding='utf-8')
        logger.info(f"Successfully exported CSV to {filename}")
        return True
    except Exception as e:
        logger.error(f"Failed to export CSV to {filename}: {e}")
        return False


def export_to_excel(
    df: pd.DataFrame, 
    filename: str, 
    sheet_name: str = 'Sheet1'
) -> bool:
    """
    Export DataFrame to Excel file using openpyxl engine.
    
    Args:
        df: DataFrame to export
        filename: Output filename
        sheet_name: Sheet name (default 'Sheet1')
    
    Returns:
        True on success, False on failure
    """
    try:
        df.to_excel(filename, sheet_name=sheet_name, index=False, engine='openpyxl')
        logger.info(f"Successfully exported Excel to {filename}")
        return True
    except Exception as e:
        logger.error(f"Failed to export Excel to {filename}: {e}")
        return False


def export_multiple_sheets(
    data_dict: Dict[str, pd.DataFrame], 
    filename: str
) -> bool:
    """
    Export multiple DataFrames to multi-sheet Excel workbook.
    
    Args:
        data_dict: Dictionary mapping sheet names to DataFrames
        filename: Output filename
    
    Returns:
        True on success, False on failure
    """
    try:
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            for sheet_name, df in data_dict.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        logger.info(f"Successfully exported multi-sheet Excel to {filename}")
        return True
    except Exception as e:
        logger.error(f"Failed to export multi-sheet Excel to {filename}: {e}")
        return False


def create_download_link(
    df: pd.DataFrame, 
    filename: str, 
    format: str = 'csv'
) -> Optional[bytes]:
    """
    Produce bytes ready for st.download_button in Streamlit.
    
    Args:
        df: DataFrame to export
        filename: Filename for download
        format: Export format ('csv' or 'excel')
    
    Returns:
        Bytes ready for download, or None on failure
    """
    try:
        if format.lower() == 'csv':
            # Return UTF-8 encoded CSV bytes
            csv_string = df.to_csv(index=False, encoding='utf-8')
            return csv_string.encode('utf-8')
        
        elif format.lower() == 'excel':
            # Return xlsx bytes via BytesIO buffer
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Sheet1')
            buffer.seek(0)
            return buffer.getvalue()
        
        else:
            logger.error(f"Unsupported format: {format}")
            return None
    
    except Exception as e:
        logger.error(f"Failed to create download link for {filename}: {e}")
        return None
