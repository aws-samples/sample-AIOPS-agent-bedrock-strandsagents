"""
Unit tests for IssueStateService

Tests the state management functionality of the IssueStateService class.

Requirements: 4.1, 4.2, 4.6
"""

import pytest
import os
import json
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

from src.services.issue_state_service import IssueStateService
from src.models.dashboard_models import IssueStatus, IssueState, StateChange


class TestIssueStateServiceBasic:
    """Test suite for basic IssueStateService functionality"""
    
    def setup_method(self):
        """Set up test fixtures with a temporary storage file"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = os.path.join(self.temp_dir, "test_states.json")
        self.service = IssueStateService(storage_path=self.storage_path)
    
    def teardown_method(self):
        """Clean up temporary files"""
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    # ==================== Get State Tests ====================
    
    def test_get_state_nonexistent(self):
        """Test getting state for a non-existent issue returns None"""
        result = self.service.get_state("nonexistent-issue")
        assert result is None
    
    def test_get_state_after_update(self):
        """Test getting state after an update returns the correct state"""
        self.service.update_state("issue-1", "new", "user1")
        
        state = self.service.get_state("issue-1")
        
        assert state is not None
        assert state.issue_id == "issue-1"
        assert state.status == IssueStatus.NEW
        assert state.updated_by == "user1"
    
    # ==================== Update State Tests (Requirement 4.1) ====================
    
    def test_update_state_new(self):
        """Test updating state to 'new'
        
        Validates: Requirements 4.1
        """
        state = self.service.update_state("issue-1", "new", "operator1")
        
        assert state.status == IssueStatus.NEW
        assert state.issue_id == "issue-1"
        assert state.updated_by == "operator1"
    
    def test_update_state_acknowledged(self):
        """Test updating state to 'acknowledged'
        
        Validates: Requirements 4.1
        """
        state = self.service.update_state("issue-1", "acknowledged", "operator1")
        
        assert state.status == IssueStatus.ACKNOWLEDGED
    
    def test_update_state_in_progress(self):
        """Test updating state to 'in_progress'
        
        Validates: Requirements 4.1
        """
        state = self.service.update_state("issue-1", "in_progress", "operator1")
        
        assert state.status == IssueStatus.IN_PROGRESS
    
    def test_update_state_resolved(self):
        """Test updating state to 'resolved'
        
        Validates: Requirements 4.1
        """
        state = self.service.update_state("issue-1", "resolved", "operator1")
        
        assert state.status == IssueStatus.RESOLVED
    
    def test_update_state_invalid_status(self):
        """Test that invalid status values are rejected
        
        Validates: Requirements 4.1
        """
        with pytest.raises(ValueError) as exc_info:
            self.service.update_state("issue-1", "invalid_status", "operator1")
        
        assert "Invalid status" in str(exc_info.value)
        assert "invalid_status" in str(exc_info.value)
    
    def test_update_state_empty_status(self):
        """Test that empty status is rejected
        
        Validates: Requirements 4.1
        """
        with pytest.raises(ValueError):
            self.service.update_state("issue-1", "", "operator1")
    
    def test_update_state_case_sensitive(self):
        """Test that status values are case-sensitive
        
        Validates: Requirements 4.1
        """
        # Uppercase should fail
        with pytest.raises(ValueError):
            self.service.update_state("issue-1", "NEW", "operator1")
        
        # Lowercase should work
        state = self.service.update_state("issue-1", "new", "operator1")
        assert state.status == IssueStatus.NEW
    
    def test_update_state_with_comment(self):
        """Test updating state with a comment"""
        state = self.service.update_state(
            "issue-1", "acknowledged", "operator1", 
            comment="Investigating the issue"
        )
        
        assert state.status == IssueStatus.ACKNOWLEDGED
        assert len(state.history) == 1
        assert state.history[0].comment == "Investigating the issue"
    
    # ==================== State History Tests (Requirements 4.2, 4.6) ====================
    
    def test_state_history_records_change(self):
        """Test that state changes are recorded in history
        
        Validates: Requirements 4.2
        """
        # Initial state
        self.service.update_state("issue-1", "new", "user1")
        
        # Update state
        self.service.update_state("issue-1", "acknowledged", "user2")
        
        history = self.service.get_state_history("issue-1")
        
        assert len(history) == 2
        # Second change should be from NEW to ACKNOWLEDGED
        assert history[1].from_status == IssueStatus.NEW
        assert history[1].to_status == IssueStatus.ACKNOWLEDGED
        assert history[1].changed_by == "user2"
    
    def test_state_history_records_timestamp(self):
        """Test that state changes record timestamps
        
        Validates: Requirements 4.2
        """
        before = datetime.now(timezone.utc)
        self.service.update_state("issue-1", "new", "user1")
        after = datetime.now(timezone.utc)
        
        history = self.service.get_state_history("issue-1")
        
        assert len(history) == 1
        assert before <= history[0].changed_at <= after
    
    def test_state_history_records_operator(self):
        """Test that state changes record the operator
        
        Validates: Requirements 4.2
        """
        self.service.update_state("issue-1", "new", "alice")
        self.service.update_state("issue-1", "in_progress", "bob")
        self.service.update_state("issue-1", "resolved", "charlie")
        
        history = self.service.get_state_history("issue-1")
        
        assert history[0].changed_by == "alice"
        assert history[1].changed_by == "bob"
        assert history[2].changed_by == "charlie"
    
    def test_get_state_history_complete(self):
        """Test that complete state history is returned
        
        Validates: Requirements 4.6
        """
        # Create a sequence of state changes
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-1", "acknowledged", "user2")
        self.service.update_state("issue-1", "in_progress", "user3")
        self.service.update_state("issue-1", "resolved", "user4")
        
        history = self.service.get_state_history("issue-1")
        
        # Should have 4 history entries
        assert len(history) == 4
        
        # Verify the sequence
        assert history[0].to_status == IssueStatus.NEW
        assert history[1].from_status == IssueStatus.NEW
        assert history[1].to_status == IssueStatus.ACKNOWLEDGED
        assert history[2].from_status == IssueStatus.ACKNOWLEDGED
        assert history[2].to_status == IssueStatus.IN_PROGRESS
        assert history[3].from_status == IssueStatus.IN_PROGRESS
        assert history[3].to_status == IssueStatus.RESOLVED
    
    def test_get_state_history_chronological_order(self):
        """Test that history is returned in chronological order
        
        Validates: Requirements 4.6
        """
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-1", "acknowledged", "user2")
        self.service.update_state("issue-1", "resolved", "user3")
        
        history = self.service.get_state_history("issue-1")
        
        # Verify chronological order
        for i in range(len(history) - 1):
            assert history[i].changed_at <= history[i + 1].changed_at
    
    def test_get_state_history_nonexistent_issue(self):
        """Test getting history for non-existent issue returns empty list
        
        Validates: Requirements 4.6
        """
        history = self.service.get_state_history("nonexistent")
        assert history == []
    
    # ==================== Multiple Issues Tests ====================
    
    def test_multiple_issues_independent(self):
        """Test that multiple issues have independent states"""
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "acknowledged", "user2")
        self.service.update_state("issue-3", "resolved", "user3")
        
        state1 = self.service.get_state("issue-1")
        state2 = self.service.get_state("issue-2")
        state3 = self.service.get_state("issue-3")
        
        assert state1.status == IssueStatus.NEW
        assert state2.status == IssueStatus.ACKNOWLEDGED
        assert state3.status == IssueStatus.RESOLVED
    
    def test_get_all_states(self):
        """Test getting all tracked states"""
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "acknowledged", "user2")
        
        all_states = self.service.get_all_states()
        
        assert len(all_states) == 2
        assert "issue-1" in all_states
        assert "issue-2" in all_states
    
    def test_delete_state(self):
        """Test deleting a state"""
        self.service.update_state("issue-1", "new", "user1")
        
        result = self.service.delete_state("issue-1")
        
        assert result is True
        assert self.service.get_state("issue-1") is None
    
    def test_delete_state_nonexistent(self):
        """Test deleting a non-existent state returns False"""
        result = self.service.delete_state("nonexistent")
        assert result is False


class TestIssueStateServiceExternalSync:
    """Test suite for external state synchronization"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = os.path.join(self.temp_dir, "test_states.json")
        self.service = IssueStateService(storage_path=self.storage_path)
    
    def teardown_method(self):
        """Clean up temporary files"""
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_sync_external_state_alarm_ok(self):
        """Test syncing CloudWatch alarm OK state"""
        # Create initial state
        self.service.update_state("alarm-1", "new", "system")
        
        # Sync external OK state
        result = self.service.sync_external_state("alarm-1", "OK", "cloudwatch")
        
        assert result is not None
        assert result.status == IssueStatus.RESOLVED
    
    def test_sync_external_state_alarm_alarm(self):
        """Test syncing CloudWatch alarm ALARM state"""
        result = self.service.sync_external_state("alarm-1", "ALARM", "cloudwatch")
        
        assert result is not None
        assert result.status == IssueStatus.NEW
    
    def test_sync_external_state_case_resolved(self):
        """Test syncing support case resolved state"""
        self.service.update_state("case-1", "in_progress", "user1")
        
        result = self.service.sync_external_state("case-1", "resolved", "support")
        
        assert result is not None
        assert result.status == IssueStatus.RESOLVED
    
    def test_sync_external_state_case_pending_customer(self):
        """Test syncing support case pending-customer-action state"""
        self.service.update_state("case-1", "new", "user1")
        
        result = self.service.sync_external_state(
            "case-1", "pending-customer-action", "support"
        )
        
        assert result is not None
        assert result.status == IssueStatus.ACKNOWLEDGED
    
    def test_sync_external_state_no_change_needed(self):
        """Test that sync returns None when no change is needed"""
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Sync same state
        result = self.service.sync_external_state("issue-1", "OK", "cloudwatch")
        
        # Should return None since state is already RESOLVED
        assert result is None
    
    def test_sync_external_state_records_source(self):
        """Test that sync records the external source in history"""
        result = self.service.sync_external_state("issue-1", "OK", "cloudwatch")
        
        history = self.service.get_state_history("issue-1")
        
        assert len(history) == 1
        assert "system:cloudwatch" in history[0].changed_by
        assert "OK" in history[0].comment
    
    def test_sync_external_state_unknown_status(self):
        """Test syncing with unknown external status defaults to NEW"""
        result = self.service.sync_external_state(
            "issue-1", "unknown_status", "external"
        )
        
        assert result is not None
        assert result.status == IssueStatus.NEW


