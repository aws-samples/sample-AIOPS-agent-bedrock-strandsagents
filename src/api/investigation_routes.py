"""事件调查 API 路由"""
import asyncio
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from ..agents.investigation_agent import get_investigation_agent
from ..services.case_service import get_case_service

router = APIRouter(prefix="/api/v1/investigation", tags=["investigation"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    region: str = "cn-north-1"
    lang: str = "zh"  # zh or en


class CreateCaseRequest(BaseModel):
    session_id: str = "default"
    subject: str
    severity: str = "normal"
    service_code: str = "general-info"


@router.post("/chat")
def chat_with_investigation(req: ChatRequest):
    """与事件调查 Agent 对话"""
    try:
        agent = get_investigation_agent(req.session_id)
        agent.set_region(req.region)
        agent.set_language(req.lang)
        return agent.investigate(req.message, req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_with_investigation_stream(req: ChatRequest):
    """与事件调查 Agent 对话（流式输出）"""
    import json
    
    agent = get_investigation_agent(req.session_id)
    agent.set_region(req.region)
    agent.set_language(req.lang)
    
    async def generate():
        try:
            async for chunk in agent.investigate_stream(req.message, req.session_id):
                # 对数据进行 JSON 编码以正确处理特殊字符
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
        agent = get_investigation_agent(session_id)
        return agent.clear_history(session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/history")
def get_chat_history(session_id: str = Query(default="default")):
    """获取对话历史"""
    try:
        agent = get_investigation_agent(session_id)
        return {"history": agent.get_history(session_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
def get_investigation_summary(session_id: str = Query(default="default")):
    """获取调查摘要"""
    try:
        agent = get_investigation_agent(session_id)
        return {"summary": agent.get_summary()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-case")
def create_case_from_investigation(req: CreateCaseRequest):
    """从调查结果创建案例"""
    try:
        agent = get_investigation_agent(req.session_id)
        summary = agent.get_summary()
        
        if not summary or summary == "没有调查记录":
            raise HTTPException(status_code=400, detail="没有调查记录，无法创建案例")
        
        # 构建案例内容
        case_content = f"""## 事件调查报告

### 调查主题
{req.subject}

### 调查过程与分析
{summary}

---
*此案例由事件调查助手自动生成*
"""
        
        return {
            "success": True,
            "case_data": {
                "subject": req.subject,
                "severity": req.severity,
                "service_code": req.service_code,
                "content": case_content,
                "summary": summary
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
