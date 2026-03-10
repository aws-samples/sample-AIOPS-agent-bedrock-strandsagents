"""生成 AWS AIOps Agent 助手系统架构图"""
from diagrams import Diagram, Cluster, Edge
from diagrams.aws.compute import EC2, Lambda, ECS, EKS
from diagrams.aws.database import RDS, Aurora, ElastiCache, Dynamodb, DocumentDB
from diagrams.aws.network import VPC, CloudFront, ELB, APIGateway
from diagrams.aws.management import Cloudwatch
from diagrams.aws.security import WAF
from diagrams.aws.integration import SNS, SQS
from diagrams.aws.cost import CostExplorer
from diagrams.aws.general import General
from diagrams.aws.storage import S3
from diagrams.aws.analytics import ManagedStreamingForKafka, ElasticsearchService
from diagrams.onprem.client import User
from diagrams.onprem.compute import Server
from diagrams.programming.framework import Vue, FastAPI
from diagrams.programming.language import Python
import os

# 切换到项目根目录
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

graph_attr = {
    "fontsize": "18",
    "bgcolor": "#FAFBFC",
    "pad": "1.0",
    "nodesep": "0.5",
    "ranksep": "1.2",
}

node_attr = {
    "fontsize": "11",
}

edge_attr = {
    "color": "#888888",
    "penwidth": "1.0",
}

