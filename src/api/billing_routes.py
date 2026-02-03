"""账单分析 API 路由"""
import json
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from ..collectors.billing_collector import BillingCollector
from ..agents.billing_analyzer import get_billing_analyzer

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    lang: str = "zh"  # zh or en


@router.get("/summary")
def get_billing_summary():
    """获取账单摘要"""
    try:
        collector = BillingCollector()
        return collector.get_billing_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monthly")
def get_monthly_cost(months: int = Query(default=6)):
    """获取月度成本"""
    try:
        collector = BillingCollector()
        return {"data": collector.get_monthly_cost(months)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/daily")
def get_daily_cost(days: int = Query(default=30)):
    """获取日成本"""
    try:
        collector = BillingCollector()
        return {"data": collector.get_daily_cost(days)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/services")
def get_service_breakdown(days: int = Query(default=30)):
    """获取服务成本明细"""
    try:
        collector = BillingCollector()
        return {"data": collector.get_service_breakdown(days)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/forecast")
def get_cost_forecast(days: int = Query(default=30)):
    """获取成本预测"""
    try:
        collector = BillingCollector()
        return collector.get_cost_forecast(days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/top-resources")
def get_top_resources(days: int = Query(default=30), limit: int = Query(default=20)):
    """获取成本最高的资源"""
    try:
        collector = BillingCollector()
        return {"data": collector.get_top_cost_resources(days, limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat")
def chat_with_billing(req: ChatRequest):
    """与账单分析 Agent 对话"""
    try:
        analyzer = get_billing_analyzer(req.session_id)
        analyzer.set_language(req.lang)
        return analyzer.analyze(req.message, req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_with_billing_stream(req: ChatRequest):
    """与账单分析 Agent 对话（流式输出）"""
    analyzer = get_billing_analyzer(req.session_id)
    analyzer.set_language(req.lang)
    
    async def generate():
        try:
            async for chunk in analyzer.analyze_stream(req.message, req.session_id):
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
        analyzer = get_billing_analyzer(session_id)
        return analyzer.clear_history(session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/history")
def get_chat_history(session_id: str = Query(default="default")):
    """获取对话历史"""
    try:
        analyzer = get_billing_analyzer(session_id)
        return {"history": analyzer.get_history(session_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
