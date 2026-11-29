"""
Dashboard Service - KPI calculations and summary statistics.

Provides all metrics and data for the main dashboard including:
- Key Performance Indicators (KPIs)
- Time series data for charts
- Distribution analyses
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
from typing import Optional, Dict, Any
from backend.database.queries import DatabaseQueries
from backend import config
from backend.utils.calculations import calculate_labour_efficiency


class DashboardService:
    """Service class for dashboard KPIs and metrics."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def get_kpi_summary(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate all KPI metrics for the dashboard.
        
        Args:
            start_date: Filter start date (YYYY-MM-DD)
            end_date: Filter end date (YYYY-MM-DD)
            
        Returns:
            Dictionary with all KPI values
        """
        # Get repair orders
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        # Get parts issues
        all_parts_issues = self.db.get_parts_issues()
        unlinked_parts = self.db.get_parts_issues(unlinked_only=True)
        
        # Get labour entries
        all_labour_entries = self.db.get_labour_entries()
        unlinked_labour = all_labour_entries[all_labour_entries['repair_order_id'].isna()] if not all_labour_entries.empty else pd.DataFrame()
        
        # Get feedback
        feedback = self.db.get_customer_feedback(start_date=start_date, end_date=end_date)
        
        # Get bay assignments
        bay_assignments = self.db.get_bay_assignments(start_date=start_date, end_date=end_date)
        
        # Calculate KPIs
        total_job_cards = len(repair_orders)
        completed_jobs = len(repair_orders[repair_orders['closed_on'].notna()])
        pending_jobs = len(repair_orders[repair_orders['closed_on'].isna()])
        
        total_vehicles_serviced = repair_orders['vehicle_id'].nunique() if not repair_orders.empty else 0
        total_parts_issued = len(all_parts_issues)
        unlinked_parts_count = len(unlinked_parts)
        
        # Labour metrics
        total_labour_entries = len(all_labour_entries)
        unlinked_labour_entries = len(unlinked_labour)
        
        # Calculate labour efficiency using shared function
        if not all_labour_entries.empty and 'hours_worked' in all_labour_entries.columns:
            total_actual_hours = all_labour_entries['hours_worked'].sum()
            total_standard_hours = all_labour_entries['standard_hours'].sum()
            avg_labour_efficiency_pct = calculate_labour_efficiency(total_standard_hours, total_actual_hours)
        else:
            avg_labour_efficiency_pct = 0
        
        # Calculate parts reconciliation rate
        linked_parts_count = total_parts_issued - unlinked_parts_count
        parts_reconciliation_rate_pct = (
            (linked_parts_count / total_parts_issued * 100) if total_parts_issued > 0 else 0
        )
        
        # Calculate average turnaround time (in days)
        completed_orders = repair_orders[repair_orders['closed_on'].notna()].copy()
        if not completed_orders.empty:
            completed_orders['turnaround_days'] = (
                completed_orders['closed_on'] - completed_orders['opened_on']
            ).dt.total_seconds() / 86400  # Convert to days
            avg_turnaround = completed_orders['turnaround_days'].mean()
        else:
            avg_turnaround = 0
        
        # Calculate average customer rating
        if not feedback.empty and 'rating' in feedback.columns:
            avg_rating = feedback['rating'].mean()
        else:
            avg_rating = 0
        
        # Calculate bay utilization
        if not bay_assignments.empty and 'occupied_hours' in bay_assignments.columns:
            total_occupied_hours = bay_assignments['occupied_hours'].sum()
            
            # Calculate available hours
            if start_date and end_date:
                date_range = pd.to_datetime(end_date) - pd.to_datetime(start_date)
                total_days = date_range.days + 1
            else:
                # Use actual date range from bay assignments
                total_days = (
                    bay_assignments['bay_exit_at'].max() - 
                    bay_assignments['bay_entry_at'].min()
                ).days + 1
            
            # Get number of bays
            num_bays = len(self.db.get_bays())
            
            # Calculate available hours using config values
            available_hours = (
                (total_days / 7) * 
                config.OPERATING_DAYS_PER_WEEK * 
                config.OPERATING_HOURS_PER_DAY * 
                num_bays
            )
            
            bay_utilization = (total_occupied_hours / available_hours * 100) if available_hours > 0 else 0
        else:
            bay_utilization = 0
        
        return {
            'total_job_cards': total_job_cards,
            'completed_jobs': completed_jobs,
            'pending_jobs': pending_jobs,
            'total_vehicles_serviced': total_vehicles_serviced,
            'total_parts_issued': total_parts_issued,
            'unlinked_parts_issues': unlinked_parts_count,
            'total_labour_entries': total_labour_entries,
            'unlinked_labour_entries': unlinked_labour_entries,
            'avg_labour_efficiency_pct': round(avg_labour_efficiency_pct, 1),
            'parts_reconciliation_rate_pct': round(parts_reconciliation_rate_pct, 1),
            'avg_turnaround_days': round(avg_turnaround, 1),
            'avg_customer_rating': round(avg_rating, 2),
            'bay_utilization_percent': round(bay_utilization, 1)
        }
    
    def get_job_cards_over_time(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = 'D'
    ) -> pd.DataFrame:
        """
        Get job card counts over time for time series chart.
        
        Args:
            start_date: Filter start date
            end_date: Filter end date
            frequency: Pandas frequency string ('D'=daily, 'W'=weekly, 'M'=monthly)
            
        Returns:
            DataFrame with date and count columns
        """
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        if repair_orders.empty:
            return pd.DataFrame(columns=['date', 'count'])
        
        # Group by date
        time_series = repair_orders.groupby(
            repair_orders['opened_on'].dt.to_period(frequency)
        ).size().reset_index()
        
        time_series.columns = ['date', 'count']
        time_series['date'] = time_series['date'].dt.to_timestamp()
        
        return time_series
    
    def get_jobs_by_service_type(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get job card distribution by service type.
        
        Returns:
            DataFrame with work_type and count columns
        """
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        if repair_orders.empty:
            return pd.DataFrame(columns=['work_type', 'count'])
        
        distribution = repair_orders['work_type'].value_counts().reset_index()
        distribution.columns = ['work_type', 'count']
        
        return distribution
    
    def get_jobs_by_technician(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get job card distribution by technician.
        
        Returns:
            DataFrame with mechanic_name and count columns
        """
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        if repair_orders.empty:
            return pd.DataFrame(columns=['mechanic_name', 'count'])
        
        distribution = repair_orders['mechanic_name'].value_counts().reset_index()
        distribution.columns = ['mechanic_name', 'count']
        
        return distribution
    
    def get_parts_consumption(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        top_n: int = 10
    ) -> pd.DataFrame:
        """
        Get top parts by consumption quantity.
        
        Args:
            top_n: Number of top parts to return
            
        Returns:
            DataFrame with part information and quantities
        """
        # Get all parts issues
        parts_issues = self.db.get_parts_issues()
        
        if parts_issues.empty:
            return pd.DataFrame(columns=['part_name', 'total_quantity', 'issue_count'])
        
        # Filter by date if provided
        if start_date:
            parts_issues = parts_issues[
                parts_issues['issued_at'] >= pd.to_datetime(start_date)
            ]
        if end_date:
            parts_issues = parts_issues[
                parts_issues['issued_at'] <= pd.to_datetime(end_date)
            ]
        
        # Aggregate by part
        consumption = parts_issues.groupby('part_name').agg({
            'quantity': 'sum',
            'issue_id': 'count'
        }).reset_index()
        
        consumption.columns = ['part_name', 'total_quantity', 'issue_count']
        consumption = consumption.sort_values('total_quantity', ascending=False).head(top_n)
        
        return consumption
    
    def get_monthly_activity(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get monthly workshop activity summary.
        
        Returns:
            DataFrame with month, job_count, avg_labour_hours, total_revenue
        """
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        if repair_orders.empty:
            return pd.DataFrame(columns=['month', 'job_count', 'avg_labour_hours', 'total_labour_charge'])
        
        # Extract month
        repair_orders['month'] = repair_orders['opened_on'].dt.to_period('M')
        
        # Aggregate by month
        monthly = repair_orders.groupby('month').agg({
            'id': 'count',
            'labour_hours': 'mean',
            'labour_charge': 'sum'
        }).reset_index()
        
        monthly.columns = ['month', 'job_count', 'avg_labour_hours', 'total_labour_charge']
        monthly['month'] = monthly['month'].dt.to_timestamp()
        monthly['avg_labour_hours'] = monthly['avg_labour_hours'].round(1)
        monthly['total_labour_charge'] = monthly['total_labour_charge'].round(2)
        
        return monthly
    
    def get_customer_ratings_distribution(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get distribution of customer ratings (1-5 stars).
        
        Returns:
            DataFrame with rating and count columns
        """
        feedback = self.db.get_customer_feedback(start_date=start_date, end_date=end_date)
        
        if feedback.empty or 'rating' not in feedback.columns:
            return pd.DataFrame(columns=['rating', 'count'])
        
        # Create distribution for all ratings 1-5
        all_ratings = pd.DataFrame({'rating': [1, 2, 3, 4, 5]})
        
        distribution = feedback['rating'].value_counts().reset_index()
        distribution.columns = ['rating', 'count']
        
        # Merge to ensure all ratings are present
        distribution = all_ratings.merge(distribution, on='rating', how='left')
        distribution['count'] = distribution['count'].fillna(0).astype(int)
        distribution = distribution.sort_values('rating')
        
        return distribution
    
    def get_summary_stats(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get additional summary statistics for the dashboard.
        
        Returns:
            Dictionary with various summary metrics
        """
        repair_orders = self.db.get_repair_orders(start_date=start_date, end_date=end_date)
        
        if repair_orders.empty:
            return {
                'total_labour_hours': 0,
                'total_labour_charge': 0,
                'avg_labour_charge_per_job': 0,
                'unique_customers': 0,
                'unique_vehicles': 0
            }
        
        return {
            'total_labour_hours': round(repair_orders['labour_hours'].sum(), 1),
            'total_labour_charge': round(repair_orders['labour_charge'].sum(), 2),
            'avg_labour_charge_per_job': round(repair_orders['labour_charge'].mean(), 2),
            'unique_customers': repair_orders['customer_id'].nunique(),
            'unique_vehicles': repair_orders['vehicle_id'].nunique()
        }


if __name__ == '__main__':
    # Test dashboard service
    print("Testing Dashboard Service...\n")
    
    service = DashboardService()
    
    # Test KPI summary
    print("=== KPI Summary ===")
    kpis = service.get_kpi_summary()
    for key, value in kpis.items():
        print(f"{key}: {value}")
    
    print("\n=== Jobs by Service Type ===")
    service_dist = service.get_jobs_by_service_type()
    print(service_dist)
    
    print("\n=== Top Parts Consumption ===")
    parts = service.get_parts_consumption(top_n=5)
    print(parts)
    
    print("\n=== Customer Ratings Distribution ===")
    ratings = service.get_customer_ratings_distribution()
    print(ratings)
