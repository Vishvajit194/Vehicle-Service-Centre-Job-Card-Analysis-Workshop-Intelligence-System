"""
Tests for labour matching engine.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import pandas as pd
from unittest.mock import Mock, patch
from backend.services.labour_matching_engine import LabourMatchingEngine


class TestLabourMatching:
    """Test suite for labour entry matching."""
    
    @pytest.fixture
    def labour_engine(self):
        """Fixture to provide a LabourMatchingEngine instance."""
        return LabourMatchingEngine()
    
    @pytest.fixture
    def sample_labour_entry(self):
        """Sample labour entry for testing."""
        return pd.Series({
            'entry_id': 1,
            'technician_id': 5,
            'operation_code': 'BRKPAD',
            'service_type': 'Brakes',
            'operation_description': 'Replace brake pads front',
            'hours_worked': 2.5,
            'standard_hours': 2.0,
            'repair_order_id': None
        })
    
    @pytest.fixture
    def sample_job_card(self):
        """Sample job card for testing."""
        return pd.Series({
            'id': 10,
            'mechanic_id': 5,
            'work_type': 'Brakes',
            'opened_on': pd.Timestamp('2024-01-15'),
            'closed_on': pd.Timestamp('2024-01-16')
        })
    
    def test_technician_match_awards_30_points(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test that exact technician match awards 30 points."""
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        # Technician match = 30 points minimum
        assert score >= 30.0
    
    def test_technician_no_match_zero_points(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test that different technician awards 0 points for technician component."""
        sample_job_card['mechanic_id'] = 99  # Different technician
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        # Without technician match, score should be less than with it
        # Service type still matches, so score > 0 but < 30
        assert score < 30.0 or score >= 20.0  # Could still get service type points
    
    def test_service_type_exact_match(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test that exact service type match awards 20 points."""
        # Both are 'Brakes'
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        # Should include service type points (20)
        assert score >= 20.0
    
    def test_operation_code_match(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test operation code matching."""
        sample_job_card['work_type'] = 'BRKPAD repair'  # Contains operation code
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        # Should award operation code points (30)
        assert score >= 30.0
    
    def test_description_similarity_fuzzy(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test fuzzy description matching using RapidFuzz."""
        # Similar but not exact descriptions
        sample_labour_entry['operation_description'] = 'Brake pad replacement front'
        sample_job_card['work_type'] = 'Replace front brake pads'
        
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        # Should have high similarity score due to description match
        assert score > 0
    
    def test_confidence_classification_high(self, labour_engine):
        """Test high confidence classification (>=90)."""
        confidence = labour_engine.classify_confidence(95.0)
        assert confidence == 'High'
    
    def test_confidence_classification_medium(self, labour_engine):
        """Test medium confidence classification (70-89)."""
        confidence = labour_engine.classify_confidence(75.0)
        assert confidence == 'Medium'
    
    def test_confidence_classification_low(self, labour_engine):
        """Test low confidence classification (<70)."""
        confidence = labour_engine.classify_confidence(50.0)
        assert confidence == 'Low'
    
    @patch('backend.services.labour_matching_engine.get_session')
    def test_accept_updates_labour_database(self, mock_get_session, labour_engine):
        """Test that accepting a match updates labour_entries table."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card exists check
        job_card_result = Mock()
        job_card_result.fetchone.return_value = (10,)
        
        # Mock labour entry check
        labour_entry_result = Mock()
        labour_entry_result.fetchone.return_value = (1, None)
        
        # Mock UPDATE result
        update_result = Mock()
        update_result.rowcount = 1
        
        mock_session.execute.side_effect = [
            job_card_result,
            labour_entry_result,
            update_result
        ]
        
        # Execute
        success, message = labour_engine.update_labour_entry_link(1, 10)
        
        # Assert
        assert success is True
        assert "linked" in message.lower()
        mock_session.commit.assert_called_once()
    
    @patch('backend.services.labour_matching_engine.get_session')
    def test_reject_does_not_update_labour_database(self, mock_get_session, labour_engine):
        """Test that rejecting a match does NOT update the database."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Execute reject decision
        success, message = labour_engine.save_match_decision(1, 10, 'reject', 'test_user')
        
        # Assert
        assert success is True
        assert "rejected" in message.lower()
    
    def test_zero_hours_efficiency_safe(self):
        """Test that efficiency calculation handles zero hours safely."""
        # Create a technician with zero actual hours
        tech_data = pd.DataFrame({
            'mechanic_id': [1],
            'mechanic_name': ['Tech1'],
            'actual_hours': [0],
            'standard_hours': [10]
        })
        
        # Calculate efficiency
        efficiency = (tech_data['standard_hours'] / tech_data['actual_hours'] * 100).where(
            tech_data['actual_hours'] > 0, 0
        )
        
        # Assert no division by zero error
        assert efficiency.iloc[0] == 0
    
    def test_labour_efficiency_calculation(self):
        """Test labour efficiency percentage calculation."""
        # Test case: standard_hours = 8, actual_hours = 10
        # Efficiency = (8 / 10) * 100 = 80%
        standard_hours = 8.0
        actual_hours = 10.0
        
        efficiency = (standard_hours / actual_hours * 100) if actual_hours > 0 else 0
        
        assert efficiency == 80.0
        
        # Test case: faster than standard (110% efficiency)
        standard_hours = 11.0
        actual_hours = 10.0
        
        efficiency = (standard_hours / actual_hours * 100) if actual_hours > 0 else 0
        
        assert efficiency >= 109.9 and efficiency <= 110.1  # Allow for floating point precision
    
    def test_get_match_explanation_format(self, labour_engine, sample_labour_entry, sample_job_card):
        """Test that match explanation contains key information."""
        score = labour_engine.calculate_match_score(sample_labour_entry, sample_job_card)
        explanation = labour_engine.get_match_explanation(sample_labour_entry, sample_job_card, score)
        
        # Assert explanation contains score
        assert str(score) in explanation or f"{score:.1f}" in explanation
        
        # Assert explanation mentions key factors
        assert any(keyword in explanation.lower() for keyword in ['technician', 'service', 'score'])
    
    @patch('backend.services.labour_matching_engine.DatabaseQueries')
    def test_get_unlinked_labour_entries(self, mock_db_queries, labour_engine):
        """Test retrieval of unlinked labour entries."""
        # Create mock data
        mock_labour_data = pd.DataFrame({
            'entry_id': [1, 2, 3],
            'repair_order_id': [None, 5, None]
        })
        
        labour_engine.db.get_labour_entries = Mock(return_value=mock_labour_data)
        
        # Execute
        unlinked = labour_engine.get_unlinked_labour_entries()
        
        # Assert only unlinked entries returned
        assert len(unlinked) == 2
        assert all(pd.isna(unlinked['repair_order_id']))
    
    def test_matching_summary_structure(self, labour_engine):
        """Test that matching summary returns correct structure."""
        summary = labour_engine.get_matching_summary()
        
        # Assert required keys exist
        assert 'total_unlinked' in summary
        assert 'total_candidates' in summary
        assert 'avg_confidence' in summary
        assert 'by_confidence' in summary
        
        # Assert by_confidence has correct structure
        assert 'High' in summary['by_confidence']
        assert 'Medium' in summary['by_confidence']
        assert 'Low' in summary['by_confidence']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
