"""
Unit tests for CorrelationEngine

Tests the AI-driven correlation analysis functionality of the CorrelationEngine class.

Requirements: 3.1, 3.2, 3.5
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, patch, MagicMock

from src.agents.correlation_engine import CorrelationEngine
from src.models.dashboard_models import (
    Issue,
    IssueType,
    IssueSeverity,
    IssueStatus,
    CorrelationGroup,
)


class TestCorrelationEngineInit:
    """Test suite for CorrelationEngine initialization"""
    
    def test_init_default_time_window(self):
        """Test default time window is 30 minutes"""
        engine = CorrelationEngine()
        assert engine.time_window_minutes == 30
    
    def test_init_custom_time_window(self):
        """Test custom time window initialization"""
        engine = CorrelationEngine(time_window_minutes=60)
        assert engine.time_window_minutes == 60
    
    def test_init_agent_is_none(self):
        """Test agent is None on initialization"""
        engine = CorrelationEngine()
        assert engine.agent is None
    
    def test_set_language_zh(self):
        """Test setting language to Chinese"""
        engine = CorrelationEngine()
        engine.set_language("zh")
        assert engine._lang == "zh"
    
    def test_set_language_en(self):
        """Test setting language to English"""
        engine = CorrelationEngine()
        engine.set_language("en")
        assert engine._lang == "en"
    
    def test_set_language_invalid(self):
        """Test setting invalid language is ignored"""
        engine = CorrelationEngine()
        engine.set_language("fr")  # Invalid language
        assert engine._lang == "zh"  # Should remain default


class TestTimeWindowGrouping:
    """Test suite for time window grouping functionality
    
    Validates: Requirements 3.1
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine(time_window_minutes=30)
    
    def _create_issue(
        self,
        issue_id: str,
        created_at: datetime,
        vpc_id: str = None,
        subnet_id: str = None,
        resource_type: str = None
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        return Issue(
            id=issue_id,
            type=IssueType.ALARM,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            resource_type=resource_type,
            created_at=created_at,
            updated_at=created_at,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_group_by_time_window_empty_list(self):
        """Test grouping empty list returns empty list
        
        Validates: Requirements 3.1
        """
        groups = self.engine._group_by_time_window([])
        assert groups == []
    
    def test_group_by_time_window_single_issue(self):
        """Test grouping single issue returns single group
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [self._create_issue("issue-1", now)]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 1
        assert len(groups[0]) == 1
        assert groups[0][0].id == "issue-1"
    
    def test_group_by_time_window_within_window(self):
        """Test issues within 30 minutes are grouped together
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=10)),
            self._create_issue("issue-3", now + timedelta(minutes=20)),
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 1
        assert len(groups[0]) == 3
    
    def test_group_by_time_window_outside_window(self):
        """Test issues outside 30 minutes are in separate groups
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=45)),  # Outside window
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 2
        assert len(groups[0]) == 1
        assert len(groups[1]) == 1
    
    def test_group_by_time_window_boundary(self):
        """Test issues at exactly 30 minutes boundary
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=30)),  # Exactly at boundary
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        # At exactly 30 minutes, should still be in same group (<=)
        assert len(groups) == 1
        assert len(groups[0]) == 2
    
    def test_group_by_time_window_just_outside_boundary(self):
        """Test issues just outside 30 minutes boundary
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=31)),  # Just outside
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 2
    
    def test_group_by_time_window_multiple_groups(self):
        """Test multiple distinct time groups
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            # Group 1: 0-20 minutes
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=20)),
            # Group 2: 60-80 minutes (outside first group's window)
            self._create_issue("issue-3", now + timedelta(minutes=60)),
            self._create_issue("issue-4", now + timedelta(minutes=80)),
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 2
        assert len(groups[0]) == 2
        assert len(groups[1]) == 2
    
    def test_group_by_time_window_unsorted_input(self):
        """Test grouping works with unsorted input
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-3", now + timedelta(minutes=20)),
            self._create_issue("issue-1", now),
            self._create_issue("issue-2", now + timedelta(minutes=10)),
        ]
        
        groups = self.engine._group_by_time_window(issues)
        
        assert len(groups) == 1
        assert len(groups[0]) == 3


class TestResourceCorrelation:
    """Test suite for resource correlation analysis
    
    Validates: Requirements 3.2
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine()
    
    def _create_issue(
        self,
        issue_id: str,
        vpc_id: str = None,
        subnet_id: str = None,
        resource_type: str = None,
        issue_type: IssueType = IssueType.ALARM
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        now = datetime.now(timezone.utc)
        return Issue(
            id=issue_id,
            type=issue_type,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            resource_type=resource_type,
            created_at=now,
            updated_at=now,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_analyze_resource_correlation_same_vpc(self):
        """Test resource correlation detection for same VPC
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123"),
            self._create_issue("issue-2", vpc_id="vpc-123"),
        ]
        
        correlation = self.engine._analyze_resource_correlation(issues)
        
        assert correlation is not None
        assert "VPC" in correlation
        assert "vpc-123" in correlation
    
    def test_analyze_resource_correlation_same_subnet(self):
        """Test resource correlation detection for same subnet
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", subnet_id="subnet-456"),
            self._create_issue("issue-2", subnet_id="subnet-456"),
        ]
        
        correlation = self.engine._analyze_resource_correlation(issues)
        
        assert correlation is not None
        assert "子网" in correlation
        assert "subnet-456" in correlation
    
    def test_analyze_resource_correlation_ec2_rds_no_resource_correlation(self):
        """Test that EC2-RDS without shared VPC/subnet is not a resource correlation
        
        Note: Service dependency (EC2-RDS) is handled by _analyze_service_dependency,
        not _analyze_resource_correlation. This test verifies that resource correlation
        only detects shared VPC/subnet, not service dependencies.
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", resource_type="EC2"),
            self._create_issue("issue-2", resource_type="RDS"),
        ]
        
        # Resource correlation should be None since there's no shared VPC/subnet
        correlation = self.engine._analyze_resource_correlation(issues)
        
        # EC2-RDS dependency is detected by _analyze_service_dependency, not here
        assert correlation is None
    
    def test_analyze_service_dependency_ec2_rds(self):
        """Test service dependency detection for EC2 and RDS
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", resource_type="EC2"),
            self._create_issue("issue-2", resource_type="RDS"),
        ]
        
        correlation = self.engine._analyze_service_dependency(issues)
        
        assert correlation is not None
        assert "EC2" in correlation and "RDS" in correlation
    
    def test_analyze_resource_correlation_no_correlation(self):
        """Test no correlation when issues have different resources
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-111"),
            self._create_issue("issue-2", vpc_id="vpc-222"),
        ]
        
        correlation = self.engine._analyze_resource_correlation(issues)
        
        # Different VPCs, no single shared resource
        assert correlation is None or "VPC" not in correlation
    
    def test_analyze_resource_correlation_empty_list(self):
        """Test resource correlation with empty list
        
        Validates: Requirements 3.2
        """
        correlation = self.engine._analyze_resource_correlation([])
        assert correlation is None
    
    def test_determine_correlation_type_resource(self):
        """Test correlation type determination for resource correlation
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123"),
            self._create_issue("issue-2", vpc_id="vpc-123"),
        ]
        
        correlation_type = self.engine._determine_correlation_type(issues)
        
        assert correlation_type == "resource"
    
    def test_determine_correlation_type_dependency(self):
        """Test correlation type determination for service dependency
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1", resource_type="EC2"),
            self._create_issue("issue-2", resource_type="RDS"),
        ]
        
        correlation_type = self.engine._determine_correlation_type(issues)
        
        assert correlation_type == "dependency"
    
    def test_determine_correlation_type_time(self):
        """Test correlation type determination defaults to time
        
        Validates: Requirements 3.2
        """
        issues = [
            self._create_issue("issue-1"),
            self._create_issue("issue-2"),
        ]
        
        correlation_type = self.engine._determine_correlation_type(issues)
        
        assert correlation_type == "time"


class TestRootCauseAnalysis:
    """Test suite for root cause analysis generation
    
    Validates: Requirements 3.5
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine()
    
    def _create_issue(
        self,
        issue_id: str,
        vpc_id: str = None,
        resource_type: str = None,
        severity: IssueSeverity = IssueSeverity.MEDIUM
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        now = datetime.now(timezone.utc)
        return Issue(
            id=issue_id,
            type=IssueType.ALARM,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=severity,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            vpc_id=vpc_id,
            resource_type=resource_type,
            created_at=now,
            updated_at=now,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_rule_based_root_cause_analysis_resource_zh(self):
        """Test rule-based root cause analysis for resource correlation in Chinese
        
        Validates: Requirements 3.5
        """
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123"),
            self._create_issue("issue-2", vpc_id="vpc-123"),
        ]
        
        analysis = self.engine._rule_based_root_cause_analysis(issues, "resource", "zh")
        
        assert "根因" in analysis
        assert "网络" in analysis or "基础设施" in analysis
        assert "调查" in analysis
    
    def test_rule_based_root_cause_analysis_resource_en(self):
        """Test rule-based root cause analysis for resource correlation in English
        
        Validates: Requirements 3.5
        """
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123"),
            self._create_issue("issue-2", vpc_id="vpc-123"),
        ]
        
        analysis = self.engine._rule_based_root_cause_analysis(issues, "resource", "en")
        
        assert "Root Cause" in analysis
        assert "network" in analysis.lower() or "infrastructure" in analysis.lower()
        assert "Investigation" in analysis
    
    def test_rule_based_root_cause_analysis_dependency_zh(self):
        """Test rule-based root cause analysis for dependency correlation in Chinese
        
        Validates: Requirements 3.5
        """
        issues = [
            self._create_issue("issue-1", resource_type="EC2"),
            self._create_issue("issue-2", resource_type="RDS"),
        ]
        
        analysis = self.engine._rule_based_root_cause_analysis(issues, "dependency", "zh")
        
        assert "根因" in analysis
        assert "EC2" in analysis or "RDS" in analysis or "数据库" in analysis
    
    def test_rule_based_root_cause_analysis_time_zh(self):
        """Test rule-based root cause analysis for time correlation in Chinese
        
        Validates: Requirements 3.5
        """
        issues = [
            self._create_issue("issue-1"),
            self._create_issue("issue-2"),
        ]
        
        analysis = self.engine._rule_based_root_cause_analysis(issues, "time", "zh")
        
        assert "根因" in analysis
        assert "级联" in analysis or "触发" in analysis
    
    def test_rule_based_root_cause_analysis_high_severity(self):
        """Test root cause analysis includes priority guidance for high severity
        
        Validates: Requirements 3.5
        """
        issues = [
            self._create_issue("issue-1", severity=IssueSeverity.CRITICAL),
            self._create_issue("issue-2", severity=IssueSeverity.HIGH),
        ]
        
        analysis = self.engine._rule_based_root_cause_analysis(issues, "time", "zh")
        
        assert "优先" in analysis