class TestIssueStateServicePersistence:
    """Test suite for state persistence functionality
    
    Validates: Requirements 4.3
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = os.path.join(self.temp_dir, "test_states.json")
    
    def teardown_method(self):
        """Clean up temporary files"""
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        backup_path = f"{self.storage_path}.backup"
        if os.path.exists(backup_path):
            os.remove(backup_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_persist_creates_file(self):
        """Test that persistence creates the storage file"""
        service = IssueStateService(storage_path=self.storage_path)
        service.update_state("issue-1", "new", "user1")
        
        assert os.path.exists(self.storage_path)
    
    def test_persist_creates_directory(self):
        """Test that persistence creates the directory if needed"""
        nested_path = os.path.join(self.temp_dir, "nested", "dir", "states.json")
        service = IssueStateService(storage_path=nested_path)
        service.update_state("issue-1", "new", "user1")
        
        assert os.path.exists(nested_path)
        
        # Cleanup
        os.remove(nested_path)
        os.rmdir(os.path.dirname(nested_path))
        os.rmdir(os.path.dirname(os.path.dirname(nested_path)))
    
    def test_load_restores_state(self):
        """Test that loading restores persisted state
        
        Validates: Requirements 4.3
        """
        # Create and persist state
        service1 = IssueStateService(storage_path=self.storage_path)
        service1.update_state("issue-1", "acknowledged", "user1")
        service1.update_state("issue-1", "in_progress", "user2")
        
        # Create new service instance (should load from file)
        service2 = IssueStateService(storage_path=self.storage_path)
        
        state = service2.get_state("issue-1")
        
        assert state is not None
        assert state.status == IssueStatus.IN_PROGRESS
        assert state.updated_by == "user2"
    
    def test_load_restores_history(self):
        """Test that loading restores state history
        
        Validates: Requirements 4.3
        """
        # Create state with history
        service1 = IssueStateService(storage_path=self.storage_path)
        service1.update_state("issue-1", "new", "user1")
        service1.update_state("issue-1", "acknowledged", "user2")
        service1.update_state("issue-1", "resolved", "user3")
        
        # Load in new instance
        service2 = IssueStateService(storage_path=self.storage_path)
        
        history = service2.get_state_history("issue-1")
        
        assert len(history) == 3
        assert history[0].to_status == IssueStatus.NEW
        assert history[1].to_status == IssueStatus.ACKNOWLEDGED
        assert history[2].to_status == IssueStatus.RESOLVED
    
    def test_load_handles_missing_file(self):
        """Test that loading handles missing file gracefully"""
        service = IssueStateService(storage_path=self.storage_path)
        
        # Should start with empty state
        assert service.get_all_states() == {}
    
    def test_load_handles_corrupted_file(self):
        """Test that loading handles corrupted file gracefully"""
        # Write corrupted JSON
        with open(self.storage_path, "w") as f:
            f.write("{ invalid json }")
        
        service = IssueStateService(storage_path=self.storage_path)
        
        # Should start with empty state
        assert service.get_all_states() == {}
        
        # Should have created backup
        backup_path = f"{self.storage_path}.backup"
        assert os.path.exists(backup_path)
    
    def test_persist_round_trip(self):
        """Test complete round-trip of persist and load
        
        Validates: Requirements 4.3
        """
        # Create complex state
        service1 = IssueStateService(storage_path=self.storage_path)
        service1.update_state("issue-1", "new", "alice", comment="Created")
        service1.update_state("issue-1", "acknowledged", "bob", comment="Looking into it")
        service1.update_state("issue-2", "in_progress", "charlie")
        service1.update_state("issue-3", "resolved", "dave", comment="Fixed")
        
        # Load in new instance
        service2 = IssueStateService(storage_path=self.storage_path)
        
        # Verify all states
        state1 = service2.get_state("issue-1")
        state2 = service2.get_state("issue-2")
        state3 = service2.get_state("issue-3")
        
        assert state1.status == IssueStatus.ACKNOWLEDGED
        assert state2.status == IssueStatus.IN_PROGRESS
        assert state3.status == IssueStatus.RESOLVED
        
        # Verify history with comments
        history1 = service2.get_state_history("issue-1")
        assert len(history1) == 2
        assert history1[0].comment == "Created"
        assert history1[1].comment == "Looking into it"


class TestIssueStateServiceValidStatuses:
    """Test suite for status enumeration completeness
    
    Validates: Requirements 4.1 - THE Dashboard SHALL 为每个问题项维护 Issue_Status，
    支持 new、acknowledged、in_progress、resolved 四种状态
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = os.path.join(self.temp_dir, "test_states.json")
        self.service = IssueStateService(storage_path=self.storage_path)
    
    def teardown_method(self):
        """Clean up temporary files"""
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_valid_statuses_exactly_four(self):
        """Test that exactly four valid statuses exist
        
        Validates: Requirements 4.1
        """
        valid_statuses = IssueStateService.VALID_STATUSES
        
        assert len(valid_statuses) == 4
    
    def test_valid_statuses_contains_new(self):
        """Test that 'new' is a valid status
        
        Validates: Requirements 4.1
        """
        assert IssueStatus.NEW in IssueStateService.VALID_STATUSES
        
        # Should be accepted
        state = self.service.update_state("test", "new", "user")
        assert state.status == IssueStatus.NEW
    
    def test_valid_statuses_contains_acknowledged(self):
        """Test that 'acknowledged' is a valid status
        
        Validates: Requirements 4.1
        """
        assert IssueStatus.ACKNOWLEDGED in IssueStateService.VALID_STATUSES
        
        # Should be accepted
        state = self.service.update_state("test", "acknowledged", "user")
        assert state.status == IssueStatus.ACKNOWLEDGED
    
    def test_valid_statuses_contains_in_progress(self):
        """Test that 'in_progress' is a valid status
        
        Validates: Requirements 4.1
        """
        assert IssueStatus.IN_PROGRESS in IssueStateService.VALID_STATUSES
        
        # Should be accepted
        state = self.service.update_state("test", "in_progress", "user")
        assert state.status == IssueStatus.IN_PROGRESS
    
    def test_valid_statuses_contains_resolved(self):
        """Test that 'resolved' is a valid status
        
        Validates: Requirements 4.1
        """
        assert IssueStatus.RESOLVED in IssueStateService.VALID_STATUSES
        
        # Should be accepted
        state = self.service.update_state("test", "resolved", "user")
        assert state.status == IssueStatus.RESOLVED
    
    def test_all_valid_statuses_accepted(self):
        """Test that all four valid statuses are accepted
        
        Validates: Requirements 4.1
        """
        valid_status_values = ["new", "acknowledged", "in_progress", "resolved"]
        
        for i, status in enumerate(valid_status_values):
            state = self.service.update_state(f"issue-{i}", status, "user")
            assert state.status.value == status
    
    def test_invalid_statuses_rejected(self):
        """Test that invalid statuses are rejected
        
        Validates: Requirements 4.1
        """
        invalid_statuses = [
            "pending",
            "closed",
            "open",
            "cancelled",
            "deferred",
            "NEW",  # Wrong case
            "Acknowledged",  # Wrong case
            "IN_PROGRESS",  # Wrong case
            "RESOLVED",  # Wrong case
        ]
        
        for invalid_status in invalid_statuses:
            with pytest.raises(ValueError):
                self.service.update_state("test", invalid_status, "user")


