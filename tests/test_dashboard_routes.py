"""
Unit tests for Dashboard API Routes

Tests the dashboard API endpoints for the Ops Dashboard feature.

Requirements: 1.1-1.6, 2.1-2.8, 3.1-3.6, 4.1-4.6
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.api.dashboard_routes import router
from src.models.dashboard_models import (
    Issue,
    IssueType,
    IssueSeverity,
    IssueStatus,
    IssueState,
    SummaryCard,
    CorrelationGroup,
    StateChange,
)
from src.services.dashboard_aggregator import DashboardData


# Create test app
app = FastAPI()
app.include_router(router)
client = TestClient(app)


def create_mock_issue(
    issue_id: str = "test-issue-1",
    issue_type: IssueType = IssueType.ALARM,
    priority_score: int = 75,
    status: IssueStatus = IssueStatus.NEW
) -> Issue:
    """Helper to create a mock issue"""
    return Issue(
        id=issue_id,
        type=issue_type,
        title=f"Test Issue {issue_id}",
        description="Test description",
        severity=IssueSeverity.HIGH,
        status=status,
        priority_score=priority_score,
        source="Test",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        duration_minutes=30,
        raw_data={}
    )


def create_mock_dashboard_data(issues: list = None) -> DashboardData:
    """Helper to create mock dashboard data"""
    if issues is None:
        issues = [
            create_mock_issue("alarm-1", IssueType.ALARM, 85),
            create_mock_issue("health-1", IssueType.HEALTH_EVENT, 60),
            create_mock_issue("case-1", IssueType.CASE, 40),
        ]
    
    return DashboardData(
        issues=issues,
        summary_cards=[
            SummaryCard(type="alarms", title="告警", main_value=1, sub_info="EC2: 1"),
            SummaryCard(type="health_events", title="健康事件", main_value=1, sub_info="无健康事件"),
            SummaryCard(type="cases", title="案例", main_value=1, sub_info="处理中: 1"),
            SummaryCard(type="billing", title="成本", main_value=100, sub_info="环比: +5%"),
        ],
        alarms_raw=[],
        health_events_raw=[],
        cases_raw=[],
        billing_data={},
        errors={}
    )


class TestDashboardOverviewEndpoint:
    """Test suite for GET /api/v1/dashboard/overview endpoint"""
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes._get_correlation_engine')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_overview_success(
        self,
        mock_state_service,
        mock_correlation_engine,
        mock_aggregator
    ):
        """Test successful overview retrieval"""
        # Setup mocks
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: sorted(x, key=lambda i: i.priority_score, reverse=True))
        mock_aggregator.return_value = mock_agg_instance
        
        mock_corr_instance = Mock()
        mock_corr_instance.analyze_correlations = Mock(return_value=[])
        mock_correlation_engine.return_value = mock_corr_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        # Make request
        response = client.get("/api/v1/dashboard/overview")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "summary_cards" in data
        assert "issues" in data
        assert "correlations" in data
        assert "last_updated" in data
        assert len(data["summary_cards"]) == 4
        assert len(data["issues"]) == 3
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes._get_correlation_engine')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_overview_with_region_param(
        self,
        mock_state_service,
        mock_correlation_engine,
        mock_aggregator
    ):
        """Test overview with custom region parameter"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_aggregator.return_value = mock_agg_instance
        
        mock_corr_instance = Mock()
        mock_corr_instance.analyze_correlations = Mock(return_value=[])
        mock_correlation_engine.return_value = mock_corr_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/overview?region=us-east-1")
        
        assert response.status_code == 200
        mock_aggregator.assert_called_with("us-east-1")


