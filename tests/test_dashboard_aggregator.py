"""
Unit tests for DashboardAggregator

Tests the data aggregation and conversion functionality of the DashboardAggregator class.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, patch, AsyncMock
import asyncio

from src.services.dashboard_aggregator import DashboardAggregator, DashboardData
from src.models.dashboard_models import (
    Issue,
    IssueType,
    IssueSeverity,
    IssueStatus,
    SummaryCard,
)


class TestDashboardAggregator:
    """Test suite for DashboardAggregator class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.aggregator = DashboardAggregator(region="cn-north-1")
    
    # ==================== Alarm Conversion Tests ====================
    
    def test_convert_alarm_to_issue_basic(self):
        """Test basic alarm to issue conversion"""
        alarm = {
            "name": "HighCPUAlarm",
            "arn": "arn:aws:cloudwatch:cn-north-1:123456789:alarm:HighCPUAlarm",
            "state": "ALARM",
            "state_reason": "Threshold Crossed: 1 datapoint was greater than the threshold",
            "metric_name": "CPUUtilization",
            "namespace": "AWS/EC2",
            "dimensions": {"InstanceId": "i-1234567890abcdef0"},
            "threshold": 80,
            "updated_at": (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        }
        
        issue = self.aggregator._convert_alarm_to_issue(alarm)
        
        assert issue.type == IssueType.ALARM
        assert issue.title == "HighCPUAlarm"
        assert issue.source == "CloudWatch"
        assert issue.resource_id == "i-1234567890abcdef0"
        assert issue.resource_type == "EC2"
        assert issue.status == IssueStatus.NEW
        assert 0 <= issue.priority_score <= 100
    
    def test_convert_alarm_to_issue_with_rds_dimension(self):
        """Test alarm conversion with RDS dimension"""
        alarm = {
            "name": "RDSHighConnections",
            "arn": "arn:aws:cloudwatch:cn-north-1:123456789:alarm:RDSHighConnections",
            "state": "ALARM",
            "state_reason": "Too many connections",
            "metric_name": "DatabaseConnections",
            "namespace": "AWS/RDS",
            "dimensions": {"DBInstanceIdentifier": "mydb-instance"},
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        issue = self.aggregator._convert_alarm_to_issue(alarm)
        
        assert issue.resource_id == "mydb-instance"
        assert issue.resource_type == "RDS"
    
    def test_convert_alarm_to_issue_with_lambda_dimension(self):
        """Test alarm conversion with Lambda dimension"""
        alarm = {
            "name": "LambdaErrors",
            "arn": "arn:aws:cloudwatch:cn-north-1:123456789:alarm:LambdaErrors",
            "state": "ALARM",
            "state_reason": "Error rate too high",
            "metric_name": "Errors",
            "namespace": "AWS/Lambda",
            "dimensions": {"FunctionName": "my-function"},
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        issue = self.aggregator._convert_alarm_to_issue(alarm)
        
        assert issue.resource_id == "my-function"
        assert issue.resource_type == "Lambda"
    
    def test_convert_alarm_to_issue_without_updated_at(self):
        """Test alarm conversion when updated_at is missing"""
        alarm = {
            "name": "TestAlarm",
            "arn": "arn:aws:cloudwatch:cn-north-1:123456789:alarm:TestAlarm",
            "state": "ALARM",
            "state_reason": "Test reason",
            "dimensions": {}
        }
        
        issue = self.aggregator._convert_alarm_to_issue(alarm)
        
        assert issue.title == "TestAlarm"
        assert issue.duration_minutes >= 0
    
    # ==================== Health Event Conversion Tests ====================
    
    def test_convert_health_event_to_issue_health_api(self):
        """Test health API event conversion"""
        event = {
            "source": "health_api",
            "data": {
                "eventTypeCode": "AWS_EC2_OPERATIONAL_ISSUE",
                "service": "EC2",
                "region": "cn-north-1",
                "eventTypeCategory": "issue",
                "startTime": datetime.now(timezone.utc) - timedelta(hours=1)
            }
        }
        
        issue = self.aggregator._convert_health_event_to_issue(event)
        
        assert issue.type == IssueType.HEALTH_EVENT
        assert issue.title == "AWS_EC2_OPERATIONAL_ISSUE"
        assert issue.severity == IssueSeverity.HIGH  # issue category
        assert "Health-health_api" in issue.source
    
    def test_convert_health_event_to_issue_rds_maintenance(self):
        """Test RDS maintenance event conversion"""
        event = {
            "source": "rds_maintenance",
            "data": {
                "ResourceIdentifier": "arn:aws:rds:cn-north-1:123456789:db:mydb",
                "PendingMaintenanceActionDetails": [
                    {
                        "Action": "system-update",
                        "Description": "System update required",
                        "ForcedApplyDate": datetime.now(timezone.utc) + timedelta(days=7)
                    }
                ]
            }
        }
        
        issue = self.aggregator._convert_health_event_to_issue(event)
        
        assert issue.type == IssueType.HEALTH_EVENT
        assert "RDS 维护" in issue.title
        assert issue.resource_id == "mydb"
        assert issue.resource_type == "RDS"
        assert issue.severity == IssueSeverity.HIGH  # Has ForcedApplyDate
    
    def test_convert_health_event_to_issue_ec2_event(self):
        """Test EC2 scheduled event conversion"""
        event = {
            "source": "ec2_event",
            "data": {
                "instance_id": "i-1234567890abcdef0",
                "event": {
                    "Code": "instance-retirement",
                    "Description": "Instance will be retired",
                    "NotBefore": datetime.now(timezone.utc) + timedelta(days=14)
                }
            }
        }
        
        issue = self.aggregator._convert_health_event_to_issue(event)
        
        assert issue.type == IssueType.HEALTH_EVENT
        assert "EC2 事件" in issue.title
        assert issue.resource_id == "i-1234567890abcdef0"
        assert issue.resource_type == "EC2"
        assert issue.severity == IssueSeverity.CRITICAL  # instance-retirement
    
    # ==================== Case Conversion Tests ====================
    
    def test_convert_case_to_issue_basic(self):
        """Test basic case to issue conversion"""
        case = {
            "case_id": "case-123456789",
            "display_id": "1234567890",
            "subject": "EC2 instance not responding",
            "status": "opened",
            "severity_code": "urgent",
            "service_code": "amazon-ec2",
            "time_created": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
            "needs_reminder": False
        }
        
        issue = self.aggregator._convert_case_to_issue(case)
        
        assert issue.type == IssueType.CASE
        assert issue.title == "EC2 instance not responding"
        assert issue.source == "AWS Support"
        assert issue.severity == IssueSeverity.HIGH  # urgent
        assert issue.status == IssueStatus.IN_PROGRESS  # opened
    
    def test_convert_case_to_issue_pending_customer(self):
        """Test case conversion with pending-customer-action status"""
        case = {
            "case_id": "case-987654321",
            "display_id": "9876543210",
            "subject": "Billing inquiry",
            "status": "pending-customer-action",
            "severity_code": "normal",
            "service_code": "billing",
            "time_created": datetime.now(timezone.utc).isoformat(),
            "needs_reminder": True
        }
        
        issue = self.aggregator._convert_case_to_issue(case)
        
        assert issue.status == IssueStatus.ACKNOWLEDGED
        assert issue.severity == IssueSeverity.MEDIUM  # normal
        assert "需要催促" in issue.description
    
    def test_convert_case_to_issue_critical_severity(self):
        """Test case conversion with critical severity"""
        case = {
            "case_id": "case-critical",
            "display_id": "1111111111",
            "subject": "Production down",
            "status": "opened",
            "severity_code": "critical",
            "service_code": "amazon-ec2",
            "time_created": datetime.now(timezone.utc).isoformat()
        }
        
        issue = self.aggregator._convert_case_to_issue(case)
        
        assert issue.severity == IssueSeverity.CRITICAL
    
    # ==================== Cost Anomaly Conversion Tests ====================
    
    def test_convert_cost_anomaly_to_issue_high_increase(self):
        """Test cost anomaly conversion with high increase (>50%)"""
        anomaly = {
            "type": "cost_increase",
            "current_cost": 1600.00,
            "last_cost": 1000.00,
            "trend_percent": 60.0  # >50% triggers CRITICAL
        }
        
        issue = self.aggregator._convert_cost_anomaly_to_issue(anomaly)
        
        assert issue.type == IssueType.COST_ANOMALY
        assert issue.severity == IssueSeverity.CRITICAL  # >50%
        assert "60.0%" in issue.title
        assert issue.source == "Cost Explorer"
    
    def test_convert_cost_anomaly_to_issue_moderate_increase(self):
        """Test cost anomaly conversion with moderate increase (>30%)"""
        anomaly = {
            "type": "cost_increase",
            "current_cost": 1400.00,
            "last_cost": 1000.00,
            "trend_percent": 40.0  # >30% triggers HIGH
        }
        
        issue = self.aggregator._convert_cost_anomaly_to_issue(anomaly)
        
        assert issue.severity == IssueSeverity.HIGH  # >30%
    
    def test_convert_cost_anomaly_to_issue_low_increase(self):
        """Test cost anomaly conversion with low increase (>20%)"""
        anomaly = {
            "type": "cost_increase",
            "current_cost": 1250.00,
            "last_cost": 1000.00,
            "trend_percent": 25.0  # >20% triggers MEDIUM
        }
        
        issue = self.aggregator._convert_cost_anomaly_to_issue(anomaly)
        
        assert issue.severity == IssueSeverity.MEDIUM  # >20%
    
    # ==================== Priority Score Tests ====================
    
    def test_calculate_priority_score_critical_severity(self):
        """Test priority score calculation for critical severity"""
        issue = Issue(
            id="test-1",
            type=IssueType.ALARM,
            title="Test",
            description="Test",
            severity=IssueSeverity.CRITICAL,
            status=IssueStatus.NEW,
            priority_score=0,
            source="Test",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            duration_minutes=300,  # 5 hours
            raw_data={}
        )
        
        score = self.aggregator.calculate_priority_score(issue)
        
        # Critical (100*0.4) + Alarm scope (70*0.3) + Long duration (100*0.3) = 40+21+30 = 91
        assert score >= 80  # Should be "urgent"
    
    def test_calculate_priority_score_low_severity_short_duration(self):
        """Test priority score calculation for low severity and short duration"""
        issue = Issue(
            id="test-2",
            type=IssueType.CASE,
            title="Test",
            description="Test",
            severity=IssueSeverity.LOW,
            status=IssueStatus.NEW,
            priority_score=0,
            source="Test",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            duration_minutes=2,  # 2 minutes
            raw_data={}
        )
        
        score = self.aggregator.calculate_priority_score(issue)
        
        # Low (25*0.4) + Case scope (50*0.3) + Short duration (30*0.3) = 10+15+9 = 34
        assert score < 50  # Should be "normal"
    
    def test_calculate_priority_score_bounds(self):
        """Test that priority score is always within 0-100"""
        # Test with extreme values
        issue = Issue(
            id="test-3",
            type=IssueType.HEALTH_EVENT,
            title="Test",
            description="Test",
            severity=IssueSeverity.CRITICAL,
            status=IssueStatus.NEW,
            priority_score=0,
            source="Test",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            duration_minutes=10000,  # Very long duration
            raw_data={}
        )
        
        score = self.aggregator.calculate_priority_score(issue)
        
        assert 0 <= score <= 100
    
    # ==================== Summary Card Tests ====================
    
    def test_create_error_summary_card(self):
        """Test error summary card creation"""
        card = self.aggregator._create_error_summary_card("alarms", "Connection timeout")
        
        assert card.type == "alarms"
        assert card.title == "告警"
        assert card.main_value == 0
        assert card.error == "Connection timeout"
        assert card.sub_info == "加载失败"
    
    def test_create_error_summary_card_all_types(self):
        """Test error summary card creation for all types"""
        types = ["alarms", "health_events", "cases", "billing"]
        expected_titles = ["告警", "健康事件", "案例", "成本"]
        
        for card_type, expected_title in zip(types, expected_titles):
            card = self.aggregator._create_error_summary_card(card_type, "Error")
            assert card.title == expected_title
            assert card.error == "Error"


class TestIssueSortingAndPriorityLabels:
    """Test suite for issue sorting and priority label functionality
    
    Validates: Requirements 2.3, 2.5, 2.6, 2.7
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.aggregator = DashboardAggregator(region="cn-north-1")
    
    def _create_issue_with_score(self, issue_id: str, priority_score: int) -> Issue:
        """Helper to create an issue with a specific priority score"""
        return Issue(
            id=issue_id,
            type=IssueType.ALARM,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=priority_score,
            source="Test",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            duration_minutes=30,
            raw_data={}
        )
    
    # ==================== Sorting Tests (Requirement 2.3) ====================
    
    def test_sort_issues_by_priority_descending(self):
        """Test that issues are sorted by priority_score in descending order
        
        Validates: Requirements 2.3
        """
        issues = [
            self._create_issue_with_score("low", 30),
            self._create_issue_with_score("high", 90),
            self._create_issue_with_score("medium", 60),
        ]
        
        sorted_issues = self.aggregator.sort_issues_by_priority(issues)
        
        assert sorted_issues[0].id == "high"
        assert sorted_issues[1].id == "medium"
        assert sorted_issues[2].id == "low"
        
        # Verify descending order
        for i in range(len(sorted_issues) - 1):
            assert sorted_issues[i].priority_score >= sorted_issues[i + 1].priority_score
    
    def test_sort_issues_empty_list(self):
        """Test sorting an empty list returns empty list
        
        Validates: Requirements 2.3
        """
        sorted_issues = self.aggregator.sort_issues_by_priority([])
        assert sorted_issues == []
    
    def test_sort_issues_single_item(self):
        """Test sorting a single item list
        
        Validates: Requirements 2.3
        """
        issues = [self._create_issue_with_score("only", 50)]
        sorted_issues = self.aggregator.sort_issues_by_priority(issues)
        
        assert len(sorted_issues) == 1
        assert sorted_issues[0].id == "only"
    
    def test_sort_issues_with_equal_scores(self):
        """Test sorting issues with equal priority scores maintains stability
        
        Validates: Requirements 2.3
        """
        issues = [
            self._create_issue_with_score("first", 75),
            self._create_issue_with_score("second", 75),
            self._create_issue_with_score("third", 75),
        ]
        
        sorted_issues = self.aggregator.sort_issues_by_priority(issues)
        
        # All should have the same score
        assert all(issue.priority_score == 75 for issue in sorted_issues)
        assert len(sorted_issues) == 3
    
    def test_sort_issues_preserves_original_list(self):
        """Test that sorting does not modify the original list
        
        Validates: Requirements 2.3
        """
        issues = [
            self._create_issue_with_score("low", 30),
            self._create_issue_with_score("high", 90),
        ]
        original_order = [issue.id for issue in issues]
        
        self.aggregator.sort_issues_by_priority(issues)
        
        # Original list should be unchanged
        assert [issue.id for issue in issues] == original_order
    
    # ==================== Priority Label Tests (Requirements 2.5, 2.6, 2.7) ====================
    
    def test_get_priority_label_urgent(self):
        """Test that score >= 80 returns '紧急' (urgent)
        
        Validates: Requirements 2.5
        """
        assert self.aggregator.get_priority_label(80) == "紧急"
        assert self.aggregator.get_priority_label(90) == "紧急"
        assert self.aggregator.get_priority_label(100) == "紧急"
    
    def test_get_priority_label_important(self):
        """Test that 50 <= score < 80 returns '重要' (important)
        
        Validates: Requirements 2.6
        """
        assert self.aggregator.get_priority_label(50) == "重要"
        assert self.aggregator.get_priority_label(65) == "重要"
        assert self.aggregator.get_priority_label(79) == "重要"
    
    def test_get_priority_label_normal(self):
        """Test that score < 50 returns '一般' (normal)
        
        Validates: Requirements 2.7
        """
        assert self.aggregator.get_priority_label(0) == "一般"
        assert self.aggregator.get_priority_label(25) == "一般"
        assert self.aggregator.get_priority_label(49) == "一般"
    
    def test_get_priority_label_boundary_values(self):
        """Test priority label at exact boundary values
        
        Validates: Requirements 2.5, 2.6, 2.7
        """
        # Boundary at 80
        assert self.aggregator.get_priority_label(79) == "重要"
        assert self.aggregator.get_priority_label(80) == "紧急"
        
        # Boundary at 50
        assert self.aggregator.get_priority_label(49) == "一般"
        assert self.aggregator.get_priority_label(50) == "重要"
    
    # ==================== Priority Color Tests (Requirements 2.5, 2.6, 2.7) ====================
    
    def test_get_priority_color_red(self):
        """Test that score >= 80 returns 'red'
        
        Validates: Requirements 2.5
        """
        assert self.aggregator.get_priority_color(80) == "red"
        assert self.aggregator.get_priority_color(90) == "red"
        assert self.aggregator.get_priority_color(100) == "red"
    
    def test_get_priority_color_orange(self):
        """Test that 50 <= score < 80 returns 'orange'
        
        Validates: Requirements 2.6
        """
        assert self.aggregator.get_priority_color(50) == "orange"
        assert self.aggregator.get_priority_color(65) == "orange"
        assert self.aggregator.get_priority_color(79) == "orange"
    
    def test_get_priority_color_blue(self):
        """Test that score < 50 returns 'blue'
        
        Validates: Requirements 2.7
        """
        assert self.aggregator.get_priority_color(0) == "blue"
        assert self.aggregator.get_priority_color(25) == "blue"
        assert self.aggregator.get_priority_color(49) == "blue"
    
    def test_get_priority_color_boundary_values(self):
        """Test priority color at exact boundary values
        
        Validates: Requirements 2.5, 2.6, 2.7
        """
        # Boundary at 80
        assert self.aggregator.get_priority_color(79) == "orange"
        assert self.aggregator.get_priority_color(80) == "red"
        
        # Boundary at 50
        assert self.aggregator.get_priority_color(49) == "blue"
        assert self.aggregator.get_priority_color(50) == "orange"
    
    # ==================== Integration Tests ====================
    
    def test_label_and_color_consistency(self):
        """Test that label and color mappings are consistent
        
        Validates: Requirements 2.5, 2.6, 2.7
        """
        test_scores = [0, 25, 49, 50, 65, 79, 80, 90, 100]
        
        for score in test_scores:
            label = self.aggregator.get_priority_label(score)
            color = self.aggregator.get_priority_color(score)
            
            if label == "紧急":
                assert color == "red", f"Score {score}: 紧急 should be red"
            elif label == "重要":
                assert color == "orange", f"Score {score}: 重要 should be orange"
            elif label == "一般":
                assert color == "blue", f"Score {score}: 一般 should be blue"


class TestIssueFiltering:
    """Test suite for issue filtering functionality
    
    Validates: Requirements 2.8
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.aggregator = DashboardAggregator(region="cn-north-1")
    
    def _create_issue(
        self,
        issue_id: str,
        issue_type: IssueType,
        priority_score: int,
        status: IssueStatus
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        return Issue(
            id=issue_id,
            type=issue_type,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=status,
            priority_score=priority_score,
            source="Test",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            duration_minutes=30,
            raw_data={}
        )
    
    def _create_test_issues(self) -> list:
        """Create a diverse set of test issues"""
        return [
            # Alarm issues with different priorities and statuses
            self._create_issue("alarm-1", IssueType.ALARM, 85, IssueStatus.NEW),
            self._create_issue("alarm-2", IssueType.ALARM, 60, IssueStatus.IN_PROGRESS),
            self._create_issue("alarm-3", IssueType.ALARM, 30, IssueStatus.RESOLVED),
            # Health event issues
            self._create_issue("health-1", IssueType.HEALTH_EVENT, 90, IssueStatus.NEW),
            self._create_issue("health-2", IssueType.HEALTH_EVENT, 55, IssueStatus.ACKNOWLEDGED),
            # Case issues
            self._create_issue("case-1", IssueType.CASE, 75, IssueStatus.IN_PROGRESS),
            self._create_issue("case-2", IssueType.CASE, 40, IssueStatus.NEW),
            # Cost anomaly issues
            self._create_issue("cost-1", IssueType.COST_ANOMALY, 80, IssueStatus.NEW),
            self._create_issue("cost-2", IssueType.COST_ANOMALY, 25, IssueStatus.ACKNOWLEDGED),
        ]
    
    # ==================== Filter by Type Tests ====================
    
    def test_filter_by_type_alarm(self):
        """Test filtering issues by ALARM type
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, issue_type=IssueType.ALARM)
        
        assert len(filtered) == 3
        assert all(issue.type == IssueType.ALARM for issue in filtered)
        assert {issue.id for issue in filtered} == {"alarm-1", "alarm-2", "alarm-3"}
    
    def test_filter_by_type_health_event(self):
        """Test filtering issues by HEALTH_EVENT type
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, issue_type=IssueType.HEALTH_EVENT)
        
        assert len(filtered) == 2
        assert all(issue.type == IssueType.HEALTH_EVENT for issue in filtered)
    
    def test_filter_by_type_case(self):
        """Test filtering issues by CASE type
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, issue_type=IssueType.CASE)
        
        assert len(filtered) == 2
        assert all(issue.type == IssueType.CASE for issue in filtered)
    
    def test_filter_by_type_cost_anomaly(self):
        """Test filtering issues by COST_ANOMALY type
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, issue_type=IssueType.COST_ANOMALY)
        
        assert len(filtered) == 2
        assert all(issue.type == IssueType.COST_ANOMALY for issue in filtered)
    
    # ==================== Filter by Priority Level Tests ====================
    
    def test_filter_by_priority_urgent(self):
        """Test filtering issues by '紧急' (urgent) priority level (score >= 80)
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, priority_level="紧急")
        
        # Issues with score >= 80: alarm-1 (85), health-1 (90), cost-1 (80)
        assert len(filtered) == 3
        assert all(issue.priority_score >= 80 for issue in filtered)
        assert {issue.id for issue in filtered} == {"alarm-1", "health-1", "cost-1"}
    
    def test_filter_by_priority_important(self):
        """Test filtering issues by '重要' (important) priority level (50 <= score < 80)
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, priority_level="重要")
        
        # Issues with 50 <= score < 80: alarm-2 (60), health-2 (55), case-1 (75)
        assert len(filtered) == 3
        assert all(50 <= issue.priority_score < 80 for issue in filtered)
        assert {issue.id for issue in filtered} == {"alarm-2", "health-2", "case-1"}
    
    def test_filter_by_priority_normal(self):
        """Test filtering issues by '一般' (normal) priority level (score < 50)
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, priority_level="一般")
        
        # Issues with score < 50: alarm-3 (30), case-2 (40), cost-2 (25)
        assert len(filtered) == 3
        assert all(issue.priority_score < 50 for issue in filtered)
        assert {issue.id for issue in filtered} == {"alarm-3", "case-2", "cost-2"}
    
    def test_filter_by_priority_boundary_80(self):
        """Test filtering at priority boundary score = 80
        
        Validates: Requirements 2.8
        """
        issues = [
            self._create_issue("score-79", IssueType.ALARM, 79, IssueStatus.NEW),
            self._create_issue("score-80", IssueType.ALARM, 80, IssueStatus.NEW),
            self._create_issue("score-81", IssueType.ALARM, 81, IssueStatus.NEW),
        ]
        
        urgent = self.aggregator.filter_issues(issues, priority_level="紧急")
        important = self.aggregator.filter_issues(issues, priority_level="重要")
        
        assert {i.id for i in urgent} == {"score-80", "score-81"}
        assert {i.id for i in important} == {"score-79"}
    
    def test_filter_by_priority_boundary_50(self):
        """Test filtering at priority boundary score = 50
        
        Validates: Requirements 2.8
        """
        issues = [
            self._create_issue("score-49", IssueType.ALARM, 49, IssueStatus.NEW),
            self._create_issue("score-50", IssueType.ALARM, 50, IssueStatus.NEW),
            self._create_issue("score-51", IssueType.ALARM, 51, IssueStatus.NEW),
        ]
        
        important = self.aggregator.filter_issues(issues, priority_level="重要")
        normal = self.aggregator.filter_issues(issues, priority_level="一般")
        
        assert {i.id for i in important} == {"score-50", "score-51"}
        assert {i.id for i in normal} == {"score-49"}
    
    # ==================== Filter by Status Tests ====================
    
    def test_filter_by_status_new(self):
        """Test filtering issues by NEW status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, status=IssueStatus.NEW)
        
        # NEW status: alarm-1, health-1, case-2, cost-1
        assert len(filtered) == 4
        assert all(issue.status == IssueStatus.NEW for issue in filtered)
    
    def test_filter_by_status_acknowledged(self):
        """Test filtering issues by ACKNOWLEDGED status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, status=IssueStatus.ACKNOWLEDGED)
        
        # ACKNOWLEDGED status: health-2, cost-2
        assert len(filtered) == 2
        assert all(issue.status == IssueStatus.ACKNOWLEDGED for issue in filtered)
    
    def test_filter_by_status_in_progress(self):
        """Test filtering issues by IN_PROGRESS status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, status=IssueStatus.IN_PROGRESS)
        
        # IN_PROGRESS status: alarm-2, case-1
        assert len(filtered) == 2
        assert all(issue.status == IssueStatus.IN_PROGRESS for issue in filtered)
    
    def test_filter_by_status_resolved(self):
        """Test filtering issues by RESOLVED status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues, status=IssueStatus.RESOLVED)
        
        # RESOLVED status: alarm-3
        assert len(filtered) == 1
        assert filtered[0].id == "alarm-3"
        assert filtered[0].status == IssueStatus.RESOLVED
    
    # ==================== Combined Filter Tests ====================
    
    def test_filter_by_type_and_priority(self):
        """Test filtering by both type and priority level
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Filter for urgent alarms
        filtered = self.aggregator.filter_issues(
            issues,
            issue_type=IssueType.ALARM,
            priority_level="紧急"
        )
        
        # Only alarm-1 (85) is an urgent alarm
        assert len(filtered) == 1
        assert filtered[0].id == "alarm-1"
        assert filtered[0].type == IssueType.ALARM
        assert filtered[0].priority_score >= 80
    
    def test_filter_by_type_and_status(self):
        """Test filtering by both type and status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Filter for new health events
        filtered = self.aggregator.filter_issues(
            issues,
            issue_type=IssueType.HEALTH_EVENT,
            status=IssueStatus.NEW
        )
        
        # Only health-1 is a new health event
        assert len(filtered) == 1
        assert filtered[0].id == "health-1"
    
    def test_filter_by_priority_and_status(self):
        """Test filtering by both priority level and status
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Filter for urgent issues that are new
        filtered = self.aggregator.filter_issues(
            issues,
            priority_level="紧急",
            status=IssueStatus.NEW
        )
        
        # Urgent (>=80) and NEW: alarm-1 (85), health-1 (90), cost-1 (80)
        assert len(filtered) == 3
        assert all(issue.priority_score >= 80 for issue in filtered)
        assert all(issue.status == IssueStatus.NEW for issue in filtered)
    
    def test_filter_by_all_criteria(self):
        """Test filtering by type, priority level, and status simultaneously
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Filter for important cases that are in progress
        filtered = self.aggregator.filter_issues(
            issues,
            issue_type=IssueType.CASE,
            priority_level="重要",
            status=IssueStatus.IN_PROGRESS
        )
        
        # Only case-1 (75, IN_PROGRESS) matches
        assert len(filtered) == 1
        assert filtered[0].id == "case-1"
        assert filtered[0].type == IssueType.CASE
        assert 50 <= filtered[0].priority_score < 80
        assert filtered[0].status == IssueStatus.IN_PROGRESS
    
    # ==================== Edge Cases ====================
    
    def test_filter_empty_list(self):
        """Test filtering an empty list returns empty list
        
        Validates: Requirements 2.8
        """
        filtered = self.aggregator.filter_issues(
            [],
            issue_type=IssueType.ALARM,
            priority_level="紧急",
            status=IssueStatus.NEW
        )
        
        assert filtered == []
    
    def test_filter_no_criteria(self):
        """Test filtering with no criteria returns all issues
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        filtered = self.aggregator.filter_issues(issues)
        
        assert len(filtered) == len(issues)
        assert filtered == issues
    
    def test_filter_no_matches(self):
        """Test filtering when no issues match criteria
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Filter for resolved cost anomalies (none exist)
        filtered = self.aggregator.filter_issues(
            issues,
            issue_type=IssueType.COST_ANOMALY,
            status=IssueStatus.RESOLVED
        )
        
        assert filtered == []
    
    def test_filter_preserves_original_list(self):
        """Test that filtering does not modify the original list
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        original_count = len(issues)
        original_ids = {issue.id for issue in issues}
        
        self.aggregator.filter_issues(
            issues,
            issue_type=IssueType.ALARM,
            priority_level="紧急"
        )
        
        # Original list should be unchanged
        assert len(issues) == original_count
        assert {issue.id for issue in issues} == original_ids
    
    def test_filter_invalid_priority_level_returns_all(self):
        """Test that invalid priority level returns all issues (no filtering)
        
        Validates: Requirements 2.8
        """
        issues = self._create_test_issues()
        
        # Invalid priority level should not filter anything
        filtered = self.aggregator.filter_issues(
            issues,
            priority_level="invalid_level"
        )
        
        # All issues should be returned since invalid priority doesn't match any condition
        assert len(filtered) == len(issues)


