"""
Issue State Service

This module implements the IssueStateService class that manages issue state
tracking and persistence for the Ops Dashboard.

Requirements: 4.1, 4.2, 4.6
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pathlib import Path

from ..models.dashboard_models import (
    IssueState,
    IssueStatus,
    StateChange,
)


class IssueStateService:
    """问题状态管理服务
    
    Manages issue state tracking, including CRUD operations and state history.
    Persists state to a JSON file for durability.
    
    Requirements: 4.1, 4.2, 4.6
    
    Attributes:
        storage_path: Path to the JSON file for state persistence
        _states: In-memory cache of issue states
    """
    
    # Valid status values as per Requirement 4.1
    VALID_STATUSES = {
        IssueStatus.NEW,
        IssueStatus.ACKNOWLEDGED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.RESOLVED,
    }
    
    def __init__(self, storage_path: str = "data/issue_states.json"):
        """Initialize the IssueStateService.
        
        Args:
            storage_path: Path to the JSON file for state persistence.
                         Defaults to "data/issue_states.json".
        """
        self.storage_path = storage_path
        self._states: Dict[str, IssueState] = {}
        self._load()
    
    def get_state(self, issue_id: str) -> Optional[IssueState]:
        """获取问题状态
        
        Retrieves the current state of an issue by its ID.
        
        Args:
            issue_id: The unique identifier of the issue
            
        Returns:
            IssueState if found, None otherwise
        """
        return self._states.get(issue_id)
    
    def update_state(
        self,
        issue_id: str,
        status: str,
        operator: str,
        comment: Optional[str] = None
    ) -> IssueState:
        """更新问题状态
        
        Updates the status of an issue and records the change in history.
        If the issue doesn't exist, creates a new state entry.
        
        Args:
            issue_id: The unique identifier of the issue
            status: The new status value (must be one of: new, acknowledged,
                   in_progress, resolved)
            operator: The name/ID of the person making the change
            comment: Optional comment explaining the status change
            
        Returns:
            The updated IssueState
            
        Raises:
            ValueError: If the status is not a valid IssueStatus value
            
        Requirements: 4.1, 4.2
        """
        # Validate status - Requirement 4.1
        try:
            new_status = IssueStatus(status)
        except ValueError:
            valid_values = [s.value for s in self.VALID_STATUSES]
            raise ValueError(
                f"Invalid status '{status}'. Must be one of: {valid_values}"
            )
        
        if new_status not in self.VALID_STATUSES:
            valid_values = [s.value for s in self.VALID_STATUSES]
            raise ValueError(
                f"Invalid status '{status}'. Must be one of: {valid_values}"
            )
        
        now = datetime.now(timezone.utc)
        
        # Get existing state or create new one
        existing_state = self._states.get(issue_id)
        
        if existing_state:
            # Record state change in history - Requirement 4.2
            state_change = StateChange(
                from_status=existing_state.status,
                to_status=new_status,
                changed_at=now,
                changed_by=operator,
                comment=comment
            )
            
            # Update the state
            existing_state.status = new_status
            existing_state.updated_at = now
            existing_state.updated_by = operator
            existing_state.history.append(state_change)
            
            updated_state = existing_state
        else:
            # Create new state entry
            # For new issues, record initial state in history
            initial_change = StateChange(
                from_status=IssueStatus.NEW,  # Assume initial state is NEW
                to_status=new_status,
                changed_at=now,
                changed_by=operator,
                comment=comment or "Initial state"
            )
            
            updated_state = IssueState(
                issue_id=issue_id,
                status=new_status,
                updated_at=now,
                updated_by=operator,
                history=[initial_change]
            )
            
            self._states[issue_id] = updated_state
        
        # Persist changes
        self._persist()
        
        return updated_state
    
    def get_state_history(self, issue_id: str) -> List[StateChange]:
        """获取状态变更历史
        
        Retrieves the complete history of state changes for an issue.
        
        Args:
            issue_id: The unique identifier of the issue
            
        Returns:
            List of StateChange records in chronological order,
            or empty list if issue not found
            
        Requirements: 4.6
        """
        state = self._states.get(issue_id)
        if state:
            return state.history
        return []
    
    def sync_external_state(
        self,
        issue_id: str,
        external_status: str,
        source: str = "external"
    ) -> Optional[IssueState]:
        """同步外部状态变化
        
        Synchronizes state changes from external data sources (e.g., when an
        alarm recovers to OK state). Maps external status values to internal
        IssueStatus values.
        
        Args:
            issue_id: The unique identifier of the issue
            external_status: The status value from the external source
            source: Description of the external source (for audit trail)
            
        Returns:
            Updated IssueState if sync was performed, None if no change needed
            
        Requirements: 4.5
        """
        # Map common external status values to internal IssueStatus
        external_status_map = {
            # CloudWatch alarm states
            "OK": IssueStatus.RESOLVED,
            "ALARM": IssueStatus.NEW,
            "INSUFFICIENT_DATA": IssueStatus.NEW,
            # Support case states
            "resolved": IssueStatus.RESOLVED,
            "opened": IssueStatus.IN_PROGRESS,
            "pending-customer-action": IssueStatus.ACKNOWLEDGED,
            "pending-amazon-action": IssueStatus.IN_PROGRESS,
            "unassigned": IssueStatus.NEW,
            # Generic states
            "closed": IssueStatus.RESOLVED,
            "open": IssueStatus.NEW,
            "in_progress": IssueStatus.IN_PROGRESS,
            "acknowledged": IssueStatus.ACKNOWLEDGED,
        }
        
        # Get mapped status or use the external status directly
        mapped_status = external_status_map.get(
            external_status,
            external_status.lower().replace("-", "_")
        )
        
        # Try to convert to IssueStatus
        try:
            if isinstance(mapped_status, IssueStatus):
                new_status = mapped_status
            else:
                new_status = IssueStatus(mapped_status)
        except ValueError:
            # If we can't map the status, default to NEW
            new_status = IssueStatus.NEW
        
        # Check if state exists and if update is needed
        existing_state = self._states.get(issue_id)
        if existing_state and existing_state.status == new_status:
            # No change needed
            return None
        
        # Update the state
        return self.update_state(
            issue_id=issue_id,
            status=new_status.value,
            operator=f"system:{source}",
            comment=f"Synced from external source: {external_status}"
        )
    
    def get_all_states(self) -> Dict[str, IssueState]:
        """获取所有问题状态
        
        Returns a copy of all tracked issue states.
        
        Returns:
            Dictionary mapping issue_id to IssueState
        """
        return dict(self._states)
    
    def is_resolved_visible(self, issue_id: str) -> bool:
        """检查已解决问题是否仍然可见
        
        Resolved issues remain visible for 24 hours after being resolved.
        
        Args:
            issue_id: The unique identifier of the issue
            
        Returns:
            True if the issue is visible (not resolved, or resolved within 24 hours)
            False if the issue is resolved and more than 24 hours have passed,
            or if the issue doesn't exist
            
        Requirements: 4.4
        """
        state = self.get_state(issue_id)
        if state is None:
            return False
        
        if state.status != IssueStatus.RESOLVED:
            return True
        
        # Check if resolved within 24 hours
        now = datetime.now(timezone.utc)
        resolved_time = state.updated_at
        hours_since_resolved = (now - resolved_time).total_seconds() / 3600
        
        return hours_since_resolved <= 24
    
    def get_visible_states(self) -> Dict[str, IssueState]:
        """获取所有可见的问题状态
        
        Returns all states that are either:
        - Not resolved
        - Resolved within the last 24 hours
        
        Requirements: 4.4
        """
        visible = {}
        for issue_id, state in self._states.items():
            if self.is_resolved_visible(issue_id):
                visible[issue_id] = state
        return visible
    
    def delete_state(self, issue_id: str) -> bool:
        """删除问题状态
        
        Removes the state tracking for an issue.
        
        Args:
            issue_id: The unique identifier of the issue
            
        Returns:
            True if state was deleted, False if issue not found
        """
        if issue_id in self._states:
            del self._states[issue_id]
            self._persist()
            return True
        return False
    
    def _persist(self) -> None:
        """持久化到文件
        
        Saves all issue states to the JSON storage file.
        Creates the directory if it doesn't exist.
        
        Requirements: 4.3
        """
        # Ensure directory exists
        storage_dir = os.path.dirname(self.storage_path)
        if storage_dir:
            Path(storage_dir).mkdir(parents=True, exist_ok=True)
        
        # Convert states to serializable format
        data = {}
        for issue_id, state in self._states.items():
            data[issue_id] = {
                "issue_id": state.issue_id,
                "status": state.status.value,
                "updated_at": state.updated_at.isoformat(),
                "updated_by": state.updated_by,
                "history": [
                    {
                        "from_status": change.from_status.value,
                        "to_status": change.to_status.value,
                        "changed_at": change.changed_at.isoformat(),
                        "changed_by": change.changed_by,
                        "comment": change.comment
                    }
                    for change in state.history
                ]
            }
        
        # Write to file
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _load(self) -> None:
        """从文件加载
        
        Loads issue states from the JSON storage file.
        If the file doesn't exist or is corrupted, starts with empty state.
        
        Requirements: 4.3
        """
        if not os.path.exists(self.storage_path):
            self._states = {}
            return
        
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self._states = {}
            for issue_id, state_data in data.items():
                # Parse history
                history = []
                for change_data in state_data.get("history", []):
                    history.append(StateChange(
                        from_status=IssueStatus(change_data["from_status"]),
                        to_status=IssueStatus(change_data["to_status"]),
                        changed_at=datetime.fromisoformat(change_data["changed_at"]),
                        changed_by=change_data["changed_by"],
                        comment=change_data.get("comment")
                    ))
                
                # Create IssueState
                self._states[issue_id] = IssueState(
                    issue_id=state_data["issue_id"],
                    status=IssueStatus(state_data["status"]),
                    updated_at=datetime.fromisoformat(state_data["updated_at"]),
                    updated_by=state_data["updated_by"],
                    history=history
                )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # If file is corrupted, backup and start fresh
            if os.path.exists(self.storage_path):
                backup_path = f"{self.storage_path}.backup"
                try:
                    os.rename(self.storage_path, backup_path)
                except OSError:
                    pass
            self._states = {}


# Singleton instance for convenience
_default_service: Optional[IssueStateService] = None


def get_issue_state_service(
    storage_path: str = "data/issue_states.json"
) -> IssueStateService:
    """Get the default IssueStateService instance.
    
    Creates a singleton instance if one doesn't exist.
    
    Args:
        storage_path: Path to the JSON storage file
        
    Returns:
        IssueStateService instance
    """
    global _default_service
    if _default_service is None:
        _default_service = IssueStateService(storage_path)
    return _default_service