class TestIssuesEndpoint:
    """Test suite for GET /api/v1/dashboard/issues endpoint"""
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_issues_success(self, mock_state_service, mock_aggregator):
        """Test successful issues list retrieval"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_agg_instance.filter_issues = Mock(side_effect=lambda x, **kwargs: x)
        mock_aggregator.return_value = mock_agg_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/issues")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "issues" in data
        assert "total" in data
        assert "filtered_count" in data
        assert data["total"] == 3
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_issues_with_type_filter(self, mock_state_service, mock_aggregator):
        """Test issues list with type filter"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_agg_instance.filter_issues = Mock(side_effect=lambda x, **kwargs: [i for i in x if i.type == kwargs.get('issue_type')])
        mock_aggregator.return_value = mock_agg_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/issues?issue_type=alarm")
        
        assert response.status_code == 200
        data = response.json()
        assert data["filtered_count"] == 1
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_issues_invalid_type_filter(self, mock_state_service, mock_aggregator):
        """Test issues list with invalid type filter returns 400"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_aggregator.return_value = mock_agg_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/issues?issue_type=invalid_type")
        
        assert response.status_code == 400
        assert "Invalid issue_type" in response.json()["detail"]


class TestIssueDetailEndpoint:
    """Test suite for GET /api/v1/dashboard/issues/{issue_id} endpoint"""
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_issue_detail_success(self, mock_state_service, mock_aggregator):
        """Test successful issue detail retrieval"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.get_priority_label = Mock(return_value="重要")
        mock_agg_instance.get_priority_color = Mock(return_value="orange")
        mock_aggregator.return_value = mock_agg_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/issues/alarm-1")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "issue" in data
        assert "priority_label" in data
        assert "priority_color" in data
        assert data["issue"]["id"] == "alarm-1"
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_issue_detail_not_found(self, mock_state_service, mock_aggregator):
        """Test issue detail returns 404 when not found"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_aggregator.return_value = mock_agg_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/issues/non-existent-id")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]


class TestUpdateIssueStatusEndpoint:
    """Test suite for PUT /api/v1/dashboard/issues/{issue_id}/status endpoint"""
    
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_update_status_success(self, mock_state_service):
        """Test successful status update"""
        mock_state = IssueState(
            issue_id="test-issue",
            status=IssueStatus.ACKNOWLEDGED,
            updated_at=datetime.now(timezone.utc),
            updated_by="test-user",
            history=[]
        )
        
        mock_state_instance = Mock()
        mock_state_instance.update_state = Mock(return_value=mock_state)
        mock_state_service.return_value = mock_state_instance
        
        response = client.put(
            "/api/v1/dashboard/issues/test-issue/status",
            json={
                "status": "acknowledged",
                "operator": "test-user",
                "comment": "Acknowledging issue"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["issue_id"] == "test-issue"
        assert data["status"] == "acknowledged"
    
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_update_status_invalid_status(self, mock_state_service):
        """Test status update with invalid status returns 400"""
        response = client.put(
            "/api/v1/dashboard/issues/test-issue/status",
            json={
                "status": "invalid_status",
                "operator": "test-user"
            }
        )
        
        assert response.status_code == 400
        assert "Invalid status" in response.json()["detail"]


class TestCorrelationsEndpoint:
    """Test suite for GET /api/v1/dashboard/correlations endpoint"""
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes._get_correlation_engine')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_correlations_success(
        self,
        mock_state_service,
        mock_correlation_engine,
        mock_aggregator
    ):
        """Test successful correlations retrieval"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_aggregator.return_value = mock_agg_instance
        
        mock_corr_instance = Mock()
        mock_corr_instance.analyze_correlations = Mock(return_value=[])
        mock_correlation_engine.return_value = mock_corr_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/correlations")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "correlations" in data
        assert "total_groups" in data
        assert "total_correlated_issues" in data
    
    @patch('src.api.dashboard_routes._get_aggregator')
    @patch('src.api.dashboard_routes._get_correlation_engine')
    @patch('src.api.dashboard_routes.get_issue_state_service')
    def test_get_correlations_with_lang_param(
        self,
        mock_state_service,
        mock_correlation_engine,
        mock_aggregator
    ):
        """Test correlations with language parameter"""
        mock_agg_instance = Mock()
        mock_agg_instance.aggregate_all = AsyncMock(return_value=create_mock_dashboard_data())
        mock_agg_instance.sort_issues_by_priority = Mock(side_effect=lambda x: x)
        mock_aggregator.return_value = mock_agg_instance
        
        mock_corr_instance = Mock()
        mock_corr_instance.analyze_correlations = Mock(return_value=[])
        mock_correlation_engine.return_value = mock_corr_instance
        
        mock_state_instance = Mock()
        mock_state_instance.get_state = Mock(return_value=None)
        mock_state_service.return_value = mock_state_instance
        
        response = client.get("/api/v1/dashboard/correlations?lang=en")
        
        assert response.status_code == 200
        mock_corr_instance.analyze_correlations.assert_called_once()
        # Verify lang parameter was passed
        call_args = mock_corr_instance.analyze_correlations.call_args
        assert call_args[0][1] == "en"  # Second positional arg is lang
