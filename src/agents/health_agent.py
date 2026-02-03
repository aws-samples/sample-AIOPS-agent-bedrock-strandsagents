"""健康通知 Agent - 查看 AWS 服务健康状态和升级提醒"""
import boto3
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from strands import Agent, tool
from .alarm_analyzer import create_model_from_config


class HealthAgent:
    """使用 AI 分析 AWS 健康事件并提供建议"""
    
    def __init__(self):
        self.agent: Optional[Agent] = None
        self.conversation_history: List[Dict] = []
        self._config_version: Optional[str] = None
        self._region = "us-east-1"  # Health API 只在 us-east-1 可用
        self._lang = "zh"
    
    def _get_config_version(self) -> str:
        from ..services.config_service import get_config_service
        config = get_config_service().get_config()
        llm = config.llm
        return f"{llm.provider}:{llm.bedrock.model_id}:{llm.ollama.host}:{llm.siliconflow.model}:{self._lang}"
    
    def _ensure_agent(self):
        current_version = self._get_config_version()
        if self.agent is None or self._config_version != current_version:
            print(f"创建健康通知 Agent，配置版本: {current_version}")
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt(self._lang),
                tools=[
                    self.get_health_events,
                    self.get_event_details,
                    self.get_affected_resources,
                    self.get_scheduled_changes,
                    self.get_service_health_summary,
                    self.get_rds_pending_maintenance,
                    self.get_ec2_scheduled_events
                ]
            )
            self._config_version = current_version
    
    def _get_system_prompt(self, lang: str = "zh") -> str:
        if lang == "en":
            return """You are a professional AWS operations expert, responsible for helping users understand AWS service health status and planned maintenance events.

You can use the following tools to get health information:
- get_health_events: Get current and upcoming health events
- get_event_details: Get details of a specific event
- get_affected_resources: Get list of affected resources
- get_scheduled_changes: Get planned changes and maintenance
- get_service_health_summary: Get service health summary
- get_rds_pending_maintenance: Get RDS pending maintenance operations
- get_ec2_scheduled_events: Get EC2 scheduled events

When analyzing health events, you need to:
1. Identify critical events and urgency levels
2. Explain the impact on user resources
3. Provide response recommendations and best practices
4. Remind users about maintenance time windows

Please respond in English with clear, actionable recommendations."""
        
        return """你是一个专业的 AWS 运维专家，负责帮助用户了解 AWS 服务健康状态和计划维护事件。

你可以使用以下工具获取健康信息：
- get_health_events: 获取当前和即将发生的健康事件
- get_event_details: 获取特定事件的详细信息
- get_affected_resources: 获取受影响的资源列表
- get_scheduled_changes: 获取计划中的变更和维护
- get_service_health_summary: 获取服务健康摘要
- get_rds_pending_maintenance: 获取 RDS 待处理的维护操作
- get_ec2_scheduled_events: 获取 EC2 计划事件

分析健康事件时，你需要：
1. 识别关键事件和紧急程度
2. 说明事件对用户资源的影响
3. 提供应对建议和最佳实践
4. 提醒用户注意维护时间窗口

请用中文回复，提供清晰、可操作的建议。"""

    @tool
    def get_health_events(self, status: str = "open") -> str:
        """获取 AWS 健康事件
        Args:
            status: 事件状态 (open/upcoming/closed/all)
        """
        try:
            health = boto3.client("health", region_name="us-east-1")
            
            filter_params = {}
            if status != "all":
                if status == "open":
                    filter_params["eventStatusCodes"] = ["open"]
                elif status == "upcoming":
                    filter_params["eventStatusCodes"] = ["upcoming"]
                elif status == "closed":
                    filter_params["eventStatusCodes"] = ["closed"]
                else:
                    filter_params["eventStatusCodes"] = ["open", "upcoming"]
            
            response = health.describe_events(filter=filter_params) if filter_params else health.describe_events()
            events = response.get("events", [])
            
            if not events:
                return f"没有找到状态为 {status} 的健康事件，这是好消息！"
            
            result = f"找到 {len(events)} 个健康事件:\n"
            for event in events[:15]:
                result += f"\n📌 {event.get('eventTypeCode', 'N/A')}\n"
                result += f"   服务: {event.get('service', 'N/A')}\n"
                result += f"   区域: {event.get('region', 'global')}\n"
                result += f"   状态: {event.get('statusCode', 'N/A')}\n"
                result += f"   类别: {event.get('eventTypeCategory', 'N/A')}\n"
                if event.get('startTime'):
                    result += f"   开始: {event['startTime'].strftime('%Y-%m-%d %H:%M')}\n"
                if event.get('endTime'):
                    result += f"   结束: {event['endTime'].strftime('%Y-%m-%d %H:%M')}\n"
                result += f"   ARN: {event.get('arn', 'N/A')}\n"
            
            return result
        except Exception as e:
            if "SubscriptionRequiredException" in str(e):
                return "需要 Business 或 Enterprise Support 计划才能使用 AWS Health API。正在尝试其他方式获取健康信息..."
            return f"获取健康事件失败: {str(e)}"

    @tool
    def get_event_details(self, event_arn: str) -> str:
        """获取健康事件详细信息
        Args:
            event_arn: 事件 ARN
        """
        try:
            health = boto3.client("health", region_name="us-east-1")
            response = health.describe_event_details(eventArns=[event_arn])
            
            successful = response.get("successfulSet", [])
            if not successful:
                return f"未找到事件详情: {event_arn}"
            
            detail = successful[0]
            event = detail.get("event", {})
            description = detail.get("eventDescription", {}).get("latestDescription", "无描述")
            
            result = f"""事件详情:
  类型: {event.get('eventTypeCode', 'N/A')}
  服务: {event.get('service', 'N/A')}
  区域: {event.get('region', 'global')}
  状态: {event.get('statusCode', 'N/A')}
  类别: {event.get('eventTypeCategory', 'N/A')}
  
描述:
{description}"""
            return result
        except Exception as e:
            return f"获取事件详情失败: {str(e)}"

    @tool
    def get_affected_resources(self, event_arn: str) -> str:
        """获取受健康事件影响的资源
        Args:
            event_arn: 事件 ARN
        """
        try:
            health = boto3.client("health", region_name="us-east-1")
            response = health.describe_affected_entities(
                filter={"eventArns": [event_arn]}
            )
            
            entities = response.get("entities", [])
            if not entities:
                return "没有找到受影响的资源"
            
            result = f"受影响的资源 ({len(entities)} 个):\n"
            for entity in entities[:20]:
                result += f"  - {entity.get('entityValue', 'N/A')}\n"
                result += f"    状态: {entity.get('statusCode', 'N/A')}\n"
            
            return result
        except Exception as e:
            return f"获取受影响资源失败: {str(e)}"

    @tool
    def get_scheduled_changes(self) -> str:
        """获取计划中的变更和维护事件"""
        try:
            health = boto3.client("health", region_name="us-east-1")
            response = health.describe_events(
                filter={
                    "eventTypeCategories": ["scheduledChange"],
                    "eventStatusCodes": ["open", "upcoming"]
                }
            )
            
            events = response.get("events", [])
            if not events:
                return "没有计划中的变更或维护事件"
            
            result = f"计划中的变更 ({len(events)} 个):\n"
            for event in events:
                result += f"\n🔧 {event.get('eventTypeCode', 'N/A')}\n"
                result += f"   服务: {event.get('service', 'N/A')}\n"
                result += f"   区域: {event.get('region', 'global')}\n"
                if event.get('startTime'):
                    result += f"   计划时间: {event['startTime'].strftime('%Y-%m-%d %H:%M')}\n"
            
            return result
        except Exception as e:
            if "SubscriptionRequiredException" in str(e):
                return "需要 Business/Enterprise Support 计划。尝试使用 RDS/EC2 API 获取维护信息..."
            return f"获取计划变更失败: {str(e)}"

    @tool
    def get_service_health_summary(self) -> str:
        """获取服务健康摘要"""
        try:
            health = boto3.client("health", region_name="us-east-1")
            
            # 获取各类事件数量
            open_events = health.describe_events(filter={"eventStatusCodes": ["open"]})
            upcoming_events = health.describe_events(filter={"eventStatusCodes": ["upcoming"]})
            
            open_count = len(open_events.get("events", []))
            upcoming_count = len(upcoming_events.get("events", []))
            
            result = f"""AWS 健康状态摘要:
  
📊 事件统计:
  - 进行中的事件: {open_count} 个
  - 即将发生的事件: {upcoming_count} 个
  
"""
            if open_count > 0:
                result += "⚠️ 进行中的事件:\n"
                for event in open_events["events"][:5]:
                    result += f"  - {event.get('service')}: {event.get('eventTypeCode')}\n"
            
            if upcoming_count > 0:
                result += "\n📅 即将发生的事件:\n"
                for event in upcoming_events["events"][:5]:
                    result += f"  - {event.get('service')}: {event.get('eventTypeCode')}\n"
            
            if open_count == 0 and upcoming_count == 0:
                result += "✅ 所有服务运行正常，没有待处理的事件"
            
            return result
        except Exception as e:
            if "SubscriptionRequiredException" in str(e):
                return "AWS Health API 需要 Business/Enterprise Support 计划。正在使用替代方法..."
            return f"获取健康摘要失败: {str(e)}"

    @tool
    def get_rds_pending_maintenance(self) -> str:
        """获取 RDS 待处理的维护操作"""
        try:
            rds = boto3.client("rds", region_name=self._region)
            response = rds.describe_pending_maintenance_actions()
            
            actions = response.get("PendingMaintenanceActions", [])
            if not actions:
                return "没有待处理的 RDS 维护操作"
            
            result = f"RDS 待处理维护 ({len(actions)} 个):\n"
            for action in actions:
                resource = action.get("ResourceIdentifier", "N/A")
                result += f"\n📦 资源: {resource.split(':')[-1]}\n"
                
                for detail in action.get("PendingMaintenanceActionDetails", []):
                    result += f"   操作: {detail.get('Action', 'N/A')}\n"
                    result += f"   描述: {detail.get('Description', 'N/A')}\n"
                    if detail.get('AutoAppliedAfterDate'):
                        result += f"   自动应用时间: {detail['AutoAppliedAfterDate'].strftime('%Y-%m-%d')}\n"
                    if detail.get('ForcedApplyDate'):
                        result += f"   强制应用时间: {detail['ForcedApplyDate'].strftime('%Y-%m-%d')}\n"
                    if detail.get('CurrentApplyDate'):
                        result += f"   当前计划时间: {detail['CurrentApplyDate'].strftime('%Y-%m-%d')}\n"
            
            return result
        except Exception as e:
            return f"获取 RDS 维护信息失败: {str(e)}"

    @tool
    def get_ec2_scheduled_events(self) -> str:
        """获取 EC2 计划事件（如实例退役、系统维护）"""
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            response = ec2.describe_instance_status(
                Filters=[
                    {"Name": "event.code", "Values": [
                        "instance-reboot", "system-reboot", "system-maintenance",
                        "instance-retirement", "instance-stop"
                    ]}
                ],
                IncludeAllInstances=True
            )
            
            instances_with_events = []
            for status in response.get("InstanceStatuses", []):
                events = status.get("Events", [])
                if events:
                    instances_with_events.append({
                        "instance_id": status["InstanceId"],
                        "events": events
                    })
            
            if not instances_with_events:
                return "没有 EC2 计划事件"
            
            result = f"EC2 计划事件 ({len(instances_with_events)} 个实例):\n"
            for item in instances_with_events:
                result += f"\n🖥️ 实例: {item['instance_id']}\n"
                for event in item["events"]:
                    result += f"   事件: {event.get('Code', 'N/A')}\n"
                    result += f"   描述: {event.get('Description', 'N/A')}\n"
                    if event.get('NotBefore'):
                        result += f"   最早时间: {event['NotBefore'].strftime('%Y-%m-%d %H:%M')}\n"
                    if event.get('NotAfter'):
                        result += f"   最晚时间: {event['NotAfter'].strftime('%Y-%m-%d %H:%M')}\n"
            
            return result
        except Exception as e:
            return f"获取 EC2 计划事件失败: {str(e)}"

    def set_region(self, region: str):
        """设置 AWS 区域（用于 RDS/EC2 查询）"""
        self._region = region
    
    def set_language(self, lang: str):
        """设置响应语言 (zh/en)"""
        if lang in ["zh", "en"]:
            self._lang = lang
            self.agent = None

    def analyze(self, user_message: str, session_id: str = "default") -> Dict:
        """分析健康事件（支持持续对话）"""
        self._ensure_agent()
        
        try:
            response = self.agent(user_message)
            analysis = self._extract_response_text(response)
            
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": analysis})
            
            return {
                "success": True,
                "response": analysis,
                "session_id": session_id
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "response": f"分析失败: {str(e)}",
                "session_id": session_id
            }
    
    async def analyze_stream(self, user_message: str, session_id: str = "default"):
        """分析健康事件（流式输出）"""
        self._ensure_agent()
        
        self.conversation_history.append({"role": "user", "content": user_message})
        full_response = []
        
        try:
            async for event in self.agent.stream_async(user_message):
                if isinstance(event, dict) and 'data' in event:
                    chunk = event['data']
                    if isinstance(chunk, str):
                        full_response.append(chunk)
                        yield chunk
            
            complete_response = ''.join(full_response)
            if complete_response:
                self.conversation_history.append({"role": "assistant", "content": complete_response})
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_msg = f"分析失败: {str(e)}"
            self.conversation_history.append({"role": "assistant", "content": error_msg})
            yield error_msg
    
    def _extract_response_text(self, response) -> str:
        if isinstance(response, str):
            return response
        elif hasattr(response, 'message'):
            msg = response.message
            if isinstance(msg, dict):
                content = msg.get('content', [])
                if content and isinstance(content, list):
                    texts = []
                    for block in content:
                        if isinstance(block, dict) and 'text' in block:
                            texts.append(block['text'])
                        elif hasattr(block, 'text'):
                            texts.append(block.text)
                    return '\n'.join(texts) if texts else str(msg)
                return str(content) if content else str(msg)
            elif hasattr(msg, 'content'):
                content = msg.content
                if isinstance(content, list):
                    texts = []
                    for block in content:
                        if isinstance(block, dict) and 'text' in block:
                            texts.append(block['text'])
                        elif hasattr(block, 'text'):
                            texts.append(block.text)
                    return '\n'.join(texts) if texts else str(content)
                return str(content)
            return str(msg)
        return str(response)
    
    def clear_history(self, session_id: str = "default"):
        self.conversation_history = []
        return {"success": True, "message": "对话历史已清除"}
    
    def get_history(self, session_id: str = "default") -> List[Dict]:
        return self.conversation_history


# 全局单例
_health_agents: Dict[str, HealthAgent] = {}


def get_health_agent(session_id: str = "default") -> HealthAgent:
    global _health_agents
    if session_id not in _health_agents:
        _health_agents[session_id] = HealthAgent()
    return _health_agents[session_id]
