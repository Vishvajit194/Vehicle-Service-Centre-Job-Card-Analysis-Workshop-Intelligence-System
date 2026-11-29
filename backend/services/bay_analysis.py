"""
Bay Analysis Service - Workshop bay utilization tracking.

Provides metrics for analyzing bay usage including:
- Bay utilization percentages
- Busiest bays identification
- Utilization trends over time
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import logging
from typing import Optional
from backend import config
from backend.database.queries import DatabaseQueries

logger = logging.getLogger(__name__)


class BayAnalysisService:
    """Service class for bay utilization analysis."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def calculate_bay_utilization(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calculate bay utilization for each bay.
        
        BAY UTILIZATION FORMULA:
        Utilization % = (Occupied Hours / Available Hours) × 100
        
        WHERE:
        - Occupied Hours = Sum of (bay_exit_at - bay_entry_at) for all assignments in period
        - Available Hours = (days_in_range / 7) × OPERATING_DAYS_PER_WEEK × OPERATING_HOURS_PER_DAY
        
        EXAMPLE (1 week, 5-day week, 8-hour days):
        - Date range: 7 days
        - Available hours = (7 / 7) × 5 × 8 = 40 hours per bay
        - Occupied hours: 35 hours (actual time bays were in use)
        - Utilization: (35 / 40) × 100 = 87.5%
        
        CONFIGURATION (from config.py):
        - OPERATING_DAYS_PER_WEEK: typically 5 (Mon-Fri)
        - OPERATING_HOURS_PER_DAY: typically 8
        
        Args:
            start_date: Filter start date (YYYY-MM-DD)
            end_date: Filter end date (YYYY-MM-DD)
            
        Returns:
            DataFrame with columns: bay_id, bay_name, bay_type, total_occupied_hours, 
                                   available_hours, utilization_percent
        
        Note:
            Overlapping assignments for the same bay are summed together. This may result
            in utilization > 100% if multiple vehicles occupy the same bay during 
            overlapping time periods (current behavior documented as acceptable).
        """
        try:
            # Validate date range
            if start_date and end_date:
                start_dt = pd.to_datetime(start_date)
                end_dt = pd.to_datetime(end_date)
                if start_dt > end_dt:
                    # Return empty DataFrame with correct columns if date range is invalid
                    return pd.DataFrame(columns=[
                        'bay_id', 'bay_name', 'bay_type', 'total_occupied_hours',
                        'available_hours', 'utilization_percent'
                    ])
            
            # Get bay assignments
            assignments = self.db.get_bay_assignments(start_date=start_date, end_date=end_date)
            
            if assignments.empty:
                return pd.DataFrame(columns=[
                    'bay_id', 'bay_name', 'bay_type', 'total_occupied_hours',
                    'available_hours', 'utilization_percent'
                ])
            
            # Filter out assignments with invalid timestamps
            # Remove rows where bay_entry_at or bay_exit_at is null
            assignments = assignments.dropna(subset=['bay_entry_at', 'bay_exit_at'])
            
            # Remove rows where bay_entry_at > bay_exit_at
            assignments = assignments[assignments['bay_entry_at'] <= assignments['bay_exit_at']]
            
            if assignments.empty:
                return pd.DataFrame(columns=[
                    'bay_id', 'bay_name', 'bay_type', 'total_occupied_hours',
                    'available_hours', 'utilization_percent'
                ])
            
            # Calculate date range
            if start_date and end_date:
                start = pd.to_datetime(start_date)
                end = pd.to_datetime(end_date)
                days_in_range = (end - start).days + 1
            else:
                # Use actual date range from assignments
                start = assignments['bay_entry_at'].min()
                end = assignments['bay_exit_at'].max()
                days_in_range = (end - start).days + 1
            
            # FORMULA: Available Hours = (days / 7) × OPERATING_DAYS_PER_WEEK × OPERATING_HOURS_PER_DAY
            # This calculates the theoretical maximum working hours per bay
            # Examples:
            # - 7 days, 5-day week, 8-hour day = (7/7) × 5 × 8 = 40 hours
            # - 30 days, 5-day week, 8-hour day = (30/7) × 5 × 8 ≈ 171 hours
            available_hours_per_bay = (
                (days_in_range / 7) * 
                config.OPERATING_DAYS_PER_WEEK * 
                config.OPERATING_HOURS_PER_DAY
            )
            
            # Group by bay and sum occupied hours
            utilization = assignments.groupby(['bay_id', 'bay_name', 'bay_type']).agg({
                'occupied_hours': 'sum'
            }).reset_index()
            
            utilization = utilization.rename(columns={'occupied_hours': 'total_occupied_hours'})
            
            # Add available hours and calculate utilization percentage
            utilization['available_hours'] = available_hours_per_bay
            
            # Handle zero available hours gracefully to avoid division by zero
            if available_hours_per_bay <= 0:
                utilization['utilization_percent'] = 0.0
            else:
                utilization['utilization_percent'] = (
                    utilization['total_occupied_hours'] / utilization['available_hours'] * 100
                )
            
            return utilization
        except Exception as e:
            logger.error(f'Error in calculate_bay_utilization: {e}')
            return pd.DataFrame(columns=[
                'bay_id', 'bay_name', 'bay_type', 'total_occupied_hours',
                'available_hours', 'utilization_percent'
            ])
    
    def get_busiest_bays(self) -> pd.DataFrame:
        """
        Get all bays sorted by utilization percentage.
        
        Returns:
            DataFrame sorted by utilization_percent descending
        """
        try:
            # Get utilization for all data (no date filter)
            utilization = self.calculate_bay_utilization()
            
            if utilization.empty:
                return pd.DataFrame()
            
            # Sort by utilization percentage descending
            return utilization.sort_values('utilization_percent', ascending=False)
        except Exception as e:
            logger.error(f'Error in get_busiest_bays: {e}')
            return pd.DataFrame()
    
    def get_utilization_trends(self) -> pd.DataFrame:
        """
        Calculate monthly utilization trends.
        
        Returns:
            DataFrame with columns: month, avg_utilization_percent
        
        Note:
            Uses 30-day approximation for monthly calculations. This is an estimate
            since actual months vary between 28-31 days. For precise calculations,
            use actual calendar days per month.
        """
        try:
            # Get all bay assignments
            assignments = self.db.get_bay_assignments()
            
            if assignments.empty:
                return pd.DataFrame(columns=['month', 'avg_utilization_percent'])
            
            # Extract month from bay_entry_at
            assignments['month'] = assignments['bay_entry_at'].dt.to_period('M').dt.to_timestamp()
            
            # Group by month and bay
            monthly_data = assignments.groupby(['month', 'bay_id', 'bay_name']).agg({
                'occupied_hours': 'sum'
            }).reset_index()
            
            # Calculate available hours per month
            # Approximate: assume 30 days per month
            available_hours_per_bay_per_month = (
                (30 / 7) * 
                config.OPERATING_DAYS_PER_WEEK * 
                config.OPERATING_HOURS_PER_DAY
            )
            
            monthly_data['available_hours'] = available_hours_per_bay_per_month
            monthly_data['utilization_percent'] = (
                monthly_data['occupied_hours'] / monthly_data['available_hours'] * 100
            )
            
            # Average across all bays for each month
            trends = monthly_data.groupby('month')['utilization_percent'].mean().reset_index()
            trends = trends.rename(columns={'utilization_percent': 'avg_utilization_percent'})
            
            return trends.sort_values('month')
        except Exception as e:
            logger.error(f'Error in get_utilization_trends: {e}')
            return pd.DataFrame(columns=['month', 'avg_utilization_percent'])


if __name__ == '__main__':
    # Test the service
    service = BayAnalysisService()
    
    print("=== Bay Analysis Service Test ===\n")
    
    # Test bay utilization
    print("1. Bay Utilization:")
    utilization = service.calculate_bay_utilization()
    print(f"   Found {len(utilization)} bays")
    if not utilization.empty:
        print(utilization)
    
    # Test busiest bays
    print("\n2. Busiest Bays:")
    busiest = service.get_busiest_bays()
    if not busiest.empty:
        print(busiest[['bay_name', 'bay_type', 'utilization_percent']])
    
    # Test utilization trends
    print("\n3. Utilization Trends:")
    trends = service.get_utilization_trends()
    print(f"   Found {len(trends)} months")
    if not trends.empty:
        print(trends)
