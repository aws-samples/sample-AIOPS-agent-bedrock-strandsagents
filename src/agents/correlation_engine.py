"""
Correlation Engine - AI 驱动的问题关联分析引擎

This module implements the CorrelationEngine class that uses AI to analyze
correlations between issues in the Ops Dashboard.

Requirements: 3.1, 3.2, 3.5
"""

import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from strands import Agent

from ..models.dashboard_models import (
    Issue,
    CorrelationGroup,
    IssueType,
)
from ..services.config_service import get_config_service


def create_model_from_config():
    """根据配置创建模型 - Bedrock 强制使用 us-east-1"""
    import boto3
    
    config = get_config_service().get_config()
    llm_config = config.llm
    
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


class CorrelationEngine:
    """AI 驱动的问题关联分析引擎
    
    This engine analyzes issues to identify correlations based on:
    - Time window (default 30 minutes) - Requirement 3.1
    - Resource correlation (VPC, subnet, security group) - Requirement 3.2
    - Service dependency correlation - Requirement 3.2
    
    It also generates root cause analysis and investigation suggestions - Requirement 3.5
    """
    
    def __init__(self, time_window_minutes: int = 30):
        """Initialize the CorrelationEngine
        
        Args:
            time_window_minutes: Time window for grouping related issues (default: 30)
        """
        self.agent: Optional[Agent] = None
        self.time_window_minutes = time_window_minutes
        self._config_version: Optional[str] = None
        self._lang: str = "zh"  # Default language
    
    def set_language(self, lang: str) -> None:
        """Set the language for output
        
        Args:
            lang: Language code ("zh" for Chinese, "en" for English)
        """
        if lang in ("zh", "en"):
            self._lang = lang
    
    def _get_config_version(self) -> str:
        """获取配置版本，用于检测配置变化"""
        config = get_config_service().get_config()
        llm = config.llm
        return f"{llm.provider}:{llm.bedrock.region}:{llm.bedrock.model_id}:{llm.ollama.host}:{llm.siliconflow.model}"
    
    def _ensure_agent(self):
        """确保 Agent 已初始化，配置变化时重新创建"""
        current_version = self._get_config_version()
        
        if self.agent is None or self._config_version != current_version:
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt()
            )
            self._config_version = current_version
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI agent"""
        return """你是一个专业的 AWS 运维专家，负责分析多个运维问题之间的关联关系。

当收到一组问题时，你需要：
1. 分析这些问题是否存在关联（时间关联、资源关联、服务依赖关联）
2. 识别可能的根本原因
3. 提供调查方向和建议