class TestAnalyzeCorrelations:
    """Test suite for the main analyze_correlations method
    
    Validates: Requirements 3.1, 3.2, 3.5
    """
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine()
    
    def _create_issue(
        self,
        issue_id: str,
        created_at: datetime,
        vpc_id: str = None,
        subnet_id: str = None,
        resource_type: str = None,
        issue_type: IssueType = IssueType.ALARM
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        return Issue(
            id=issue_id,
            type=issue_type,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            resource_type=resource_type,
            created_at=created_at,
            updated_at=created_at,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_analyze_correlations_empty_list(self):
        """Test analyzing empty list returns empty list
        
        Validates: Requirements 3.1
        """
        groups = self.engine.analyze_correlations([])
        assert groups == []
    
    def test_analyze_correlations_single_issue(self):
        """Test analyzing single issue returns no correlations
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [self._create_issue("issue-1", now)]
        
        groups = self.engine.analyze_correlations(issues)
        
        # Single issue cannot form a correlation group
        assert groups == []
    
    def test_analyze_correlations_two_related_issues(self):
        """Test analyzing two related issues creates correlation group
        
        Validates: Requirements 3.1, 3.2
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now, vpc_id="vpc-123"),
            self._create_issue("issue-2", now + timedelta(minutes=10), vpc_id="vpc-123"),
        ]
        
        groups = self.engine.analyze_correlations(issues)
        
        assert len(groups) >= 1
        assert len(groups[0].issues) == 2
    
    def test_analyze_correlations_returns_correlation_group_model(self):
        """Test that analyze_correlations returns CorrelationGroup objects
        
        Validates: Requirements 3.1, 3.2, 3.5
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now, vpc_id="vpc-123"),
            self._create_issue("issue-2", now + timedelta(minutes=10), vpc_id="vpc-123"),
        ]
        
        groups = self.engine.analyze_correlations(issues)
        
        assert len(groups) >= 1
        group = groups[0]
        
        # Verify CorrelationGroup structure
        assert isinstance(group, CorrelationGroup)
        assert group.id is not None
        assert len(group.issues) >= 2
        assert group.correlation_type in ["resource", "time", "dependency"]
        assert group.summary is not None
        assert group.root_cause_analysis is not None
        assert 0 <= group.confidence <= 1
        assert group.created_at is not None
    
    def test_analyze_correlations_language_zh(self):
        """Test analyze_correlations generates Chinese content
        
        Validates: Requirements 3.5
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now, vpc_id="vpc-123"),
            self._create_issue("issue-2", now + timedelta(minutes=10), vpc_id="vpc-123"),
        ]
        
        groups = self.engine.analyze_correlations(issues, lang="zh")
        
        assert len(groups) >= 1
        # Chinese content should contain Chinese characters
        assert any(ord(c) > 127 for c in groups[0].summary)
    
    def test_analyze_correlations_language_en(self):
        """Test analyze_correlations generates English content
        
        Validates: Requirements 3.5
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now, vpc_id="vpc-123"),
            self._create_issue("issue-2", now + timedelta(minutes=10), vpc_id="vpc-123"),
        ]
        
        groups = self.engine.analyze_correlations(issues, lang="en")
        
        assert len(groups) >= 1
        # English content should contain English words (not primarily Chinese)
        summary = groups[0].summary
        # Check that summary contains expected English keywords
        assert "issue" in summary.lower() or "related" in summary.lower() or "infrastructure" in summary.lower()
    
    def test_analyze_correlations_unrelated_issues(self):
        """Test analyzing unrelated issues (different time windows, no shared resources)
        
        Validates: Requirements 3.1
        """
        now = datetime.now(timezone.utc)
        issues = [
            self._create_issue("issue-1", now, vpc_id="vpc-111"),
            self._create_issue("issue-2", now + timedelta(hours=2), vpc_id="vpc-222"),
        ]
        
        groups = self.engine.analyze_correlations(issues)
        
        # Issues are in different time windows and have no shared resources
        # Should not form a correlation group
        assert len(groups) == 0


class TestConfidenceCalculation:
    """Test suite for confidence score calculation"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine()
    
    def _create_issue(
        self,
        issue_id: str,
        vpc_id: str = None,
        subnet_id: str = None
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        now = datetime.now(timezone.utc)
        return Issue(
            id=issue_id,
            type=IssueType.ALARM,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            created_at=now,
            updated_at=now,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_calculate_confidence_empty_list(self):
        """Test confidence is 0 for empty list"""
        confidence = self.engine._calculate_confidence([], "time")
        assert confidence == 0.0
    
    def test_calculate_confidence_bounds(self):
        """Test confidence is always between 0 and 1"""
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123", subnet_id="subnet-456"),
            self._create_issue("issue-2", vpc_id="vpc-123", subnet_id="subnet-456"),
            self._create_issue("issue-3", vpc_id="vpc-123", subnet_id="subnet-456"),
            self._create_issue("issue-4", vpc_id="vpc-123", subnet_id="subnet-456"),
            self._create_issue("issue-5", vpc_id="vpc-123", subnet_id="subnet-456"),
        ]
        
        confidence = self.engine._calculate_confidence(issues, "resource")
        
        assert 0 <= confidence <= 1
    
    def test_calculate_confidence_resource_higher_than_time(self):
        """Test resource correlation has higher confidence than time"""
        issues = [
            self._create_issue("issue-1", vpc_id="vpc-123"),
            self._create_issue("issue-2", vpc_id="vpc-123"),
        ]
        
        resource_confidence = self.engine._calculate_confidence(issues, "resource")
        time_confidence = self.engine._calculate_confidence(issues, "time")
        
        assert resource_confidence > time_confidence
    
    def test_calculate_confidence_more_issues_higher(self):
        """Test more issues result in higher confidence"""
        issues_2 = [
            self._create_issue("issue-1"),
            self._create_issue("issue-2"),
        ]
        issues_4 = [
            self._create_issue("issue-1"),
            self._create_issue("issue-2"),
            self._create_issue("issue-3"),
            self._create_issue("issue-4"),
        ]
        
        confidence_2 = self.engine._calculate_confidence(issues_2, "time")
        confidence_4 = self.engine._calculate_confidence(issues_4, "time")
        
        assert confidence_4 > confidence_2


class TestSummaryGeneration:
    """Test suite for summary generation"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = CorrelationEngine()
    
    def _create_issue(
        self,
        issue_id: str,
        issue_type: IssueType = IssueType.ALARM
    ) -> Issue:
        """Helper to create an issue with specific attributes"""
        now = datetime.now(timezone.utc)
        return Issue(
            id=issue_id,
            type=issue_type,
            title=f"Test Issue {issue_id}",
            description="Test description",
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.NEW,
            priority_score=50,
            source="Test",
            created_at=now,
            updated_at=now,
            duration_minutes=30,
            raw_data={}
        )
    
    def test_generate_summary_zh_resource(self):
        """Test Chinese summary for resource correlation"""
        issues = [
            self._create_issue("issue-1", IssueType.ALARM),
            self._create_issue("issue-2", IssueType.HEALTH_EVENT),
        ]
        
        summary = self.engine._generate_summary(issues, "resource", "同一 VPC", "zh")
        
        assert "2" in summary
        assert "相关问题" in summary
    
    def test_generate_summary_en_resource(self):
        """Test English summary for resource correlation"""
        issues = [
            self._create_issue("issue-1", IssueType.ALARM),
            self._create_issue("issue-2", IssueType.HEALTH_EVENT),
        ]
        
        summary = self.engine._generate_summary(issues, "resource", "Same VPC", "en")
        
        assert "2" in summary
        assert "related issues" in summary.lower()
    
    def test_generate_summary_includes_issue_types(self):
        """Test summary includes issue types"""
        issues = [
            self._create_issue("issue-1", IssueType.ALARM),
            self._create_issue("issue-2", IssueType.CASE),
        ]
        
        summary = self.engine._generate_summary(issues, "time", None, "zh")
        
        assert "alarm" in summary or "case" in summary
