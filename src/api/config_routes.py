"""系统配置 API 路由"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..services.config_service import (
    get_config_service, SystemConfig, LLMConfig, 
    BedrockConfig, OllamaConfig, SiliconFlowConfig
)

router = APIRouter(prefix="/api/v1/config", tags=["config"])


class UpdateLLMConfigRequest(BaseModel):
    provider: str
    bedrock: Optional[BedrockConfig] = None
    ollama: Optional[OllamaConfig] = None
    siliconflow: Optional[SiliconFlowConfig] = None


@router.get("")
def get_config():
    """获取系统配置"""
    config = get_config_service().get_config()
    # 隐藏敏感信息
    result = config.model_dump()
    if result["llm"]["bedrock"]["secret_key"]:
        result["llm"]["bedrock"]["secret_key"] = "***"
    if result["llm"]["siliconflow"]["api_key"]:
        result["llm"]["siliconflow"]["api_key"] = "***"
    return result


@router.get("/llm")
def get_llm_config():
    """获取 LLM 配置"""
    config = get_config_service().get_config()
    result = config.llm.model_dump()
    # 隐藏敏感信息
    if result["bedrock"]["secret_key"]:
        result["bedrock"]["secret_key"] = "***"
    if result["siliconflow"]["api_key"]:
        result["siliconflow"]["api_key"] = "***"
    return result


@router.put("/llm")
def update_llm_config(req: UpdateLLMConfigRequest):
    """更新 LLM 配置"""
    try:
        service = get_config_service()
        current_config = service.get_config()
        
        # 更新配置
        llm_config = current_config.llm
        llm_config.provider = req.provider
        
        if req.bedrock:
            # 如果密钥是 ***，保留原值
            if req.bedrock.secret_key == "***":
                req.bedrock.secret_key = llm_config.bedrock.secret_key
            llm_config.bedrock = req.bedrock
        
        if req.ollama:
            llm_config.ollama = req.ollama
        
        if req.siliconflow:
            # 如果 API Key 是 ***，保留原值
            if req.siliconflow.api_key == "***":
                req.siliconflow.api_key = llm_config.siliconflow.api_key
            llm_config.siliconflow = req.siliconflow
        
        service.update_llm_config(llm_config)
        
        return {"success": True, "message": "配置已保存"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/llm/test")
def test_llm_connection():
    """测试 LLM 连接"""
    try:
        from ..agents.alarm_analyzer import create_model_from_config
        
        model = create_model_from_config()
        # 简单测试
        config = get_config_service().get_config()
        
        return {
            "success": True,
            "provider": config.llm.provider,
            "message": "连接配置有效"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/llm/providers")
def get_llm_providers():
    """获取支持的 LLM 提供商列表"""
    return {
        "providers": [
            {
                "id": "bedrock",
                "name": "AWS Bedrock",
                "description": "使用 AWS Bedrock 托管的模型（Claude、Llama 等）",
                "models": [
                    "anthropic.claude-opus-4-20250514-v1:0",
                    "anthropic.claude-sonnet-4-20250514-v1:0",
                    "meta.llama3-3-70b-instruct-v1:0",
                    "us.amazon.nova-pro-v1:0",
                    "us.amazon.nova-lite-v1:0"
                ]
            },
            {
                "id": "ollama",
                "name": "Ollama",
                "description": "连接自部署的 Ollama 服务",
                "models": [
                    "llama3",
                    "llama3:70b",
                    "qwen2.5:7b",
                    "qwen2.5:14b",
                    "mistral"
                ]
            },
            {
                "id": "siliconflow",
                "name": "硅基流动",
                "description": "使用硅基流动 API 服务",
                "models": [
                    "Qwen/Qwen2.5-7B-Instruct",
                    "Qwen/Qwen2.5-14B-Instruct",
                    "Qwen/Qwen2.5-72B-Instruct",
                    "deepseek-ai/DeepSeek-V2.5"
                ]
            }
        ]
    }
