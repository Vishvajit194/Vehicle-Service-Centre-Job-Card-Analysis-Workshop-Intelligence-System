"""
Labour Matching Engine - Labour entry to job card matching service.

Provides intelligent matching of unlinked labour entries to repair orders using:
- Multi-factor scoring (technician, operation code, service type, date, description)
- Confidence classification (High/Medium/Low)
- Match explanations
- Audit trail for match decisions
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import json
import logging
from typing import Dict, Any, Tuple
from datetime import datetime
from sqlalchemy import text
from backend import config
from backend.database.queries import DatabaseQueries
from backend.database.connection import get_session
from rapidfuzz.fuzz import token_set_ratio, ratio

logger = logging.getLogger(__name__)


class LabourMatchingEngine:
    """Service class for matching unlinked labour entries to job cards."""
    
    def __init__(self):
        self.db = DatabaseQueries()
        self.match_decisions_path = Path(__file__).parent.parent / '.agents' / 'tasks' / 'labour_match_audit.jsonl'
    
    def get_unlinked_labour_entries(self) -> pd.DataFrame:
        """
        Get all labour entries without linked repair orders.
        
        Returns:
            DataFrame of unlinked labour entries
        """
        try:
            labour_entries = self.db.get_labour_entries()
            if labour_entries.empty:
                return pd.DataFrame()
            
            # Filter for unlinked entries (repair_order_id IS NULL)
            unlinked = labour_entries[labour_entries['repair_order_id'].isna()].copy()
            return unlinked
        except Exception as e:
            logger.error(f'Error in get_unlinked_labour_entries: {e}')
            return pd.DataFrame()
    
    def find_candidate_job_cards(self, labour_entry: pd.Series) -> pd.DataFrame:
        """
        Find candidate job cards for a labour entry.
        
        LIMITATION: Cannot apply date-based filtering on labour_entries themselves 
        because labour_entries table has no date/timestamp columns.
        
        MITIGATION: Filter repair_orders to recent jobs within LABOUR_MATCHING_DATE_WINDOW_DAYS
        (default 90 days) based on opened_on date to limit candidate pool size and improve relevance.
        
        Args:
            labour_entry: Series containing labour entry data
        
        Returns:
            DataFrame of candidate repair orders (filtered by technician and date window)
        """
        try:
            # Get all repair orders
            all_orders = self.db.get_repair_orders()
            
            if all_orders.empty:
                return pd.DataFrame()
            
            # Filter by technician if available
            technician_id = labour_entry.get('technician_id')
            if pd.notna(technician_id):
                candidates = all_orders[all_orders['mechanic_id'] == technician_id].copy()
            else:
                candidates = all_orders.copy()
            
            # Apply date window filter to limit candidate pool
            # Use most recent jobs within configured window
            if not candidates.empty and 'opened_on' in candidates.columns:
                # Convert opened_on to datetime if needed
                if not pd.api.types.is_datetime64_any_dtype(candidates['opened_on']):
                    candidates['opened_on'] = pd.to_datetime(candidates['opened_on'])
                
                # Calculate cutoff date (window days before most recent job)
                max_date = candidates['opened_on'].max()
                cutoff_date = max_date - pd.Timedelta(days=config.LABOUR_MATCHING_DATE_WINDOW_DAYS)
                
                # Filter to jobs within window
                candidates = candidates[candidates['opened_on'] >= cutoff_date].copy()
                
                logger.debug(
                    f"Filtered labour candidates: {len(candidates)} jobs within "
                    f"{config.LABOUR_MATCHING_DATE_WINDOW_DAYS} days (from {cutoff_date.date()} to {max_date.date()})"
                )
            
            return candidates
        except Exception as e:
            logger.error(f'Error in find_candidate_job_cards: {e}')
            return pd.DataFrame()
    
    def calculate_match_score(
        self,
        labour_entry: pd.Series,
        job_card: pd.Series
    ) -> float:
        """
        Calculate match score between labour entry and job card.
        
        IMPORTANT: labour_entries table has no date/timestamp columns, so date_proximity 
        scoring (15 points) cannot be applied. The 15 points are reserved in config but 
        effectively unreachable, reducing maximum achievable score to 85/100.
        
        Maximum achievable score: 85/100
        - Technician match: 25 points
        - Operation code match: 25 points  
        - Service type match: 20 points
        - Description similarity: 15 points
        - Date proximity: 15 points (N/A - no timestamp in labour_entries)
        
        Args:
            labour_entry: Series containing labour entry data
            job_card: Series containing repair order data
        
        Returns:
            Match score (0-85, maximum achievable is 85 out of 100-point scale)
        """
        try:
            score = 0.0
            weights = config.LABOUR_MATCHING_WEIGHTS
            
            # 1. Technician match (25 points)
            if pd.notna(labour_entry.get('technician_id')) and pd.notna(job_card.get('mechanic_id')):
                if labour_entry['technician_id'] == job_card['mechanic_id']:
                    score += weights['technician_match']
            
            # 2. Operation code match (25 points) - using fuzzy matching
            labour_op_code = str(labour_entry.get('operation_code', '')).strip().upper()
            # Job cards don't have operation codes directly, so we use fuzzy match against work_type
            work_type = str(job_card.get('work_type', '')).upper()
            if labour_op_code and work_type:
                # Check substring match (exact)
                if labour_op_code in work_type:
                    score += weights['operation_code_match']
                else:
                    # Try fuzzy match for similar operation codes
                    fuzzy_score = ratio(labour_op_code, work_type)
                    if fuzzy_score >= 70:
                        # Award partial points for similar but not exact match
                        score += weights['operation_code_match'] * (fuzzy_score / 100)
            
            # 3. Service type match (20 points)
            labour_service = str(labour_entry.get('service_type', '')).strip().lower()
            job_work_type = str(job_card.get('work_type', '')).strip().lower()
            
            if labour_service and job_work_type:
                if labour_service == job_work_type:
                    score += weights['service_type_match']
                elif ratio(labour_service, job_work_type) >= 70:
                    score += weights['service_type_match'] * 0.5
            
            # 4. Date proximity (15 points) - CANNOT BE IMPLEMENTED
            # labour_entries has no date field, so we cannot calculate temporal distance
            # This 15 points remains unreachable, capping max score at 85
            
            # 5. Description similarity (15 points)
            labour_desc = str(labour_entry.get('operation_description', ''))
            job_work_type = str(job_card.get('work_type', ''))
            
            if labour_desc and job_work_type:
                similarity = token_set_ratio(labour_desc, job_work_type)
                score += (similarity / 100) * weights['description_similarity']
            
            return round(score, 1)
        except Exception as e:
            logger.error(f'Error in calculate_match_score: {e}')
            return 0.0
    
    def classify_confidence(self, score: float) -> str:
        """
        Classify confidence level based on match score.
        
        Args:
            score: Match score (0-100)
        
        Returns:
            'High', 'Medium', or 'Low'
        """
        try:
            thresholds = config.LABOUR_MATCHING_THRESHOLDS
            if score >= thresholds['high']:
                return 'High'
            elif score >= thresholds['medium']:
                return 'Medium'
            else:
                return 'Low'
        except Exception as e:
            logger.error(f'Error in classify_confidence: {e}')
            return 'Low'
    
    def get_match_explanation(
        self,
        labour_entry: pd.Series,
        job_card: pd.Series,
        score: float
    ) -> str:
        """
        Generate human-readable explanation of match score.
        
        Args:
            labour_entry: Series containing labour entry data
            job_card: Series containing repair order data
            score: Match score
        
        Returns:
            Explanation string
        """
        try:
            explanations = []
            
            # Technician match
            if pd.notna(labour_entry.get('technician_id')) and pd.notna(job_card.get('mechanic_id')):
                if labour_entry['technician_id'] == job_card['mechanic_id']:
                    explanations.append("✓ Technician match")
                else:
                    explanations.append("✗ Different technician")
            else:
                explanations.append("⚠ Technician unknown")
            
            # Service type match
            labour_service = str(labour_entry.get('service_type', '')).strip().lower()
            job_work_type = str(job_card.get('work_type', '')).strip().lower()
            
            if labour_service and job_work_type:
                if labour_service == job_work_type:
                    explanations.append("✓ Service type match")
                else:
                    similarity = ratio(labour_service, job_work_type)
                    if similarity >= 70:
                        explanations.append(f"⚠ Service type similar ({similarity}%)")
                    else:
                        explanations.append("✗ Different service type")
            
            # Description similarity
            labour_desc = str(labour_entry.get('operation_description', ''))
            job_work_type = str(job_card.get('work_type', ''))
            
            if labour_desc and job_work_type:
                similarity = token_set_ratio(labour_desc, job_work_type)
                explanations.append(f"Description similarity: {similarity}%")
            
            # Date matching limitation
            explanations.append("⚠ Date matching N/A (no labour entry timestamp)")
            
            return ", ".join(explanations) + f" (Score: {score})"
        except Exception as e:
            logger.error(f'Error in get_match_explanation: {e}')
            return f"Score: {score}"
    
    def update_labour_entry_link(
        self,
        labour_id: int,
        job_card_id: int
    ) -> Tuple[bool, str]:
        """
        Update the database to link a labour entry to a job card.
        
        Args:
            labour_id: Labour entry ID
            job_card_id: Job card (repair order) ID
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        session = get_session()
        try:
            # 1. Validate job_card_id exists
            job_card_check = session.execute(
                text("SELECT id FROM repair_orders WHERE id = :job_card_id"),
                {"job_card_id": job_card_id}
            ).fetchone()
            
            if not job_card_check:
                return False, f"Job card #{job_card_id} does not exist"
            
            # 2. Validate labour_id exists and is unlinked
            labour_check = session.execute(
                text("SELECT entry_id, repair_order_id FROM labour_entries WHERE entry_id = :labour_id"),
                {"labour_id": labour_id}
            ).fetchone()
            
            if not labour_check:
                return False, f"Labour entry #{labour_id} does not exist"
            
            if labour_check[1] is not None:
                return False, f"Labour entry #{labour_id} is already linked to job card #{labour_check[1]}"
            
            # 3. Execute UPDATE within transaction
            result = session.execute(
                text("""
                    UPDATE labour_entries 
                    SET repair_order_id = :job_card_id 
                    WHERE entry_id = :labour_id AND repair_order_id IS NULL
                """),
                {"job_card_id": job_card_id, "labour_id": labour_id}
            )
            
            if result.rowcount == 0:
                session.rollback()
                return False, "This entry was just linked by another user or in another session. Please refresh the page to see the current status."
            
            # 4. Commit transaction
            session.commit()
            logger.info(f"Successfully linked labour entry #{labour_id} to job card #{job_card_id}")
            
            return True, f"Labour entry #{labour_id} linked to job card #{job_card_id}"
            
        except Exception as e:
            session.rollback()
            error_msg = f"Database error while linking labour entry: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
        finally:
            session.close()
    
    def save_match_decision(
        self,
        labour_id: int,
        job_card_id: int,
        decision: str,
        user: str,
        reason: str = ''
    ) -> Tuple[bool, str]:
        """
        Save match decision to audit trail and update database if accepted.
        
        IMPORTANT: SQLite and JSONL audit trail are not atomic. If the database
        update succeeds but the JSONL write fails, the database link persists but
        no audit record is created. This is acceptable for the demo/academic context.
        In a production system, consider using database-level audit logging or
        implementing a two-phase commit pattern.
        
        Args:
            labour_id: Labour entry ID
            job_card_id: Job card (repair order) ID
            decision: 'accept' or 'reject'
            user: Username making the decision
            reason: Optional reason for the decision
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # If decision is 'accept', update the database first
            if decision == 'accept':
                success, message = self.update_labour_entry_link(labour_id, job_card_id)
                if not success:
                    return False, message
            
            # Create directory if it doesn't exist
            self.match_decisions_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create record
            record = {
                'labour_id': int(labour_id),
                'job_card_id': int(job_card_id),
                'decision': str(decision),
                'user': str(user),
                'reason': str(reason),
                'timestamp': datetime.now().isoformat()
            }
            
            # Append to JSONL file (audit trail)
            with open(self.match_decisions_path, 'a') as f:
                f.write(json.dumps(record) + '\n')
            
            if decision == 'accept':
                return True, f"Match accepted and saved to database"
            else:
                return True, f"Match rejected and recorded"
                
        except Exception as e:
            error_msg = f'Error in save_match_decision: {str(e)}'
            logger.error(error_msg)
            return False, error_msg
    
    def get_matching_summary(self) -> Dict[str, Any]:
        """
        Get summary of matching results.
        
        Returns:
            Dictionary with total_unlinked, matches by confidence level
        """
        try:
            unlinked = self.get_unlinked_labour_entries()
            
            if unlinked.empty:
                return {
                    'total_unlinked': 0,
                    'total_candidates': 0,
                    'avg_confidence': 0,
                    'by_confidence': {'High': 0, 'Medium': 0, 'Low': 0}
                }
            
            total_unlinked = len(unlinked)
            confidence_counts = {'High': 0, 'Medium': 0, 'Low': 0}
            total_scores = []
            total_candidates = 0
            
            # Analyze each unlinked entry
            for _, entry in unlinked.iterrows():
                candidates = self.find_candidate_job_cards(entry)
                total_candidates += len(candidates)
                
                if not candidates.empty:
                    # Find best match
                    best_score = 0
                    for _, candidate in candidates.iterrows():
                        score = self.calculate_match_score(entry, candidate)
                        if score > best_score:
                            best_score = score
                    
                    if best_score > 0:
                        confidence = self.classify_confidence(best_score)
                        confidence_counts[confidence] += 1
                        total_scores.append(best_score)
            
            avg_confidence = sum(total_scores) / len(total_scores) if total_scores else 0
            
            return {
                'total_unlinked': total_unlinked,
                'total_candidates': total_candidates,
                'avg_confidence': round(avg_confidence, 1),
                'by_confidence': confidence_counts
            }
        except Exception as e:
            logger.error(f'Error in get_matching_summary: {e}')
            return {
                'total_unlinked': 0,
                'total_candidates': 0,
                'avg_confidence': 0,
                'by_confidence': {'High': 0, 'Medium': 0, 'Low': 0}
            }


if __name__ == '__main__':
    # Test the service
    engine = LabourMatchingEngine()
    
    print("=== Labour Matching Engine Service Test ===\n")
    
    # Test unlinked labour entries
    print("1. Unlinked Labour Entries:")
    unlinked = engine.get_unlinked_labour_entries()
    print(f"   Found {len(unlinked)} unlinked labour entries")
    
    # Test matching for first few entries
    if not unlinked.empty:
        print("\n2. Sample Matching Results:")
        for idx, entry in unlinked.head(3).iterrows():
            print(f"\n   Entry #{entry.get('entry_id', 'N/A')}: {entry.get('operation_description', 'N/A')}")
            candidates = engine.find_candidate_job_cards(entry)
            print(f"   Found {len(candidates)} candidate job cards")
            
            if not candidates.empty:
                for _, candidate in candidates.head(2).iterrows():
                    score = engine.calculate_match_score(entry, candidate)
                    confidence = engine.classify_confidence(score)
                    explanation = engine.get_match_explanation(entry, candidate, score)
                    print(f"      Job Card #{candidate['id']}: {confidence} confidence")
                    print(f"      {explanation}")
    
    # Test summary
    print("\n3. Matching Summary:")
    summary = engine.get_matching_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
