"""Dashboard API 路由

运维驾驶舱 API 路由，提供统一的运维数据聚合和问题管理接口。

Requirements: 1.1-1.6, 2.1-2.8, 3.1-3.6, 4.1-4.6
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..models.dashboard_models import (
    Issue,
    IssueType,
    IssueStatus,
    IssueState,
    SummaryCard,
    DashboardOverview,
    CorrelationGroup,
    StateChange,
)
from ..services.dashboard_aggregator import DashboardAggregator
from ..services.issue_state_service import get_issue_state_service
from ..agents.correlation_engine import CorrelationEngine


router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


# ========== Request/Response Models ==========

class UpdateStatusRequest(BaseModel):
    """更新问题状态请求"""
    status: str
    operator: str
    comment: Optional[str] = None


class IssueListResponse(BaseModel):
    """问题列表响应"""
    issues: List[Issue]
    total: int
    filtered_count: int


class IssueDetail(BaseModel):
    """问题详情响应"""
    issue: Issue
    state: Optional[IssueState] = None
    priority_label: str
    priority_color: str


class CorrelationResponse(BaseModel):
    """关联分析响应"""
    correlations: List[CorrelationGroup]
    total_groups: int
    total_correlated_issues: int


# ========== Helper Functions ==========

def _get_aggregator(region: str, lang: str = "zh") -> DashboardAggregator:
    """获取 DashboardAggregator 实例"""
    return DashboardAggregator(region=region, lang=lang)


def _get_correlation_engine() -> CorrelationEngine:
    """获取 CorrelationEngine 实例"""
    return CorrelationEngine()


# ========== API Endpoints ==========

@router.get("/overview", response_model=DashboardOverview)
async def get_dashboard_overview(
    region: str = Query(default="cn-north-1", description="AWS 区域"),
    lang: str = Query(default="zh", description="语言 (zh/en)")
):
    """获取驾驶舱概览数据
    
    聚合所有数据源（告警、健康事件、案例、成本）的摘要信息，
    并进行 AI 关联分析。
    
    Requirements: 1.1-1.6, 2.1-2.8, 3.1-3.6
    """
    try:
        aggregator = _get_aggregator(region, lang)
        correlation_engine = _get_correlation_engine()
        issue_state_service = get_issue_state_service()
        
        # 聚合所有数据源
        dashboard_data = await aggregator.aggregate_all()
        
        # 获取问题列表并应用状态
        issues = dashboard_data.issues
        
        # 应用持久化的状态
        for issue in issues:
            state = issue_state_service.get_state(issue.id)
            if state:
                issue.status = state.status
        
        # 按优先级排序
        sorted_issues = aggregator.sort_issues_by_priority(issues)
        
        # 进行关联分析
        try:
            correlations = correlation_engine.analyze_correlations(sorted_issues, lang)
        except Exception:
            # 关联分析失败时回退到空列表 (Requirement 3.6)
            correlations = []
        
        return DashboardOverview(
            summary_cards=dashboard_data.summary_cards,
            issues=sorted_issues,
            correlations=correlations,
            last_updated=datetime.now(timezone.utc)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/issues", response_model=IssueListResponse)
async def get_issues(
    region: str = Query(default="cn-north-1", description="AWS 区域"),
    issue_type: Optional[str] = Query(default=None, description="问题类型筛选 (alarm, health_event, case, cost_anomaly)"),
    priority: Optional[str] = Query(default=None, description="优先级筛选 (紧急, 重要, 一般)"),
    status: Optional[str] = Query(default=None, description="状态筛选 (new, acknowledged, in_progress, resolved)"),
    lang: str = Query(default="zh", description="语言 (zh/en)")
):
    """获取问题列表（支持筛选）
    
    返回所有问题项，支持按类型、优先级、状态进行筛选。
    
    Requirements: 2.1-2.8
    """
    try:
        aggregator = _get_aggregator(region, lang)
        issue_state_service = get_issue_state_service()
        
        # 聚合所有数据源
        dashboard_data = await aggregator.aggregate_all()
        issues = dashboard_data.issues
        
        # 应用持久化的状态
        for issue in issues:
            state = issue_state_service.get_state(issue.id)
            if state:
                issue.status = state.status
        
        # 按优先级排序
        sorted_issues = aggregator.sort_issues_by_priority(issues)
        total = len(sorted_issues)
        
        # 应用筛选条件
        filtered_issues = sorted_issues
        
        # 按类型筛选
        if issue_type:
            try:
                type_enum = IssueType(issue_type)
                filtered_issues = aggregator.filter_issues(
                    filtered_issues, 
                    issue_type=type_enum
                )
            except ValueError:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid issue_type: {issue_type}. Valid values: {[t.value for t in IssueType]}"
                )
        
        # 按优先级筛选
        if priority:
            filtered_issues = aggregator.filter_issues(
                filtered_issues,
                priority_level=priority
            )
        
        # 按状态筛选
        if status:
            try:
                status_enum = IssueStatus(status)
                filtered_issues = aggregator.filter_issues(
                    filtered_issues,
                    status=status_enum
                )
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status: {status}. Valid values: {[s.value for s in IssueStatus]}"
                )
        
        return IssueListResponse(
            issues=filtered_issues,
            total=total,
            filtered_count=len(filtered_issues)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/issues/{issue_id}", response_model=IssueDetail)
async def get_issue_detail(
    issue_id: str,
    region: str = Query(default="cn-north-1", description="AWS 区域"),
    lang: str = Query(default="zh", description="语言 (zh/en)")
):
    """获取问题详情
    
    返回单个问题的详细信息，包括状态历史记录。
    
    Requirements: 4.6
    """
    try:
        aggregator = _get_aggregator(region, lang)
        issue_state_service = get_issue_state_service()
        
        # 聚合所有数据源
        dashboard_data = await aggregator.aggregate_all()
        
        # 查找指定问题
        issue = None
        for i in dashboard_data.issues:
            if i.id == issue_id:
                issue = i
                break
        
        if not issue:
            raise HTTPException(status_code=404, detail=f"Issue not found: {issue_id}")
        
        # 获取状态信息
        state = issue_state_service.get_state(issue_id)
        if state:
            issue.status = state.status
        
        # 获取优先级标签和颜色
        priority_label = aggregator.get_priority_label(issue.priority_score)
        priority_color = aggregator.get_priority_color(issue.priority_score)
        
        return IssueDetail(
            issue=issue,
            state=state,
            priority_label=priority_label,
            priority_color=priority_color
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/issues/{issue_id}/status", response_model=IssueState)
async def update_issue_status(
    issue_id: str,
    req: UpdateStatusRequest,
    region: str = Query(default="cn-north-1", description="AWS 区域")
):
    """更新问题状态
    
    更新问题的状态，并记录状态变更历史。
    
    Requirements: 4.1, 4.2, 4.3
    """
    try:
        issue_state_service = get_issue_state_service()
        
        # 验证状态值
        try:
            IssueStatus(req.status)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status: {req.status}. Valid values: {[s.value for s in IssueStatus]}"
            )
        
        # 更新状态
        updated_state = issue_state_service.update_state(
            issue_id=issue_id,
            status=req.status,
            operator=req.operator,
            comment=req.comment
        )
        
        return updated_state
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/correlations", response_model=CorrelationResponse)
async def get_correlations(
    region: str = Query(default="cn-north-1", description="AWS 区域"),
    lang: str = Query(default="zh", description="语言 (zh/en)")
):
    """获取关联分析结果
    
    对当前所有问题进行 AI 关联分析，返回关联组列表。
    
    Requirements: 3.1-3.6
    """
    try:
        aggregator = _get_aggregator(region, lang)
        correlation_engine = _get_correlation_engine()
        issue_state_service = get_issue_state_service()
        
        # 聚合所有数据源
        dashboard_data = await aggregator.aggregate_all()
        issues = dashboard_data.issues
        
        # 应用持久化的状态
        for issue in issues:
            state = issue_state_service.get_state(issue.id)
            if state:
                issue.status = state.status
        
        # 按优先级排序
        sorted_issues = aggregator.sort_issues_by_priority(issues)
        
        # 进行关联分析
        try:
            correlations = correlation_engine.analyze_correlations(sorted_issues, lang)
        except Exception:
            # 关联分析失败时回退到空列表 (Requirement 3.6)
            correlations = []
        
        # 计算关联问题总数
        total_correlated_issues = sum(len(g.issues) for g in correlations)
        
        return CorrelationResponse(
            correlations=correlations,
            total_groups=len(correlations),
            total_correlated_issues=total_correlated_issues
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