with Diagram(
    "AWS AIOps Agent 助手 — 系统架构",
    filename="architecture-diagram",
    show=False,
    direction="TB",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
    outformat="png",
):
    # ========== 用户层 ==========
    user = User("运维人员\n(浏览器)")

    # ========== 前端层 ==========
    with Cluster("前端 — Vue 3 + Element Plus + Vue Flow", graph_attr={"bgcolor": "#E8F4FD", "style": "rounded", "fontsize": "14"}):
        frontend = Vue("SPA 单页应用\nVite 5 / i18n")
        with Cluster("功能面板 (Tab 导航)"):
            dashboard_ui = General("运维驾驶舱")
            topology_ui = General("VPC 拓扑")
            alarm_ui = General("告警管理")
            case_ui = General("案例管理")
            invest_ui = General("事件调查")
            health_ui = General("健康通知")
            billing_ui = General("账单分析")
            config_ui = General("系统配置")

    # ========== 后端 API 层 ==========
    with Cluster("后端 — FastAPI + Uvicorn (Python 3.10+)", graph_attr={"bgcolor": "#FFF3E0", "style": "rounded", "fontsize": "14"}):
        api_gw = FastAPI("FastAPI\n/api/v1/*")
        with Cluster("API 路由层 (10 个 Router)"):
            r_dashboard = Python("dashboard")
            r_topology = Python("topology")
            r_alarm = Python("alarm")
            r_case = Python("case")
            r_invest = Python("investigation")
            r_health = Python("health")
            r_billing = Python("billing")
            r_config = Python("config")
            r_auth = Python("auth")
            r_export = Python("export")

    # ========== 业务服务层 ==========
    with Cluster("业务服务层", graph_attr={"bgcolor": "#F3E5F5", "style": "rounded", "fontsize": "14"}):
        svc_dashboard = Python("DashboardAggregator\n数据聚合")
        svc_config = Python("ConfigService\n配置管理 (单例)")
        svc_workspace = Python("WorkspaceService\n工作空间/快照")
        svc_issue = Python("IssueStateService\n问题状态跟踪")
        svc_auth = Python("AuthService\n用户认证")
        svc_export = Python("ExportService\n导出 / S3")
        svc_alarm_mon = Python("AlarmMonitorService\nSNS 告警监控")
        svc_case = Python("CaseService\n案例看守")

    # ========== AI Agent 层 ==========
    with Cluster("AI Agent 层 — Strands Agents SDK", graph_attr={"bgcolor": "#E8F5E9", "style": "rounded", "fontsize": "14"}):
        with Cluster("分析 Agent (@tool 装饰器)"):
            ag_alarm = Python("AlarmAnalyzer\n告警智能分析")
            ag_billing = Python("BillingAnalyzer\n成本优化建议")
            ag_case = Python("CaseQualityAnalyzer\n案例质量评估")
            ag_health = Python("HealthAgent\n健康事件分析")
        with Cluster("调查与关联"):
            ag_invest = Python("InvestigationAgent\n事件调查 (40+ 工具)")
            ag_corr = Python("CorrelationEngine\n跨域关联分析")

    # ========== 数据收集层 ==========
    with Cluster("数据收集器 — Boto3 封装", graph_attr={"bgcolor": "#FFF9C4", "style": "rounded", "fontsize": "14"}):
        c_vpc = Python("VpcCollector\n20+ 资源类型")
        c_alarm = Python("AlarmCollector")
        c_billing = Python("BillingCollector")
        c_case = Python("CaseCollector")

    # ========== 数据存储 ==========
    with Cluster("数据存储", graph_attr={"bgcolor": "#EFEBE9", "style": "rounded", "fontsize": "14"}):
        store_json = Server("本地 JSON\ndata/")
        store_dynamo = Dynamodb("DynamoDB\n(可选后端)")

    # ========== LLM 提供商 ==========
    with Cluster("LLM 提供商 (可切换)", graph_attr={"bgcolor": "#FCE4EC", "style": "rounded", "fontsize": "14"}):
        llm_bedrock = General("AWS Bedrock\nClaude")
        llm_ollama = Server("Ollama\n本地模型")
        llm_silicon = General("硅基流动\nSiliconFlow")

    # ========== AWS 云服务 ==========
    with Cluster("AWS 云服务 (Boto3 访问)", graph_attr={"bgcolor": "#E3F2FD", "style": "rounded", "fontsize": "14"}):
        with Cluster("计算"):
            aws_ec2 = EC2("EC2")
            aws_lambda = Lambda("Lambda")
            aws_ecs = ECS("ECS")
            aws_eks = EKS("EKS")
        with Cluster("网络"):
            aws_vpc = VPC("VPC")
            aws_elb = ELB("ELB/ALB/NLB")
            aws_apigw = APIGateway("API GW")
            aws_cf = CloudFront("CloudFront")
        with Cluster("数据库"):
            aws_rds = RDS("RDS")
            aws_aurora = Aurora("Aurora")
            aws_cache = ElastiCache("ElastiCache")
            aws_docdb = DocumentDB("DocumentDB")
        with Cluster("监控与集成"):
            aws_cw = Cloudwatch("CloudWatch")
            aws_sns = SNS("SNS")
            aws_health = General("Health API")
            aws_support = General("Support API")
        with Cluster("其他服务"):
            aws_s3 = S3("S3")
            aws_cost = CostExplorer("Cost Explorer")
            aws_waf = WAF("WAF")
            aws_sqs = SQS("SQS")
            aws_msk = ManagedStreamingForKafka("MSK")
            aws_os = ElasticsearchService("OpenSearch")
            aws_ddb = Dynamodb("DynamoDB")

    # ========== 连线：用户 → 前端 → 后端 ==========
    user >> Edge(label="HTTPS", color="#1565C0") >> frontend
    frontend >> Edge(label="Axios HTTP/SSE", color="#1565C0") >> api_gw

    # ========== 后端 API → 服务层 / Agent ==========
    r_dashboard >> svc_dashboard
    r_config >> svc_config
    r_alarm >> ag_alarm
    r_billing >> ag_billing
    r_health >> ag_health
    r_invest >> ag_invest
    r_case >> svc_case
    r_auth >> svc_auth
    r_export >> svc_export
    r_topology >> c_vpc

    # ========== 服务层 → 收集器 / Agent ==========
    svc_dashboard >> Edge(style="dashed") >> ag_corr
    svc_dashboard >> c_alarm
    svc_dashboard >> c_case
    svc_dashboard >> c_billing
    svc_case >> ag_case
    svc_alarm_mon >> aws_sns

    # ========== Agent → LLM ==========
    ag_alarm >> Edge(color="#C62828", style="dashed") >> llm_bedrock
    ag_billing >> Edge(color="#C62828", style="dashed") >> llm_bedrock
    ag_invest >> Edge(color="#C62828", style="dashed") >> llm_bedrock
    ag_corr >> Edge(color="#C62828", style="dashed") >> llm_bedrock
    ag_health >> Edge(color="#C62828", style="dashed") >> llm_bedrock

    # ========== 收集器 → AWS 服务 ==========
    c_vpc >> Edge(color="#E65100") >> aws_vpc
    c_alarm >> Edge(color="#E65100") >> aws_cw
    c_billing >> Edge(color="#E65100") >> aws_cost
    c_case >> Edge(color="#E65100") >> aws_support

    # ========== InvestigationAgent → AWS 多种资源 ==========
    ag_invest >> Edge(color="#2E7D32", style="dashed", label="40+ @tool\nBoto3") >> aws_ec2
    ag_invest >> Edge(color="#2E7D32", style="dashed") >> aws_rds
    ag_invest >> Edge(color="#2E7D32", style="dashed") >> aws_lambda
    ag_invest >> Edge(color="#2E7D32", style="dashed") >> aws_s3
    ag_invest >> Edge(color="#2E7D32", style="dashed") >> aws_cw

    # ========== 存储连线 ==========
    svc_workspace >> store_json
    svc_workspace >> Edge(style="dashed", label="STORAGE_BACKEND") >> store_dynamo
    svc_config >> store_json
    svc_auth >> store_json
    svc_issue >> store_json
