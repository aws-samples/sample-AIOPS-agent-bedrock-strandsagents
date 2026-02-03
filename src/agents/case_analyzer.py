"""案例质量分析 Agent"""
from typing import Dict
from strands import Agent
from .alarm_analyzer import create_model_from_config


class CaseQualityAnalyzer:
    """分析 AWS Support 案例回复质量"""
    
    def __init__(self):
        self.agent = None
    
    def _ensure_agent(self):
        """确保 Agent 已初始化"""
        if self.agent is None:
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt()
            )
    
    def _get_system_prompt(self) -> str:
        return """你是一个专业的 AWS 技术支持质量评估专家。

你的任务是评估 AWS Support 工程师的回复质量，从以下维度进行评分：

1. 响应速度（是否及时回复）
2. 问题理解（是否准确理解客户问题）
3. 解决方案质量（提供的方案是否有效、完整）
4. 沟通清晰度（回复是否清晰易懂）
5. 专业程度（技术深度和准确性）

评分标准：
- 90-100分：优秀 - 快速响应，准确理解问题，提供完整有效的解决方案
- 70-89分：良好 - 响应及时，基本解决问题，但可能需要多次沟通
- 50-69分：一般 - 响应较慢或解决方案不够完整
- 0-49分：需改进 - 响应慢，未能有效解决问题

请用中文回复，给出总分和详细评估理由。"""
    
    def analyze_quality(self, case: Dict) -> Dict:
        """分析案例回复质量"""
        self._ensure_agent()
        
        # 构建分析内容
        analysis_content = self._format_case_for_analysis(case)
        
        prompt = f"""请评估以下 AWS Support 案例的服务质量：

{analysis_content}

请提供：
1. 总体评分（0-100分）
2. 各维度评分
3. 详细评估理由
4. 改进建议（如有）"""
        
        try:
            response = self.agent(prompt)
            
            # 提取响应文本
            if isinstance(response, str):
                analysis = response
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
            
            # 尝试从分析中提取分数
            score = self._extract_score(analysis)
            
            return {
                "success": True,
                "score": score,
                "reason": analysis,
                "case_id": case.get("case_id")
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "score": None,
                "reason": f"分析失败: {str(e)}",
                "case_id": case.get("case_id")
            }
    
    def _format_case_for_analysis(self, case: Dict) -> str:
        """格式化案例用于分析"""
        lines = [
            f"案例编号: {case.get('display_id')}",
            f"案例主题: {case.get('subject')}",
            f"严重级别: {case.get('severity_code')}",
            f"服务类别: {case.get('service_code')}",
            f"创建时间: {case.get('time_created')}",
            f"当前状态: {case.get('status')}",
            f"AWS 回复次数: {case.get('aws_reply_count', 0)}",
            f"客户回复次数: {case.get('customer_reply_count', 0)}",
            "",
            "=== 沟通记录 ==="
        ]
        
        communications = case.get("communications", [])
        # 按时间排序，最早的在前
        communications = sorted(communications, key=lambda x: x.get("timeCreated", ""))
        
        for i, comm in enumerate(communications[-10:], 1):  # 最多显示最近10条
            submitted_by = comm.get("submittedBy", "Unknown")
            time_created = comm.get("timeCreated", "")
            body = comm.get("body", "")[:1000]  # 限制长度
            
            role = "AWS Support" if "Amazon Web Services" in submitted_by else "客户"
            lines.append(f"\n[{i}] {role} - {time_created}")
            lines.append(f"{body}")
        
        return "\n".join(lines)
    
    def _extract_score(self, analysis: str) -> int:
        """从分析文本中提取分数"""
        import re
        
        # 尝试匹配各种分数格式
        patterns = [
            r'总体评分[：:]\s*(\d+)',
            r'总分[：:]\s*(\d+)',
            r'评分[：:]\s*(\d+)',
            r'(\d+)\s*分',
            r'(\d+)/100'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, analysis)
            if match:
                score = int(match.group(1))
                if 0 <= score <= 100:
                    return score
        
        return 70  # 默认分数
    
    def generate_reply_suggestion(self, case: Dict) -> Dict:
        """生成回复建议"""
        self._ensure_agent()
        
        analysis_content = self._format_case_for_analysis(case)
        
        prompt = f"""基于以下 AWS Support 案例的沟通记录，请生成一个专业的回复建议：

{analysis_content}

请提供：
1. 建议的回复内容（中文）
2. 回复要点说明"""
        
        try:
            response = self.agent(prompt)
            
            if isinstance(response, str):
                suggestion = response
            elif hasattr(response, 'message'):
                msg = response.message
                if isinstance(msg, dict):
                    content = msg.get('content', [])
                    if content and isinstance(content, list):
                        texts = [block.get('text', '') if isinstance(block, dict) else str(block) for block in content]
                        suggestion = '\n'.join(texts)
                    else:
                        suggestion = str(content)
                else:
                    suggestion = str(msg)
            else:
                suggestion = str(response)
            
            return {
                "success": True,
                "suggestion": suggestion,
                "case_id": case.get("case_id")
            }
        except Exception as e:
            return {
                "success": False,
                "suggestion": f"生成建议失败: {str(e)}",
                "case_id": case.get("case_id")
            }


# 全局单例
_analyzer: CaseQualityAnalyzer = None


def get_case_analyzer() -> CaseQualityAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = CaseQualityAnalyzer()
    return _analyzer
