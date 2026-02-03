"""健康通知 API 路由"""
import json
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from ..agents.health_agent import get_health_agent

router = APIRouter(prefix="/api/v1/health", tags=["health"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    region: str = "us-east-1"
    lang: str = "zh"  # zh or en


@router.post("/chat")
def chat_with_health(req: ChatRequest):
    """与健康通知 Agent 对话"""
    try:
        agent = get_health_agent(req.session_id)
        agent.set_region(req.region)
        agent.set_language(req.lang)
        return agent.analyze(req.message, req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_with_health_stream(req: ChatRequest):
    """与健康通知 Agent 对话（流式输出）"""
    agent = get_health_agent(req.session_id)
    agent.set_region(req.region)
    agent.set_language(req.lang)
    
    async def generate():
        try:
            async for chunk in agent.analyze_stream(req.message, req.session_id):
                encoded = json.dumps(chunk, ensure_ascii=False)
                yield f"data: {encoded}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: [ERROR] {str(e)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Content-Type": "text/event-stream; charset=utf-8"
        }
    )


@router.post("/chat/clear")
def clear_chat_history(session_id: str = Query(default="default")):
    """清除对话历史"""
    try:
        agent = get_health_agent(session_id)
        return agent.clear_history(session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/history")
def get_chat_history(session_id: str = Query(default="default")):
    """获取对话历史"""
    try:
        agent = get_health_agent(session_id)
        return {"history": agent.get_history(session_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
def get_health_summary(region: str = Query(default="us-east-1")):
    """获取健康状态摘要（快速查看）"""
    try:
        import boto3
        
        result = {
            "rds_maintenance": [],
            "ec2_events": [],
            "health_events": []
        }
        
        # 获取 RDS 待维护
        try:
            rds = boto3.client("rds", region_name=region)
            rds_response = rds.describe_pending_maintenance_actions()
            for action in rds_response.get("PendingMaintenanceActions", []):
                resource = action.get("ResourceIdentifier", "").split(":")[-1]
                for detail in action.get("PendingMaintenanceActionDetails", []):
                    result["rds_maintenance"].append({
                        "resource": resource,
                        "action": detail.get("Action"),
                        "description": detail.get("Description"),
                        "auto_apply_date": detail.get("AutoAppliedAfterDate").isoformat() if detail.get("AutoAppliedAfterDate") else None,
                        "forced_apply_date": detail.get("ForcedApplyDate").isoformat() if detail.get("ForcedApplyDate") else None
                    })
        except Exception as e:
            print(f"获取 RDS 维护失败: {e}")
        
        # 获取 EC2 计划事件
        try:
            ec2 = boto3.client("ec2", region_name=region)
            ec2_response = ec2.describe_instance_status(IncludeAllInstances=True)
            for status in ec2_response.get("InstanceStatuses", []):
                events = status.get("Events", [])
                if events:
                    for event in events:
                        result["ec2_events"].append({
                            "instance_id": status["InstanceId"],
                            "code": event.get("Code"),
                            "description": event.get("Description"),
                            "not_before": event.get("NotBefore").isoformat() if event.get("NotBefore") else None,
                            "not_after": event.get("NotAfter").isoformat() if event.get("NotAfter") else None
                        })
        except Exception as e:
            print(f"获取 EC2 事件失败: {e}")
        
        # 尝试获取 Health API（需要 Business Support）
        try:
            health = boto3.client("health", region_name="us-east-1")
            health_response = health.describe_events(
                filter={"eventStatusCodes": ["open", "upcoming"]}
            )
            for event in health_response.get("events", [])[:10]:
                result["health_events"].append({
                    "service": event.get("service"),
                    "event_type": event.get("eventTypeCode"),
                    "region": event.get("region"),
                    "status": event.get("statusCode"),
                    "category": event.get("eventTypeCategory"),
                    "start_time": event.get("startTime").isoformat() if event.get("startTime") else None
                })
        except Exception as e:
            if "SubscriptionRequiredException" not in str(e):
                print(f"获取 Health 事件失败: {e}")
        
        # 计算总数
        result["total_count"] = (
            len(result["rds_maintenance"]) + 
            len(result["ec2_events"]) + 
            len(result["health_events"])
        )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
