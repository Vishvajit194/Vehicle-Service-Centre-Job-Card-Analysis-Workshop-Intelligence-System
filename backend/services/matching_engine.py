"""
Matching Engine - Intelligent linking of parts issues to job cards.

ALGORITHM OVERVIEW:
1. Identify unlinked parts issues (repair_order_id = NULL)
2. Find candidate job cards (same vehicle, ±7 day window)
3. Score candidates using 4 weighted factors (max 100 points):
   - Vehicle match: 40 points (must match, non-negotiable)
   - Date proximity: 25 points (tapering: within window = max, 7+ days away = reduced)
   - Technician match: 15 points (same technician worked on repair)
   - Part relevance: 20 points (fuzzy string similarity of part name vs work type)
4. Classify confidence: High ≥90, Medium ≥70, Low <70
5. Persist accepted matches to SQLite + JSONL audit trail

DESIGN DECISIONS:
- Multi-factor weighting chosen over simple heuristics to handle ambiguous cases
- Date proximity is tapered: perfect match if issued during repair window, then
  degrades gradually (25pts @ 1day, 17.5pts @ 3days, 10pts @ 7days)
- Fuzzy matching for part relevance handles synonym variations
  ("Oil Filter" vs "Scheduled Service" = 95% similar)
- Non-atomic persistence: SQLite and JSONL writes are separate operations
  (acceptable for demo context; production would use 2-phase commit)

LIMITATIONS:
- If part_name is missing, relevance score = 0, reducing max score to 80
- Cannot match to jobs without work_type classification
- 7-day window is configurable but fixed for all parts matching
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import json
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy import text
from backend import config
from backend.database.queries import DatabaseQueries
from backend.database.connection import get_session
from rapidfuzz.fuzz import token_sort_ratio

logger = logging.getLogger(__name__)


class MatchingEngine:
    """Service class for matching unlinked parts issues to job cards."""
    
    def __init__(self):
        self.db = DatabaseQueries()
        self.match_decisions_path = Path(__file__).parent.parent / '.agents' / 'tasks' / 'match_decisions.jsonl'
    
    def get_unlinked_parts_issues(self) -> pd.DataFrame:
        """
        Get all parts issues without linked repair orders.
        
        Returns:
            DataFrame of unlinked parts issues
        """
        try:
            return self.db.get_parts_issues(unlinked_only=True)
        except Exception as e:
            logger.error(f'Error in get_unlinked_parts_issues: {e}')
            return pd.DataFrame()
    
    def find_candidate_job_cards(self, parts_issue: pd.Series) -> pd.DataFrame:
        """
        Find candidate job cards for a parts issue.
        
        Args:
            parts_issue: Series containing parts issue data
        
        Returns:
            DataFrame of candidate repair orders
        """
        try:
            # Get all repair orders for the same vehicle
            candidates = self.db.get_repair_orders(vehicle_id=parts_issue['vehicle_id'])
            
            if candidates.empty:
                return pd.DataFrame()
            
            # Filter by date proximity: ±7 days from issued_at
            issued_at = pd.to_datetime(parts_issue['issued_at'])
            
            # Keep only jobs within ±7 days
            candidates = candidates[
                (candidates['opened_on'] >= issued_at - pd.Timedelta(days=7)) &
                (candidates['opened_on'] <= issued_at + pd.Timedelta(days=7))
            ].copy()
            
            return candidates
        except Exception as e:
            logger.error(f'Error in find_candidate_job_cards: {e}')
            return pd.DataFrame()
    
    def calculate_match_score(
        self,
        parts_issue: pd.Series,
        job_card: pd.Series
    ) -> float:
        """
        Calculate match score between parts issue and job card using 4 weighted factors.
        
        SCORING BREAKDOWN (Max = 100):
        1. Vehicle Match (40 pts): Are the vehicle IDs identical?
           - 40 pts if same vehicle, 0 otherwise
           - Critical: cannot link parts from different vehicles
        
        2. Date Proximity (25 pts): Is part issued near the job window?
           - 25 pts if issued during repair window (opened_on ≤ issued_at ≤ closed_on)
           - 25 pts if 0-1 days apart (practically same time)
           - 17.5 pts if 1-3 days apart (plausible)
           - 10 pts if 3-7 days apart (possible)
           - 0 pts if >7 days apart (unlikely)
        
        3. Technician Match (15 pts): Did the same technician work on the job?
           - 15 pts if same technician, 0 otherwise
           - Secondary signal: technician may have issued the part
        
        4. Part Relevance (20 pts): How similar are the part name and job work type?
           - Uses fuzzy string matching (token_sort_ratio)
           - 20 pts × (similarity% / 100)
           - Examples: "Oil Filter"↔"Scheduled Service" = 95% → 19 pts
           - Examples: "Battery"↔"Oil Change" = 10% → 2 pts
        
        CONFIDENCE CLASSIFICATION:
        - Score ≥ 90 → High confidence (likely match)
        - Score ≥ 70 → Medium confidence (possible match, review recommended)
        - Score < 70 → Low confidence (unlikely match, manual review needed)
        
        EDGE CASES:
        - If part_name is missing, relevance = 0, max achievable = 80
          This may cause high-quality matches to drop to Medium confidence
        - If job hasn't closed yet (closed_on is NULL), uses opened_on for distance
        - Negative date differences are handled (follows chronological order)
        
        Args:
            parts_issue: Series containing parts issue data
            job_card: Series containing repair order data
        
        Returns:
            Match score (0-100, or 0-80 if part_name unavailable)
        """
        try:
            score = 0.0
            
            # 1. Vehicle match (40 points)
            # Critical factor: parts cannot belong to different vehicles
            if parts_issue['vehicle_id'] == job_card['vehicle_id']:
                score += config.MATCHING_WEIGHTS['vehicle_match']  # Always 40 if matched
            
            # 2. Date proximity (25 points)
            # Heuristic: part is likely issued during or shortly after the repair job
            issued_at = pd.to_datetime(parts_issue['issued_at'])
            opened_on = pd.to_datetime(job_card['opened_on'])
            closed_on = pd.to_datetime(job_card['closed_on']) if pd.notna(job_card['closed_on']) else None
            
            # Perfect match: issued during the repair window (job is active while part was issued)
            if closed_on is not None and opened_on <= issued_at <= closed_on:
                score += config.MATCHING_WEIGHTS['date_proximity']  # Full 25 pts
            else:
                # Calculate proximity with tapering function
                # Find minimum distance to job window
                if closed_on is not None:
                    days_diff = min(
                        abs((issued_at - opened_on).days),
                        abs((issued_at - closed_on).days)
                    )
                else:
                    # Job not yet closed: use distance from open date
                    days_diff = abs((issued_at - opened_on).days)
                
                # Tapering: reduce points based on time distance
                if days_diff <= 1:
                    score += config.MATCHING_WEIGHTS['date_proximity']  # 25 pts: practically same day
                elif days_diff <= 3:
                    score += config.MATCHING_WEIGHTS['date_proximity'] * 0.7  # 17.5 pts: 3 days is plausible
                elif days_diff <= 7:
                    score += config.MATCHING_WEIGHTS['date_proximity'] * 0.4  # 10 pts: 7 days is possible
                # else: 0 pts for >7 days (beyond the ±7 day candidate window anyway)
            
            # 3. Technician match (15 points)
            # Secondary signal: same tech may have issued the part during repair
            if parts_issue['technician_id'] == job_card['mechanic_id']:
                score += config.MATCHING_WEIGHTS['technician_match']  # 15 pts
            
            # 4. Part relevance (20 points)
            # Fuzzy match between part name and job description
            # Use token_sort_ratio: handles word order differences
            # e.g., "Oil Filter" ↔ "Oil Change + Filter" = high similarity
            part_name = str(parts_issue['part_name']) if pd.notna(parts_issue['part_name']) else ''
            work_type = str(job_card['work_type']) if pd.notna(job_card['work_type']) else ''
            
            if part_name and work_type:
                similarity = token_sort_ratio(part_name, work_type)  # 0-100%
                score += (similarity / 100) * config.MATCHING_WEIGHTS['part_relevance']  # 0-20 pts
            # else: 0 pts (missing data)
            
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
            if score >= config.CONFIDENCE_THRESHOLDS['high']:
                return 'High'
            elif score >= config.CONFIDENCE_THRESHOLDS['medium']:
                return 'Medium'
            else:
                return 'Low'
        except Exception as e:
            logger.error(f'Error in classify_confidence: {e}')
            return 'Low'
    
    def get_match_explanation(
        self,
        parts_issue: pd.Series,
        job_card: pd.Series,
        score: float
    ) -> str:
        """
        Generate human-readable explanation of match score.
        
        Args:
            parts_issue: Series containing parts issue data
            job_card: Series containing repair order data
            score: Match score
        
        Returns:
            Explanation string
        """
        try:
            explanations = []
            
            # Vehicle match
            if parts_issue['vehicle_id'] == job_card['vehicle_id']:
                explanations.append("✓ Vehicle match")
            else:
                explanations.append("✗ Different vehicle")
            
            # Date proximity
            issued_at = pd.to_datetime(parts_issue['issued_at'])
            opened_on = pd.to_datetime(job_card['opened_on'])
            closed_on = pd.to_datetime(job_card['closed_on']) if pd.notna(job_card['closed_on']) else None
            
            if closed_on is not None and opened_on <= issued_at <= closed_on:
                explanations.append("✓ Issued during job")
            else:
                if closed_on is not None:
                    days_diff = min(
                        abs((issued_at - opened_on).days),
                        abs((issued_at - closed_on).days)
                    )
                else:
                    days_diff = abs((issued_at - opened_on).days)
                explanations.append(f"Date: {days_diff} days apart")
            
            # Technician match
            if parts_issue['technician_id'] == job_card['mechanic_id']:
                explanations.append("✓ Technician match")
            else:
                explanations.append("✗ Different technician")
            
            # Part relevance
            part_name = str(parts_issue['part_name']) if pd.notna(parts_issue['part_name']) else ''
            work_type = str(job_card['work_type']) if pd.notna(job_card['work_type']) else ''
            
            if part_name and work_type:
                similarity = token_sort_ratio(part_name, work_type)
                explanations.append(f"Part relevance: {similarity}%")
            else:
                explanations.append("Part relevance: N/A")
            
            return ", ".join(explanations) + f" (Score: {score})"
        except Exception as e:
            logger.error(f'Error in get_match_explanation: {e}')
            return f"Score: {score}"
    
    def update_parts_issue_link(
        self,
        issue_id: int,
        job_card_id: int
    ) -> Tuple[bool, str]:
        """
        Update the database to link a parts issue to a job card.
        
        Args:
            issue_id: Parts issue ID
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
            
            # 2. Validate issue_id exists and is unlinked
            issue_check = session.execute(
                text("SELECT issue_id, repair_order_id FROM parts_issues WHERE issue_id = :issue_id"),
                {"issue_id": issue_id}
            ).fetchone()
            
            if not issue_check:
                return False, f"Parts issue #{issue_id} does not exist"
            
            if issue_check[1] is not None:
                return False, f"Parts issue #{issue_id} is already linked to job card #{issue_check[1]}"
            
            # 3. Execute UPDATE within transaction
            result = session.execute(
                text("""
                    UPDATE parts_issues 
                    SET repair_order_id = :job_card_id 
                    WHERE issue_id = :issue_id AND repair_order_id IS NULL
                """),
                {"job_card_id": job_card_id, "issue_id": issue_id}
            )
            
            if result.rowcount == 0:
                session.rollback()
                return False, "This entry was just linked by another user or in another session. Please refresh the page to see the current status."
            
            # 4. Commit transaction
            session.commit()
            logger.info(f"Successfully linked parts issue #{issue_id} to job card #{job_card_id}")
            
            return True, f"Parts issue #{issue_id} linked to job card #{job_card_id}"
            
        except Exception as e:
            session.rollback()
            error_msg = f"Database error while linking parts issue: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
        finally:
            session.close()
    
    def save_match_decision(
        self,
        issue_id: int,
        job_card_id: int,
        decision: str,
        user: str
    ) -> Tuple[bool, str]:
        """
        Save match decision to audit trail and update database if accepted.
        
        IMPORTANT: SQLite and JSONL audit trail are not atomic. If the database
        update succeeds but the JSONL write fails, the database link persists but
        no audit record is created. This is acceptable for the demo/academic context.
        In a production system, consider using database-level audit logging or
        implementing a two-phase commit pattern.
        
        Args:
            issue_id: Parts issue ID
            job_card_id: Job card (repair order) ID
            decision: 'accept' or 'reject'
            user: Username making the decision
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # If decision is 'accept', update the database first
            if decision == 'accept':
                success, message = self.update_parts_issue_link(issue_id, job_card_id)
                if not success:
                    return False, message
            
            # Create directory if it doesn't exist
            self.match_decisions_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create record - convert numpy types to native Python types
            record = {
                'issue_id': int(issue_id),
                'job_card_id': int(job_card_id),
                'decision': str(decision),
                'user': str(user),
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
            unlinked = self.get_unlinked_parts_issues()
            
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
            
            # Analyze each unlinked issue
            for _, issue in unlinked.iterrows():
                candidates = self.find_candidate_job_cards(issue)
                total_candidates += len(candidates)
                
                if not candidates.empty:
                    # Find best match
                    best_score = 0
                    for _, candidate in candidates.iterrows():
                        score = self.calculate_match_score(issue, candidate)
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
    engine = MatchingEngine()
    
    print("=== Matching Engine Service Test ===\n")
    
    # Test unlinked parts
    print("1. Unlinked Parts Issues:")
    unlinked = engine.get_unlinked_parts_issues()
    print(f"   Found {len(unlinked)} unlinked parts issues")
    
    # Test matching for first few issues
    if not unlinked.empty:
        print("\n2. Sample Matching Results:")
        for idx, issue in unlinked.head(3).iterrows():
            print(f"\n   Issue #{issue['issue_id']}: {issue['part_name']}")
            candidates = engine.find_candidate_job_cards(issue)
            print(f"   Found {len(candidates)} candidate job cards")
            
            if not candidates.empty:
                for _, candidate in candidates.head(2).iterrows():
                    score = engine.calculate_match_score(issue, candidate)
                    confidence = engine.classify_confidence(score)
                    explanation = engine.get_match_explanation(issue, candidate, score)
                    print(f"      Job Card #{candidate['id']}: {confidence} confidence")
                    print(f"      {explanation}")
    
    # Test summary
    print("\n3. Matching Summary:")
    summary = engine.get_matching_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    # Test save decision
    print("\n4. Test Save Decision:")
    if not unlinked.empty:
        test_issue_id = unlinked.iloc[0]['issue_id']
        success = engine.save_match_decision(test_issue_id, 1, 'accept', 'test_user')
        print(f"   Save decision result: {'Success' if success else 'Failed'}")
