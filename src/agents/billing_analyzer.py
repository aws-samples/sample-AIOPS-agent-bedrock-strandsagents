"""账单分析 Agent - 支持持续对话"""
import json
from typing import Dict, List, Optional
from strands import Agent, tool
from .alarm_analyzer import create_model_from_config
from ..collectors.billing_collector import BillingCollector


class BillingAnalyzerAgent:
    """使用 AI 分析 AWS 账单并提供优化建议"""
    
    def __init__(self):
        self.collector = BillingCollector()
        self.agent: Optional[Agent] = None
        self.conversation_history: List[Dict] = []
        self._config_version: Optional[str] = None
        self._lang = "zh"
    
    def _get_config_version(self) -> str:
        """获取配置版本"""
        from ..services.config_service import get_config_service
        config = get_config_service().get_config()
        llm = config.llm
        return f"{llm.provider}:{llm.bedrock.model_id}:{llm.ollama.host}:{llm.siliconflow.model}:{self._lang}"
    
    def _ensure_agent(self):
        """确保 Agent 已初始化"""
        current_version = self._get_config_version()
        
        if self.agent is None or self._config_version != current_version:
            print(f"创建账单分析 Agent，配置版本: {current_version}")
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt(self._lang),
                tools=[
                    self.get_monthly_costs,
                    self.get_daily_costs,
                    self.get_service_breakdown,
                    self.get_cost_forecast,
                    self.get_top_resources
                ]
            )
            self._config_version = current_version
    
    def _get_system_prompt(self, lang: str = "zh") -> str:
        if lang == "en":
            return """You are a professional AWS cost optimization expert, responsible for analyzing AWS bills and providing optimization recommendations.

You can use the following tools to get billing data:
- get_monthly_costs: Get monthly cost trends
- get_daily_costs: Get daily cost data
- get_service_breakdown: Get costs by service
- get_cost_forecast: Get cost forecast
- get_top_resources: Get highest cost resources

When analyzing bills, you need to:
1. Identify highest cost services and resources
2. Analyze cost trends (increasing/decreasing/stable)
3. Discover abnormal spending or spikes
4. Provide specific optimization recommendations, including:
   - Reserved Instances/Savings Plans recommendations
   - Resource sizing recommendations
   - Unused resource cleanup recommendations
   - Storage optimization recommendations
   - Data transfer optimization recommendations

Please respond in English with clear, actionable recommendations."""
        
        return """你是一个专业的 AWS 成本优化专家，负责分析 AWS 账单并提供优化建议。

你可以使用以下工具获取账单数据：
- get_monthly_costs: 获取月度成本趋势
- get_daily_costs: 获取日成本数据
- get_service_breakdown: 获取按服务分类的成本
- get_cost_forecast: 获取成本预测
- get_top_resources: 获取成本最高的资源

分析账单时，你需要：
1. 识别成本最高的服务和资源
2. 分析成本趋势（上升/下降/稳定）
3. 发现异常支出或突增
4. 提供具体的优化建议，包括：
   - 预留实例/Savings Plans 建议
   - 资源规格调整建议
   - 未使用资源清理建议
   - 存储优化建议
   - 数据传输优化建议

请用中文回复，提供清晰、可操作的建议。"""
    
    @tool
    def get_monthly_costs(self, months: int = 6) -> str:
        """获取最近几个月的月度成本数据
        
        Args:
            months: 要查询的月数，默认6个月
        """
        try:
            data = self.collector.get_monthly_cost(months)
            if not data:
                return "没有获取到月度成本数据"
            
            result = "月度成本数据:\n"
            for period in data:
                result += f"\n{period['start']} 至 {period['end']}:\n"
                result += f"  总成本: {period['total_cost']} CNY\n"
                result += "  主要服务:\n"
                for svc in period['services'][:5]:
                    result += f"    - {svc['service']}: {svc['cost']} {svc['unit']}\n"
            
            return result
        except Exception as e:
            return f"获取月度成本失败: {str(e)}"
    
    @tool
    def get_daily_costs(self, days: int = 30) -> str:
        """获取最近几天的日成本数据
        
        Args:
            days: 要查询的天数，默认30天
        """
        try:
            data = self.collector.get_daily_cost(days)
            if not data:
                return "没有获取到日成本数据"
            
            result = f"最近 {days} 天的日成本:\n"
            for day in data[-10:]:  # 只显示最近10天
                result += f"  {day['date']}: {day['cost']} {day['unit']}\n"
            
            # 计算平均值
            avg_cost = sum(d['cost'] for d in data) / len(data) if data else 0
            result += f"\n平均日成本: {round(avg_cost, 2)} CNY"
            
            return result
        except Exception as e:
            return f"获取日成本失败: {str(e)}"
    
    @tool
    def get_service_breakdown(self, days: int = 30) -> str:
        """获取按服务分类的成本明细
        
        Args:
            days: 统计周期天数，默认30天
        """
        try:
            data = self.collector.get_service_breakdown(days)
            if not data:
                return "没有获取到服务成本数据"
            
            total = sum(s['cost'] for s in data)
            result = f"最近 {days} 天按服务分类的成本 (总计: {round(total, 2)} CNY):\n"
            
            for svc in data[:15]:  # 显示前15个服务
                percent = round(svc['cost'] / total * 100, 1) if total > 0 else 0
                result += f"  - {svc['service']}: {svc['cost']} CNY ({percent}%)\n"
            
            return result
        except Exception as e:
            return f"获取服务明细失败: {str(e)}"
    
    @tool
    def get_cost_forecast(self, days: int = 30) -> str:
        """获取未来成本预测
        
        Args:
            days: 预测天数，默认30天
        """
        try:
            data = self.collector.get_cost_forecast(days)
            if not data or data.get("total_forecast", 0) == 0:
                return "没有获取到成本预测数据"
            
            result = f"未来 {days} 天成本预测:\n"
            result += f"  预计总成本: {data['total_forecast']} {data['unit']}\n"
            
            if data.get("forecast_by_period"):
                result += "  按周期预测:\n"
                for p in data["forecast_by_period"]:
                    result += f"    {p['start']} - {p['end']}: {p['mean']} CNY\n"
            
            return result
        except Exception as e:
            return f"获取成本预测失败: {str(e)}"
    
    @tool
    def get_top_resources(self, days: int = 30, limit: int = 10) -> str:
        """获取成本最高的资源
        
        Args:
            days: 统计周期天数，默认30天
            limit: 返回数量限制，默认10个
        """
        try:
            data = self.collector.get_top_cost_resources(days, limit)
            if not data:
                return "没有获取到资源成本数据"
            
            result = f"成本最高的 {limit} 个资源类型:\n"
            for res in data:
                result += f"  - {res['resource']}: {res['cost']} CNY\n"
            
            return result
        except Exception as e:
            return f"获取资源成本失败: {str(e)}"
    
    def analyze(self, user_message: str, session_id: str = "default") -> Dict:
        """分析账单或回答问题（支持持续对话）"""
        self._ensure_agent()
        
        try:
            # 如果是新对话或请求分析，先获取账单摘要
            if "分析" in user_message and len(self.conversation_history) == 0:
                # 获取账单摘要作为上下文
                summary = self.collector.get_billing_summary()
                context = self._format_summary_context(summary)
                full_prompt = f"""当前账单摘要：
{context}

用户问题：{user_message}

请基于以上数据进行分析，如需更多数据可以调用相关工具。"""
            else:
                full_prompt = user_message
            
            # 调用 Agent
            response = self.agent(full_prompt)
            
            # 提取响应文本
            analysis = self._extract_response_text(response)
            
            # 保存对话历史
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
            self.conversation_history.append({
                "role": "assistant", 
                "content": analysis
            })
            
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
        """分析账单（流式输出）"""
        self._ensure_agent()
        
        # 如果是新对话或请求分析，先获取账单摘要
        if "分析" in user_message and len(self.conversation_history) == 0:
            summary = self.collector.get_billing_summary()
            context = self._format_summary_context(summary)
            full_prompt = f"""当前账单摘要：
{context}

用户问题：{user_message}

请基于以上数据进行分析，如需更多数据可以调用相关工具。"""
        else:
            full_prompt = user_message
        
        self.conversation_history.append({"role": "user", "content": user_message})
        full_response = []
        
        try:
            async for event in self.agent.stream_async(full_prompt):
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
    
    def _format_summary_context(self, summary: Dict) -> str:
        """格式化账单摘要为上下文"""
        lines = [
            f"本月成本: {summary.get('current_month_cost', 0)} CNY",
            f"上月成本: {summary.get('last_month_cost', 0)} CNY",
            f"环比变化: {summary.get('trend_percent', 0)}%",
            f"预测成本: {summary.get('forecast_cost', 0)} CNY",
            "",
            "成本最高的服务:"
        ]
        
        for svc in summary.get("top_services", []):
            lines.append(f"  - {svc['service']}: {svc['cost']} CNY")
        
        return "\n".join(lines)
    
    def _extract_response_text(self, response) -> str:
        """从 Agent 响应中提取文本"""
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
        """清除对话历史"""
        self.conversation_history = []
        return {"success": True, "message": "History cleared"}
    
    def set_language(self, lang: str):
        """设置响应语言 (zh/en)"""
        if lang in ["zh", "en"]:
            self._lang = lang
            self.agent = None
    
    def get_history(self, session_id: str = "default") -> List[Dict]:
        """获取对话历史"""
        return self.conversation_history


# 全局单例（按 session 管理）
_analyzers: Dict[str, BillingAnalyzerAgent] = {}


def get_billing_analyzer(session_id: str = "default") -> BillingAnalyzerAgent:
    global _analyzers
    if session_id not in _analyzers:
        _analyzers[session_id] = BillingAnalyzerAgent()
    return _analyzers[session_id]