请用简洁的语言回复，便于运维人员快速理解。"""
    
    def analyze_correlations(
        self,
        issues: List[Issue],
        lang: str = "zh"
    ) -> List[CorrelationGroup]:
        """分析问题列表中的关联关系
        
        This method identifies correlations between issues based on:
        - Time window grouping (Requirement 3.1)
        - Resource correlation (Requirement 3.2)
        - Service dependency (Requirement 3.2)
        
        Args:
            issues: List of issues to analyze
            lang: Language for output ("zh" for Chinese, "en" for English)
        
        Returns:
            List of CorrelationGroup objects containing correlated issues
        
        Validates: Requirements 3.1, 3.2, 3.5
        """
        if not issues:
            return []
        
        correlation_groups: List[CorrelationGroup] = []
        processed_issue_ids: set = set()
        
        # Step 1: Group by time window (Requirement 3.1)
        time_groups = self._group_by_time_window(issues)
        
        # Step 2: For each time group, analyze resource and dependency correlations
        for time_group in time_groups:
            if len(time_group) < 2:
                # Single issue, no correlation possible
                continue
            
            # Analyze resource correlation (Requirement 3.2)
            resource_correlation = self._analyze_resource_correlation(time_group)
            
            # Analyze service dependency correlation (Requirement 3.2)
            dependency_correlation = self._analyze_service_dependency(time_group)
            
            # Determine correlation type and create group if correlation found
            if resource_correlation or dependency_correlation:
                # Determine primary correlation type
                if resource_correlation and dependency_correlation:
                    correlation_type = "resource_and_dependency"
                elif resource_correlation:
                    correlation_type = "resource"
                else:
                    correlation_type = "dependency"
                
                # Generate summary
                summary = self._generate_correlation_summary(
                    time_group,
                    correlation_type,
                    resource_correlation,
                    dependency_correlation,
                    lang
                )
                
                # Generate root cause analysis (Requirement 3.5)
                root_cause_analysis = self._generate_root_cause_analysis_simple(
                    time_group,
                    correlation_type,
                    resource_correlation,
                    dependency_correlation,
                    lang
                )
                
                # Calculate confidence based on correlation strength
                confidence = self._calculate_confidence(
                    time_group,
                    correlation_type,
                    resource_correlation,
                    dependency_correlation
                )
                
                group = CorrelationGroup(
                    id=f"corr-{uuid.uuid4().hex[:8]}",
                    issues=time_group,
                    correlation_type=correlation_type,
                    summary=summary,
                    root_cause_analysis=root_cause_analysis,
                    confidence=confidence,
                    created_at=datetime.now(timezone.utc)
                )
                
                correlation_groups.append(group)
                processed_issue_ids.update(issue.id for issue in time_group)
        
        return correlation_groups
    
    def _group_by_time_window(self, issues: List[Issue]) -> List[List[Issue]]:
        """按时间窗口分组
        
        Groups issues that occurred within the same time window (default 30 minutes).
        
        Args:
            issues: List of issues to group
        
        Returns:
            List of issue groups, where each group contains issues within the same time window
        
        Validates: Requirements 3.1
        """
        if not issues:
            return []
        
        # Sort issues by created_at time
        sorted_issues = sorted(issues, key=lambda x: x.created_at)
        
        groups: List[List[Issue]] = []
        current_group: List[Issue] = []
        
        for issue in sorted_issues:
            if not current_group:
                # Start a new group
                current_group.append(issue)
            else:
                # Check if this issue is within the time window of the first issue in the group
                first_issue_time = current_group[0].created_at
                time_diff = (issue.created_at - first_issue_time).total_seconds() / 60
                
                if time_diff <= self.time_window_minutes:
                    # Within time window, add to current group
                    current_group.append(issue)
                else:
                    # Outside time window, save current group and start new one
                    groups.append(current_group)
                    current_group = [issue]
        
        # Don't forget the last group
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def _analyze_resource_correlation(self, issues: List[Issue]) -> Optional[str]:
        """分析资源关联（VPC、子网、安全组）
        
        Identifies if issues share common resources like VPC, subnet, or security group.
        Does NOT check for service dependencies - that's handled by _analyze_service_dependency.
        
        Args:
            issues: List of issues to analyze
        
        Returns:
            Description of resource correlation if found, None otherwise
        
        Validates: Requirements 3.2
        """
        if len(issues) < 2:
            return None
        
        # Collect VPC IDs
        vpc_ids = set()
        subnet_ids = set()
        
        for issue in issues:
            if issue.vpc_id:
                vpc_ids.add(issue.vpc_id)
            if issue.subnet_id:
                subnet_ids.add(issue.subnet_id)
        
        # Check for common VPC
        issues_with_vpc = [i for i in issues if i.vpc_id]
        if len(issues_with_vpc) >= 2:
            # Check if multiple issues share the same VPC
            vpc_to_issues: Dict[str, List[Issue]] = {}
            for issue in issues_with_vpc:
                if issue.vpc_id not in vpc_to_issues:
                    vpc_to_issues[issue.vpc_id] = []
                vpc_to_issues[issue.vpc_id].append(issue)
            
            for vpc_id, vpc_issues in vpc_to_issues.items():
                if len(vpc_issues) >= 2:
                    return f"同一 VPC ({vpc_id}) 中的 {len(vpc_issues)} 个资源出现问题"
        
        # Check for common subnet
        issues_with_subnet = [i for i in issues if i.subnet_id]
        if len(issues_with_subnet) >= 2:
            subnet_to_issues: Dict[str, List[Issue]] = {}
            for issue in issues_with_subnet:
                if issue.subnet_id not in subnet_to_issues:
                    subnet_to_issues[issue.subnet_id] = []
                subnet_to_issues[issue.subnet_id].append(issue)
            
            for subnet_id, subnet_issues in subnet_to_issues.items():
                if len(subnet_issues) >= 2:
                    return f"同一子网 ({subnet_id}) 中的 {len(subnet_issues)} 个资源出现问题"
        
        return None
    
    def _analyze_service_dependency(self, issues: List[Issue]) -> Optional[str]:
        """分析服务依赖关联
        
        Identifies if issues are related through service dependencies
        (e.g., EC2 and RDS running on it).
        
        Args:
            issues: List of issues to analyze
        
        Returns:
            Description of service dependency if found, None otherwise
        
        Validates: Requirements 3.2
        """
        if len(issues) < 2:
            return None
        
        # Define common service dependencies
        # EC2 -> RDS, EC2 -> Lambda, EC2 -> ELB, etc.
        service_dependencies = {
            "EC2": ["RDS", "Lambda", "ELB", "ALB", "NLB"],
            "RDS": ["EC2"],
            "Lambda": ["EC2", "RDS", "DynamoDB", "S3"],
            "ELB": ["EC2"],
            "ALB": ["EC2", "Lambda"],
            "NLB": ["EC2"],
        }
        
        # Collect resource types from issues
        resource_types = set()
        for issue in issues:
            if issue.resource_type:
                resource_types.add(issue.resource_type)
        
        # Check for known dependencies
        for primary_service, dependent_services in service_dependencies.items():
            if primary_service in resource_types:
                for dependent in dependent_services:
                    if dependent in resource_types:
                        return f"{primary_service} 和 {dependent} 之间存在服务依赖关系"
        
        return None
    
    def _determine_correlation_type(self, issues: List[Issue]) -> str:
        """Determine the type of correlation for a group of issues
        
        Args:
            issues: List of issues to analyze
        
        Returns:
            Correlation type: "resource", "dependency", or "time"
        
        Validates: Requirements 3.2
        """
        # Check for resource correlation first
        resource_correlation = self._analyze_resource_correlation(issues)
        if resource_correlation:
            return "resource"
        
        # Check for service dependency
        dependency_correlation = self._analyze_service_dependency(issues)
        if dependency_correlation:
            return "dependency"
        
        # Default to time correlation
        return "time"
    
    def _rule_based_root_cause_analysis(
        self,
        issues: List[Issue],
        correlation_type: str,
        lang: str
    ) -> str:
        """Generate rule-based root cause analysis
        
        This method generates root cause analysis based on predefined rules
        without using AI.
        
        Args:
            issues: List of correlated issues
            correlation_type: Type of correlation ("resource", "dependency", "time")
            lang: Language for output ("zh" or "en")
        
        Returns:
            Root cause analysis string
        
        Validates: Requirements 3.5
        """
        # Collect resource types and severities
        resource_types = set(issue.resource_type for issue in issues if issue.resource_type)
        severities = [issue.severity for issue in issues]
        has_high_severity = any(s.value in ("critical", "high") for s in severities)
        
        if lang == "en":
            if correlation_type == "resource":
                analysis = "**Possible Root Cause:** Network or infrastructure issue affecting multiple resources in the same VPC/subnet.\n\n"
                analysis += "**Investigation Direction:**\n"
                analysis += "1. Check VPC flow logs for network anomalies\n"
                analysis += "2. Verify security group rules haven't changed\n"
                analysis += "3. Check for any recent infrastructure changes\n"
            elif correlation_type == "dependency":
                services = ", ".join(resource_types) if resource_types else "multiple services"
                analysis = f"**Possible Root Cause:** Service dependency failure between {services}.\n\n"
                analysis += "**Investigation Direction:**\n"
                analysis += "1. Check the health of upstream services\n"
                analysis += "2. Verify database connections and performance\n"
                analysis += "3. Review application logs for connection errors\n"
            else:  # time
                analysis = "**Possible Root Cause:** Cascading failure or common trigger event.\n\n"
                analysis += "**Investigation Direction:**\n"
                analysis += "1. Check for recent deployments or configuration changes\n"
                analysis += "2. Review CloudTrail for API activity\n"
                analysis += "3. Check for external dependencies or third-party service issues\n"
            
            if has_high_severity:
                analysis += "\n**Priority:** High severity issues detected - prioritize immediate investigation."
        else:
            if correlation_type == "resource":
                analysis = "**可能的根因：** 网络或基础设施问题影响了同一 VPC/子网中的多个资源。\n\n"
                analysis += "**调查方向：**\n"
                analysis += "1. 检查 VPC 流日志是否有网络异常\n"
                analysis += "2. 验证安全组规则是否有变更\n"
                analysis += "3. 检查是否有最近的基础设施变更\n"
            elif correlation_type == "dependency":
                services = ", ".join(resource_types) if resource_types else "多个服务"
                analysis = f"**可能的根因：** {services} 之间的服务依赖故障。\n\n"
                analysis += "**调查方向：**\n"
                analysis += "1. 检查上游服务的健康状态\n"
                analysis += "2. 验证数据库连接和性能\n"
                analysis += "3. 查看应用日志中的连接错误\n"
            else:  # time
                analysis = "**可能的根因：** 级联故障或共同触发事件。\n\n"
                analysis += "**调查方向：**\n"
                analysis += "1. 检查最近的部署或配置变更\n"
                analysis += "2. 查看 CloudTrail 中的 API 活动\n"
                analysis += "3. 检查外部依赖或第三方服务问题\n"
            
            if has_high_severity:
                analysis += "\n**优先级：** 检测到高严重性问题 - 优先进行紧急调查。"
        
        return analysis
    
    def _generate_summary(
        self,
        issues: List[Issue],
        correlation_type: str,
        correlation_detail: Optional[str],
        lang: str
    ) -> str:
        """Generate a summary for the correlation group
        
        Args:
            issues: List of correlated issues
            correlation_type: Type of correlation
            correlation_detail: Additional detail about the correlation
            lang: Language for output
        
        Returns:
            Summary string
        """
        issue_count = len(issues)
        issue_types = set(issue.type.value for issue in issues)
        types_str = ", ".join(issue_types)
        
        if lang == "en":
            if correlation_type == "resource":
                base = f"{issue_count} related issues ({types_str})"
                if correlation_detail:
                    return f"{base} - {correlation_detail}"
                return f"{base} in the same infrastructure"
            elif correlation_type == "dependency":
                return f"{issue_count} related issues ({types_str}) with service dependency"
            else:
                return f"{issue_count} related issues ({types_str}) occurred within time window"
        else:
            if correlation_type == "resource":
                base = f"{issue_count} 个相关问题 ({types_str})"
                if correlation_detail:
                    return f"{base} - {correlation_detail}"
                return f"{base} 位于同一基础设施"
            elif correlation_type == "dependency":
                return f"{issue_count} 个相关问题 ({types_str}) 存在服务依赖"
            else:
                return f"{issue_count} 个相关问题 ({types_str}) 在时间窗口内发生"
    
    def _generate_correlation_summary(
        self,
        issues: List[Issue],
        correlation_type: str,
        resource_correlation: Optional[str],
        dependency_correlation: Optional[str],
        lang: str
    ) -> str:
        """Generate a summary of the correlation
        
        Args:
            issues: List of correlated issues
            correlation_type: Type of correlation found
            resource_correlation: Resource correlation description
            dependency_correlation: Dependency correlation description
            lang: Language for output
        
        Returns:
            Summary string describing the correlation
        """
        issue_count = len(issues)
        
        if lang == "en":
            if correlation_type == "resource_and_dependency":
                return f"{issue_count} issues with resource and service dependency correlation"
            elif correlation_type == "resource":
                return f"{issue_count} issues in the same resource group"
            else:
                return f"{issue_count} issues with service dependency"
        else:
            if correlation_type == "resource_and_dependency":
                return f"{issue_count} 个问题存在资源和服务依赖关联"
            elif correlation_type == "resource":
                return f"{issue_count} 个问题位于同一资源组"
            else:
                return f"{issue_count} 个问题存在服务依赖关联"
    
    def _generate_root_cause_analysis_simple(
        self,
        issues: List[Issue],
        correlation_type: str,
        resource_correlation: Optional[str],
        dependency_correlation: Optional[str],
        lang: str
    ) -> str:
        """Generate root cause analysis without AI (simple version)
        
        This is a fallback method that generates analysis based on rules.
        
        Args:
            issues: List of correlated issues
            correlation_type: Type of correlation
            resource_correlation: Resource correlation description
            dependency_correlation: Dependency correlation description
            lang: Language for output
        
        Returns:
            Root cause analysis string
        
        Validates: Requirements 3.5
        """
        analysis_parts = []
        
        # Collect issue types
        issue_types = set(issue.type for issue in issues)
        resource_types = set(issue.resource_type for issue in issues if issue.resource_type)
        
        if lang == "en":
            # English analysis
            if resource_correlation:
                analysis_parts.append(f"Resource correlation detected: {resource_correlation}")
                analysis_parts.append("Suggested investigation: Check network connectivity and security group rules in the affected VPC/subnet.")
            
            if dependency_correlation:
                analysis_parts.append(f"Service dependency detected: {dependency_correlation}")
                analysis_parts.append("Suggested investigation: Check the health of dependent services and their connections.")
            
            if IssueType.ALARM in issue_types and IssueType.HEALTH_EVENT in issue_types:
                analysis_parts.append("Both alarms and health events detected - this may indicate an AWS infrastructure issue.")
            
            if not analysis_parts:
                analysis_parts.append(f"Multiple issues ({len(issues)}) occurred within a {self.time_window_minutes}-minute window.")
                analysis_parts.append("Suggested investigation: Review recent changes and check for common dependencies.")
        else:
            # Chinese analysis
            if resource_correlation:
                analysis_parts.append(f"检测到资源关联：{resource_correlation}")
                analysis_parts.append("建议调查方向：检查受影响 VPC/子网中的网络连接和安全组规则。")
            
            if dependency_correlation:
                analysis_parts.append(f"检测到服务依赖：{dependency_correlation}")
                analysis_parts.append("建议调查方向：检查依赖服务的健康状态及其连接。")
            
            if IssueType.ALARM in issue_types and IssueType.HEALTH_EVENT in issue_types:
                analysis_parts.append("同时检测到告警和健康事件 - 这可能表明存在 AWS 基础设施问题。")
            
            if not analysis_parts:
                analysis_parts.append(f"在 {self.time_window_minutes} 分钟内发生了 {len(issues)} 个问题。")
                analysis_parts.append("建议调查方向：检查最近的变更并查找共同依赖项。")
        
        return "\n".join(analysis_parts)
    
    def _generate_root_cause_analysis(
        self,
        group: CorrelationGroup,
        lang: str
    ) -> str:
        """生成根因分析说明（使用 AI）
        
        Uses AI to generate detailed root cause analysis and investigation suggestions.
        
        Args:
            group: CorrelationGroup to analyze
            lang: Language for output ("zh" or "en")
        
        Returns:
            AI-generated root cause analysis
        
        Validates: Requirements 3.5, 6.4
        """
        try:
            self._ensure_agent()
            
            # Format issues for AI analysis
            issues_desc = self._format_issues_for_analysis(group.issues)
            
            if lang == "en":
                prompt = f"""Analyze the following correlated issues and provide:
