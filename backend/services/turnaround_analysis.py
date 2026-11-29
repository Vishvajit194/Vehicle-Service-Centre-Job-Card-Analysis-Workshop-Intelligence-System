"""
Turnaround Analysis Service - Job completion time analysis.

Provides metrics for analyzing turnaround times including:
- Overall turnaround statistics (mean, median, min, max)
- Breakdown by service type
- Breakdown by technician
- Identification of slow jobs exceeding threshold

TURNAROUND CALCULATION:
Turnaround Days = (closed_on - opened_on) in days

METRICS:
- Mean: Average job duration
- Median: Midpoint job duration (robust to outliers)
- Min: Shortest job turnaround
- Max: Longest job turnaround
- Total jobs analyzed: Count of completed jobs (closed_on is not NULL)

EXAMPLE:
Job opened: 2025-01-10
Job closed: 2025-01-14
Turnaround: 4 days

FILTERING:
- Only completed jobs are analyzed (closed_on must be not NULL)
- Pending jobs (closed_on = NULL) are excluded from calculations
- Date range filters applied if specified
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import logging
from typing import Optional, Dict, Any
from backend import config
from backend.database.queries import DatabaseQueries

logger = logging.getLogger(__name__)


class TurnaroundAnalysisService:
    """Service class for turnaround time analysis."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def calculate_turnaround_times(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate overall turnaround time statistics for completed jobs.
        
        CALCULATION:
        1. Get all repair orders in date range
        2. Filter to completed jobs only (closed_on is not NULL)
        3. Calculate duration: (closed_on - opened_on) in days
        4. Compute: mean, median, min, max using pandas statistical functions
        
        INTERPRETATION:
        mean_days: Average job duration (use to predict typical turnaround)
        median_days: Midpoint duration (robust to extreme outliers)
        min_days: Best-case scenario (fastest job in period)
        max_days: Worst-case scenario (slowest job in period)
        
        EXAMPLE:
        [4, 5, 5, 6, 7, 8, 100] days (100 is outlier)
        - mean: 19.4 days (skewed by outlier)
        - median: 6 days (robust, ignores outlier)
        - min: 4 days
        - max: 100 days
        
        Args:
            start_date: Filter start date (YYYY-MM-DD), or None for all data
            end_date: Filter end date (YYYY-MM-DD), or None for all data
            
        Returns:
            Dictionary with keys:
            - mean_days: Average turnaround (float)
            - median_days: Median turnaround (float)
            - min_days: Minimum turnaround (float)
            - max_days: Maximum turnaround (float)
            - total_jobs_analyzed: Count of completed jobs (int)
        """
        try:
            # Get repair orders with closed dates only
            repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
            
            if repair_orders.empty:
                return {
                    'mean_days': 0,
                    'median_days': 0,
                    'min_days': 0,
                    'max_days': 0,
                    'total_jobs_analyzed': 0
                }
            
            # Filter only completed jobs (closed_on is not NULL)
            completed = repair_orders[repair_orders['closed_on'].notna()].copy()
            
            if completed.empty:
                return {
                    'mean_days': 0,
                    'median_days': 0,
                    'min_days': 0,
                    'max_days': 0,
                    'total_jobs_analyzed': 0
                }
            
            # Calculate turnaround in days
            completed['turnaround_days'] = (
                completed['closed_on'] - completed['opened_on']
            ).dt.total_seconds() / 86400
            
            return {
                'mean_days': float(completed['turnaround_days'].mean()),
                'median_days': float(completed['turnaround_days'].median()),
                'min_days': float(completed['turnaround_days'].min()),
                'max_days': float(completed['turnaround_days'].max()),
                'total_jobs_analyzed': len(completed)
            }
        except Exception as e:
            logger.error(f'Error in calculate_turnaround_times: {e}')
            return {
                'mean_days': 0,
                'median_days': 0,
                'min_days': 0,
                'max_days': 0,
                'total_jobs_analyzed': 0
            }
    
    def get_turnaround_by_service_type(self) -> pd.DataFrame:
        """
        Calculate turnaround times by service type.
        
        Returns:
            DataFrame with columns: work_type, mean_days, median_days, job_count
        """
        try:
            repair_orders = self.db.get_repair_orders()
            
            if repair_orders.empty:
                return pd.DataFrame(columns=['work_type', 'mean_days', 'median_days', 'job_count'])
            
            # Filter only completed jobs
            completed = repair_orders[repair_orders['closed_on'].notna()].copy()
            
            if completed.empty:
                return pd.DataFrame(columns=['work_type', 'mean_days', 'median_days', 'job_count'])
            
            # Calculate turnaround in days
            completed['turnaround_days'] = (
                completed['closed_on'] - completed['opened_on']
            ).dt.total_seconds() / 86400
            
            # Group by work type
            result = completed.groupby('work_type')['turnaround_days'].agg([
                ('mean_days', 'mean'),
                ('median_days', 'median'),
                ('job_count', 'count')
            ]).reset_index()
            
            return result
        except Exception as e:
            logger.error(f'Error in get_turnaround_by_service_type: {e}')
            return pd.DataFrame(columns=['work_type', 'mean_days', 'median_days', 'job_count'])
    
    def get_turnaround_by_technician(self) -> pd.DataFrame:
        """
        Calculate turnaround times by technician.
        
        Returns:
            DataFrame with columns: mechanic_name, mean_days, median_days, job_count
        """
        try:
            repair_orders = self.db.get_repair_orders()
            
            if repair_orders.empty:
                return pd.DataFrame(columns=['mechanic_name', 'mean_days', 'median_days', 'job_count'])
            
            # Filter only completed jobs
            completed = repair_orders[repair_orders['closed_on'].notna()].copy()
            
            if completed.empty:
                return pd.DataFrame(columns=['mechanic_name', 'mean_days', 'median_days', 'job_count'])
            
            # Calculate turnaround in days
            completed['turnaround_days'] = (
                completed['closed_on'] - completed['opened_on']
            ).dt.total_seconds() / 86400
            
            # Group by mechanic
            result = completed.groupby('mechanic_name')['turnaround_days'].agg([
                ('mean_days', 'mean'),
                ('median_days', 'median'),
                ('job_count', 'count')
            ]).reset_index()
            
            return result
        except Exception as e:
            logger.error(f'Error in get_turnaround_by_technician: {e}')
            return pd.DataFrame(columns=['mechanic_name', 'mean_days', 'median_days', 'job_count'])
    
    def get_slow_jobs(self, threshold_days: float = 7.0) -> pd.DataFrame:
        """
        Identify jobs exceeding turnaround threshold.
        
        Args:
            threshold_days: Minimum turnaround days to flag as slow
            
        Returns:
            DataFrame of repair orders exceeding threshold, sorted by turnaround descending
        """
        try:
            repair_orders = self.db.get_repair_orders()
            
            if repair_orders.empty:
                return pd.DataFrame()
            
            # Filter only completed jobs
            completed = repair_orders[repair_orders['closed_on'].notna()].copy()
            
            if completed.empty:
                return pd.DataFrame()
            
            # Calculate turnaround in days
            completed['turnaround_days'] = (
                completed['closed_on'] - completed['opened_on']
            ).dt.total_seconds() / 86400
            
            # Filter slow jobs
            slow_jobs = completed[completed['turnaround_days'] > threshold_days].copy()
            
            # Sort by turnaround descending
            slow_jobs = slow_jobs.sort_values('turnaround_days', ascending=False)
            
            return slow_jobs
        except Exception as e:
            logger.error(f'Error in get_slow_jobs: {e}')
            return pd.DataFrame()


if __name__ == '__main__':
    # Test the service
    service = TurnaroundAnalysisService()
    
    print("=== Turnaround Analysis Service Test ===\n")
    
    # Test overall turnaround times
    print("1. Overall Turnaround Statistics:")
    stats = service.calculate_turnaround_times()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # Test by service type
    print("\n2. Turnaround by Service Type:")
    by_service = service.get_turnaround_by_service_type()
    print(f"   Found {len(by_service)} service types")
    if not by_service.empty:
        print(by_service.head())
    
    # Test by technician
    print("\n3. Turnaround by Technician:")
    by_tech = service.get_turnaround_by_technician()
    print(f"   Found {len(by_tech)} technicians")
    if not by_tech.empty:
        print(by_tech)
    
    # Test slow jobs
    print("\n4. Slow Jobs (>7 days):")
    slow = service.get_slow_jobs(threshold_days=7.0)
    print(f"   Found {len(slow)} slow jobs")
    if not slow.empty:
        print(slow[['id', 'work_type', 'mechanic_name', 'turnaround_days']].head())