class TestDashboardAggregatorAsync:
    """Test suite for async methods of DashboardAggregator"""
    
    @pytest.fixture
    def aggregator(self):
        return DashboardAggregator(region="cn-north-1")
    
    @pytest.mark.asyncio
    async def test_aggregate_all_with_mocked_collectors(self, aggregator):
        """Test aggregate_all with mocked data collectors"""
        # Mock the alarm collector
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.return_value = [
                {
                    "name": "TestAlarm",
                    "arn": "arn:aws:cloudwatch:cn-north-1:123:alarm:TestAlarm",
                    "state": "ALARM",
                    "state_reason": "Test",
                    "namespace": "AWS/EC2",
                    "dimensions": {},
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            ]
            
            # Mock case service
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.return_value = [
                    {
                        "case_id": "case-123",
                        "display_id": "123",
                        "subject": "Test Case",
                        "status": "opened",
                        "severity_code": "normal",
                        "service_code": "test",
                        "time_created": datetime.now(timezone.utc).isoformat()
                    }
                ]
                
                # Mock billing collector
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = {
                        "current_month_cost": 1000.0,
                        "last_month_cost": 900.0,
                        "trend_percent": 11.1,
                        "forecast_cost": 1100.0
                    }
                    
                    # Mock boto3 clients for health events
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        assert isinstance(result, DashboardData)
                        assert len(result.summary_cards) == 4
                        assert len(result.issues) >= 2  # At least alarm and case
                        
                        # Check that we have cards for all types
                        card_types = [card.type for card in result.summary_cards]
                        assert "alarms" in card_types
                        assert "health_events" in card_types
                        assert "cases" in card_types
                        assert "billing" in card_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


class TestErrorIsolation:
    """Test suite for error isolation mechanism
    
    Validates: Requirements 1.5
    
    WHEN 任一数据源返回错误 THEN Dashboard SHALL 在对应卡片上显示错误状态，但不影响其他卡片的正常展示
    """
    
    @pytest.fixture
    def aggregator(self):
        return DashboardAggregator(region="cn-north-1")
    
    def _mock_successful_alarm_data(self):
        """Return mock successful alarm data"""
        return [
            {
                "name": "TestAlarm",
                "arn": "arn:aws:cloudwatch:cn-north-1:123:alarm:TestAlarm",
                "state": "ALARM",
                "state_reason": "Test reason",
                "namespace": "AWS/EC2",
                "dimensions": {"InstanceId": "i-123"},
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        ]
    
    def _mock_successful_case_data(self):
        """Return mock successful case data"""
        return [
            {
                "case_id": "case-123",
                "display_id": "123",
                "subject": "Test Case",
                "status": "opened",
                "severity_code": "normal",
                "service_code": "test",
                "time_created": datetime.now(timezone.utc).isoformat()
            }
        ]
    
    def _mock_successful_billing_data(self):
        """Return mock successful billing data"""
        return {
            "current_month_cost": 1000.0,
            "last_month_cost": 900.0,
            "trend_percent": 11.1,
            "forecast_cost": 1100.0
        }
    
    @pytest.mark.asyncio
    async def test_alarm_failure_does_not_affect_other_sources(self, aggregator):
        """Test that when alarm collection fails, other data sources still return data
        
        **Validates: Requirements 1.5**
        """
        # Mock alarm collector to raise an exception
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.side_effect = Exception("Alarm service unavailable")
            
            # Mock case service to return successful data
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.return_value = self._mock_successful_case_data()
                
                # Mock billing collector to return successful data
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = self._mock_successful_billing_data()
                    
                    # Mock boto3 clients for health events (successful)
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify error is recorded for alarms
                        assert "alarms" in result.errors
                        assert "Alarm service unavailable" in result.errors["alarms"]
                        
                        # Verify other data sources still have data
                        assert len(result.cases_raw) == 1
                        assert result.billing_data is not None
                        
                        # Verify we have summary cards for all types
                        card_types = {card.type for card in result.summary_cards}
                        assert "alarms" in card_types
                        assert "cases" in card_types
                        assert "billing" in card_types
                        assert "health_events" in card_types
                        
                        # Verify alarm card has error state
                        alarm_card = next(c for c in result.summary_cards if c.type == "alarms")
                        assert alarm_card.error is not None
                        assert alarm_card.main_value == 0
                        
                        # Verify case card is successful
                        case_card = next(c for c in result.summary_cards if c.type == "cases")
                        assert case_card.error is None
                        assert case_card.main_value == 1
    
    @pytest.mark.asyncio
    async def test_case_failure_does_not_affect_other_sources(self, aggregator):
        """Test that when case collection fails, other data sources still return data
        
        **Validates: Requirements 1.5**
        """
        # Mock alarm collector to return successful data
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.return_value = self._mock_successful_alarm_data()
            
            # Mock case service to raise an exception
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.side_effect = Exception("Case service unavailable")
                
                # Mock billing collector to return successful data
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = self._mock_successful_billing_data()
                    
                    # Mock boto3 clients for health events
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify error is recorded for cases
                        assert "cases" in result.errors
                        assert "Case service unavailable" in result.errors["cases"]
                        
                        # Verify other data sources still have data
                        assert len(result.alarms_raw) == 1
                        assert result.billing_data is not None
                        
                        # Verify case card has error state
                        case_card = next(c for c in result.summary_cards if c.type == "cases")
                        assert case_card.error is not None
                        
                        # Verify alarm card is successful
                        alarm_card = next(c for c in result.summary_cards if c.type == "alarms")
                        assert alarm_card.error is None
                        assert alarm_card.main_value == 1
    
    @pytest.mark.asyncio
    async def test_billing_failure_does_not_affect_other_sources(self, aggregator):
        """Test that when billing collection fails, other data sources still return data
        
        **Validates: Requirements 1.5**
        """
        # Mock alarm collector to return successful data
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.return_value = self._mock_successful_alarm_data()
            
            # Mock case service to return successful data
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.return_value = self._mock_successful_case_data()
                
                # Mock billing collector to raise an exception
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.side_effect = Exception("Billing service unavailable")
                    
                    # Mock boto3 clients for health events
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify error is recorded for billing
                        assert "billing" in result.errors
                        assert "Billing service unavailable" in result.errors["billing"]
                        
                        # Verify other data sources still have data
                        assert len(result.alarms_raw) == 1
                        assert len(result.cases_raw) == 1
                        
                        # Verify billing card has error state
                        billing_card = next(c for c in result.summary_cards if c.type == "billing")
                        assert billing_card.error is not None
                        
                        # Verify alarm and case cards are successful
                        alarm_card = next(c for c in result.summary_cards if c.type == "alarms")
                        assert alarm_card.error is None
                        case_card = next(c for c in result.summary_cards if c.type == "cases")
                        assert case_card.error is None
    
    @pytest.mark.asyncio
    async def test_multiple_failures_still_return_partial_results(self, aggregator):
        """Test that when multiple data sources fail, remaining sources still return data
        
        **Validates: Requirements 1.5**
        """
        # Mock alarm collector to raise an exception
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.side_effect = Exception("Alarm service unavailable")
            
            # Mock case service to raise an exception
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.side_effect = Exception("Case service unavailable")
                
                # Mock billing collector to return successful data
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = self._mock_successful_billing_data()
                    
                    # Mock boto3 clients for health events
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify errors are recorded for both failed sources
                        assert "alarms" in result.errors
                        assert "cases" in result.errors
                        
                        # Verify billing still has data
                        assert result.billing_data is not None
                        assert "billing" not in result.errors
                        
                        # Verify we still have 4 summary cards
                        assert len(result.summary_cards) == 4
                        
                        # Verify error cards have error state
                        alarm_card = next(c for c in result.summary_cards if c.type == "alarms")
                        assert alarm_card.error is not None
                        case_card = next(c for c in result.summary_cards if c.type == "cases")
                        assert case_card.error is not None
                        
                        # Verify billing card is successful
                        billing_card = next(c for c in result.summary_cards if c.type == "billing")
                        assert billing_card.error is None
    
    @pytest.mark.asyncio
    async def test_error_summary_card_contains_error_message(self, aggregator):
        """Test that error summary cards contain the error message
        
        **Validates: Requirements 1.5**
        """
        error_message = "Connection timeout after 30 seconds"
        
        # Mock alarm collector to raise an exception with specific message
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.side_effect = Exception(error_message)
            
            # Mock other services to succeed
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.return_value = []
                
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = self._mock_successful_billing_data()
                    
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify error message is in the errors dict
                        assert error_message in result.errors["alarms"]
                        
                        # Verify error message is in the summary card
                        alarm_card = next(c for c in result.summary_cards if c.type == "alarms")
                        assert alarm_card.error == error_message
                        assert alarm_card.sub_info == "加载失败"
    
    @pytest.mark.asyncio
    async def test_successful_sources_have_issues_when_others_fail(self, aggregator):
        """Test that successful data sources contribute issues even when others fail
        
        **Validates: Requirements 1.5**
        """
        # Mock alarm collector to raise an exception
        with patch.object(aggregator.alarm_collector, 'get_alarms_by_state') as mock_alarms:
            mock_alarms.side_effect = Exception("Alarm service unavailable")
            
            # Mock case service to return successful data with multiple cases
            with patch.object(aggregator.case_service, 'get_all_cases') as mock_cases:
                mock_cases.return_value = [
                    {
                        "case_id": "case-1",
                        "display_id": "1",
                        "subject": "Test Case 1",
                        "status": "opened",
                        "severity_code": "urgent",
                        "service_code": "test",
                        "time_created": datetime.now(timezone.utc).isoformat()
                    },
                    {
                        "case_id": "case-2",
                        "display_id": "2",
                        "subject": "Test Case 2",
                        "status": "pending-customer-action",
                        "severity_code": "normal",
                        "service_code": "test",
                        "time_created": datetime.now(timezone.utc).isoformat()
                    }
                ]
                
                # Mock billing collector to return data with cost anomaly
                with patch.object(aggregator.billing_collector, 'get_billing_summary') as mock_billing:
                    mock_billing.return_value = {
                        "current_month_cost": 1500.0,
                        "last_month_cost": 1000.0,
                        "trend_percent": 50.0,  # >20% triggers cost anomaly issue
                        "forecast_cost": 1800.0
                    }
                    
                    with patch('boto3.client') as mock_boto:
                        mock_health = Mock()
                        mock_health.describe_events.return_value = {"events": []}
                        mock_rds = Mock()
                        mock_rds.describe_pending_maintenance_actions.return_value = {
                            "PendingMaintenanceActions": []
                        }
                        mock_ec2 = Mock()
                        mock_ec2.describe_instance_status.return_value = {
                            "InstanceStatuses": []
                        }
                        
                        def get_client(service, **kwargs):
                            if service == "health":
                                return mock_health
                            elif service == "rds":
                                return mock_rds
                            elif service == "ec2":
                                return mock_ec2
                            return Mock()
                        
                        mock_boto.side_effect = get_client
                        
                        result = await aggregator.aggregate_all()
                        
                        # Verify we have issues from successful sources
                        # 2 cases + 1 cost anomaly (50% > 20% threshold)
                        assert len(result.issues) >= 3
                        
                        # Verify issue types
                        issue_types = {issue.type for issue in result.issues}
                        assert IssueType.CASE in issue_types
                        assert IssueType.COST_ANOMALY in issue_types
                        
                        # Verify no alarm issues (since alarms failed)
                        alarm_issues = [i for i in result.issues if i.type == IssueType.ALARM]
                        assert len(alarm_issues) == 0
    
    def test_create_error_summary_card_structure(self, aggregator):
        """Test that error summary cards have correct structure
        
        **Validates: Requirements 1.5**
        """
        card = aggregator._create_error_summary_card("alarms", "Test error")
        
        assert card.type == "alarms"
        assert card.title == "告警"
        assert card.main_value == 0
        assert card.sub_info == "加载失败"
        assert card.trend is None
        assert card.error == "Test error"
    
    def test_create_error_summary_card_all_types(self, aggregator):
        """Test error summary card creation for all data source types
        
        **Validates: Requirements 1.5**
        """
        test_cases = [
            ("alarms", "告警"),
            ("health_events", "健康事件"),
            ("cases", "案例"),
            ("billing", "成本"),
        ]
        
        for card_type, expected_title in test_cases:
            card = aggregator._create_error_summary_card(card_type, f"Error for {card_type}")
            
            assert card.type == card_type
            assert card.title == expected_title
            assert card.error == f"Error for {card_type}"
            assert card.main_value == 0
            assert card.sub_info == "加载失败"
