"""告警分析 Agent - 使用 Strands SDK 分析 CloudWatch 告警"""
import boto3
import json
from typing import Optional
from strands import Agent, tool
from ..services.config_service import get_config_service


def create_model_from_config():
    """根据配置创建模型 - Bedrock 强制使用 us-east-1"""
    config = get_config_service().get_config()
    llm_config = config.llm
    
    print(f"[LLM Config] Provider: {llm_config.provider}")
    
    if llm_config.provider == "bedrock":
        from strands.models import BedrockModel
        bedrock_cfg = llm_config.bedrock
        
        # 强制使用 us-east-1
        region = "us-east-1"
        endpoint_url = "https://bedrock-runtime.us-east-1.amazonaws.com"
        model_id = bedrock_cfg.model_id or "anthropic.claude-sonnet-4-20250514-v1:0"
        
        # 必须配置 AK/SK
        if not bedrock_cfg.access_key or not bedrock_cfg.secret_key:
            raise ValueError("Bedrock 需要配置 Access Key 和 Secret Key（Global AWS 账号）")
        
        print(f"[Bedrock] Endpoint: {endpoint_url}, Model: {model_id}")
        
        # 创建带有自定义凭证的 boto3 session
        boto_session = boto3.Session(
            aws_access_key_id=bedrock_cfg.access_key,
            aws_secret_access_key=bedrock_cfg.secret_key,
            region_name=region
        )
        
        return BedrockModel(
            boto_session=boto_session,
            endpoint_url=endpoint_url,
            model_id=model_id
        )
    
    elif llm_config.provider == "ollama":
        from strands.models import OllamaModel
        ollama_cfg = llm_config.ollama
        return OllamaModel(
            host=ollama_cfg.host,
            model=ollama_cfg.model
        )
    
    elif llm_config.provider == "siliconflow":
        from strands.models.openai import OpenAIModel
        sf_cfg = llm_config.siliconflow
        return OpenAIModel(
            client_args={
                "api_key": sf_cfg.api_key,
                "base_url": sf_cfg.base_url
            },
            model_id=sf_cfg.model
        )
    
    else:
        raise ValueError(f"不支持的 LLM 提供商: {llm_config.provider}")


class AlarmAnalyzerAgent:
    """使用 AI 分析 CloudWatch 告警"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.region = region
        self.sns = boto3.client("sns", region_name=region)
        self.cloudwatch = boto3.client("cloudwatch", region_name=region)
        self.agent: Optional[Agent] = None
        self._config_version: Optional[str] = None
    
    def _get_config_version(self) -> str:
        """获取配置版本，用于检测配置变化"""
        config = get_config_service().get_config()
        llm = config.llm
        # 用配置内容生成版本标识
        return f"{llm.provider}:{llm.bedrock.region}:{llm.bedrock.model_id}:{llm.ollama.host}:{llm.siliconflow.model}"
    
    def _ensure_agent(self):
        """确保 Agent 已初始化，配置变化时重新创建"""
        current_version = self._get_config_version()
        
        # 如果配置变化了，重新创建 Agent
        if self.agent is None or self._config_version != current_version:
            print(f"创建新的 Agent，配置版本: {current_version}")
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt(),
                tools=[self.get_metric_data, self.get_alarm_history]
            )
            self._config_version = current_version
    
    def _get_system_prompt(self) -> str:
        return """你是一个专业的 AWS 运维专家，负责分析 CloudWatch 告警。

当收到告警信息时，你需要：
1. 解释告警的含义和触发原因
2. 评估告警的严重性（Critical/High/Medium/Low）
3. 分析可能的根本原因
4. 提供具体的解决建议和操作步骤

