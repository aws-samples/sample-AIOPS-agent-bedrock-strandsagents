"""系统配置服务"""
import os
import json
from typing import Optional
from pydantic import BaseModel

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "../../data/config.json")
ENV_FILE = os.path.join(os.path.dirname(__file__), "../../.env")

# 凭证字段与对应的环境变量名映射
_CREDENTIAL_ENV_MAP = {
    ("bedrock", "access_key"): "BEDROCK_ACCESS_KEY",
    ("bedrock", "secret_key"): "BEDROCK_SECRET_KEY",
    ("siliconflow", "api_key"): "SILICONFLOW_API_KEY",
}


class BedrockConfig(BaseModel):
    """Bedrock 配置"""
    access_key: str = ""
    secret_key: str = ""
    region: str = "us-east-1"
    model_id: str = "anthropic.claude-sonnet-4-20250514-v1:0"


class OllamaConfig(BaseModel):
    """Ollama 配置"""
    host: str = "http://localhost:11434"
    model: str = "llama3"


class SiliconFlowConfig(BaseModel):
    """硅基流动配置"""
    api_key: str = ""
    model: str = "Qwen/Qwen2.5-7B-Instruct"
    base_url: str = "https://api.siliconflow.cn/v1"


class LLMConfig(BaseModel):
    """LLM 配置"""
    provider: str = "bedrock"  # bedrock, ollama, siliconflow
    bedrock: BedrockConfig = BedrockConfig()
    ollama: OllamaConfig = OllamaConfig()
    siliconflow: SiliconFlowConfig = SiliconFlowConfig()


class SystemConfig(BaseModel):
    """系统配置"""
    llm: LLMConfig = LLMConfig()
    sns_topic_arn: str = ""
    auto_analyze_enabled: bool = False


class ConfigService:
    """配置管理服务"""
    
    def __init__(self):
        self._ensure_config_dir()
    
    def _ensure_config_dir(self):
        config_dir = os.path.dirname(CONFIG_FILE)
        os.makedirs(config_dir, exist_ok=True)
    
    def get_config(self) -> SystemConfig:
        """获取配置 - 每次都从文件读取，确保获取最新配置"""
        return self._load_config()
    
    def save_config(self, config: SystemConfig):
        """保存配置 - 凭证写入 .env，非敏感配置写入 JSON"""
        data = config.model_dump()
        
        # 提取凭证并从 JSON 数据中清除
        credentials = {}
        for (provider, field), env_var in _CREDENTIAL_ENV_MAP.items():
            value = data["llm"].get(provider, {}).get(field, "")
            if value and value != "***":
                credentials[env_var] = value
            # JSON 中不保存凭证
            if provider in data["llm"] and field in data["llm"][provider]:
                data["llm"][provider][field] = ""
        
        # 保存非敏感配置到 JSON
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 将凭证写入 .env 文件
        if credentials:
            self._update_env_file(credentials)
    
    def _update_env_file(self, credentials: dict):
        """更新 .env 文件中的凭证"""
        lines = []
        if os.path.exists(ENV_FILE):
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
        
        # 更新已有的环境变量行
        updated_keys = set()
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                key = stripped.split("=", 1)[0].strip()
                if key in credentials:
                    lines[i] = f"{key}={credentials[key]}\n"
                    updated_keys.add(key)
        
        # 追加新的环境变量（如果 .env 中不存在）
        for key, value in credentials.items():
            if key not in updated_keys:
                lines.append(f"{key}={value}\n")
        
        with open(ENV_FILE, "w", encoding="utf-8") as f:
            f.writelines(lines)
        
        # 同步更新当前进程的环境变量
        for key, value in credentials.items():
            os.environ[key] = value
    
    def update_llm_config(self, llm_config: LLMConfig):
        """更新 LLM 配置"""
        config = self.get_config()
        config.llm = llm_config
        self.save_config(config)
    
    def _load_config(self) -> SystemConfig:
        """加载配置 - 优先使用环境变量"""
        config = SystemConfig()
        
        # 从文件加载基础配置
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    config = SystemConfig(**data)
            except Exception as e:
                print(f"加载配置失败: {e}")
        
        # 环境变量覆盖敏感信息（优先级更高）
        # Bedrock
        if os.getenv("BEDROCK_ACCESS_KEY"):
            config.llm.bedrock.access_key = os.getenv("BEDROCK_ACCESS_KEY")
        if os.getenv("BEDROCK_SECRET_KEY"):
            config.llm.bedrock.secret_key = os.getenv("BEDROCK_SECRET_KEY")
        if os.getenv("BEDROCK_REGION"):
            config.llm.bedrock.region = os.getenv("BEDROCK_REGION")
        if os.getenv("BEDROCK_MODEL_ID"):
            config.llm.bedrock.model_id = os.getenv("BEDROCK_MODEL_ID")
        
        # SiliconFlow
        if os.getenv("SILICONFLOW_API_KEY"):
            config.llm.siliconflow.api_key = os.getenv("SILICONFLOW_API_KEY")
        if os.getenv("SILICONFLOW_MODEL"):
            config.llm.siliconflow.model = os.getenv("SILICONFLOW_MODEL")
        
        # Ollama
        if os.getenv("OLLAMA_HOST"):
            config.llm.ollama.host = os.getenv("OLLAMA_HOST")
        if os.getenv("OLLAMA_MODEL"):
            config.llm.ollama.model = os.getenv("OLLAMA_MODEL")
        
        # LLM Provider
        if os.getenv("LLM_PROVIDER"):
            config.llm.provider = os.getenv("LLM_PROVIDER")
        
        return config


# 全局单例
_config_service: Optional[ConfigService] = None


def get_config_service() -> ConfigService:
    global _config_service
    if _config_service is None:
        _config_service = ConfigService()
    return _config_service
