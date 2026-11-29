"""
Feedback Analysis Service - Customer feedback and sentiment analysis.

Provides metrics for analyzing customer feedback including:
- Overall feedback summary
- Feedback by service type
- Feedback trends over time
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import logging
from typing import Dict, Any
from backend import config
from backend.database.queries import DatabaseQueries

logger = logging.getLogger(__name__)


class FeedbackAnalysisService:
    """Service class for customer feedback analysis."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def get_feedback_summary(self) -> Dict[str, Any]:
        """
        Calculate overall feedback summary statistics.
        
        Returns:
            Dictionary with total_feedback, avg_rating, rating_distribution, 
            sentiment_distribution
        """
        try:
            feedback = self.db.get_customer_feedback()
            
            if feedback.empty:
                return {
                    'total_feedback': 0,
                    'avg_rating': 0,
                    'rating_distribution': {},
                    'sentiment_distribution': {}
                }
            
            # Calculate statistics
            total_feedback = len(feedback)
            avg_rating = float(feedback['rating'].mean())
            
            # Rating distribution (1-5)
            rating_dist = feedback['rating'].value_counts().to_dict()
            
            # Sentiment distribution
            sentiment_dist = {}
            if 'sentiment_label' in feedback.columns:
                sentiment_dist = feedback['sentiment_label'].value_counts().to_dict()
            
            return {
                'total_feedback': total_feedback,
                'avg_rating': avg_rating,
                'rating_distribution': rating_dist,
                'sentiment_distribution': sentiment_dist
            }
        except Exception as e:
            logger.error(f'Error in get_feedback_summary: {e}')
            return {
                'total_feedback': 0,
                'avg_rating': 0,
                'rating_distribution': {},
                'sentiment_distribution': {}
            }
    
    def get_feedback_by_service_type(self) -> pd.DataFrame:
        """
        Calculate feedback metrics by service type.
        
        Returns:
            DataFrame with columns: work_type, avg_rating, feedback_count
        """
        try:
            feedback = self.db.get_customer_feedback()
            repair_orders = self.db.get_repair_orders()
            
            if feedback.empty or repair_orders.empty:
                return pd.DataFrame(columns=['work_type', 'avg_rating', 'feedback_count'])
            
            # Join feedback to repair orders via repair_order_id
            if 'repair_order_id' in feedback.columns:
                feedback_with_service = feedback.merge(
                    repair_orders[['id', 'work_type']],
                    left_on='repair_order_id',
                    right_on='id',
                    how='left'
                )
            else:
                # Fallback: join by vehicle_id and closest date
                feedback_with_service = feedback.merge(
                    repair_orders[['vehicle_id', 'work_type', 'opened_on']],
                    on='vehicle_id',
                    how='left'
                )
                
                # Filter to closest date match
                feedback_with_service['date_diff'] = abs(
                    (feedback_with_service['feedback_date'] - feedback_with_service['opened_on']).dt.days
                )
                feedback_with_service = feedback_with_service.sort_values('date_diff').groupby(
                    feedback_with_service.index
                ).first()
            
            # Group by work type
            by_service = feedback_with_service.groupby('work_type').agg({
                'rating': ['mean', 'count']
            }).reset_index()
            
            by_service.columns = ['work_type', 'avg_rating', 'feedback_count']
            
            return by_service
        except Exception as e:
            logger.error(f'Error in get_feedback_by_service_type: {e}')
            return pd.DataFrame(columns=['work_type', 'avg_rating', 'feedback_count'])
    
    def get_feedback_trends(self) -> pd.DataFrame:
        """
        Calculate monthly feedback trends.
        
        Returns:
            DataFrame with columns: month, avg_rating, feedback_count, 
                                   positive_count, negative_count
        """
        try:
            feedback = self.db.get_customer_feedback()
            
            if feedback.empty:
                return pd.DataFrame(columns=[
                    'month', 'avg_rating', 'feedback_count',
                    'positive_count', 'negative_count'
                ])
            
            # Extract month from feedback_date
            feedback['month'] = feedback['feedback_date'].dt.to_period('M').dt.to_timestamp()
            
            # Calculate monthly statistics
            monthly = feedback.groupby('month').agg({
                'rating': ['mean', 'count']
            }).reset_index()
            
            monthly.columns = ['month', 'avg_rating', 'feedback_count']
            
            # Count positive and negative sentiments if sentiment_label exists
            if 'sentiment_label' in feedback.columns:
                sentiment_counts = feedback.groupby(['month', 'sentiment_label']).size().unstack(fill_value=0)
                
                if 'positive' in sentiment_counts.columns:
                    monthly['positive_count'] = sentiment_counts['positive'].values
                else:
                    monthly['positive_count'] = 0
                
                if 'negative' in sentiment_counts.columns:
                    monthly['negative_count'] = sentiment_counts['negative'].values
                else:
                    monthly['negative_count'] = 0
            else:
                monthly['positive_count'] = 0
                monthly['negative_count'] = 0
            
            return monthly.sort_values('month')
        except Exception as e:
            logger.error(f'Error in get_feedback_trends: {e}')
            return pd.DataFrame(columns=[
                'month', 'avg_rating', 'feedback_count',
                'positive_count', 'negative_count'
            ])


if __name__ == '__main__':
    # Test the service
    service = FeedbackAnalysisService()
    
    print("=== Feedback Analysis Service Test ===\n")
    
    # Test feedback summary
    print("1. Feedback Summary:")
    summary = service.get_feedback_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    # Test by service type
    print("\n2. Feedback by Service Type:")
    by_service = service.get_feedback_by_service_type()
    print(f"   Found {len(by_service)} service types")
    if not by_service.empty:
        print(by_service)
    
    # Test trends
    print("\n3. Feedback Trends:")
    trends = service.get_feedback_trends()
    print(f"   Found {len(trends)} months")
    if not trends.empty:
        print(trends)