请用中文回复，格式清晰，便于运维人员快速理解和处理。"""
    
    @tool
    def get_metric_data(self, namespace: str, metric_name: str, 
                        dimensions: dict, period: int = 300) -> str:
        """获取指标的最近数据点，用于分析趋势
        
        Args:
            namespace: CloudWatch 命名空间
            metric_name: 指标名称
            dimensions: 维度字典
            period: 数据点周期（秒）
        """
        try:
            from datetime import datetime, timedelta
            
            dim_list = [{"Name": k, "Value": v} for k, v in dimensions.items()]
            
            response = self.cloudwatch.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=dim_list,
                StartTime=datetime.utcnow() - timedelta(hours=1),
                EndTime=datetime.utcnow(),
                Period=period,
                Statistics=["Average", "Maximum", "Minimum"]
            )
            
            datapoints = response.get("Datapoints", [])
            if not datapoints:
                return "没有找到最近的数据点"
            
            # 按时间排序
            datapoints.sort(key=lambda x: x["Timestamp"])
            
            result = f"最近 1 小时的 {metric_name} 数据:\n"
            for dp in datapoints[-6:]:  # 最近 6 个数据点
                result += f"- {dp['Timestamp'].strftime('%H:%M')}: "
                result += f"平均={dp.get('Average', 'N/A'):.2f}, "
                result += f"最大={dp.get('Maximum', 'N/A'):.2f}\n"
            
            return result
        except Exception as e:
            return f"获取指标数据失败: {str(e)}"
    
    @tool
    def get_alarm_history(self, alarm_name: str) -> str:
        """获取告警的历史状态变化
        
        Args:
            alarm_name: 告警名称
        """
        try:
            from datetime import datetime, timedelta
            
            response = self.cloudwatch.describe_alarm_history(
                AlarmName=alarm_name,
                HistoryItemType="StateUpdate",
                StartDate=datetime.utcnow() - timedelta(days=7),
                EndDate=datetime.utcnow(),
                MaxRecords=10
            )
            
            history = response.get("AlarmHistoryItems", [])
            if not history:
                return "没有找到历史记录"
            
            result = f"告警 {alarm_name} 最近 7 天的状态变化:\n"
            for item in history:
                result += f"- {item['Timestamp'].strftime('%Y-%m-%d %H:%M')}: {item['HistorySummary']}\n"
            
            return result
        except Exception as e:
            return f"获取告警历史失败: {str(e)}"
    
    def analyze_alarm(self, alarm: dict) -> dict:
        """分析单个告警"""
        self._ensure_agent()
        
        # 构建告警描述
        alarm_desc = self._format_alarm_for_analysis(alarm)
        
        # 调用 Agent 分析
        prompt = f"""请分析以下 CloudWatch 告警：

{alarm_desc}

请提供：
1. 告警解释
2. 严重性评估（Critical/High/Medium/Low）
3. 可能原因
4. 解决建议"""
        
        try:
            response = self.agent(prompt)
            
            # Strands SDK 返回的是 AgentResult，提取文本内容
            # response 可能是字符串或有 message 属性的对象
            if isinstance(response, str):
                analysis = response
            elif hasattr(response, 'message'):
                # 处理 message 对象
                msg = response.message
                if isinstance(msg, dict):
                    content = msg.get('content', [])
                    if content and isinstance(content, list):
                        # 提取所有文本块
                        texts = []
                        for block in content:
                            if isinstance(block, dict) and 'text' in block:
                                texts.append(block['text'])
                            elif hasattr(block, 'text'):
                                texts.append(block.text)
                        analysis = '\n'.join(texts) if texts else str(msg)
                    else:
                        analysis = str(content) if content else str(msg)
                elif hasattr(msg, 'content'):
                    content = msg.content
                    if isinstance(content, list):
                        texts = []
                        for block in content:
                            if isinstance(block, dict) and 'text' in block:
                                texts.append(block['text'])
                            elif hasattr(block, 'text'):
                                texts.append(block.text)
                        analysis = '\n'.join(texts) if texts else str(content)
                    else:
                        analysis = str(content)
                else:
                    analysis = str(msg)
            else:
                analysis = str(response)
            
            return {
                "alarm_name": alarm.get("name"),
                "analysis": analysis,
                "success": True
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "alarm_name": alarm.get("name"),
                "analysis": f"分析失败: {str(e)}",
                "success": False
            }
    
    def _format_alarm_for_analysis(self, alarm: dict) -> str:
        """格式化告警信息用于分析"""
        lines = [
            f"告警名称: {alarm.get('name')}",
            f"状态: {alarm.get('state')}",
            f"命名空间: {alarm.get('namespace', 'N/A')}",
            f"指标: {alarm.get('metric_name', 'N/A')}",
            f"阈值: {alarm.get('comparison', '')} {alarm.get('threshold', 'N/A')}",
            f"评估周期: {alarm.get('period', 'N/A')}秒 × {alarm.get('evaluation_periods', 'N/A')}次",
        ]
        
        if alarm.get("dimensions"):
            lines.append(f"维度: {json.dumps(alarm['dimensions'], ensure_ascii=False)}")
        
        if alarm.get("state_reason"):
            lines.append(f"状态原因: {alarm['state_reason']}")
        
        return "\n".join(lines)
    
    def send_analysis_to_sns(self, alarm: dict, analysis: str, 
                             topic_arn: str) -> dict:
        """将分析结果发送到 SNS 主题"""
        subject = f"[告警分析] {alarm.get('name')} - {alarm.get('state')}"
        
        message = f"""CloudWatch 告警自动分析报告
{'=' * 50}

告警名称: {alarm.get('name')}
告警状态: {alarm.get('state')}
触发时间: {alarm.get('updated_at', 'N/A')}

{'=' * 50}
AI 分析结果
{'=' * 50}

{analysis}

{'=' * 50}
此消息由 VPC Topology 告警分析系统自动生成
"""
        
        try:
            response = self.sns.publish(
                TopicArn=topic_arn,
                Subject=subject[:100],  # SNS subject 限制 100 字符
                Message=message
            )
            return {
                "success": True,
                "message_id": response["MessageId"]
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
