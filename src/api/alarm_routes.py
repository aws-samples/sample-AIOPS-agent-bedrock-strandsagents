"""CloudWatch 告警 API 路由"""
import boto3
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from ..collectors.alarm_collector import AlarmCollector
from ..services.alarm_monitor_service import get_monitor_service

router = APIRouter(prefix="/api/v1/alarms", tags=["alarms"])


class StartMonitorRequest(BaseModel):
    sns_topic_arn: Optional[str] = None


class AnalyzeAlarmRequest(BaseModel):
    alarm: dict
    sns_topic_arn: Optional[str] = None


@router.get("")
def list_alarms(
    region: str = Query(default="cn-north-1"),
    state: str = Query(default=None, description="过滤状态: ALARM, OK, INSUFFICIENT_DATA")
):
    """列出所有告警"""
    try:
        collector = AlarmCollector(region=region)
        if state:
            alarms = collector.get_alarms_by_state(state)
        else:
            alarms = collector.get_all_alarms()
        
        # 统计
        summary = {"ALARM": 0, "OK": 0, "INSUFFICIENT_DATA": 0}
        for alarm in alarms:
            s = alarm["state"]
            if s in summary:
                summary[s] += 1
        
        return {
            "alarms": alarms,
            "total": len(alarms),
            "summary": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/resource/{resource_id}")
def get_resource_alarms(
    resource_id: str,
    region: str = Query(default="cn-north-1")
):
    """获取特定资源的告警"""
    try:
        collector = AlarmCollector(region=region)
        alarms = collector.get_alarms_for_resource(resource_id)
        return {"resource_id": resource_id, "alarms": alarms}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resources")
def get_resources_alarms(
    resource_ids: list[str],
    region: str = Query(default="cn-north-1")
):
    """批量获取多个资源的告警"""
    try:
        collector = AlarmCollector(region=region)
        result = collector.get_alarms_for_resources(resource_ids)
        return {"alarms_by_resource": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
def get_alarm_summary(region: str = Query(default="cn-north-1")):
    """获取告警摘要"""
    try:
        collector = AlarmCollector(region=region)
        alarms = collector.get_all_alarms()
        
        summary = {
            "total": len(alarms),
            "by_state": {"ALARM": 0, "OK": 0, "INSUFFICIENT_DATA": 0},
            "by_namespace": {},
            "alarming": []
        }
        
        for alarm in alarms:
            state = alarm["state"]
            namespace = alarm.get("namespace", "Composite")
            
            if state in summary["by_state"]:
                summary["by_state"][state] += 1
            
            if namespace not in summary["by_namespace"]:
                summary["by_namespace"][namespace] = 0
            summary["by_namespace"][namespace] += 1
            
            if state == "ALARM":
                summary["alarming"].append({
                    "name": alarm["name"],
                    "namespace": namespace,
                    "reason": alarm.get("state_reason", "")[:100]
                })
        
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 告警自动分析 ==========

@router.get("/monitor/status")
def get_monitor_status(region: str = Query(default="cn-north-1")):
    """获取告警监控状态"""
    service = get_monitor_service(region)
    return service.get_status()


@router.post("/monitor/start")
def start_monitor(
    req: StartMonitorRequest,
    region: str = Query(default="cn-north-1")
):
    """启动告警自动分析监控"""
    try:
        service = get_monitor_service(region)
        result = service.start(sns_topic_arn=req.sns_topic_arn)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/monitor/stop")
def stop_monitor(region: str = Query(default="cn-north-1")):
    """停止告警自动分析监控"""
    service = get_monitor_service(region)
    return service.stop()


@router.post("/analyze")
def analyze_alarm(
    req: AnalyzeAlarmRequest,
    region: str = Query(default="cn-north-1")
):
    """手动分析单个告警"""
    try:
        service = get_monitor_service(region)
        if req.sns_topic_arn:
            service.sns_topic_arn = req.sns_topic_arn
        result = service.analyze_alarm_now(req.alarm)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analysis/history")
def get_analysis_history(
    region: str = Query(default="cn-north-1"),
    limit: int = Query(default=20)
):
    """获取分析历史"""
    service = get_monitor_service(region)
    return {"history": service.get_analysis_history(limit)}


@router.get("/sns/topics")
def list_sns_topics(region: str = Query(default="cn-north-1")):
    """列出可用的 SNS 主题"""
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
        raise HTTPException(status_code=500, detail=str(e))
