"""案例管理 API 路由"""
import boto3
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from ..services.case_service import get_case_service
from ..agents.case_analyzer import get_case_analyzer

router = APIRouter(prefix="/api/v1/cases", tags=["cases"])


class AutoRemindRequest(BaseModel):
    case_id: str
    enabled: bool
    interval_hours: int = 24
    region: str = "us-east-1"


class WatchModeRequest(BaseModel):
    case_id: str
    enabled: bool
    sns_topic_arn: str = ""
    region: str = "us-east-1"


class AnalyzeQualityRequest(BaseModel):
    case: dict
    region: str = "us-east-1"


@router.get("")
def list_cases(
    include_resolved: bool = Query(default=False),
    region: str = Query(default="us-east-1", description="AWS 区域，中国区域使用 cn-north-1")
):
    """列出所有案例"""
    try:
        service = get_case_service(region)
        cases = service.get_all_cases(include_resolved)
        
        # 统计
        summary = {
            "total": len(cases),
            "opened": sum(1 for c in cases if c.get("status") == "opened"),
            "pending_customer": sum(1 for c in cases if c.get("status") == "pending-customer-action"),
            "resolved": sum(1 for c in cases if c.get("status") == "resolved"),
            "needs_reminder": sum(1 for c in cases if c.get("needs_reminder"))
        }
        
        return {
            "cases": cases,
            "summary": summary,
            "region": region
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 静态路由必须放在动态路由 /{case_id} 之前
@router.get("/sns/topics")
def list_sns_topics(region: str = Query(default="us-east-1")):
    """列出可用的 SNS 主题（支持全球区域）"""
    try:
        sns = boto3.client("sns", region_name=region)
        response = sns.list_topics()
        topics = []
        for topic in response.get("Topics", []):
            arn = topic["TopicArn"]
            name = arn.split(":")[-1]
            topics.append({"arn": arn, "name": name})
        return {"topics": topics}
    except Exception as e:
        import traceback
        traceback.print_exc()
        # 返回空列表而不是抛出错误
        return {"topics": [], "error": str(e)}


@router.get("/pending/reminder")
def get_cases_needing_reminder(
    hours: int = Query(default=24),
    region: str = Query(default="us-east-1")
):
    """获取需要催促的案例"""
    try:
        service = get_case_service(region)
        cases = service.collector.get_cases_awaiting_reply(hours)
        return {"cases": cases, "count": len(cases)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/watch/status")
def get_watch_status():
    """获取看守状态"""
    service = get_case_service()
    return service.get_watch_status()


# 动态路由放在最后
@router.get("/{case_id}")
def get_case(case_id: str, region: str = Query(default="us-east-1")):
    """获取单个案例详情"""
    try:
        service = get_case_service(region)
        case = service.collector.get_case_by_id(case_id)
        if not case:
            raise HTTPException(status_code=404, detail="案例不存在")
        return case
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auto-remind")
def set_auto_remind(req: AutoRemindRequest):
    """设置自动催促"""
    try:
        service = get_case_service(req.region)
        return service.set_auto_remind(req.case_id, req.enabled, req.interval_hours)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/watch-mode")
def set_watch_mode(req: WatchModeRequest):
    """设置看守模式"""
    try:
        service = get_case_service(req.region)
        return service.set_watch_mode(req.case_id, req.enabled, req.sns_topic_arn)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-quality")
def analyze_quality(req: AnalyzeQualityRequest):
    """分析案例回复质量"""
    try:
        analyzer = get_case_analyzer()
        result = analyzer.analyze_quality(req.case)
        
        # 保存评分
        if result.get("success") and result.get("score"):
            service = get_case_service(req.region)
            service.save_quality_score(
                req.case.get("case_id"),
                result["score"],
                result["reason"]
            )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggest-reply")
def suggest_reply(req: AnalyzeQualityRequest):
    """生成回复建议"""
    try:
        analyzer = get_case_analyzer()
        return analyzer.generate_reply_suggestion(req.case)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
