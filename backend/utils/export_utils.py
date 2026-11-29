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
        format: 'csv' or 'excel'
    
    Returns:
        Bytes for download or None on error
    """
    try:
        if format == 'csv':
            return df.to_csv(index=False).encode('utf-8')
        elif format == 'excel':
            buffer = BytesIO()
            df.to_excel(buffer, index=False, engine='openpyxl')
            return buffer.getvalue()
        else:
            logger.error(f"Unsupported format: {format}")
            return None
    except Exception as e:
        logger.error(f"Failed to create download link: {e}")
        return None


def generate_parts_reconciliation_report(
    unlinked_parts_df: pd.DataFrame,
    matching_summary: dict
) -> pd.DataFrame:
    """
    Generate formatted parts reconciliation report.
    
    Args:
        unlinked_parts_df: DataFrame of unlinked parts issues
        matching_summary: Summary dict from MatchingEngine
    
    Returns:
        Formatted DataFrame ready for export
    """
    try:
        # Create summary section
        summary_data = {
            'Metric': [
                'Total Unlinked Issues',
                'High Confidence Matches',
                'Medium Confidence Matches',
                'Low Confidence Matches',
                'Average Confidence',
                'Total Candidates Found'
            ],
            'Value': [
                matching_summary.get('total_unlinked', 0),
                matching_summary.get('by_confidence', {}).get('High', 0),
                matching_summary.get('by_confidence', {}).get('Medium', 0),
                matching_summary.get('by_confidence', {}).get('Low', 0),
                f"{matching_summary.get('avg_confidence', 0):.1f}%",
                matching_summary.get('total_candidates', 0)
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        
        # Format unlinked parts details
        if not unlinked_parts_df.empty:
            details_df = unlinked_parts_df[[
                'issue_id', 'vehicle_id', 'part_name', 'quantity',
                'unit_price', 'technician_id', 'issued_at'
            ]].copy()
            details_df.columns = [
                'Issue ID', 'Vehicle ID', 'Part Name', 'Quantity',
                'Unit Price', 'Technician ID', 'Issued At'
            ]
        else:
            details_df = pd.DataFrame()
        
        # Combine summary and details
        # Add blank row separator
        separator = pd.DataFrame([[''] * len(summary_df.columns)], columns=summary_df.columns)
        
        # For export, we'll return both parts
        return summary_df, details_df
        
    except Exception as e:
        logger.error(f"Failed to generate parts reconciliation report: {e}")
        return pd.DataFrame(), pd.DataFrame()


def generate_labour_reconciliation_report(
    unlinked_labour_df: pd.DataFrame,
    matching_summary: dict
) -> tuple:
    """
    Generate formatted labour reconciliation report.
    
    Args:
        unlinked_labour_df: DataFrame of unlinked labour entries
        matching_summary: Summary dict from LabourMatchingEngine
    
    Returns:
        Tuple of (summary_df, details_df)
    """
    try:
        # Create summary section
        summary_data = {
            'Metric': [
                'Total Unlinked Entries',
                'High Confidence Matches',
                'Medium Confidence Matches',
                'Low Confidence Matches',
                'Average Confidence',
                'Total Candidates Found'
            ],
            'Value': [
                matching_summary.get('total_unlinked', 0),
                matching_summary.get('by_confidence', {}).get('High', 0),
                matching_summary.get('by_confidence', {}).get('Medium', 0),
                matching_summary.get('by_confidence', {}).get('Low', 0),
                f"{matching_summary.get('avg_confidence', 0):.1f}%",
                matching_summary.get('total_candidates', 0)
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        
        # Format unlinked labour details
        if not unlinked_labour_df.empty:
            detail_cols = []
            if 'entry_id' in unlinked_labour_df.columns:
                detail_cols.append('entry_id')
            if 'technician_id' in unlinked_labour_df.columns:
                detail_cols.append('technician_id')
            if 'operation_code' in unlinked_labour_df.columns:
                detail_cols.append('operation_code')
            if 'operation_description' in unlinked_labour_df.columns:
                detail_cols.append('operation_description')
            if 'service_type' in unlinked_labour_df.columns:
                detail_cols.append('service_type')
            if 'hours_worked' in unlinked_labour_df.columns:
                detail_cols.append('hours_worked')
            if 'standard_hours' in unlinked_labour_df.columns:
                detail_cols.append('standard_hours')
            
            details_df = unlinked_labour_df[detail_cols].copy()
            # Rename columns for display
            column_map = {
                'entry_id': 'Entry ID',
                'technician_id': 'Technician ID',
                'operation_code': 'Operation Code',
                'operation_description': 'Operation Description',
                'service_type': 'Service Type',
                'hours_worked': 'Hours Worked',
                'standard_hours': 'Standard Hours'
            }
            details_df.rename(columns={k: v for k, v in column_map.items() if k in details_df.columns}, inplace=True)
        else:
            details_df = pd.DataFrame()
        
        return summary_df, details_df
        
    except Exception as e:
        logger.error(f"Failed to generate labour reconciliation report: {e}")
        return pd.DataFrame(), pd.DataFrame()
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
