"""
Dashboard Aggregator Service

This module implements the DashboardAggregator class that collects data from
multiple sources (alarms, health events, cases, billing) and converts them
to a unified Issue format for the Ops Dashboard.

Requirements: 2.1, 1.1, 1.2, 1.3, 1.4
"""

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from ..models.dashboard_models import (
    Issue,
    IssueType,
    IssueSeverity,
    IssueStatus,
    SummaryCard,
    DashboardOverview,
    CorrelationGroup,
)
from ..collectors.alarm_collector import AlarmCollector
from ..collectors.billing_collector import BillingCollector
from .case_service import get_case_service


@dataclass
class DashboardData:
    """Aggregated dashboard data container"""
    issues: List[Issue]
    summary_cards: List[SummaryCard]
    alarms_raw: List[Dict]
    health_events_raw: List[Dict]
    cases_raw: List[Dict]
    billing_data: Dict
    errors: Dict[str, str]


class DashboardAggregator:
    """驾驶舱数据聚合器
    
    Aggregates data from multiple sources (alarms, health events, cases, billing)
    and converts them to a unified Issue format.
    
    Requirements: 2.1, 1.1, 1.2, 1.3, 1.4
    """
    
    # i18n translations
    TRANSLATIONS = {
        "zh": {
            "no_alarms": "无告警",
            "no_health_events": "无健康事件",
            "no_pending_cases": "无待处理案例",
            "loading_failed": "加载失败",
            "rds_maintenance": "RDS维护",
            "ec2_events": "EC2事件",
            "health_events": "Health事件",
            "notifications": "通知",
            "processing": "处理中",
            "pending_response": "待响应",
            "mom_change": "环比",
            "forecast": "预测",
            "cost_anomaly": "成本异常",
            "mom_increase": "环比增长",
            "this_month_cost": "本月成本",
            "last_month_cost": "上月",
            "increase": "增长",
            "priority_urgent": "紧急",
            "priority_important": "重要",
            "priority_normal": "一般",
            "title_alarms": "告警",
            "title_health_events": "健康事件",
            "title_cases": "案例",
            "title_billing": "成本",
            "metric_triggered": "指标 {metric} 触发告警",
            "service_region": "服务: {service}, 区域: {region}",
            "rds_maintenance_title": "RDS 维护: {action}",
            "rds_maintenance_desc": "待处理的 RDS 维护操作",
            "ec2_event_title": "EC2 事件: {code}",
            "ec2_event_desc": "EC2 实例 {instance} 有计划事件",
            "aws_notification": "AWS 通知",
            "source": "来源",
            "type": "类型",
            "region": "区域",
            "case_service": "服务",
            "case_status": "状态",
            "needs_reminder": "(需要催促)",
        },
        "en": {
            "no_alarms": "No alarms",
            "no_health_events": "No health events",
            "no_pending_cases": "No pending cases",
            "loading_failed": "Loading failed",
            "rds_maintenance": "RDS Maintenance",
            "ec2_events": "EC2 Events",
            "health_events": "Health Events",
            "notifications": "Notifications",
            "processing": "Processing",
            "pending_response": "Pending",
            "mom_change": "MoM",
            "forecast": "Forecast",
            "cost_anomaly": "Cost Anomaly",
            "mom_increase": "MoM increase",
            "this_month_cost": "This month",
            "last_month_cost": "Last month",
            "increase": "increase",
            "priority_urgent": "Urgent",
            "priority_important": "Important",
            "priority_normal": "Normal",
            "title_alarms": "Alarms",
            "title_health_events": "Health Events",
            "title_cases": "Cases",
            "title_billing": "Cost",
            "metric_triggered": "Metric {metric} triggered alarm",
            "service_region": "Service: {service}, Region: {region}",
            "rds_maintenance_title": "RDS Maintenance: {action}",
            "rds_maintenance_desc": "Pending RDS maintenance action",
            "ec2_event_title": "EC2 Event: {code}",
            "ec2_event_desc": "EC2 instance {instance} has scheduled event",
            "aws_notification": "AWS Notification",
            "source": "Source",
            "type": "Type",
            "region": "Region",
            "case_service": "Service",
            "case_status": "Status",
            "needs_reminder": "(needs follow-up)",
        }
    }
    
    def __init__(self, region: str = "cn-north-1", lang: str = "zh"):
        """Initialize the aggregator with the specified region.
        
        Args:
            region: AWS region for data collection
            lang: Language for text output (zh/en)
        """
        self.region = region
        self.lang = lang if lang in self.TRANSLATIONS else "zh"
        self.alarm_collector = AlarmCollector(region)
        self.case_service = get_case_service(region)
        self.billing_collector = BillingCollector()
    
    def t(self, key: str, **kwargs) -> str:
        """Get translated text.
        
        Args:
            key: Translation key
            **kwargs: Format arguments
            
        Returns:
            Translated text
        """
        text = self.TRANSLATIONS.get(self.lang, self.TRANSLATIONS["zh"]).get(key, key)
        if kwargs:
            return text.format(**kwargs)
        return text
    
    async def aggregate_all(self) -> DashboardData:
        """并行聚合所有数据源
        
        Collects data from all four sources (alarms, health events, cases, billing)
        in parallel and converts them to the unified Issue format.
        
        Returns:
            DashboardData containing all aggregated issues and summary cards
            
        Requirements: 2.1, 1.1, 1.2, 1.3, 1.4
        """
        # Collect data from all sources in parallel
        results = await asyncio.gather(
            self._collect_alarms(),
            self._collect_health_events(),
            self._collect_cases(),
            self._collect_billing(),
            return_exceptions=True
        )
        
        # Process results and handle errors
        alarms_result, health_result, cases_result, billing_result = results
        
        issues: List[Issue] = []
        summary_cards: List[SummaryCard] = []
        errors: Dict[str, str] = {}
        
        # Raw data containers
        alarms_raw: List[Dict] = []
        health_events_raw: List[Dict] = []
        cases_raw: List[Dict] = []
        billing_data: Dict = {}
        
        # Process alarms
        if isinstance(alarms_result, Exception):
            errors["alarms"] = str(alarms_result)
            summary_cards.append(self._create_error_summary_card("alarms", str(alarms_result)))
        else:
            alarms_raw, alarm_issues, alarm_card = alarms_result
            issues.extend(alarm_issues)
            summary_cards.append(alarm_card)
        
        # Process health events
        if isinstance(health_result, Exception):
            errors["health_events"] = str(health_result)
            summary_cards.append(self._create_error_summary_card("health_events", str(health_result)))
        else:
            health_events_raw, health_issues, health_card = health_result
            issues.extend(health_issues)
            summary_cards.append(health_card)
        
        # Process cases
        if isinstance(cases_result, Exception):
            errors["cases"] = str(cases_result)
            summary_cards.append(self._create_error_summary_card("cases", str(cases_result)))
        else:
            cases_raw, case_issues, case_card = cases_result
            issues.extend(case_issues)
            summary_cards.append(case_card)
        
        # Process billing
        if isinstance(billing_result, Exception):
            errors["billing"] = str(billing_result)
            summary_cards.append(self._create_error_summary_card("billing", str(billing_result)))
        else:
            billing_data, billing_issues, billing_card = billing_result
            issues.extend(billing_issues)
            summary_cards.append(billing_card)
        
        return DashboardData(
            issues=issues,
            summary_cards=summary_cards,
            alarms_raw=alarms_raw,
            health_events_raw=health_events_raw,
            cases_raw=cases_raw,
            billing_data=billing_data,
            errors=errors
        )
    
    async def _collect_alarms(self) -> Tuple[List[Dict], List[Issue], SummaryCard]:
        """Collect alarms and convert to issues.
        
        Returns:
            Tuple of (raw alarms, converted issues, summary card)
        """
        # Run synchronous collector in thread pool
        loop = asyncio.get_event_loop()
        alarms = await loop.run_in_executor(
            None, 
            self.alarm_collector.get_alarms_by_state, 
            "ALARM"
        )
        
        # Convert alarms to issues
        issues = [self._convert_alarm_to_issue(alarm) for alarm in alarms]
        
        # Create summary card
        # Group by namespace for sub_info
        namespace_counts: Dict[str, int] = {}
        for alarm in alarms:
            ns = alarm.get("namespace", "Unknown")
            namespace_counts[ns] = namespace_counts.get(ns, 0) + 1
        
        top_namespaces = sorted(namespace_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        sub_info = ", ".join([f"{ns}: {count}" for ns, count in top_namespaces]) if top_namespaces else self.t("no_alarms")
        
        summary_card = SummaryCard(
            type="alarms",
            title=self.t("title_alarms"),
            main_value=len(alarms),
            sub_info=sub_info,
            trend=None,
            error=None
        )
        
        return alarms, issues, summary_card
    
    async def _collect_health_events(self) -> Tuple[List[Dict], List[Issue], SummaryCard]:
        """Collect health events and convert to issues.
        
        Returns:
            Tuple of (raw events, converted issues, summary card)
        """
        import boto3
        
        loop = asyncio.get_event_loop()
        
        health_events: List[Dict] = []
        rds_maintenance: List[Dict] = []
        ec2_events: List[Dict] = []
        
        # Collect Health API events
        try:
            health_client = boto3.client("health", region_name="us-east-1")
            
            def get_health_events():
                try:
                    all_events = []
                    # Query open and upcoming events
                    response = health_client.describe_events(
                        filter={"eventStatusCodes": ["open", "upcoming"]}
                    )
                    all_events.extend(response.get("events", []))
                    
                    # Also query recent closed events (last 7 days) for visibility
                    from datetime import timedelta
                    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
                    try:
                        closed_response = health_client.describe_events(
                            filter={
                                "eventStatusCodes": ["closed"],
                                "startTimes": [{"from": seven_days_ago}]
                            }
                        )
                        all_events.extend(closed_response.get("events", []))
                    except Exception:
                        pass  # Closed events query is optional
                    
                    return all_events
                except Exception as e:
                    if "SubscriptionRequiredException" in str(e):
                        return []  # Business/Enterprise support required
                    raise
            
            health_events = await loop.run_in_executor(None, get_health_events)
        except Exception:
            pass  # Health API may not be available
        
        # Collect RDS pending maintenance
        try:
            rds_client = boto3.client("rds", region_name=self.region)
            
            def get_rds_maintenance():
                response = rds_client.describe_pending_maintenance_actions()
                return response.get("PendingMaintenanceActions", [])
            
            rds_maintenance = await loop.run_in_executor(None, get_rds_maintenance)
        except Exception:
            pass
        
        # Collect EC2 scheduled events
        try:
            ec2_client = boto3.client("ec2", region_name=self.region)
            
            def get_ec2_events():
                response = ec2_client.describe_instance_status(
                    Filters=[
                        {"Name": "event.code", "Values": [
                            "instance-reboot", "system-reboot", "system-maintenance",
                            "instance-retirement", "instance-stop"
                        ]}
                    ],
                    IncludeAllInstances=True
                )
                events = []
                for status in response.get("InstanceStatuses", []):
                    for event in status.get("Events", []):
                        events.append({
                            "instance_id": status["InstanceId"],
                            "event": event
                        })
                return events
            
            ec2_events = await loop.run_in_executor(None, get_ec2_events)
        except Exception:
            pass
        
        # Collect AWS User Notifications (console bell icon notifications)
        user_notifications: List[Dict] = []
        try:
            notifications_client = boto3.client("notifications", region_name="us-east-1")
            
            def get_user_notifications():
                all_notifications = []
                
                # 获取托管通知事件（包含 Health Dashboard 历史通知）
                try:
                    managed_response = notifications_client.list_managed_notification_events(
                        maxResults=50
                    )
                    for event in managed_response.get("managedNotificationEvents", []):
                        all_notifications.append({
                            "source": "managed",
                            "data": event
                        })
                except Exception:
                    pass
                
                # 也获取用户配置的通知事件
                from datetime import timedelta
                seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
                try:
                    response = notifications_client.list_notification_events(
                        startTime=seven_days_ago,
                        locale="zh_CN",
                        maxResults=50
                    )
                    for event in response.get("notificationEvents", []):
                        all_notifications.append({
                            "source": "user_config",
                            "data": event
                        })
                except Exception:
                    pass
                
                return all_notifications
            
            user_notifications = await loop.run_in_executor(None, get_user_notifications)
        except Exception:
            pass  # User Notifications API may not be available
        
        # Combine all health-related events
        all_events = []
        
        for event in health_events:
            all_events.append({
                "source": "health_api",
                "data": event
            })
        
        for action in rds_maintenance:
            all_events.append({
                "source": "rds_maintenance",
                "data": action
            })
        
        for event in ec2_events:
            all_events.append({
                "source": "ec2_event",
                "data": event
            })
        
        for notification in user_notifications:
            all_events.append({
                "source": "user_notification",
                "data": notification
            })
        
        # Convert to issues
        issues = [self._convert_health_event_to_issue(event) for event in all_events]
        
        # Create summary card
        sub_info_parts = []
        if rds_maintenance:
            sub_info_parts.append(f"{self.t('rds_maintenance')}: {len(rds_maintenance)}")
        if ec2_events:
            sub_info_parts.append(f"{self.t('ec2_events')}: {len(ec2_events)}")
        if health_events:
            sub_info_parts.append(f"{self.t('health_events')}: {len(health_events)}")
        if user_notifications:
            sub_info_parts.append(f"{self.t('notifications')}: {len(user_notifications)}")
        
        sub_info = ", ".join(sub_info_parts) if sub_info_parts else self.t("no_health_events")
        
        summary_card = SummaryCard(
            type="health_events",
            title=self.t("title_health_events"),
            main_value=len(all_events),
            sub_info=sub_info,
            trend=None,
            error=None
        )
        
        return all_events, issues, summary_card
    
    async def _collect_cases(self) -> Tuple[List[Dict], List[Issue], SummaryCard]:
        """Collect support cases and convert to issues.
        
        Returns:
            Tuple of (raw cases, converted issues, summary card)
        """
        loop = asyncio.get_event_loop()
        
        # Get all open cases
        cases = await loop.run_in_executor(
            None,
            self.case_service.get_all_cases,
            False  # include_resolved=False
        )
        
        # Convert cases to issues
        issues = [self._convert_case_to_issue(case) for case in cases]
        
        # Calculate summary info
        pending_customer = sum(1 for c in cases if c.get("status") == "pending-customer-action")
        opened = sum(1 for c in cases if c.get("status") == "opened")
        
        sub_info_parts = []
        if opened:
            sub_info_parts.append(f"{self.t('processing')}: {opened}")
        if pending_customer:
            sub_info_parts.append(f"{self.t('pending_response')}: {pending_customer}")
        
        sub_info = ", ".join(sub_info_parts) if sub_info_parts else self.t("no_pending_cases")
        
        summary_card = SummaryCard(
            type="cases",
            title=self.t("title_cases"),
            main_value=len(cases),
            sub_info=sub_info,
            trend=None,
            error=None
        )
        
        return cases, issues, summary_card
    
    async def _collect_billing(self) -> Tuple[Dict, List[Issue], SummaryCard]:
        """Collect billing data and convert anomalies to issues.
        
        Returns:
            Tuple of (billing summary, converted issues, summary card)
        """
        loop = asyncio.get_event_loop()
        
        # Get billing summary
        billing_summary = await loop.run_in_executor(
            None,
            self.billing_collector.get_billing_summary
        )
        
        # Convert cost anomalies to issues
        issues: List[Issue] = []
        
        # Check for significant cost increase (>20% month-over-month)
        trend_percent = billing_summary.get("trend_percent", 0)
        if trend_percent > 20:
            anomaly = {
                "type": "cost_increase",
                "current_cost": billing_summary.get("current_month_cost", 0),
                "last_cost": billing_summary.get("last_month_cost", 0),
                "trend_percent": trend_percent
            }
            issues.append(self._convert_cost_anomaly_to_issue(anomaly))
        
        # Create summary card
        current_cost = billing_summary.get("current_month_cost", 0)
        forecast_cost = billing_summary.get("forecast_cost", 0)
        
        trend = None
        if trend_percent > 5:
            trend = "up"
        elif trend_percent < -5:
            trend = "down"
        else:
            trend = "stable"
        
        sub_info = f"{self.t('mom_change')}: {trend_percent:+.1f}%, {self.t('forecast')}: ${forecast_cost:.2f}"
        
        summary_card = SummaryCard(
            type="billing",
            title=self.t("title_billing"),
            main_value=int(current_cost),
            sub_info=sub_info,
            trend=trend,
            error=None
        )
        
        return billing_summary, issues, summary_card
    
    def _convert_alarm_to_issue(self, alarm: dict) -> Issue:
        """将告警转换为统一的 Issue 格式
        
        Args:
            alarm: Raw alarm data from AlarmCollector
            
        Returns:
            Issue object representing the alarm
        """
        now = datetime.now(timezone.utc)
        
        # Parse updated_at timestamp
        updated_at_str = alarm.get("updated_at")
        if updated_at_str:
            try:
                updated_at = datetime.fromisoformat(updated_at_str.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                updated_at = now
        else:
            updated_at = now
        
        # Calculate duration
        duration_minutes = int((now - updated_at).total_seconds() / 60)
        
        # Determine severity based on alarm state and threshold
        severity = IssueSeverity.HIGH  # Default for ALARM state
        
        # Extract resource info from dimensions
        dimensions = alarm.get("dimensions", {})
        resource_id = None
        resource_type = None
        vpc_id = None
        subnet_id = None
        
        for dim_name, dim_value in dimensions.items():
            if dim_name == "InstanceId":
                resource_id = dim_value
                resource_type = "EC2"
            elif dim_name == "DBInstanceIdentifier":
                resource_id = dim_value
                resource_type = "RDS"
            elif dim_name == "FunctionName":
                resource_id = dim_value
                resource_type = "Lambda"
            elif dim_name == "VpcId":
                vpc_id = dim_value
            elif dim_name == "SubnetId":
                subnet_id = dim_value
        
        # Build description
        description = alarm.get("state_reason", "")
        if alarm.get("metric_name"):
            description = self.t("metric_triggered", metric=alarm.get('metric_name')) + ": " + description
        
        issue = Issue(
            id=f"alarm-{alarm.get('arn', alarm.get('name', 'unknown'))}",
            type=IssueType.ALARM,
            title=alarm.get("name", "Unknown Alarm"),
            description=description,
            severity=severity,
            status=IssueStatus.NEW,
            priority_score=0,  # Will be calculated later
            source="CloudWatch",
            resource_id=resource_id,
            resource_type=resource_type,
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            created_at=updated_at,
            updated_at=updated_at,
            duration_minutes=duration_minutes,
            raw_data=alarm
        )
        
        # Calculate priority score
        issue.priority_score = self.calculate_priority_score(issue)
        
        return issue
    
    def _convert_health_event_to_issue(self, event: dict) -> Issue:
        """将健康事件转换为统一的 Issue 格式
        
        Args:
            event: Raw health event data
            
        Returns:
            Issue object representing the health event
        """
        now = datetime.now(timezone.utc)
        source_type = event.get("source", "unknown")
        data = event.get("data", {})
        
        title = ""
        description = ""
        severity = IssueSeverity.MEDIUM
        resource_id = None
        resource_type = None
        created_at = now
        
        if source_type == "health_api":
            title = data.get("eventTypeCode", "Health Event")
            description = self.t("service_region", service=data.get('service', 'N/A'), region=data.get('region', 'global'))
            
            # Determine severity based on event category
            category = data.get("eventTypeCategory", "")
            if category == "issue":
                severity = IssueSeverity.HIGH
            elif category == "scheduledChange":
                severity = IssueSeverity.MEDIUM
            else:
                severity = IssueSeverity.LOW
            
            if data.get("startTime"):
                created_at = data["startTime"]
                if not isinstance(created_at, datetime):
                    created_at = now
                elif created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=timezone.utc)
        
        elif source_type == "rds_maintenance":
            resource_id = data.get("ResourceIdentifier", "").split(":")[-1]
            resource_type = "RDS"
            
            actions = data.get("PendingMaintenanceActionDetails", [])
            if actions:
                action = actions[0]
                title = self.t("rds_maintenance_title", action=action.get('Action', 'maintenance'))
                description = action.get("Description", self.t("rds_maintenance_desc"))
                
                if action.get("ForcedApplyDate"):
                    severity = IssueSeverity.HIGH
                elif action.get("AutoAppliedAfterDate"):
                    severity = IssueSeverity.MEDIUM
                else:
                    severity = IssueSeverity.LOW
            else:
                title = self.t("rds_maintenance_title", action="maintenance")
                description = self.t("rds_maintenance_desc")
        
        elif source_type == "ec2_event":
            resource_id = data.get("instance_id")
            resource_type = "EC2"
            
            event_data = data.get("event", {})
            event_code = event_data.get("Code", "unknown")
            title = self.t("ec2_event_title", code=event_code)
            description = event_data.get("Description", self.t("ec2_event_desc", instance=resource_id))
            
            # Severity based on event type
            if event_code in ["instance-retirement", "instance-stop"]:
                severity = IssueSeverity.CRITICAL
            elif event_code in ["system-reboot", "instance-reboot"]:
                severity = IssueSeverity.HIGH
            else:
                severity = IssueSeverity.MEDIUM
            
            if event_data.get("NotBefore"):
                not_before = event_data["NotBefore"]
                if isinstance(not_before, datetime):
                    created_at = not_before
                    if created_at.tzinfo is None:
                        created_at = created_at.replace(tzinfo=timezone.utc)
        
        elif source_type == "user_notification":
            # AWS User Notifications (console bell icon)
            notification_data = data.get("data", {})
            notification_source = data.get("source", "unknown")
            
            # 处理托管通知和用户配置通知的不同格式
            if notification_source == "managed":
                notification_event = notification_data.get("notificationEvent", {})
                creation_time_raw = notification_data.get("creationTime")
            else:
                notification_event = notification_data.get("notificationEvent", {})
                creation_time_raw = notification_data.get("creationTime")
            
            message_components = notification_event.get("messageComponents", {})
            source_metadata = notification_event.get("sourceEventMetadata", {})
            
            title = message_components.get("headline", self.t("aws_notification"))
            notification_type = notification_event.get("notificationType", "")
            event_status = notification_event.get("eventStatus", "")
            source_service = source_metadata.get("source", "aws")
            event_type = source_metadata.get("eventType", "")
            event_region = source_metadata.get("eventOriginRegion", "")
            
            description = f"{self.t('source')}: {source_service}"
            if event_type:
                description += f", {self.t('type')}: {event_type}"
            if event_region:
                description += f", {self.t('region')}: {event_region}"
            
            # Determine severity based on notification type and title keywords
            title_lower = title.lower()
            if "urgent" in title_lower or "action required" in title_lower or "critical" in title_lower:
                severity = IssueSeverity.CRITICAL
            elif "warning" in title_lower or "important" in title_lower or "reminder" in title_lower:
                severity = IssueSeverity.HIGH
            elif notification_type == "ALERT":
                severity = IssueSeverity.HIGH
            else:
                severity = IssueSeverity.MEDIUM
            
            # Parse creation time
            if creation_time_raw:
                if isinstance(creation_time_raw, datetime):
                    created_at = creation_time_raw
                    if created_at.tzinfo is None:
                        created_at = created_at.replace(tzinfo=timezone.utc)
                elif isinstance(creation_time_raw, str):
                    try:
                        created_at = datetime.fromisoformat(creation_time_raw.replace("Z", "+00:00"))
                    except (ValueError, TypeError):
                        created_at = now
            
            # Extract resource info from source
            if "sagemaker" in source_service.lower():
                resource_type = "SageMaker"
            elif "ec2" in source_service.lower():
                resource_type = "EC2"
            elif "rds" in source_service.lower():
                resource_type = "RDS"
            elif "devicefarm" in source_service.lower():
                resource_type = "Device Farm"
            elif "health" in source_service.lower():
                resource_type = "Health"
        
        # Calculate duration
        if isinstance(created_at, datetime):
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            duration_minutes = max(0, int((now - created_at).total_seconds() / 60))
        else:
            duration_minutes = 0
            created_at = now
        
        issue = Issue(
            id=f"health-{source_type}-{hash(str(data)) % 100000}",
            type=IssueType.HEALTH_EVENT,
            title=title,
            description=description,
            severity=severity,
            status=IssueStatus.NEW,
            priority_score=0,
            source=f"Health-{source_type}",
            resource_id=resource_id,
            resource_type=resource_type,
            vpc_id=None,
            subnet_id=None,
            created_at=created_at,
            updated_at=now,
            duration_minutes=duration_minutes,
            raw_data=event
        )
        
        issue.priority_score = self.calculate_priority_score(issue)
        
        return issue
    
    def _convert_case_to_issue(self, case: dict) -> Issue:
        """将案例转换为统一的 Issue 格式
        
        Args:
            case: Raw case data from CaseService
            
        Returns:
            Issue object representing the case
        """
        now = datetime.now(timezone.utc)
        
        # Parse created time
        time_created_str = case.get("time_created")
        if time_created_str:
            try:
                created_at = datetime.fromisoformat(time_created_str.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                created_at = now
        else:
            created_at = now
        
        # Ensure timezone awareness
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        
        # Calculate duration
        duration_minutes = int((now - created_at).total_seconds() / 60)
        
        # Map severity code to IssueSeverity
        severity_code = case.get("severity_code", "normal")
        severity_map = {
            "critical": IssueSeverity.CRITICAL,
            "urgent": IssueSeverity.HIGH,
            "high": IssueSeverity.HIGH,
            "normal": IssueSeverity.MEDIUM,
            "low": IssueSeverity.LOW
        }
        severity = severity_map.get(severity_code, IssueSeverity.MEDIUM)
        
        # Map case status to IssueStatus
        case_status = case.get("status", "opened")
        status_map = {
            "opened": IssueStatus.IN_PROGRESS,
            "pending-customer-action": IssueStatus.ACKNOWLEDGED,
            "pending-amazon-action": IssueStatus.IN_PROGRESS,
            "resolved": IssueStatus.RESOLVED,
            "unassigned": IssueStatus.NEW
        }
        status = status_map.get(case_status, IssueStatus.NEW)
        
        # Build description
        description = f"{self.t('case_service')}: {case.get('service_code', 'N/A')}, {self.t('case_status')}: {case_status}"
        if case.get("needs_reminder"):
            description += f" {self.t('needs_reminder')}"
        
        issue = Issue(
            id=f"case-{case.get('case_id', 'unknown')}",
            type=IssueType.CASE,
            title=case.get("subject", "Support Case"),
            description=description,
            severity=severity,
            status=status,
            priority_score=0,
            source="AWS Support",
            resource_id=case.get("display_id"),
            resource_type="Support Case",
            vpc_id=None,
            subnet_id=None,
            created_at=created_at,
            updated_at=now,
            duration_minutes=duration_minutes,
            raw_data=case
        )
        
        issue.priority_score = self.calculate_priority_score(issue)
        
        return issue
    
    def _convert_cost_anomaly_to_issue(self, anomaly: dict) -> Issue:
        """将成本异常转换为统一的 Issue 格式
        
        Args:
            anomaly: Cost anomaly data
            
        Returns:
            Issue object representing the cost anomaly
        """
        now = datetime.now(timezone.utc)
        
        anomaly_type = anomaly.get("type", "unknown")
        trend_percent = anomaly.get("trend_percent", 0)
        current_cost = anomaly.get("current_cost", 0)
        last_cost = anomaly.get("last_cost", 0)
        
        # Determine severity based on cost increase percentage
        if trend_percent > 50:
            severity = IssueSeverity.CRITICAL
        elif trend_percent > 30:
            severity = IssueSeverity.HIGH
        elif trend_percent > 20:
            severity = IssueSeverity.MEDIUM
        else:
            severity = IssueSeverity.LOW
        
        title = f"{self.t('cost_anomaly')}: {self.t('mom_increase')} {trend_percent:.1f}%"
        description = f"{self.t('this_month_cost')} ${current_cost:.2f}, {self.t('last_month_cost')} ${last_cost:.2f}, {self.t('increase')} {trend_percent:.1f}%"
        
        issue = Issue(
            id=f"cost-{anomaly_type}-{now.strftime('%Y%m')}",
            type=IssueType.COST_ANOMALY,
            title=title,
            description=description,
            severity=severity,
            status=IssueStatus.NEW,
            priority_score=0,
            source="Cost Explorer",
            resource_id=None,
            resource_type=None,
            vpc_id=None,
            subnet_id=None,
            created_at=now,
            updated_at=now,
            duration_minutes=0,
            raw_data=anomaly
        )
        
        issue.priority_score = self.calculate_priority_score(issue)
        
        return issue
    
    def sort_issues_by_priority(self, issues: List[Issue]) -> List[Issue]:
        """按优先级分数降序排序问题列表
        
        Args:
            issues: List of issues to sort
            
        Returns:
            Sorted list of issues with highest priority_score first
            
        Requirements: 2.3
        """
        return sorted(issues, key=lambda x: x.priority_score, reverse=True)
    
    def get_priority_label(self, priority_score: int) -> str:
        """获取优先级标签
        
        根据优先级分数返回对应的标签：
        - score >= 80: "紧急" / "Urgent"
        - 50 <= score < 80: "重要" / "Important"
        - score < 50: "一般" / "Normal"
        
        Args:
            priority_score: Priority score between 0 and 100
            
        Returns:
            Priority label string
            
        Requirements: 2.5, 2.6, 2.7
        """
        if priority_score >= 80:
            return self.t("priority_urgent")
        elif priority_score >= 50:
            return self.t("priority_important")
        else:
            return self.t("priority_normal")
    
    def get_priority_color(self, priority_score: int) -> str:
        """获取优先级颜色
        
        根据优先级分数返回对应的颜色：
        - score >= 80: "red" (红色高亮)
        - 50 <= score < 80: "orange" (橙色)
        - score < 50: "blue" (蓝色)
        
        Args:
            priority_score: Priority score between 0 and 100
            
        Returns:
            Color string ("red", "orange", or "blue")
            
        Requirements: 2.5, 2.6, 2.7
        """
        if priority_score >= 80:
            return "red"
        elif priority_score >= 50:
            return "orange"
        else:
            return "blue"
    
    def filter_issues(
        self,
        issues: List[Issue],
        issue_type: Optional[IssueType] = None,
        priority_level: Optional[str] = None,
        status: Optional[IssueStatus] = None
    ) -> List[Issue]:
        """筛选问题列表
        
        支持按问题类型、优先级级别、状态进行筛选。多个筛选条件同时应用时，
        返回满足所有条件的问题项。
        
        Args:
            issues: 问题列表
            issue_type: 按问题类型筛选 (alarm, health_event, case, cost_anomaly)
            priority_level: 按优先级级别筛选 ("紧急", "重要", "一般")
            status: 按状态筛选 (new, acknowledged, in_progress, resolved)
            
        Returns:
            筛选后的问题列表
            
        Requirements: 2.8
        """
        filtered = issues
        
        if issue_type is not None:
            filtered = [i for i in filtered if i.type == issue_type]
        
        if priority_level is not None:
            # Map priority level to score range (support both zh and en)
            urgent_labels = ["紧急", "Urgent", "urgent"]
            important_labels = ["重要", "Important", "important"]
            normal_labels = ["一般", "Normal", "normal"]
            
            if priority_level in urgent_labels:
                filtered = [i for i in filtered if i.priority_score >= 80]
            elif priority_level in important_labels:
                filtered = [i for i in filtered if 50 <= i.priority_score < 80]
            elif priority_level in normal_labels:
                filtered = [i for i in filtered if i.priority_score < 50]
        
        if status is not None:
            filtered = [i for i in filtered if i.status == status]
        
        return filtered
    
    def calculate_priority_score(self, issue: Issue) -> int:
        """计算优先级分数 (0-100)
        
        权重分配：
        - 严重性 (severity): 40%
        - 影响范围 (scope): 30%
        - 持续时间 (duration): 30%
        
        Args:
            issue: The issue to calculate priority for
            
        Returns:
            Priority score between 0 and 100
            
        Requirements: 2.2
        """
        # 严重性分数
        severity_scores = {
            IssueSeverity.CRITICAL: 100,
            IssueSeverity.HIGH: 75,
            IssueSeverity.MEDIUM: 50,
            IssueSeverity.LOW: 25
        }
        severity_score = severity_scores.get(issue.severity, 50)
        
        # 影响范围分数（基于问题类型）
        scope_scores = {
            IssueType.ALARM: 70,        # 告警通常影响单个资源
            IssueType.HEALTH_EVENT: 90, # 健康事件可能影响多个资源
            IssueType.CASE: 50,         # 案例影响范围不确定
            IssueType.COST_ANOMALY: 60  # 成本异常影响财务
        }
        scope_score = scope_scores.get(issue.type, 50)
        
        # 持续时间分数（越长越紧急）
        duration = issue.duration_minutes
        if duration < 5:
            duration_score = 30
        elif duration < 30:
            duration_score = 50
        elif duration < 60:
            duration_score = 70
        elif duration < 240:
            duration_score = 85
        else:
            duration_score = 100
        
        # 加权计算
        final_score = int(
            severity_score * 0.4 +
            scope_score * 0.3 +
            duration_score * 0.3
        )
        
        return min(100, max(0, final_score))
    
    def _create_error_summary_card(self, card_type: str, error_message: str) -> SummaryCard:
        """Create a summary card with error state.
        
        Args:
            card_type: Type of the card (alarms, health_events, cases, billing)
            error_message: Error message to display
            
        Returns:
            SummaryCard with error state
        """
        title_keys = {
            "alarms": "title_alarms",
            "health_events": "title_health_events",
            "cases": "title_cases",
            "billing": "title_billing"
        }
        
        return SummaryCard(
            type=card_type,
            title=self.t(title_keys.get(card_type, card_type)),
            main_value=0,
            sub_info=self.t("loading_failed"),
            trend=None,
            error=error_message
        )
