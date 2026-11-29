"""
Tests for parts reconciliation database persistence.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
from unittest.mock import Mock, patch, MagicMock
from backend.services.matching_engine import MatchingEngine


class TestPartsPersistence:
    """Test suite for parts issue database persistence."""
    
    @pytest.fixture
    def matching_engine(self):
        """Fixture to provide a MatchingEngine instance."""
        return MatchingEngine()
    
    @patch('backend.services.matching_engine.get_session')
    def test_accept_updates_database(self, mock_get_session, matching_engine):
        """Test that accepting a match updates the database."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card exists check
        job_card_result = Mock()
        job_card_result.fetchone.return_value = (1,)
        
        # Mock parts issue check
        parts_issue_result = Mock()
        parts_issue_result.fetchone.return_value = (123, None)
        
        # Mock UPDATE result
        update_result = Mock()
        update_result.rowcount = 1
        
        # Setup execute to return different mocks for each call
        mock_session.execute.side_effect = [
            job_card_result,  # First call: check job card exists
            parts_issue_result,  # Second call: check parts issue
            update_result  # Third call: UPDATE
        ]
        
        # Execute
        success, message = matching_engine.update_parts_issue_link(123, 1)
        
        # Assert
        assert success is True
        assert "linked" in message.lower()
        mock_session.commit.assert_called_once()
        
        # Verify the UPDATE statement includes the critical WHERE clause
        assert mock_session.execute.call_count == 3
        update_call = mock_session.execute.call_args_list[2]
        sql_text = str(update_call[0][0]).lower()
        assert "update parts_issues" in sql_text
        assert "set repair_order_id" in sql_text
        assert "where" in sql_text
        assert "issue_id" in sql_text
        assert "repair_order_id is null" in sql_text or "repair_order_id = null" in sql_text
    
    @patch('backend.services.matching_engine.get_session')
    def test_reject_does_not_update_database(self, mock_get_session, matching_engine):
        """Test that rejecting a match does NOT update the database."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Execute reject decision
        success, message = matching_engine.save_match_decision(123, 1, 'reject', 'test_user')
        
        # Assert - session should not be used for reject
        assert success is True
        assert "rejected" in message.lower()
    
    @patch('backend.services.matching_engine.get_session')
    def test_duplicate_assignment_prevented(self, mock_get_session, matching_engine):
        """Test that duplicate assignment is prevented."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card exists
        # Mock parts issue already linked
        mock_session.execute.return_value.fetchone.side_effect = [
            (1,),  # Job card exists
            (123, 5)  # Parts issue exists but already linked to job card 5
        ]
        
        # Execute
        success, message = matching_engine.update_parts_issue_link(123, 1)
        
        # Assert
        assert success is False
        assert "already linked" in message.lower()
        mock_session.rollback.assert_not_called()  # No rollback needed, just validation
    
    @patch('backend.services.matching_engine.get_session')
    def test_accept_nonexistent_job_card(self, mock_get_session, matching_engine):
        """Test that validation fails for invalid job_card_id."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card does NOT exist
        mock_session.execute.return_value.fetchone.return_value = None
        
        # Execute
        success, message = matching_engine.update_parts_issue_link(123, 999)
        
        # Assert
        assert success is False
        assert "does not exist" in message.lower()
    
    @patch('backend.services.matching_engine.get_session')
    def test_transaction_rollback_on_error(self, mock_get_session, matching_engine):
        """Test that transaction rolls back on database error."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card exists and parts issue exists
        mock_session.execute.return_value.fetchone.side_effect = [
            (1,),  # Job card exists
            (123, None)  # Parts issue exists and is unlinked
        ]
        
        # Simulate database error on UPDATE
        mock_session.execute.side_effect = [
            Mock(fetchone=lambda: (1,)),
            Mock(fetchone=lambda: (123, None)),
            Exception("Database error")
        ]
        
        # Execute
        success, message = matching_engine.update_parts_issue_link(123, 1)
        
        # Assert
        assert success is False
        assert "error" in message.lower()
        mock_session.rollback.assert_called_once()
    
    @patch('backend.services.matching_engine.get_session')
    def test_accept_decision_calls_update(self, mock_get_session, matching_engine):
        """Test that accept decision calls update_parts_issue_link."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock successful update
        job_card_result = Mock()
        job_card_result.fetchone.return_value = (1,)
        
        parts_issue_result = Mock()
        parts_issue_result.fetchone.return_value = (123, None)
        
        update_result = Mock()
        update_result.rowcount = 1
        
        mock_session.execute.side_effect = [
            job_card_result,
            parts_issue_result,
            update_result
        ]
        
        # Execute
        success, message = matching_engine.save_match_decision(123, 1, 'accept', 'test_user')
        
        # Assert
        assert success is True
        mock_session.commit.assert_called()
    
    @patch('backend.services.matching_engine.get_session')
    def test_zero_rowcount_fails(self, mock_get_session, matching_engine):
        """Test that UPDATE with 0 rowcount returns failure."""
        # Setup mock session
        mock_session = Mock()
        mock_get_session.return_value = mock_session
        
        # Mock job card exists and parts issue exists
        job_card_result = Mock()
        job_card_result.fetchone.return_value = (1,)
        
        parts_issue_result = Mock()
        parts_issue_result.fetchone.return_value = (123, None)
        
        # Mock UPDATE with 0 rowcount (concurrent modification)
        update_result = Mock()
        update_result.rowcount = 0
        
        mock_session.execute.side_effect = [
            job_card_result,
            parts_issue_result,
            update_result
        ]
        
        # Execute
        success, message = matching_engine.update_parts_issue_link(123, 1)
        
        # Assert
        assert success is False
        assert "linked by another user" in message.lower() or "refresh" in message.lower()
        mock_session.rollback.assert_called_once()


class TestPartsIntegration:
    """Integration tests with real SQLite database."""
    
    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create a temporary SQLite database for testing."""
        import sqlite3
        from sqlalchemy import create_engine
        from sqlalchemy.pool import StaticPool
        
        db_path = tmp_path / "test.db"
        
        # Create tables
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE repair_orders (
                id INTEGER PRIMARY KEY,
                vehicle_id INTEGER,
                mechanic_id INTEGER,
                opened_on TEXT,
                work_type TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE parts_issues (
                issue_id INTEGER PRIMARY KEY,
                repair_order_id INTEGER,
                part_description TEXT,
                issue_date TEXT
            )
        """)
        
        # Insert test data
        cursor.execute("INSERT INTO repair_orders (id, vehicle_id, mechanic_id, opened_on, work_type) VALUES (1, 10, 5, '2024-01-01', 'brakes')")
        cursor.execute("INSERT INTO parts_issues (issue_id, repair_order_id, part_description, issue_date) VALUES (100, NULL, 'brake pads', '2024-01-01')")
        
        conn.commit()
        conn.close()
        
        # Create engine for SQLAlchemy
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        
        return engine, db_path
    
    def test_accept_persists_to_real_database(self, temp_db):
        """Test that accept actually updates the SQLite database."""
        engine, db_path = temp_db
        
        # Patch get_session to use our temp database
        from sqlalchemy.orm import sessionmaker
        Session = sessionmaker(bind=engine)
        
        with patch('backend.services.matching_engine.get_session') as mock_get_session:
            mock_get_session.return_value = Session()
            
            matching_engine = MatchingEngine()
            success, message = matching_engine.update_parts_issue_link(100, 1)
            
            assert success is True
            
            # Verify database was actually updated
            import sqlite3
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT repair_order_id FROM parts_issues WHERE issue_id = 100")
            result = cursor.fetchone()
            conn.close()
            
            assert result is not None
            assert result[0] == 1
    
    def test_concurrent_modification_prevented(self, temp_db):
        """Test that concurrent modification is detected and prevented."""
        engine, db_path = temp_db
        
        from sqlalchemy.orm import sessionmaker
        Session = sessionmaker(bind=engine)
        
        # First, manually link the parts issue to simulate another user's action
        import sqlite3
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("UPDATE parts_issues SET repair_order_id = 2 WHERE issue_id = 100")
        conn.commit()
        conn.close()
        
        # Now try to link it again - should fail due to WHERE repair_order_id IS NULL
        with patch('backend.services.matching_engine.get_session') as mock_get_session:
            mock_get_session.return_value = Session()
            
            matching_engine = MatchingEngine()
            # This should fail validation since repair_order_id is no longer NULL
            success, message = matching_engine.update_parts_issue_link(100, 1)
            
            # Note: The validation check will catch that it's already linked
            assert success is False
            assert "already linked" in message.lower() or "failed" in message.lower()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
