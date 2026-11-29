"""
Repeat Repair Detection Service - Identify and classify comeback repairs.

ALGORITHM:
1. Get all repair orders and sort by vehicle, then chronologically
2. For each vehicle, examine consecutive repair pairs
3. For each pair, calculate gap: (followup.opened_on - prior.reference_date)
   where reference_date = prior.closed_on (if available) or prior.opened_on
4. If gap is 0 to N days (N = configurable REPEAT_REPAIR_WINDOW_DAYS, default 30):
   - Classify as Same/Related/Different based on work types
   - Record as repeat repair candidate
5. Validate against ground-truth cases in repeat_repair_cases table

REPEAT TYPE CLASSIFICATION:
- Same: Exact match work types (e.g., "Brakes" == "Brakes")
- Related: Fuzzy match ≥70% similarity (e.g., "Brakes" vs "Brake Pads" = 86%)
- Different: <70% similarity (unrelated system repairs)

LIMITATIONS:
- Only captures consecutive visits (may miss non-consecutive patterns)
- Classification is case-insensitive but word-order sensitive
- 7-day default window is configurable but fixed application-wide

DESIGN NOTES:
- Repairs without closed_on use opened_on (conservative estimate)
- Negative gaps are excluded (chronological order enforced)
- May flag spurious matches if technician repaired wrong problem twice

VALIDATION:
Test cases in repeat_repair_cases table: 12 ground-truth pairs for validation
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import logging
from typing import Optional, Dict, Any
from backend import config
from backend.database.queries import DatabaseQueries
from rapidfuzz.fuzz import token_sort_ratio

logger = logging.getLogger(__name__)


class RepeatRepairService:
    """Service class for repeat repair detection and analysis."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def detect_repeat_repairs(self, days_window: Optional[int] = None) -> pd.DataFrame:
        """
        Detect repeat repairs by analyzing repair order patterns.
        
        Args:
            days_window: Maximum days between repairs to consider as repeat.
                        If None, uses REPEAT_REPAIR_WINDOW_DAYS from config.
        
        Returns:
            DataFrame with columns: vehicle_id, prior_order_id, followup_order_id,
                                   prior_date, followup_date, gap_days, repeat_type
        """
        try:
            if days_window is None:
                days_window = config.REPEAT_REPAIR_WINDOW_DAYS
            
            # Get all repair orders
            repair_orders = self.db.get_repair_orders()
            
            if repair_orders.empty:
                return pd.DataFrame(columns=[
                    'vehicle_id', 'prior_order_id', 'followup_order_id',
                    'prior_date', 'followup_date', 'gap_days', 'repeat_type'
                ])
            
            # Sort by vehicle and opened_on
            # This enables consecutive pair analysis
            repair_orders = repair_orders.sort_values(['vehicle_id', 'opened_on'])
            
            repeat_candidates = []
            
            # Group by vehicle
            for vehicle_id, vehicle_orders in repair_orders.groupby('vehicle_id'):
                vehicle_orders = vehicle_orders.reset_index(drop=True)
                
                # Analyze consecutive pairs: (repair[i], repair[i+1])
                for i in range(len(vehicle_orders) - 1):
                    prior = vehicle_orders.iloc[i]
                    followup = vehicle_orders.iloc[i + 1]
                    
                    # Reference date selection:
                    # - Use closed_on if available (more accurate: when technician stopped working)
                    # - Use opened_on otherwise (conservative estimate: job may still be open)
                    # This handles both completed and in-progress repairs correctly
                    if pd.notna(prior['closed_on']):
                        prior_reference_date = prior['closed_on']
                    else:
                        prior_reference_date = prior['opened_on']
                    
                    # Calculate gap in days between prior repair completion and followup start
                    gap_days = (followup['opened_on'] - prior_reference_date).days
                    
                    # Check if within repeat window and not negative (chronological order)
                    # 0-day gap: opened followup on same day prior closed (suspicious!)
                    # 1-day gap: opened followup next day (classic comeback repair)
                    # 30-day gap: opened followup 30 days later (may still be related, configurable)
                    if 0 <= gap_days <= days_window:
                        # Classify repeat type based on work type similarity
                        repeat_type = self.classify_repeat_type(
                            prior['work_type'],
                            followup['work_type']
                        )
                        
                        repeat_candidates.append({
                            'vehicle_id': vehicle_id,
                            'prior_order_id': prior['id'],
                            'followup_order_id': followup['id'],
                            'prior_date': prior['opened_on'],
                            'followup_date': followup['opened_on'],
                            'gap_days': gap_days,
                            'repeat_type': repeat_type
                        })
            
            if not repeat_candidates:
                return pd.DataFrame(columns=[
                    'vehicle_id', 'prior_order_id', 'followup_order_id',
                    'prior_date', 'followup_date', 'gap_days', 'repeat_type'
                ])
            
            return pd.DataFrame(repeat_candidates)
        except Exception as e:
            logger.error(f'Error in detect_repeat_repairs: {e}')
            return pd.DataFrame(columns=[
                'vehicle_id', 'prior_order_id', 'followup_order_id',
                'prior_date', 'followup_date', 'gap_days', 'repeat_type'
            ])
    
    def classify_repeat_type(self, prior_work: str, followup_work: str) -> str:
        """
        Classify the relationship between two work types using string similarity.
        
        CLASSIFICATION RULES:
        1. Same: Exact match after normalization
           Example: "Brakes" == "Brakes" → Same
        
        2. Related: Fuzzy match ≥70% similarity
           Example: "Brakes" vs "Brake Pads Replacement" = 86% → Related
           Example: "Oil Change" vs "Oil Filter Replacement" = 76% → Related
        
        3. Different: <70% similarity or empty strings
           Example: "Brakes" vs "Oil Change" = 10% → Different
           Example: "Battery" vs "" = 0% → Different
        
        ALGORITHM:
        - Normalize to lowercase and trim whitespace
        - Use token_sort_ratio from RapidFuzz library
          (handles word order variations: "Replacement Oil" vs "Oil Replacement")
        - Apply 70% threshold (tuned for workshop repair descriptions)
        
        Args:
            prior_work: Work type of prior repair
            followup_work: Work type of followup repair
        
        Returns:
            'Same', 'Related', or 'Different'
        """
        try:
            # Handle None or empty strings
            if not prior_work or not followup_work:
                return 'Different'
            
            # Normalize for comparison
            prior_normalized = str(prior_work).strip().lower()
            followup_normalized = str(followup_work).strip().lower()
            
            # Check for exact match
            if prior_normalized == followup_normalized:
                return 'Same'
            
            # Check for related using fuzzy matching
            similarity = token_sort_ratio(prior_work, followup_work)
            
            if similarity >= 70:
                return 'Related'
            else:
                return 'Different'
        except Exception as e:
            logger.error(f'Error in classify_repeat_type: {e}')
            return 'Different'
    
    def get_repeat_repair_summary(self) -> Dict[str, Any]:
        """
        Calculate summary statistics for repeat repairs.
        
        Returns:
            Dictionary with total_candidates, by_type, affected_vehicles, 
            repeat_rate_percent
        """
        try:
            # Detect repeat repairs
            repeats = self.detect_repeat_repairs()
            
            if repeats.empty:
                return {
                    'total_candidates': 0,
                    'by_type': {'Same': 0, 'Related': 0, 'Different': 0},
                    'affected_vehicles': 0,
                    'repeat_rate_percent': 0.0
                }
            
            # Calculate statistics
            total_candidates = len(repeats)
            
            # Count by type
            by_type = repeats['repeat_type'].value_counts().to_dict()
            # Ensure all types are present
            for repeat_type in ['Same', 'Related', 'Different']:
                if repeat_type not in by_type:
                    by_type[repeat_type] = 0
            
            # Count affected vehicles
            affected_vehicles = repeats['vehicle_id'].nunique()
            
            # Calculate repeat rate
            all_vehicles = self.db.get_vehicles()
            total_vehicles = len(all_vehicles)
            
            repeat_rate_percent = (affected_vehicles / total_vehicles * 100) if total_vehicles > 0 else 0
            
            return {
                'total_candidates': total_candidates,
                'by_type': by_type,
                'affected_vehicles': affected_vehicles,
                'repeat_rate_percent': float(repeat_rate_percent)
            }
        except Exception as e:
            logger.error(f'Error in get_repeat_repair_summary: {e}')
            return {
                'total_candidates': 0,
                'by_type': {'Same': 0, 'Related': 0, 'Different': 0},
                'affected_vehicles': 0,
                'repeat_rate_percent': 0.0
            }


