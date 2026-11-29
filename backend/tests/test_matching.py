"""
Unit tests for services/matching_engine.py
Tests MatchingEngine business logic with mocked database.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from backend.services.matching_engine import MatchingEngine
from backend import config


def test_should_score_full_match(sample_parts_issue, sample_job_card):
    """Test full match awards appropriate points."""
    engine = MatchingEngine()
    
    # Ensure all factors match
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['technician_id'] = 5
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-01-05')
    sample_parts_issue['part_name'] = 'Brake Pad'
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['mechanic_id'] = 5
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    sample_job_card['work_type'] = 'Brakes'
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should have high score with all factors matching
    assert score >= 90


def test_should_score_vehicle_only(sample_parts_issue, sample_job_card):
    """Test that only vehicle match awards 40 points."""
    engine = MatchingEngine()
    
    # Only vehicle matches
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['technician_id'] = 99
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-02-01')
    sample_parts_issue['part_name'] = 'Unrelated Part'
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['mechanic_id'] = 5
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    sample_job_card['work_type'] = 'Different Work'
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should have vehicle match weight (40) but very little else
    assert score >= 40
    assert score < 50


def test_should_score_vehicle_plus_technician(sample_parts_issue, sample_job_card):
    """Test vehicle + technician match awards 55 points."""
    engine = MatchingEngine()
    
    # Vehicle and technician match, nothing else
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['technician_id'] = 5
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-02-01')
    sample_parts_issue['part_name'] = 'Unrelated Part'
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['mechanic_id'] = 5
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    sample_job_card['work_type'] = 'Different Work'
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should have vehicle (40) + technician (15) = 55 base points
    # Upper bound < 65 allows for minimal part_relevance contribution from fuzzy matching
    # (config.MATCHING_WEIGHTS allocates 20 points to part_relevance, but test data uses
    # dissimilar terms to keep fuzzy contribution under 10 points)
    assert score >= 55
    assert score < 65


def test_should_classify_high_confidence():
    """Test high confidence classification."""
    engine = MatchingEngine()
    result = engine.classify_confidence(92)
    assert result == 'High'


def test_should_classify_medium_confidence():
    """Test medium confidence classification."""
    engine = MatchingEngine()
    result = engine.classify_confidence(75)
    assert result == 'Medium'


def test_should_classify_low_confidence():
    """Test low confidence classification."""
    engine = MatchingEngine()
    result = engine.classify_confidence(50)
    assert result == 'Low'


def test_should_classify_at_high_boundary():
    """Test classification at high threshold boundary."""
    engine = MatchingEngine()
    result = engine.classify_confidence(90)
    assert result == 'High'


def test_should_classify_at_medium_boundary():
    """Test classification at medium threshold boundary."""
    engine = MatchingEngine()
    result = engine.classify_confidence(70)
    assert result == 'Medium'


def test_should_classify_just_below_medium():
    """Test classification just below medium threshold."""
    engine = MatchingEngine()
    result = engine.classify_confidence(69)
    assert result == 'Low'


def test_should_score_date_proximity_same_day(sample_parts_issue, sample_job_card):
    """Test date proximity scoring when issued within job window."""
    engine = MatchingEngine()
    
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-01-05')
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should include full date proximity weight (25) + vehicle (40)
    assert score >= 65


def test_should_score_date_proximity_2_days(sample_parts_issue, sample_job_card):
    """Test date proximity with 2 days difference."""
    engine = MatchingEngine()
    
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-01-12')
    sample_parts_issue['part_name'] = 'Brake Pad'
    sample_parts_issue['technician_id'] = 5
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['mechanic_id'] = 5
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    sample_job_card['work_type'] = 'Brakes'
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should have vehicle (40) + tapered date (25*0.7=17.5) + technician (15) + part relevance
    # Total around 85-90
    assert score >= 80
    assert score <= 95


def test_should_score_date_proximity_5_days(sample_parts_issue, sample_job_card):
    """Test date proximity with 5 days difference."""
    engine = MatchingEngine()
    
    sample_parts_issue['vehicle_id'] = 1
    sample_parts_issue['issued_at'] = pd.Timestamp('2024-01-16')
    sample_parts_issue['part_name'] = 'Brake Pad'
    sample_parts_issue['technician_id'] = 5
    
    sample_job_card['vehicle_id'] = 1
    sample_job_card['mechanic_id'] = 5
    sample_job_card['opened_on'] = pd.Timestamp('2024-01-01')
    sample_job_card['closed_on'] = pd.Timestamp('2024-01-10')
    sample_job_card['work_type'] = 'Brakes'
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Should have vehicle (40) + tapered date (25*0.4=10) + technician (15) + part relevance
    # Total around 75-85
    assert score >= 70
    assert score <= 90


def test_should_generate_match_explanation_contains_score(sample_parts_issue, sample_job_card):
    """Test match explanation includes score."""
    engine = MatchingEngine()
    
    score = 85.0
    explanation = engine.get_match_explanation(sample_parts_issue, sample_job_card, score)
    
    assert 'Score: 85' in explanation


def test_should_return_zero_score_for_different_vehicles(sample_parts_issue, sample_job_card):
    """Test that different vehicles return low score."""
    engine = MatchingEngine()
    
    sample_parts_issue['vehicle_id'] = 1
    sample_job_card['vehicle_id'] = 999
    
    score = engine.calculate_match_score(sample_parts_issue, sample_job_card)
    
    # Score should be very low without vehicle match (no vehicle points, 0)
    # But may have some points from date/technician/part relevance
    assert score < 60


def test_should_save_match_decision_creates_file(tmp_path, sample_parts_issue, sample_job_card):
    """Test that match decision is saved to file."""
    engine = MatchingEngine()
    
    # Override path to use temp directory
    test_path = tmp_path / 'match_decisions.jsonl'
    engine.match_decisions_path = test_path
    
    # Mock the entire update_parts_issue_link method to return success
    with patch.object(engine, 'update_parts_issue_link', return_value=(True, 'Parts issue linked to job card')):
        success, message = engine.save_match_decision(
            issue_id=1,
            job_card_id=10,
            decision='accept',
            user='test_user'
        )
        
        assert success is True
        assert 'accepted' in message.lower() or 'linked' in message.lower()
        assert test_path.exists()
        
        # Verify file content
        content = test_path.read_text()
        assert '"issue_id": 1' in content
        assert '"job_card_id": 10' in content
        assert '"decision": "accept"' in content
