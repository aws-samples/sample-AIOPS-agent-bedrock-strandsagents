"""CloudWatch 告警收集器"""
import boto3
from typing import Optional


class AlarmCollector:
    """收集 CloudWatch 告警状态"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.region = region
        self.cloudwatch = boto3.client("cloudwatch", region_name=region)
    
    def get_all_alarms(self) -> list[dict]:
        """获取所有告警"""
        alarms = []
        paginator = self.cloudwatch.get_paginator("describe_alarms")
        
        for page in paginator.paginate():
            for alarm in page.get("MetricAlarms", []):
                alarms.append(self._parse_alarm(alarm))
            for alarm in page.get("CompositeAlarms", []):
                alarms.append(self._parse_composite_alarm(alarm))
        
        return alarms
    
    def get_alarms_by_state(self, state: str = "ALARM") -> list[dict]:
        """按状态获取告警 (ALARM, OK, INSUFFICIENT_DATA)"""
        response = self.cloudwatch.describe_alarms(StateValue=state)
        alarms = []
        for alarm in response.get("MetricAlarms", []):
            alarms.append(self._parse_alarm(alarm))
        return alarms
    
    def get_alarms_for_resource(self, resource_id: str) -> list[dict]:
        """获取特定资源的告警"""
        all_alarms = self.get_all_alarms()
        resource_alarms = []
        
        for alarm in all_alarms:
            # 检查维度中是否包含该资源
            dimensions = alarm.get("dimensions", {})
            for dim_name, dim_value in dimensions.items():
                if resource_id in dim_value:
                    resource_alarms.append(alarm)
                    break
            
            # 检查告警名称是否包含资源 ID
            if resource_id in alarm.get("name", ""):
                if alarm not in resource_alarms:
                    resource_alarms.append(alarm)
        
        return resource_alarms
    
    def get_alarms_for_resources(self, resource_ids: list[str]) -> dict[str, list[dict]]:
        """批量获取多个资源的告警"""
        all_alarms = self.get_all_alarms()
        result = {rid: [] for rid in resource_ids}
        
        for alarm in all_alarms:
            dimensions = alarm.get("dimensions", {})
            alarm_name = alarm.get("name", "")
            
            for resource_id in resource_ids:
                matched = False
                # 检查维度
                for dim_value in dimensions.values():
                    if resource_id in dim_value:
                        matched = True
                        break
                # 检查告警名称
                if not matched and resource_id in alarm_name:
                    matched = True
                
                if matched:
                    result[resource_id].append(alarm)
        
        return result
    
    def _parse_alarm(self, alarm: dict) -> dict:
        """解析指标告警"""
        dimensions = {}
        for dim in alarm.get("Dimensions", []):
            dimensions[dim["Name"]] = dim["Value"]
        
        return {
            "name": alarm["AlarmName"],
            "arn": alarm["AlarmArn"],
            "state": alarm["StateValue"],
            "state_reason": alarm.get("StateReason", ""),
            "metric_name": alarm.get("MetricName"),
            "namespace": alarm.get("Namespace"),
            "dimensions": dimensions,
            "threshold": alarm.get("Threshold"),
            "comparison": alarm.get("ComparisonOperator"),
            "period": alarm.get("Period"),
            "evaluation_periods": alarm.get("EvaluationPeriods"),
            "updated_at": alarm.get("StateUpdatedTimestamp", "").isoformat() if alarm.get("StateUpdatedTimestamp") else None,
            "type": "metric"
        }
    
    def _parse_composite_alarm(self, alarm: dict) -> dict:
        """解析复合告警"""
        return {
            "name": alarm["AlarmName"],
            "arn": alarm["AlarmArn"],
            "state": alarm["StateValue"],
            "state_reason": alarm.get("StateReason", ""),
            "rule": alarm.get("AlarmRule"),
            "updated_at": alarm.get("StateUpdatedTimestamp", "").isoformat() if alarm.get("StateUpdatedTimestamp") else None,
            "type": "composite",
            "dimensions": {}
        }