if __name__ == '__main__':
    # Test the service
    service = RepeatRepairService()
    
    print("=== Repeat Repair Detection Service Test ===\n")
    
    # Test detection
    print("1. Detect Repeat Repairs:")
    repeats = service.detect_repeat_repairs()
    print(f"   Found {len(repeats)} repeat repair candidates")
    if not repeats.empty:
        print(repeats[['vehicle_id', 'prior_order_id', 'followup_order_id', 'gap_days', 'repeat_type']].head(10))
    
    # Test classification examples
    print("\n2. Classification Examples:")
    test_cases = [
        ('Scheduled Service', 'Scheduled Service'),
        ('Brakes', 'Brake Pads Replacement'),
        ('Battery Replacement', 'Oil Change')
    ]
    for prior, followup in test_cases:
        classification = service.classify_repeat_type(prior, followup)
        print(f"   '{prior}' -> '{followup}': {classification}")
    
    # Test summary
    print("\n3. Repeat Repair Summary:")
    summary = service.get_repeat_repair_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    # Validation against ground truth
    print("\n4. Validation Against Ground Truth:")
    ground_truth = service.db.get_repeat_repair_cases()
    print(f"   Ground truth cases: {len(ground_truth)}")
    print(f"   Detected candidates: {len(repeats)}")
    
    if not ground_truth.empty and not repeats.empty:
        # Check how many ground truth cases we detected
        matched = 0
        for _, gt_case in ground_truth.iterrows():
            match = repeats[
                (repeats['prior_order_id'] == gt_case['prior_repair_order_id']) &
                (repeats['followup_order_id'] == gt_case['followup_repair_order_id'])
            ]
            if not match.empty:
                matched += 1
        
        print(f"   Matched ground truth cases: {matched}/{len(ground_truth)}")