class TestIssueStateServiceResolvedVisibility:
    """Test suite for resolved issue visibility functionality
    
    Validates: Requirements 4.4 - WHEN 用户将问题标记为 resolved THEN Dashboard SHALL 
    将该问题移至"已解决"区域，但保留 24 小时可见
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = os.path.join(self.temp_dir, "test_states.json")
        self.service = IssueStateService(storage_path=self.storage_path)
    
    def teardown_method(self):
        """Clean up temporary files"""
        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    # ==================== is_resolved_visible Tests ====================
    
    def test_is_resolved_visible_nonexistent_issue(self):
        """Test that non-existent issues are not visible
        
        Validates: Requirements 4.4
        """
        result = self.service.is_resolved_visible("nonexistent-issue")
        assert result is False
    
    def test_is_resolved_visible_new_issue(self):
        """Test that new issues are visible
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "new", "user1")
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_acknowledged_issue(self):
        """Test that acknowledged issues are visible
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "acknowledged", "user1")
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_in_progress_issue(self):
        """Test that in_progress issues are visible
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "in_progress", "user1")
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_recently_resolved(self):
        """Test that recently resolved issues are visible
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Just resolved, should be visible
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_resolved_within_24_hours(self):
        """Test that issues resolved within 24 hours are visible
        
        Validates: Requirements 4.4
        """
        # Create a resolved issue
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Manually set the updated_at to 23 hours ago
        state = self.service.get_state("issue-1")
        state.updated_at = datetime.now(timezone.utc) - timedelta(hours=23)
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_resolved_exactly_24_hours(self):
        """Test that issues resolved exactly 24 hours ago are visible
        
        Validates: Requirements 4.4
        """
        # Create a resolved issue
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Manually set the updated_at to just under 24 hours ago (23h 59m 59s)
        # to avoid timing issues in the test
        state = self.service.get_state("issue-1")
        state.updated_at = datetime.now(timezone.utc) - timedelta(hours=23, minutes=59, seconds=59)
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is True
    
    def test_is_resolved_visible_resolved_over_24_hours(self):
        """Test that issues resolved over 24 hours ago are not visible
        
        Validates: Requirements 4.4
        """
        # Create a resolved issue
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Manually set the updated_at to 25 hours ago
        state = self.service.get_state("issue-1")
        state.updated_at = datetime.now(timezone.utc) - timedelta(hours=25)
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is False
    
    def test_is_resolved_visible_resolved_48_hours_ago(self):
        """Test that issues resolved 48 hours ago are not visible
        
        Validates: Requirements 4.4
        """
        # Create a resolved issue
        self.service.update_state("issue-1", "resolved", "user1")
        
        # Manually set the updated_at to 48 hours ago
        state = self.service.get_state("issue-1")
        state.updated_at = datetime.now(timezone.utc) - timedelta(hours=48)
        
        result = self.service.is_resolved_visible("issue-1")
        assert result is False
    
    # ==================== get_visible_states Tests ====================
    
    def test_get_visible_states_empty(self):
        """Test get_visible_states with no issues
        
        Validates: Requirements 4.4
        """
        result = self.service.get_visible_states()
        assert result == {}
    
    def test_get_visible_states_all_non_resolved(self):
        """Test get_visible_states with all non-resolved issues
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "acknowledged", "user2")
        self.service.update_state("issue-3", "in_progress", "user3")
        
        result = self.service.get_visible_states()
        
        assert len(result) == 3
        assert "issue-1" in result
        assert "issue-2" in result
        assert "issue-3" in result
    
    def test_get_visible_states_recently_resolved_included(self):
        """Test that recently resolved issues are included in visible states
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "resolved", "user2")
        
        result = self.service.get_visible_states()
        
        assert len(result) == 2
        assert "issue-1" in result
        assert "issue-2" in result
    
    def test_get_visible_states_old_resolved_excluded(self):
        """Test that old resolved issues are excluded from visible states
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "resolved", "user2")
        
        # Make issue-2 resolved more than 24 hours ago
        state = self.service.get_state("issue-2")
        state.updated_at = datetime.now(timezone.utc) - timedelta(hours=25)
        
        result = self.service.get_visible_states()
        
        assert len(result) == 1
        assert "issue-1" in result
        assert "issue-2" not in result
    
    def test_get_visible_states_mixed_resolved_ages(self):
        """Test get_visible_states with mixed resolved issue ages
        
        Validates: Requirements 4.4
        """
        # Create various issues
        self.service.update_state("issue-1", "new", "user1")
        self.service.update_state("issue-2", "resolved", "user2")  # Recent
        self.service.update_state("issue-3", "resolved", "user3")  # Old
        self.service.update_state("issue-4", "in_progress", "user4")
        
        # Make issue-3 resolved more than 24 hours ago
        state3 = self.service.get_state("issue-3")
        state3.updated_at = datetime.now(timezone.utc) - timedelta(hours=30)
        
        result = self.service.get_visible_states()
        
        assert len(result) == 3
        assert "issue-1" in result
        assert "issue-2" in result
        assert "issue-3" not in result
        assert "issue-4" in result
    
    def test_get_visible_states_boundary_24_hours(self):
        """Test get_visible_states at the 24-hour boundary
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "resolved", "user1")
        self.service.update_state("issue-2", "resolved", "user2")
        
        # issue-1: just under 24 hours ago (should be visible)
        state1 = self.service.get_state("issue-1")
        state1.updated_at = datetime.now(timezone.utc) - timedelta(hours=23, minutes=59, seconds=59)
        
        # issue-2: 24 hours and 1 minute ago (should not be visible)
        state2 = self.service.get_state("issue-2")
        state2.updated_at = datetime.now(timezone.utc) - timedelta(hours=24, minutes=1)
        
        result = self.service.get_visible_states()
        
        assert len(result) == 1
        assert "issue-1" in result
        assert "issue-2" not in result
    
    def test_get_visible_states_returns_copy(self):
        """Test that get_visible_states returns state objects (not copies)
        
        Validates: Requirements 4.4
        """
        self.service.update_state("issue-1", "new", "user1")
        
        result = self.service.get_visible_states()
        
        # The returned state should be the same object
        assert result["issue-1"] is self.service.get_state("issue-1")