1. Possible root cause
2. Investigation direction
3. Recommended actions

Correlation type: {group.correlation_type}
Correlation summary: {group.summary}

Issues:
{issues_desc}

Please respond in English, be concise and actionable."""
            else:
                prompt = f"""分析以下关联问题并提供：
1. 可能的根本原因
2. 调查方向
3. 建议的操作

关联类型：{group.correlation_type}
关联摘要：{group.summary}

问题列表：
{issues_desc}

请用中文回复，简洁且可操作。"""
            
            response = self.agent(prompt)
            
            # Extract text from response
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
            
        except Exception as e:
            # Fallback to simple analysis if AI fails
            return self._generate_root_cause_analysis_simple(
                group.issues,
                group.correlation_type,
                None,
                None,
                lang
            )
    
    def _format_issues_for_analysis(self, issues: List[Issue]) -> str:
        """Format issues for AI analysis
        
        Args:
            issues: List of issues to format
        
        Returns:
            Formatted string describing the issues
        """
        lines = []
        for i, issue in enumerate(issues, 1):
            lines.append(f"{i}. [{issue.type.value}] {issue.title}")
            lines.append(f"   严重性: {issue.severity.value}")
            lines.append(f"   资源: {issue.resource_type or 'N/A'} - {issue.resource_id or 'N/A'}")
            if issue.vpc_id:
                lines.append(f"   VPC: {issue.vpc_id}")
            if issue.subnet_id:
                lines.append(f"   子网: {issue.subnet_id}")
            lines.append(f"   描述: {issue.description[:100]}...")
            lines.append("")
        return "\n".join(lines)
    
    def _calculate_confidence(
        self,
        issues: List[Issue],
        correlation_type: str,
        resource_correlation: Optional[str] = None,
        dependency_correlation: Optional[str] = None
    ) -> float:
        """Calculate confidence score for the correlation
        
        Args:
            issues: List of correlated issues
            correlation_type: Type of correlation ("resource", "dependency", "time")
            resource_correlation: Resource correlation description (optional)
            dependency_correlation: Dependency correlation description (optional)
        
        Returns:
            Confidence score between 0 and 1
        """
        if not issues:
            return 0.0
        
        # Base confidence depends on correlation type
        if correlation_type == "resource":
            confidence = 0.7
        elif correlation_type == "dependency":
            confidence = 0.65
        else:  # time
            confidence = 0.5
        
        # Increase confidence for resource correlation
        if resource_correlation:
            confidence += 0.1
        
        # Increase confidence for dependency correlation
        if dependency_correlation:
            confidence += 0.1
        
        # Increase confidence for more issues in the group
        if len(issues) >= 3:
            confidence += 0.05
        if len(issues) >= 5:
            confidence += 0.05
        
        return min(1.0, confidence)
