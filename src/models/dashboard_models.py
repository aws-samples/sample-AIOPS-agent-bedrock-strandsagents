"""
Dashboard Models for Ops Dashboard

This module defines the Pydantic models for the Ops Dashboard feature,
including Issue types, states, correlation groups, and dashboard overview.

Requirements: 2.4, 4.1
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class IssueType(str, Enum):
    """问题类型枚举
    
    Defines the types of issues that can be displayed in the dashboard.
    """
    ALARM = "alarm"
    HEALTH_EVENT = "health_event"
    CASE = "case"
    COST_ANOMALY = "cost_anomaly"


class IssueSeverity(str, Enum):
    """问题严重性枚举
    
    Defines the severity levels for issues.
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IssueStatus(str, Enum):
    """问题状态枚举
    
    Defines the status values for issue lifecycle tracking.
    Validates: Requirements 4.1
    """
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class Issue(BaseModel):
    """统一问题模型
    
    Represents a unified issue from various data sources (alarms, health events,
    cases, cost anomalies).
    
    Validates: Requirements 2.4
    """
    id: str = Field(..., description="唯一标识符")
    type: IssueType = Field(..., description="问题类型")
    title: str = Field(..., description="问题标题")
    description: str = Field(..., description="问题描述")
    severity: IssueSeverity = Field(..., description="严重性")
    status: IssueStatus = Field(..., description="当前状态")
    priority_score: int = Field(..., ge=0, le=100, description="优先级分数 (0-100)")
    source: str = Field(..., description="来源（如 CloudWatch, Health API）")
    resource_id: Optional[str] = Field(None, description="关联资源 ID")
    resource_type: Optional[str] = Field(None, description="资源类型")
    vpc_id: Optional[str] = Field(None, description="VPC ID（用于关联分析）")
    subnet_id: Optional[str] = Field(None, description="子网 ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    duration_minutes: int = Field(..., ge=0, description="持续时间（分钟）")
    raw_data: Dict[str, Any] = Field(default_factory=dict, description="原始数据")


class StateChange(BaseModel):
    """状态变更记录
    
    Records a single state change in an issue's lifecycle.
    """
    from_status: IssueStatus = Field(..., description="变更前状态")
    to_status: IssueStatus = Field(..., description="变更后状态")
    changed_at: datetime = Field(..., description="变更时间")
    changed_by: str = Field(..., description="操作人")
    comment: Optional[str] = Field(None, description="变更备注")


class IssueState(BaseModel):
    """问题状态管理模型
    
    Manages the current state and history of an issue.
    Validates: Requirements 4.1
    """
    issue_id: str = Field(..., description="问题 ID")
    status: IssueStatus = Field(..., description="当前状态")
    updated_at: datetime = Field(..., description="最后更新时间")
    updated_by: str = Field(..., description="最后更新人")
    history: List[StateChange] = Field(default_factory=list, description="状态变更历史")


class CorrelationGroup(BaseModel):
    """关联组模型
    
    Represents a group of correlated issues identified by the AI correlation engine.
    """
    id: str = Field(..., description="关联组 ID")
    issues: List[Issue] = Field(..., description="组内问题列表")
    correlation_type: str = Field(..., description="关联类型（resource/time/dependency）")
    summary: str = Field(..., description="关联摘要")
    root_cause_analysis: str = Field(..., description="AI 生成的根因分析")
    confidence: float = Field(..., ge=0, le=1, description="置信度 (0-1)")
    created_at: datetime = Field(..., description="创建时间")


class SummaryCard(BaseModel):
    """摘要卡片模型
    
    Represents a summary card displayed on the dashboard overview.
    """
    type: str = Field(..., description="卡片类型")
    title: str = Field(..., description="标题")
    main_value: int = Field(..., description="主要数值")
    sub_info: str = Field(..., description="附加信息")
    trend: Optional[str] = Field(None, description="趋势（up/down/stable）")
    error: Optional[str] = Field(None, description="错误信息")


class DashboardOverview(BaseModel):
    """驾驶舱概览响应模型
    
    The main response model for the dashboard overview API.
    """
    summary_cards: List[SummaryCard] = Field(..., description="摘要卡片列表")
    issues: List[Issue] = Field(..., description="问题列表")
    correlations: List[CorrelationGroup] = Field(..., description="关联组列表")
    last_updated: datetime = Field(..., description="最后更新时间")
