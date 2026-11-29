"""
Technician Analysis Service - Technician productivity and performance tracking.

Provides metrics for analyzing technician performance including:
- Productivity metrics
- Comparative analysis
- Service type breakdown by technician
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import logging
from typing import Optional
from backend import config
from backend.database.queries import DatabaseQueries
from backend.utils.calculations import calculate_labour_efficiency

logger = logging.getLogger(__name__)


class TechnicianAnalysisService:
    """Service class for technician productivity analysis."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def get_technician_productivity(self) -> pd.DataFrame:
        """
        Calculate productivity metrics for all technicians including labour efficiency.
        
        METRICS CALCULATED:
        - total_jobs: Count of all repair orders assigned to technician
        - completed_jobs: Count where closed_on date is not NULL
        - avg_turnaround_days: Mean of (closed_on - opened_on) for completed jobs
        - actual_hours: Sum of hours_worked from labour_entries
        - standard_hours: Sum of manufacturer standard times from labour_entries
        
        LABOUR EFFICIENCY FORMULA:
        Efficiency % = (Standard Hours / Actual Hours) × 100
        
        INTERPRETATION:
        - 100% = Completed work in standard manufacturer time
        - >100% = Faster than standard (above average efficiency)
        - <100% = Slower than standard (below average efficiency)
        - 0% = If actual_hours is 0 or missing (safe division)
        
        EXAMPLE:
        Standard hours: 10 (manufacturer spec)
        Actual hours: 8 (actually spent)
        Efficiency: (10 / 8) × 100 = 125% (25% faster than standard)
        
        Returns:
            DataFrame with columns: mechanic_id, mechanic_name, total_jobs, 
                                   completed_jobs, avg_turnaround_days, avg_rating,
                                   actual_hours, standard_hours, labour_efficiency_pct
        """
        try:
            # Get all repair orders
            repair_orders = self.db.get_repair_orders()
            
            if repair_orders.empty:
                return pd.DataFrame(columns=[
                    'mechanic_id', 'mechanic_name', 'total_jobs',
                    'completed_jobs', 'avg_turnaround_days', 'avg_rating',
                    'actual_hours', 'standard_hours', 'labour_efficiency_pct'
                ])
            
            # Calculate productivity metrics per technician
            # Use separate aggregations instead of apply() to avoid deprecation warnings
            
            # Group by technician
            grouped = repair_orders.groupby(['mechanic_id', 'mechanic_name'])
            
            # Calculate total jobs
            total_jobs = grouped.size().reset_index(name='total_jobs')
            
            # Calculate completed jobs (where closed_on is not null)
            completed_jobs = repair_orders[repair_orders['closed_on'].notna()].groupby(
                ['mechanic_id', 'mechanic_name']
            ).size().reset_index(name='completed_jobs')
            
            # Calculate average turnaround for completed jobs
            completed_orders = repair_orders[repair_orders['closed_on'].notna()].copy()
            completed_orders['turnaround_days'] = (
                completed_orders['closed_on'] - completed_orders['opened_on']
            ).dt.total_seconds() / 86400
            
            avg_turnaround = completed_orders.groupby(
                ['mechanic_id', 'mechanic_name']
            )['turnaround_days'].mean().reset_index(name='avg_turnaround_days')
            
            # Merge all metrics
            tech_stats = total_jobs.merge(completed_jobs, on=['mechanic_id', 'mechanic_name'], how='left')
            tech_stats = tech_stats.merge(avg_turnaround, on=['mechanic_id', 'mechanic_name'], how='left')
            
            # Fill NaN values for technicians with no completed jobs
            tech_stats['completed_jobs'] = tech_stats['completed_jobs'].fillna(0).astype(int)
            tech_stats['avg_turnaround_days'] = tech_stats['avg_turnaround_days'].fillna(0)
            
            # Get labour entries and calculate efficiency metrics
            labour_entries = self.db.get_labour_entries()
            
            if not labour_entries.empty and 'technician_id' in labour_entries.columns:
                # Calculate hours worked and standard hours per technician
                labour_stats = labour_entries.groupby('technician_id').agg({
                    'hours_worked': 'sum',
                    'standard_hours': 'sum'
                }).reset_index()
                
                # Calculate efficiency percentage using shared function
                labour_stats['labour_efficiency_pct'] = labour_stats.apply(
                    lambda row: calculate_labour_efficiency(row['standard_hours'], row['hours_worked']),
                    axis=1
                )
                
                labour_stats = labour_stats.rename(columns={
                    'technician_id': 'mechanic_id',
                    'hours_worked': 'actual_hours',
                    'standard_hours': 'standard_hours'
                })
                
                # Merge labour stats with tech stats
                tech_stats = tech_stats.merge(labour_stats, on='mechanic_id', how='left')
            else:
                tech_stats['actual_hours'] = 0
                tech_stats['standard_hours'] = 0
                tech_stats['labour_efficiency_pct'] = 0
            
            # Fill NaN with 0
            tech_stats['actual_hours'] = tech_stats['actual_hours'].fillna(0)
            tech_stats['standard_hours'] = tech_stats['standard_hours'].fillna(0)
            tech_stats['labour_efficiency_pct'] = tech_stats['labour_efficiency_pct'].fillna(0)
            
            # Get customer feedback and join to get ratings
            feedback = self.db.get_customer_feedback()
            
            if not feedback.empty and 'repair_order_id' in feedback.columns:
                # Join feedback to repair orders to get mechanic ratings
                feedback_with_mechanic = feedback.merge(
                    repair_orders[['id', 'mechanic_id', 'mechanic_name']],
                    left_on='repair_order_id',
                    right_on='id',
                    how='left'
                )
                
                # Calculate average rating per technician
                ratings = feedback_with_mechanic.groupby('mechanic_id')['rating'].mean().reset_index()
                ratings = ratings.rename(columns={'rating': 'avg_rating'})
                
                # Merge ratings with tech stats
                tech_stats = tech_stats.merge(ratings, on='mechanic_id', how='left')
            else:
                tech_stats['avg_rating'] = 0
            
            # Fill NaN ratings with 0
            tech_stats['avg_rating'] = tech_stats['avg_rating'].fillna(0)
            
            return tech_stats
        except Exception as e:
            logger.error(f'Error in get_technician_productivity: {e}')
            return pd.DataFrame(columns=[
                'mechanic_id', 'mechanic_name', 'total_jobs',
                'completed_jobs', 'avg_turnaround_days', 'avg_rating',
                'actual_hours', 'standard_hours', 'labour_efficiency_pct'
            ])
    
    def get_technician_comparison(self) -> pd.DataFrame:
        """
        Get technician productivity formatted for comparison.
        
        Returns:
            DataFrame sorted by total_jobs descending
        """
        try:
            productivity = self.get_technician_productivity()
            
            if productivity.empty:
                return pd.DataFrame()
            
            # Sort by total jobs descending
            return productivity.sort_values('total_jobs', ascending=False)
        except Exception as e:
            logger.error(f'Error in get_technician_comparison: {e}')
            return pd.DataFrame()
    
    def get_technician_service_breakdown(self, technician_id: int) -> pd.DataFrame:
        """
        Get service type breakdown for a specific technician.
        
        Args:
            technician_id: ID of the technician
            
        Returns:
            DataFrame with columns: work_type, count, percentage
        """
        try:
            # Get repair orders for the technician
            repair_orders = self.db.get_repair_orders(mechanic_id=technician_id)
            
            if repair_orders.empty:
                return pd.DataFrame(columns=['work_type', 'count', 'percentage'])
            
            # Count by work type
            breakdown = repair_orders['work_type'].value_counts().reset_index()
            breakdown.columns = ['work_type', 'count']
            
            # Calculate percentage
            total = breakdown['count'].sum()
            breakdown['percentage'] = (breakdown['count'] / total * 100).round(2)
            
            return breakdown
        except Exception as e:
            logger.error(f'Error in get_technician_service_breakdown: {e}')
            return pd.DataFrame(columns=['work_type', 'count', 'percentage'])


if __name__ == '__main__':
    # Test the service
    service = TechnicianAnalysisService()
    
    print("=== Technician Analysis Service Test ===\n")
    
    # Test productivity
    print("1. Technician Productivity:")
    productivity = service.get_technician_productivity()
    print(f"   Found {len(productivity)} technicians")
    if not productivity.empty:
        print(productivity)
    
    # Test comparison
    print("\n2. Technician Comparison (sorted by total jobs):")
    comparison = service.get_technician_comparison()
    if not comparison.empty:
        print(comparison[['mechanic_name', 'total_jobs', 'completed_jobs', 'avg_turnaround_days', 'avg_rating']])
    
    # Test service breakdown for first technician
    if not productivity.empty:
        first_tech_id = productivity.iloc[0]['mechanic_id']
        first_tech_name = productivity.iloc[0]['mechanic_name']
        print(f"\n3. Service Breakdown for {first_tech_name} (ID: {first_tech_id}):")
        breakdown = service.get_technician_service_breakdown(first_tech_id)
        if not breakdown.empty:
            print(breakdown)
