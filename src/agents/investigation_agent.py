"""事件调查 Agent - 调查 AWS 资源问题"""
import json
import boto3
from typing import Dict, List, Optional
from strands import Agent, tool
from .alarm_analyzer import create_model_from_config


class InvestigationAgent:
    """使用 AI 调查 AWS 资源问题并提供建议"""
    
    def __init__(self):
        self.agent: Optional[Agent] = None
        self.conversation_history: List[Dict] = []
        self._config_version: Optional[str] = None
        self._region = "cn-north-1"
        self._lang = "zh"
    
    def _get_config_version(self) -> str:
        from ..services.config_service import get_config_service
        config = get_config_service().get_config()
        llm = config.llm
        return f"{llm.provider}:{llm.bedrock.model_id}:{llm.ollama.host}:{llm.siliconflow.model}:{self._lang}"
    
    def _ensure_agent(self):
        current_version = self._get_config_version()
        if self.agent is None or self._config_version != current_version:
            print(f"创建事件调查 Agent，配置版本: {current_version}")
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt(self._lang),
                tools=[
                    self.list_ec2_instances,
                    self.describe_ec2_instance,
                    self.get_ec2_metrics,
                    self.list_security_groups,
                    self.describe_security_group,
                    self.list_vpcs,
                    self.describe_vpc,
                    self.list_subnets,
                    self.list_rds_instances,
                    self.describe_rds_instance,
                    self.list_aurora_clusters,
                    self.describe_aurora_cluster,
                    self.list_lambda_functions,
                    self.describe_lambda_function,
                    self.get_cloudwatch_alarms,
                    self.get_recent_cloudtrail_events,
                    self.list_s3_buckets,
                    self.get_s3_bucket_info,
                    self.list_load_balancers,
                    self.describe_load_balancer,
                    # ECS/EKS
                    self.list_ecs_clusters,
                    self.describe_ecs_cluster,
                    self.list_ecs_services,
                    self.list_eks_clusters,
                    self.describe_eks_cluster,
                    # DocumentDB
                    self.list_docdb_clusters,
                    self.describe_docdb_cluster,
                    # MSK
                    self.list_msk_clusters,
                    self.describe_msk_cluster,
                    # OpenSearch
                    self.list_opensearch_domains,
                    self.describe_opensearch_domain,
                    # WAF
                    self.list_waf_web_acls,
                    self.describe_waf_web_acl,
                    # API Gateway
                    self.list_api_gateways,
                    self.describe_api_gateway,
                    # CloudFront
                    self.list_cloudfront_distributions,
                    self.describe_cloudfront_distribution,
                    # DynamoDB
                    self.list_dynamodb_tables,
                    self.describe_dynamodb_table,
                    # SQS/SNS
                    self.list_sqs_queues,
                    self.list_sns_topics,
                    # ElastiCache
                    self.list_elasticache_clusters,
                    self.describe_elasticache_cluster
                ]
            )
            self._config_version = current_version
    
    def _get_system_prompt(self, lang: str = "zh") -> str:
        if lang == "en":
            return """You are a professional AWS resource investigation expert, responsible for helping users investigate and diagnose AWS resource issues.

You can use the following tools to get AWS resource information:

【Compute Resources】
- list_ec2_instances / describe_ec2_instance: EC2 instances
- get_ec2_metrics: EC2 CloudWatch metrics
- list_lambda_functions / describe_lambda_function: Lambda functions
- list_ecs_clusters / describe_ecs_cluster / list_ecs_services: ECS container services
- list_eks_clusters / describe_eks_cluster: EKS Kubernetes services

【Databases】
- list_rds_instances / describe_rds_instance: RDS databases (MySQL/PostgreSQL/SQL Server/Oracle)
- list_aurora_clusters / describe_aurora_cluster: Aurora clusters
- list_docdb_clusters / describe_docdb_cluster: DocumentDB (MongoDB compatible)
- list_dynamodb_tables / describe_dynamodb_table: DynamoDB
- list_elasticache_clusters / describe_elasticache_cluster: ElastiCache (Redis/Memcached)

【Data Analytics】
- list_msk_clusters / describe_msk_cluster: MSK (Kafka)
- list_opensearch_domains / describe_opensearch_domain: OpenSearch

【Network and Security】
- list_vpcs / describe_vpc / list_subnets: VPC networks
- list_security_groups / describe_security_group: Security groups
- list_load_balancers / describe_load_balancer: Load balancers
- list_api_gateways / describe_api_gateway: API Gateway
- list_cloudfront_distributions / describe_cloudfront_distribution: CloudFront CDN
- list_waf_web_acls / describe_waf_web_acl: WAF firewall

【Storage and Messaging】
- list_s3_buckets / get_s3_bucket_info: S3 buckets
- list_sqs_queues: SQS message queues
- list_sns_topics: SNS notification topics

【Monitoring and Audit】
- get_cloudwatch_alarms: CloudWatch alarms
- get_recent_cloudtrail_events: CloudTrail operation events

When investigating issues, you need to:
1. Understand the problem described by the user
2. Use appropriate tools to collect relevant information
3. Analyze the collected data
4. Find the root cause of the problem
5. Provide specific solution recommendations

Please respond in English with clear, professional analysis and recommendations."""
        
        return """你是一个专业的 AWS 资源调查专家，负责帮助用户调查和诊断 AWS 资源问题。

你可以使用以下工具获取 AWS 资源信息：

【计算资源】
- list_ec2_instances / describe_ec2_instance: EC2 实例
- get_ec2_metrics: EC2 CloudWatch 指标
- list_lambda_functions / describe_lambda_function: Lambda 函数
- list_ecs_clusters / describe_ecs_cluster / list_ecs_services: ECS 容器服务
- list_eks_clusters / describe_eks_cluster: EKS Kubernetes 服务

【数据库】
- list_rds_instances / describe_rds_instance: RDS 数据库（MySQL/PostgreSQL/SQL Server/Oracle）
- list_aurora_clusters / describe_aurora_cluster: Aurora 集群
- list_docdb_clusters / describe_docdb_cluster: DocumentDB（MongoDB 兼容）
- list_dynamodb_tables / describe_dynamodb_table: DynamoDB
- list_elasticache_clusters / describe_elasticache_cluster: ElastiCache（Redis/Memcached）

【数据分析】
- list_msk_clusters / describe_msk_cluster: MSK（Kafka）
- list_opensearch_domains / describe_opensearch_domain: OpenSearch

【网络和安全】
- list_vpcs / describe_vpc / list_subnets: VPC 网络
- list_security_groups / describe_security_group: 安全组
- list_load_balancers / describe_load_balancer: 负载均衡器
- list_api_gateways / describe_api_gateway: API Gateway
- list_cloudfront_distributions / describe_cloudfront_distribution: CloudFront CDN
- list_waf_web_acls / describe_waf_web_acl: WAF 防火墙

【存储和消息】
- list_s3_buckets / get_s3_bucket_info: S3 存储桶
- list_sqs_queues: SQS 消息队列
- list_sns_topics: SNS 通知主题

【监控和审计】
- get_cloudwatch_alarms: CloudWatch 告警
- get_recent_cloudtrail_events: CloudTrail 操作事件

调查问题时，你需要：
1. 理解用户描述的问题
2. 使用合适的工具收集相关信息
3. 分析收集到的数据
4. 找出问题的根本原因
5. 提供具体的解决建议

请用中文回复，提供清晰、专业的分析和建议。"""

    def set_region(self, region: str):
        """设置 AWS 区域"""
        self._region = region
    
    def set_language(self, lang: str):
        """设置响应语言 (zh/en)"""
        if lang in ["zh", "en"]:
            self._lang = lang
            # 语言变化时重置 agent
            self.agent = None
    
    @tool
    def list_ec2_instances(self, state: str = "all") -> str:
        """列出 EC2 实例
        Args:
            state: 实例状态过滤 (running/stopped/all)
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            filters = []
            if state != "all":
                filters.append({"Name": "instance-state-name", "Values": [state]})
            response = ec2.describe_instances(Filters=filters if filters else [])
            
            instances = []
            for reservation in response.get("Reservations", []):
                for inst in reservation.get("Instances", []):
                    name = ""
                    for tag in inst.get("Tags", []):
                        if tag["Key"] == "Name":
                            name = tag["Value"]
                            break
                    instances.append({
                        "id": inst["InstanceId"],
                        "name": name,
                        "type": inst["InstanceType"],
                        "state": inst["State"]["Name"],
                        "private_ip": inst.get("PrivateIpAddress", ""),
                        "public_ip": inst.get("PublicIpAddress", "")
                    })
            
            if not instances:
                return "没有找到 EC2 实例"
            
            result = f"找到 {len(instances)} 个 EC2 实例:\n"
            for inst in instances:
                result += f"  - {inst['id']} ({inst['name']}): {inst['type']}, {inst['state']}, IP: {inst['private_ip']}\n"
            return result
        except Exception as e:
            return f"获取 EC2 实例失败: {str(e)}"

    @tool
    def describe_ec2_instance(self, instance_id: str) -> str:
        """获取 EC2 实例详细信息
        Args:
            instance_id: EC2 实例 ID
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            response = ec2.describe_instances(InstanceIds=[instance_id])
            
            if not response.get("Reservations"):
                return f"未找到实例 {instance_id}"
            
            inst = response["Reservations"][0]["Instances"][0]
            name = ""
            for tag in inst.get("Tags", []):
                if tag["Key"] == "Name":
                    name = tag["Value"]
                    break
            
            result = f"""EC2 实例详情 ({instance_id}):
  名称: {name}
  类型: {inst['InstanceType']}
  状态: {inst['State']['Name']}
  私有 IP: {inst.get('PrivateIpAddress', 'N/A')}
  公有 IP: {inst.get('PublicIpAddress', 'N/A')}
  VPC: {inst.get('VpcId', 'N/A')}
  子网: {inst.get('SubnetId', 'N/A')}
  AMI: {inst.get('ImageId', 'N/A')}
  启动时间: {inst.get('LaunchTime', 'N/A')}
  安全组: {', '.join([sg['GroupId'] for sg in inst.get('SecurityGroups', [])])}
  IAM 角色: {inst.get('IamInstanceProfile', {}).get('Arn', 'N/A')}"""
            return result
        except Exception as e:
            return f"获取实例详情失败: {str(e)}"
    
    @tool
    def get_ec2_metrics(self, instance_id: str, metric_name: str = "CPUUtilization", hours: int = 1) -> str:
        """获取 EC2 实例的 CloudWatch 指标
        Args:
            instance_id: EC2 实例 ID
            metric_name: 指标名称 (CPUUtilization/NetworkIn/NetworkOut/DiskReadOps/DiskWriteOps)
            hours: 查询时间范围（小时）
        """
        try:
            from datetime import datetime, timedelta
            cw = boto3.client("cloudwatch", region_name=self._region)
            
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
            
            response = cw.get_metric_statistics(
                Namespace="AWS/EC2",
                MetricName=metric_name,
                Dimensions=[{"Name": "InstanceId", "Value": instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=["Average", "Maximum"]
            )
            
            datapoints = response.get("Datapoints", [])
            if not datapoints:
                return f"没有找到 {metric_name} 指标数据"
            
            datapoints.sort(key=lambda x: x["Timestamp"])
            result = f"{instance_id} 的 {metric_name} 指标 (最近 {hours} 小时):\n"
            for dp in datapoints[-6:]:
                result += f"  {dp['Timestamp'].strftime('%H:%M')}: 平均 {dp['Average']:.2f}, 最大 {dp['Maximum']:.2f}\n"
            return result
        except Exception as e:
            return f"获取指标失败: {str(e)}"

    @tool
    def list_security_groups(self, vpc_id: str = "") -> str:
        """列出安全组
        Args:
            vpc_id: VPC ID（可选，用于过滤）
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            filters = []
            if vpc_id:
                filters.append({"Name": "vpc-id", "Values": [vpc_id]})
            response = ec2.describe_security_groups(Filters=filters if filters else [])
            
            sgs = response.get("SecurityGroups", [])
            if not sgs:
                return "没有找到安全组"
            
            result = f"找到 {len(sgs)} 个安全组:\n"
            for sg in sgs[:20]:
                result += f"  - {sg['GroupId']} ({sg['GroupName']}): {sg.get('Description', '')[:50]}\n"
            return result
        except Exception as e:
            return f"获取安全组失败: {str(e)}"
    
    @tool
    def describe_security_group(self, group_id: str) -> str:
        """获取安全组详细信息
        Args:
            group_id: 安全组 ID
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            response = ec2.describe_security_groups(GroupIds=[group_id])
            
            if not response.get("SecurityGroups"):
                return f"未找到安全组 {group_id}"
            
            sg = response["SecurityGroups"][0]
            result = f"""安全组详情 ({group_id}):
  名称: {sg['GroupName']}
  描述: {sg.get('Description', '')}
  VPC: {sg.get('VpcId', 'N/A')}
  
入站规则:"""
            for rule in sg.get("IpPermissions", []):
                proto = rule.get("IpProtocol", "all")
                from_port = rule.get("FromPort", "all")
                to_port = rule.get("ToPort", "all")
                sources = [ip["CidrIp"] for ip in rule.get("IpRanges", [])]
                sources += [sg["GroupId"] for sg in rule.get("UserIdGroupPairs", [])]
                result += f"\n  - {proto} {from_port}-{to_port} from {', '.join(sources) or 'N/A'}"
            
            result += "\n\n出站规则:"
            for rule in sg.get("IpPermissionsEgress", []):
                proto = rule.get("IpProtocol", "all")
                from_port = rule.get("FromPort", "all")
                to_port = rule.get("ToPort", "all")
                dests = [ip["CidrIp"] for ip in rule.get("IpRanges", [])]
                result += f"\n  - {proto} {from_port}-{to_port} to {', '.join(dests) or 'all'}"
            return result
        except Exception as e:
            return f"获取安全组详情失败: {str(e)}"

    @tool
    def list_vpcs(self) -> str:
        """列出所有 VPC"""
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            response = ec2.describe_vpcs()
            
            vpcs = response.get("Vpcs", [])
            if not vpcs:
                return "没有找到 VPC"
            
            result = f"找到 {len(vpcs)} 个 VPC:\n"
            for vpc in vpcs:
                name = ""
                for tag in vpc.get("Tags", []):
                    if tag["Key"] == "Name":
                        name = tag["Value"]
                        break
                result += f"  - {vpc['VpcId']} ({name}): {vpc['CidrBlock']}, 默认: {vpc.get('IsDefault', False)}\n"
            return result
        except Exception as e:
            return f"获取 VPC 失败: {str(e)}"
    
    @tool
    def describe_vpc(self, vpc_id: str) -> str:
        """获取 VPC 详细信息
        Args:
            vpc_id: VPC ID
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            response = ec2.describe_vpcs(VpcIds=[vpc_id])
            
            if not response.get("Vpcs"):
                return f"未找到 VPC {vpc_id}"
            
            vpc = response["Vpcs"][0]
            name = ""
            for tag in vpc.get("Tags", []):
                if tag["Key"] == "Name":
                    name = tag["Value"]
                    break
            
            # 获取子网数量
            subnets = ec2.describe_subnets(Filters=[{"Name": "vpc-id", "Values": [vpc_id]}])
            subnet_count = len(subnets.get("Subnets", []))
            
            result = f"""VPC 详情 ({vpc_id}):
  名称: {name}
  CIDR: {vpc['CidrBlock']}
  状态: {vpc['State']}
  是否默认: {vpc.get('IsDefault', False)}
  子网数量: {subnet_count}
  DHCP 选项集: {vpc.get('DhcpOptionsId', 'N/A')}"""
            return result
        except Exception as e:
            return f"获取 VPC 详情失败: {str(e)}"
    
    @tool
    def list_subnets(self, vpc_id: str = "") -> str:
        """列出子网
        Args:
            vpc_id: VPC ID（可选，用于过滤）
        """
        try:
            ec2 = boto3.client("ec2", region_name=self._region)
            filters = []
            if vpc_id:
                filters.append({"Name": "vpc-id", "Values": [vpc_id]})
            response = ec2.describe_subnets(Filters=filters if filters else [])
            
            subnets = response.get("Subnets", [])
            if not subnets:
                return "没有找到子网"
            
            result = f"找到 {len(subnets)} 个子网:\n"
            for subnet in subnets:
                name = ""
                for tag in subnet.get("Tags", []):
                    if tag["Key"] == "Name":
                        name = tag["Value"]
                        break
                result += f"  - {subnet['SubnetId']} ({name}): {subnet['CidrBlock']}, AZ: {subnet['AvailabilityZone']}\n"
            return result
        except Exception as e:
            return f"获取子网失败: {str(e)}"

    @tool
    def list_rds_instances(self) -> str:
        """列出 RDS 实例"""
        try:
            rds = boto3.client("rds", region_name=self._region)
            response = rds.describe_db_instances()
            
            instances = response.get("DBInstances", [])
            if not instances:
                return "没有找到 RDS 实例"
            
            result = f"找到 {len(instances)} 个 RDS 实例:\n"
            for inst in instances:
                result += f"  - {inst['DBInstanceIdentifier']}: {inst['Engine']} {inst.get('EngineVersion', '')}, {inst['DBInstanceClass']}, {inst['DBInstanceStatus']}\n"
            return result
        except Exception as e:
            return f"获取 RDS 实例失败: {str(e)}"
    
    @tool
    def describe_rds_instance(self, db_instance_id: str) -> str:
        """获取 RDS 实例详细信息
        Args:
            db_instance_id: RDS 实例标识符
        """
        try:
            rds = boto3.client("rds", region_name=self._region)
            response = rds.describe_db_instances(DBInstanceIdentifier=db_instance_id)
            
            if not response.get("DBInstances"):
                return f"未找到 RDS 实例 {db_instance_id}"
            
            inst = response["DBInstances"][0]
            result = f"""RDS 实例详情 ({db_instance_id}):
  引擎: {inst['Engine']} {inst.get('EngineVersion', '')}
  实例类型: {inst['DBInstanceClass']}
  状态: {inst['DBInstanceStatus']}
  存储: {inst.get('AllocatedStorage', 0)} GB
  多可用区: {inst.get('MultiAZ', False)}
  VPC: {inst.get('DBSubnetGroup', {}).get('VpcId', 'N/A')}
  端点: {inst.get('Endpoint', {}).get('Address', 'N/A')}:{inst.get('Endpoint', {}).get('Port', 'N/A')}
  安全组: {', '.join([sg['VpcSecurityGroupId'] for sg in inst.get('VpcSecurityGroups', [])])}
  备份保留: {inst.get('BackupRetentionPeriod', 0)} 天"""
            return result
        except Exception as e:
            return f"获取 RDS 实例详情失败: {str(e)}"
    
    @tool
    def list_lambda_functions(self) -> str:
        """列出 Lambda 函数"""
        try:
            lam = boto3.client("lambda", region_name=self._region)
            response = lam.list_functions()
            
            functions = response.get("Functions", [])
            if not functions:
                return "没有找到 Lambda 函数"
            
            result = f"找到 {len(functions)} 个 Lambda 函数:\n"
            for func in functions[:20]:
                result += f"  - {func['FunctionName']}: {func['Runtime']}, {func['MemorySize']}MB, 超时 {func['Timeout']}s\n"
            return result
        except Exception as e:
            return f"获取 Lambda 函数失败: {str(e)}"
    
    @tool
    def describe_lambda_function(self, function_name: str) -> str:
        """获取 Lambda 函数详细信息
        Args:
            function_name: Lambda 函数名称
        """
        try:
            lam = boto3.client("lambda", region_name=self._region)
            response = lam.get_function(FunctionName=function_name)
            
            config = response.get("Configuration", {})
            result = f"""Lambda 函数详情 ({function_name}):
  运行时: {config.get('Runtime', 'N/A')}
  内存: {config.get('MemorySize', 0)} MB
  超时: {config.get('Timeout', 0)} 秒
  代码大小: {config.get('CodeSize', 0)} 字节
  最后修改: {config.get('LastModified', 'N/A')}
  角色: {config.get('Role', 'N/A')}
  VPC: {config.get('VpcConfig', {}).get('VpcId', '无')}
  环境变量数: {len(config.get('Environment', {}).get('Variables', {}))}"""
            return result
        except Exception as e:
            return f"获取 Lambda 函数详情失败: {str(e)}"

    @tool
    def get_cloudwatch_alarms(self, state: str = "all") -> str:
        """获取 CloudWatch 告警
        Args:
            state: 告警状态过滤 (ALARM/OK/INSUFFICIENT_DATA/all)
        """
        try:
            cw = boto3.client("cloudwatch", region_name=self._region)
            if state == "all":
                response = cw.describe_alarms()
            else:
                response = cw.describe_alarms(StateValue=state)
            
            alarms = response.get("MetricAlarms", [])
            if not alarms:
                return "没有找到 CloudWatch 告警"
            
            result = f"找到 {len(alarms)} 个告警:\n"
            for alarm in alarms[:15]:
                result += f"  - {alarm['AlarmName']}: {alarm['StateValue']}, {alarm['MetricName']}\n"
            return result
        except Exception as e:
            return f"获取告警失败: {str(e)}"
    
    @tool
    def get_recent_cloudtrail_events(self, event_name: str = "", hours: int = 24) -> str:
        """获取最近的 CloudTrail 事件
        Args:
            event_name: 事件名称过滤（可选）
            hours: 查询时间范围（小时）
        """
        try:
            from datetime import datetime, timedelta
            ct = boto3.client("cloudtrail", region_name=self._region)
            
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
            
            kwargs = {"StartTime": start_time, "EndTime": end_time, "MaxResults": 20}
            if event_name:
                kwargs["LookupAttributes"] = [{"AttributeKey": "EventName", "AttributeValue": event_name}]
            
            response = ct.lookup_events(**kwargs)
            events = response.get("Events", [])
            
            if not events:
                return "没有找到 CloudTrail 事件"
            
            result = f"最近 {hours} 小时的事件:\n"
            for event in events:
                result += f"  - {event['EventTime'].strftime('%m-%d %H:%M')}: {event['EventName']} by {event.get('Username', 'N/A')}\n"
            return result
        except Exception as e:
            return f"获取 CloudTrail 事件失败: {str(e)}"
    
    @tool
    def list_s3_buckets(self) -> str:
        """列出 S3 存储桶"""
        try:
            s3 = boto3.client("s3", region_name=self._region)
            response = s3.list_buckets()
            
            buckets = response.get("Buckets", [])
            if not buckets:
                return "没有找到 S3 存储桶"
            
            result = f"找到 {len(buckets)} 个 S3 存储桶:\n"
            for bucket in buckets[:20]:
                result += f"  - {bucket['Name']}: 创建于 {bucket['CreationDate'].strftime('%Y-%m-%d')}\n"
            return result
        except Exception as e:
            return f"获取 S3 存储桶失败: {str(e)}"
    
    @tool
    def get_s3_bucket_info(self, bucket_name: str) -> str:
        """获取 S3 存储桶信息
        Args:
            bucket_name: 存储桶名称
        """
        try:
            s3 = boto3.client("s3", region_name=self._region)
            
            # 获取位置
            try:
                location = s3.get_bucket_location(Bucket=bucket_name)
                region = location.get("LocationConstraint") or "us-east-1"
            except:
                region = "未知"
            
            # 获取版本控制状态
            try:
                versioning = s3.get_bucket_versioning(Bucket=bucket_name)
                versioning_status = versioning.get("Status", "未启用")
            except:
                versioning_status = "未知"
            
            result = f"""S3 存储桶信息 ({bucket_name}):
  区域: {region}
  版本控制: {versioning_status}"""
            return result
        except Exception as e:
            return f"获取存储桶信息失败: {str(e)}"

    @tool
    def list_load_balancers(self) -> str:
        """列出负载均衡器"""
        try:
            elbv2 = boto3.client("elbv2", region_name=self._region)
            response = elbv2.describe_load_balancers()
            
            lbs = response.get("LoadBalancers", [])
            if not lbs:
                return "没有找到负载均衡器"
            
            result = f"找到 {len(lbs)} 个负载均衡器:\n"
            for lb in lbs:
                result += f"  - {lb['LoadBalancerName']}: {lb['Type']}, {lb['State']['Code']}, {lb.get('DNSName', '')[:50]}\n"
            return result
        except Exception as e:
            return f"获取负载均衡器失败: {str(e)}"
    
    @tool
    def describe_load_balancer(self, lb_name: str) -> str:
        """获取负载均衡器详细信息
        Args:
            lb_name: 负载均衡器名称
        """
        try:
            elbv2 = boto3.client("elbv2", region_name=self._region)
            response = elbv2.describe_load_balancers(Names=[lb_name])
            
            if not response.get("LoadBalancers"):
                return f"未找到负载均衡器 {lb_name}"
            
            lb = response["LoadBalancers"][0]
            result = f"""负载均衡器详情 ({lb_name}):
  类型: {lb['Type']}
  状态: {lb['State']['Code']}
  DNS: {lb.get('DNSName', 'N/A')}
  VPC: {lb.get('VpcId', 'N/A')}
  可用区: {', '.join([az['ZoneName'] for az in lb.get('AvailabilityZones', [])])}
  Scheme: {lb.get('Scheme', 'N/A')}"""
            return result
        except Exception as e:
            return f"获取负载均衡器详情失败: {str(e)}"

    # ==================== Aurora 集群 ====================
    @tool
    def list_aurora_clusters(self) -> str:
        """列出 Aurora 集群"""
        try:
            rds = boto3.client("rds", region_name=self._region)
            response = rds.describe_db_clusters()
            clusters = response.get("DBClusters", [])
            if not clusters:
                return "没有找到 Aurora 集群"
            result = f"找到 {len(clusters)} 个 Aurora 集群:\n"
            for c in clusters:
                result += f"  - {c['DBClusterIdentifier']}: {c['Engine']} {c.get('EngineVersion', '')}, {c['Status']}, 节点数: {len(c.get('DBClusterMembers', []))}\n"
            return result
        except Exception as e:
            return f"获取 Aurora 集群失败: {str(e)}"

    @tool
    def describe_aurora_cluster(self, cluster_id: str) -> str:
        """获取 Aurora 集群详情
        Args:
            cluster_id: Aurora 集群标识符
        """
        try:
            rds = boto3.client("rds", region_name=self._region)
            response = rds.describe_db_clusters(DBClusterIdentifier=cluster_id)
            if not response.get("DBClusters"):
                return f"未找到 Aurora 集群 {cluster_id}"
            c = response["DBClusters"][0]
            members = c.get("DBClusterMembers", [])
            writer = next((m["DBInstanceIdentifier"] for m in members if m.get("IsClusterWriter")), "N/A")
            readers = [m["DBInstanceIdentifier"] for m in members if not m.get("IsClusterWriter")]
            result = f"""Aurora 集群详情 ({cluster_id}):
  引擎: {c['Engine']} {c.get('EngineVersion', '')}
  状态: {c['Status']}
  写入节点: {writer}
  读取节点: {', '.join(readers) or '无'}
  端点: {c.get('Endpoint', 'N/A')}
  读取端点: {c.get('ReaderEndpoint', 'N/A')}
  端口: {c.get('Port', 'N/A')}
  多可用区: {c.get('MultiAZ', False)}
  备份保留: {c.get('BackupRetentionPeriod', 0)} 天"""
            return result
        except Exception as e:
            return f"获取 Aurora 集群详情失败: {str(e)}"

    # ==================== ECS ====================
    @tool
    def list_ecs_clusters(self) -> str:
        """列出 ECS 集群"""
        try:
            ecs = boto3.client("ecs", region_name=self._region)
            response = ecs.list_clusters()
            arns = response.get("clusterArns", [])
            if not arns:
                return "没有找到 ECS 集群"
            details = ecs.describe_clusters(clusters=arns)
            result = f"找到 {len(arns)} 个 ECS 集群:\n"
            for c in details.get("clusters", []):
                result += f"  - {c['clusterName']}: {c['status']}, 服务数: {c.get('activeServicesCount', 0)}, 任务数: {c.get('runningTasksCount', 0)}\n"
            return result
        except Exception as e:
            return f"获取 ECS 集群失败: {str(e)}"

    @tool
    def describe_ecs_cluster(self, cluster_name: str) -> str:
        """获取 ECS 集群详情
        Args:
            cluster_name: ECS 集群名称
        """
        try:
            ecs = boto3.client("ecs", region_name=self._region)
            response = ecs.describe_clusters(clusters=[cluster_name], include=["STATISTICS"])
            if not response.get("clusters"):
                return f"未找到 ECS 集群 {cluster_name}"
            c = response["clusters"][0]
            result = f"""ECS 集群详情 ({cluster_name}):
  状态: {c['status']}
  活跃服务数: {c.get('activeServicesCount', 0)}
  运行任务数: {c.get('runningTasksCount', 0)}
  待处理任务数: {c.get('pendingTasksCount', 0)}
  容器实例数: {c.get('registeredContainerInstancesCount', 0)}"""
            return result
        except Exception as e:
            return f"获取 ECS 集群详情失败: {str(e)}"

    @tool
    def list_ecs_services(self, cluster_name: str) -> str:
        """列出 ECS 集群中的服务
        Args:
            cluster_name: ECS 集群名称
        """
        try:
            ecs = boto3.client("ecs", region_name=self._region)
            response = ecs.list_services(cluster=cluster_name)
            arns = response.get("serviceArns", [])
            if not arns:
                return f"集群 {cluster_name} 中没有服务"
            details = ecs.describe_services(cluster=cluster_name, services=arns)
            result = f"集群 {cluster_name} 中的服务:\n"
            for s in details.get("services", []):
                result += f"  - {s['serviceName']}: {s['status']}, 期望: {s.get('desiredCount', 0)}, 运行: {s.get('runningCount', 0)}\n"
            return result
        except Exception as e:
            return f"获取 ECS 服务失败: {str(e)}"

    # ==================== EKS ====================
    @tool
    def list_eks_clusters(self) -> str:
        """列出 EKS 集群"""
        try:
            eks = boto3.client("eks", region_name=self._region)
            response = eks.list_clusters()
            clusters = response.get("clusters", [])
            if not clusters:
                return "没有找到 EKS 集群"
            result = f"找到 {len(clusters)} 个 EKS 集群:\n"
            for name in clusters:
                detail = eks.describe_cluster(name=name)["cluster"]
                result += f"  - {name}: {detail['status']}, 版本: {detail.get('version', 'N/A')}\n"
            return result
        except Exception as e:
            return f"获取 EKS 集群失败: {str(e)}"

    @tool
    def describe_eks_cluster(self, cluster_name: str) -> str:
        """获取 EKS 集群详情
        Args:
            cluster_name: EKS 集群名称
        """
        try:
            eks = boto3.client("eks", region_name=self._region)
            response = eks.describe_cluster(name=cluster_name)
            c = response.get("cluster", {})
            result = f"""EKS 集群详情 ({cluster_name}):
  状态: {c.get('status', 'N/A')}
  版本: {c.get('version', 'N/A')}
  端点: {c.get('endpoint', 'N/A')[:60]}...
  VPC: {c.get('resourcesVpcConfig', {}).get('vpcId', 'N/A')}
  子网: {', '.join(c.get('resourcesVpcConfig', {}).get('subnetIds', [])[:3])}..."""
            return result
        except Exception as e:
            return f"获取 EKS 集群详情失败: {str(e)}"

    # ==================== DocumentDB ====================
    @tool
    def list_docdb_clusters(self) -> str:
        """列出 DocumentDB 集群"""
        try:
            docdb = boto3.client("docdb", region_name=self._region)
            response = docdb.describe_db_clusters()
            clusters = [c for c in response.get("DBClusters", []) if c.get("Engine") == "docdb"]
            if not clusters:
                return "没有找到 DocumentDB 集群"
            result = f"找到 {len(clusters)} 个 DocumentDB 集群:\n"
            for c in clusters:
                result += f"  - {c['DBClusterIdentifier']}: {c['Status']}, 节点数: {len(c.get('DBClusterMembers', []))}\n"
            return result
        except Exception as e:
            return f"获取 DocumentDB 集群失败: {str(e)}"

    @tool
    def describe_docdb_cluster(self, cluster_id: str) -> str:
        """获取 DocumentDB 集群详情
        Args:
            cluster_id: DocumentDB 集群标识符
        """
        try:
            docdb = boto3.client("docdb", region_name=self._region)
            response = docdb.describe_db_clusters(DBClusterIdentifier=cluster_id)
            if not response.get("DBClusters"):
                return f"未找到 DocumentDB 集群 {cluster_id}"
            c = response["DBClusters"][0]
            result = f"""DocumentDB 集群详情 ({cluster_id}):
  引擎版本: {c.get('EngineVersion', 'N/A')}
  状态: {c['Status']}
  端点: {c.get('Endpoint', 'N/A')}
  读取端点: {c.get('ReaderEndpoint', 'N/A')}
  端口: {c.get('Port', 'N/A')}
  节点数: {len(c.get('DBClusterMembers', []))}
  备份保留: {c.get('BackupRetentionPeriod', 0)} 天"""
            return result
        except Exception as e:
            return f"获取 DocumentDB 集群详情失败: {str(e)}"

    # ==================== MSK (Kafka) ====================
    @tool
    def list_msk_clusters(self) -> str:
        """列出 MSK (Kafka) 集群"""
        try:
            msk = boto3.client("kafka", region_name=self._region)
            response = msk.list_clusters_v2()
            clusters = response.get("ClusterInfoList", [])
            if not clusters:
                return "没有找到 MSK 集群"
            result = f"找到 {len(clusters)} 个 MSK 集群:\n"
            for c in clusters:
                result += f"  - {c.get('ClusterName', 'N/A')}: {c.get('State', 'N/A')}, 类型: {c.get('ClusterType', 'N/A')}\n"
            return result
        except Exception as e:
            return f"获取 MSK 集群失败: {str(e)}"

    @tool
    def describe_msk_cluster(self, cluster_arn: str) -> str:
        """获取 MSK 集群详情
        Args:
            cluster_arn: MSK 集群 ARN
        """
        try:
            msk = boto3.client("kafka", region_name=self._region)
            response = msk.describe_cluster_v2(ClusterArn=cluster_arn)
            c = response.get("ClusterInfo", {})
            provisioned = c.get("Provisioned", {})
            result = f"""MSK 集群详情:
  名称: {c.get('ClusterName', 'N/A')}
  状态: {c.get('State', 'N/A')}
  类型: {c.get('ClusterType', 'N/A')}
  Kafka 版本: {provisioned.get('CurrentBrokerSoftwareInfo', {}).get('KafkaVersion', 'N/A')}
  Broker 数量: {provisioned.get('NumberOfBrokerNodes', 'N/A')}"""
            return result
        except Exception as e:
            return f"获取 MSK 集群详情失败: {str(e)}"

    # ==================== OpenSearch ====================
    @tool
    def list_opensearch_domains(self) -> str:
        """列出 OpenSearch 域"""
        try:
            opensearch = boto3.client("opensearch", region_name=self._region)
            response = opensearch.list_domain_names()
            domains = response.get("DomainNames", [])
            if not domains:
                return "没有找到 OpenSearch 域"
            result = f"找到 {len(domains)} 个 OpenSearch 域:\n"
            for d in domains:
                result += f"  - {d['DomainName']} (引擎: {d.get('EngineType', 'OpenSearch')})\n"
            return result
        except Exception as e:
            return f"获取 OpenSearch 域失败: {str(e)}"

    @tool
    def describe_opensearch_domain(self, domain_name: str) -> str:
        """获取 OpenSearch 域详情
        Args:
            domain_name: OpenSearch 域名称
        """
        try:
            opensearch = boto3.client("opensearch", region_name=self._region)
            response = opensearch.describe_domain(DomainName=domain_name)
            d = response.get("DomainStatus", {})
            cluster = d.get("ClusterConfig", {})
            result = f"""OpenSearch 域详情 ({domain_name}):
  引擎版本: {d.get('EngineVersion', 'N/A')}
  状态: {'处理中' if d.get('Processing') else '可用'}
  端点: {d.get('Endpoint', d.get('Endpoints', {}).get('vpc', 'N/A'))}
  实例类型: {cluster.get('InstanceType', 'N/A')}
  实例数量: {cluster.get('InstanceCount', 'N/A')}
  存储类型: {d.get('EBSOptions', {}).get('VolumeType', 'N/A')}
  存储大小: {d.get('EBSOptions', {}).get('VolumeSize', 'N/A')} GB"""
            return result
        except Exception as e:
            return f"获取 OpenSearch 域详情失败: {str(e)}"

    # ==================== WAF ====================
    @tool
    def list_waf_web_acls(self, scope: str = "REGIONAL") -> str:
        """列出 WAF Web ACL
        Args:
            scope: 范围 (REGIONAL/CLOUDFRONT)
        """
        try:
            wafv2 = boto3.client("wafv2", region_name=self._region if scope == "REGIONAL" else "us-east-1")
            response = wafv2.list_web_acls(Scope=scope)
            acls = response.get("WebACLs", [])
            if not acls:
                return f"没有找到 WAF Web ACL (scope={scope})"
            result = f"找到 {len(acls)} 个 WAF Web ACL:\n"
            for acl in acls:
                result += f"  - {acl['Name']}: {acl.get('Description', '无描述')[:50]}\n"
            return result
        except Exception as e:
            return f"获取 WAF Web ACL 失败: {str(e)}"

    @tool
    def describe_waf_web_acl(self, name: str, acl_id: str, scope: str = "REGIONAL") -> str:
        """获取 WAF Web ACL 详情
        Args:
            name: Web ACL 名称
            acl_id: Web ACL ID
            scope: 范围 (REGIONAL/CLOUDFRONT)
        """
        try:
            wafv2 = boto3.client("wafv2", region_name=self._region if scope == "REGIONAL" else "us-east-1")
            response = wafv2.get_web_acl(Name=name, Scope=scope, Id=acl_id)
            acl = response.get("WebACL", {})
            rules = acl.get("Rules", [])
            result = f"""WAF Web ACL 详情 ({name}):
  ID: {acl.get('Id', 'N/A')}
  默认动作: {acl.get('DefaultAction', {})}
  规则数量: {len(rules)}
  规则列表:"""
            for r in rules[:10]:
                result += f"\n    - {r['Name']}: 优先级 {r.get('Priority', 'N/A')}"
            return result
        except Exception as e:
            return f"获取 WAF Web ACL 详情失败: {str(e)}"

    # ==================== API Gateway ====================
    @tool
    def list_api_gateways(self) -> str:
        """列出 API Gateway (REST API 和 HTTP API)"""
        try:
            result = ""
            # REST API
            apigw = boto3.client("apigateway", region_name=self._region)
            rest_apis = apigw.get_rest_apis().get("items", [])
            if rest_apis:
                result += f"REST API ({len(rest_apis)} 个):\n"
                for api in rest_apis[:10]:
                    result += f"  - {api['name']}: {api['id']}\n"
            # HTTP API
            apigwv2 = boto3.client("apigatewayv2", region_name=self._region)
            http_apis = apigwv2.get_apis().get("Items", [])
            if http_apis:
                result += f"\nHTTP API ({len(http_apis)} 个):\n"
                for api in http_apis[:10]:
                    result += f"  - {api['Name']}: {api['ApiId']}, 协议: {api.get('ProtocolType', 'N/A')}\n"
            return result or "没有找到 API Gateway"
        except Exception as e:
            return f"获取 API Gateway 失败: {str(e)}"

    @tool
    def describe_api_gateway(self, api_id: str, api_type: str = "REST") -> str:
        """获取 API Gateway 详情
        Args:
            api_id: API ID
            api_type: API 类型 (REST/HTTP)
        """
        try:
            if api_type == "REST":
                apigw = boto3.client("apigateway", region_name=self._region)
                api = apigw.get_rest_api(restApiId=api_id)
                stages = apigw.get_stages(restApiId=api_id).get("item", [])
                result = f"""REST API 详情 ({api_id}):
  名称: {api.get('name', 'N/A')}
  描述: {api.get('description', '无')}
  创建时间: {api.get('createdDate', 'N/A')}
  阶段: {', '.join([s['stageName'] for s in stages])}"""
            else:
                apigwv2 = boto3.client("apigatewayv2", region_name=self._region)
                api = apigwv2.get_api(ApiId=api_id)
                result = f"""HTTP API 详情 ({api_id}):
  名称: {api.get('Name', 'N/A')}
  协议: {api.get('ProtocolType', 'N/A')}
  端点: {api.get('ApiEndpoint', 'N/A')}"""
            return result
        except Exception as e:
            return f"获取 API Gateway 详情失败: {str(e)}"

    # ==================== CloudFront ====================
    @tool
    def list_cloudfront_distributions(self) -> str:
        """列出 CloudFront 分配"""
        try:
            cf = boto3.client("cloudfront", region_name="us-east-1")
            response = cf.list_distributions()
            items = response.get("DistributionList", {}).get("Items", [])
            if not items:
                return "没有找到 CloudFront 分配"
            result = f"找到 {len(items)} 个 CloudFront 分配:\n"
            for d in items[:15]:
                result += f"  - {d['Id']}: {d.get('DomainName', 'N/A')}, 状态: {d.get('Status', 'N/A')}\n"
            return result
        except Exception as e:
            return f"获取 CloudFront 分配失败: {str(e)}"

    @tool
    def describe_cloudfront_distribution(self, distribution_id: str) -> str:
        """获取 CloudFront 分配详情
        Args:
            distribution_id: CloudFront 分配 ID
        """
        try:
            cf = boto3.client("cloudfront", region_name="us-east-1")
            response = cf.get_distribution(Id=distribution_id)
            d = response.get("Distribution", {})
            config = d.get("DistributionConfig", {})
            origins = config.get("Origins", {}).get("Items", [])
            result = f"""CloudFront 分配详情 ({distribution_id}):
  域名: {d.get('DomainName', 'N/A')}
  状态: {d.get('Status', 'N/A')}
  启用: {config.get('Enabled', False)}
  源站数量: {len(origins)}
  源站: {', '.join([o.get('DomainName', '')[:40] for o in origins[:3]])}
  默认根对象: {config.get('DefaultRootObject', '无')}"""
            return result
        except Exception as e:
            return f"获取 CloudFront 分配详情失败: {str(e)}"

    # ==================== DynamoDB ====================
    @tool
    def list_dynamodb_tables(self) -> str:
        """列出 DynamoDB 表"""
        try:
            dynamodb = boto3.client("dynamodb", region_name=self._region)
            response = dynamodb.list_tables()
            tables = response.get("TableNames", [])
            if not tables:
                return "没有找到 DynamoDB 表"
            result = f"找到 {len(tables)} 个 DynamoDB 表:\n"
            for name in tables[:20]:
                result += f"  - {name}\n"
            return result
        except Exception as e:
            return f"获取 DynamoDB 表失败: {str(e)}"

    @tool
    def describe_dynamodb_table(self, table_name: str) -> str:
        """获取 DynamoDB 表详情
        Args:
            table_name: DynamoDB 表名称
        """
        try:
            dynamodb = boto3.client("dynamodb", region_name=self._region)
            response = dynamodb.describe_table(TableName=table_name)
            t = response.get("Table", {})
            result = f"""DynamoDB 表详情 ({table_name}):
  状态: {t.get('TableStatus', 'N/A')}
  项目数: {t.get('ItemCount', 0)}
  大小: {t.get('TableSizeBytes', 0) / 1024 / 1024:.2f} MB
  计费模式: {t.get('BillingModeSummary', {}).get('BillingMode', 'PROVISIONED')}
  读取容量: {t.get('ProvisionedThroughput', {}).get('ReadCapacityUnits', 'N/A')}
  写入容量: {t.get('ProvisionedThroughput', {}).get('WriteCapacityUnits', 'N/A')}
  GSI 数量: {len(t.get('GlobalSecondaryIndexes', []))}"""
            return result
        except Exception as e:
            return f"获取 DynamoDB 表详情失败: {str(e)}"

    # ==================== SQS ====================
    @tool
    def list_sqs_queues(self) -> str:
        """列出 SQS 队列"""
        try:
            sqs = boto3.client("sqs", region_name=self._region)
            response = sqs.list_queues()
            urls = response.get("QueueUrls", [])
            if not urls:
                return "没有找到 SQS 队列"
            result = f"找到 {len(urls)} 个 SQS 队列:\n"
            for url in urls[:20]:
                name = url.split("/")[-1]
                result += f"  - {name}\n"
            return result
        except Exception as e:
            return f"获取 SQS 队列失败: {str(e)}"

    # ==================== SNS ====================
    @tool
    def list_sns_topics(self) -> str:
        """列出 SNS 主题"""
        try:
            sns = boto3.client("sns", region_name=self._region)
            response = sns.list_topics()
            topics = response.get("Topics", [])
            if not topics:
                return "没有找到 SNS 主题"
            result = f"找到 {len(topics)} 个 SNS 主题:\n"
            for t in topics[:20]:
                arn = t["TopicArn"]
                name = arn.split(":")[-1]
                result += f"  - {name}\n"
            return result
        except Exception as e:
            return f"获取 SNS 主题失败: {str(e)}"

    # ==================== ElastiCache ====================
    @tool
    def list_elasticache_clusters(self) -> str:
        """列出 ElastiCache 集群"""
        try:
            ec = boto3.client("elasticache", region_name=self._region)
            response = ec.describe_cache_clusters()
            clusters = response.get("CacheClusters", [])
            if not clusters:
                return "没有找到 ElastiCache 集群"
            result = f"找到 {len(clusters)} 个 ElastiCache 集群:\n"
            for c in clusters:
                result += f"  - {c['CacheClusterId']}: {c['Engine']} {c.get('EngineVersion', '')}, {c['CacheClusterStatus']}, {c.get('CacheNodeType', 'N/A')}\n"
            return result
        except Exception as e:
            return f"获取 ElastiCache 集群失败: {str(e)}"

    @tool
    def describe_elasticache_cluster(self, cluster_id: str) -> str:
        """获取 ElastiCache 集群详情
        Args:
            cluster_id: ElastiCache 集群 ID
        """
        try:
            ec = boto3.client("elasticache", region_name=self._region)
            response = ec.describe_cache_clusters(CacheClusterId=cluster_id, ShowCacheNodeInfo=True)
            if not response.get("CacheClusters"):
                return f"未找到 ElastiCache 集群 {cluster_id}"
            c = response["CacheClusters"][0]
            nodes = c.get("CacheNodes", [])
            result = f"""ElastiCache 集群详情 ({cluster_id}):
  引擎: {c['Engine']} {c.get('EngineVersion', '')}
  状态: {c['CacheClusterStatus']}
  节点类型: {c.get('CacheNodeType', 'N/A')}
  节点数量: {c.get('NumCacheNodes', 0)}
  可用区: {c.get('PreferredAvailabilityZone', 'N/A')}
  端点: {nodes[0].get('Endpoint', {}).get('Address', 'N/A') if nodes else 'N/A'}"""
            return result
        except Exception as e:
            return f"获取 ElastiCache 集群详情失败: {str(e)}"

    def investigate(self, user_message: str, session_id: str = "default") -> Dict:
        """调查问题（支持持续对话）"""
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
                "response": f"调查失败: {str(e)}",
                "session_id": session_id
            }
    
    async def investigate_stream(self, user_message: str, session_id: str = "default"):
        """调查问题（流式输出）"""
        self._ensure_agent()
        
        self.conversation_history.append({"role": "user", "content": user_message})
        full_response = []
        
        try:
            # 使用 strands agent 的异步流式调用
            async for event in self.agent.stream_async(user_message):
                if isinstance(event, dict) and 'data' in event:
                    # 文本块事件
                    chunk = event['data']
                    if isinstance(chunk, str):
                        full_response.append(chunk)
                        yield chunk
            
            # 保存完整响应到历史
            complete_response = ''.join(full_response)
            if complete_response:
                self.conversation_history.append({"role": "assistant", "content": complete_response})
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_msg = f"调查失败: {str(e)}"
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
    
    def get_summary(self) -> str:
        """获取调查过程摘要"""
        if not self.conversation_history:
            return "没有调查记录"
        
        summary_parts = []
        for msg in self.conversation_history:
            if msg["role"] == "user":
                summary_parts.append(f"问题: {msg['content']}")
            else:
                summary_parts.append(f"分析: {msg['content'][:500]}...")
        return "\n\n".join(summary_parts)
    
    def clear_history(self, session_id: str = "default"):
        self.conversation_history = []
        return {"success": True, "message": "对话历史已清除"}
    
    def get_history(self, session_id: str = "default") -> List[Dict]:
        return self.conversation_history


# 全局单例（按 session 管理）
_investigators: Dict[str, InvestigationAgent] = {}


def get_investigation_agent(session_id: str = "default") -> InvestigationAgent:
    global _investigators
    if session_id not in _investigators:
        _investigators[session_id] = InvestigationAgent()
    return _investigators[session_id]
