# AWS AIOps Agent 助手 / AWS AIOps Agent Assistant

AWS 智能运维管理平台，提供 VPC 拓扑可视化、告警监控、账单分析、事件调查、健康通知等功能，集成 AI 智能分析能力。

AWS intelligent operations management platform with VPC topology visualization, alarm monitoring, billing analysis, incident investigation, health notifications, and AI-powered analysis.

## 功能特性 / Features

### 多语言支持 / Multi-language Support
- 支持中文和英文界面切换
- AI 对话根据语言设置自动切换响应语言
- 所有区域选择器支持双语显示

- Support Chinese and English interface switching
- AI conversations automatically respond in the selected language
- All region selectors support bilingual display

### 1. 实时拓扑 / Live Topology
- 选择区域和 VPC，自动收集网络资源
- 支持 20+ 种资源类型：VPC、子网、IGW、NAT Gateway、路由表、EC2、安全组、VPC Endpoint、VPC Peering、ALB/NLB/CLB、Transit Gateway、Network ACL、RDS、Aurora、ElastiCache、ECS、EKS、Lambda
- 两种视图模式：静态架构图（PNG）、交互式拓扑图
- 资源统计和详情查看
- 导出功能：下载 PNG 或上传至 S3
- 支持从拓扑图直接发起事件调查

### 2. 工作空间 / Workspace
- 创建工作空间管理多个 VPC 环境
- 保存拓扑快照，支持历史对比
- 存储后端：本地文件或 DynamoDB

### 3. 告警管理 / Alarm Management
- 实时获取 CloudWatch 告警状态
- 告警摘要和详情展示
- AI 告警分析：自动解释告警原因、评估严重性、提供解决建议
- SNS 通知集成
- 支持从告警直接发起事件调查

### 4. 案例管理 / Case Management
- 列出 AWS Support 案例（需要 Support 订阅）
- 自动催促：超过 24 小时未回复的案例提醒
- 看守模式：非工作时间（18:00-09:00）监控案例回复，通过 SNS 通知
- AI 服务质量评分

### 5. 事件调查 / Incident Investigation
- AI 驱动的 AWS 资源问题调查助手
- 支持多种 AWS 资源查询：
  - **计算**: EC2 实例、Lambda 函数、ECS/EKS 容器服务
  - **数据库**: RDS (MySQL/PostgreSQL/SQL Server/Oracle)、Aurora 集群、DocumentDB、DynamoDB、ElastiCache
  - **数据分析**: MSK (Kafka)、OpenSearch
  - **网络**: VPC、子网、安全组、负载均衡器、API Gateway、CloudFront CDN
  - **安全**: WAF Web ACL
  - **存储和消息**: S3 存储桶、SQS 队列、SNS 主题
  - **监控**: CloudWatch 告警、CloudTrail 事件
- 持续对话模式，支持上下文关联
- 快捷调查按钮，一键查询常见问题
- 调查结果可一键创建 Support 案例

### 6. 健康通知 / Health Notifications
- AWS 服务健康状态监控
- 支持查询：
  - AWS Health API 事件（需要 Business/Enterprise Support）
  - RDS 待处理维护操作
  - EC2 计划事件（实例退役、系统维护等）
  - 计划中的服务变更
- 健康状态摘要面板，快速查看待处理事件
- AI 对话分析，提供应对建议

### 7. 账单分析 / Billing Analysis
- 月度/日成本趋势展示
- 按服务分类的成本明细
- 成本预测（需启用 Cost Explorer）
- AI 对话分析：支持持续对话，提供优化建议

### 8. 系统配置 / System Configuration
- LLM 模型配置：支持 AWS Bedrock、Ollama、硅基流动
- 用户管理：添加/删除用户、修改密码
- 权限控制：管理员/普通用户

## 技术栈 / Tech Stack

**后端 / Backend**
- Python 3.10+
- FastAPI
- Boto3 (AWS SDK)
- Strands Agents SDK (AI Agent)

**前端 / Frontend**
- Vue 3
- Element Plus
- Vue Flow (拓扑图)
- Vue I18n (国际化)

## 快速开始 / Quick Start

### 1. 安装依赖 / Install Dependencies

```bash
# 后端 / Backend
pip install -r requirements.txt

# 前端 / Frontend
cd frontend
npm install
```

### 2. 配置环境变量 / Configure Environment Variables

复制示例配置文件并填入实际值：
```bash
cp .env.example .env
```

编辑 `.env` 文件，配置以下内容：

```bash
# LLM 提供商选择: bedrock, ollama, siliconflow
LLM_PROVIDER=bedrock

# AWS Bedrock 配置（需要全球 AWS 账号）
BEDROCK_ACCESS_KEY=your_access_key
BEDROCK_SECRET_KEY=your_secret_key
BEDROCK_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-20250514-v1:0

# 或使用 Ollama（本地部署）
# OLLAMA_HOST=http://localhost:11434
# OLLAMA_MODEL=llama3

# 或使用硅基流动
# SILICONFLOW_API_KEY=your_api_key
# SILICONFLOW_MODEL=Qwen/Qwen2.5-7B-Instruct
```

在 macOS 上设置永久环境变量，编辑 ~/.zshrc 文件：

```bash
# 打开文件
nano ~/.zshrc

# 在文件末尾添加
export BEDROCK_ACCESS_KEY="你的AccessKey"
export BEDROCK_SECRET_KEY="你的SecretKey"
export BEDROCK_REGION="us-east-1"

# 保存后执行
source ~/.zshrc
```

或者用一行命令添加：

```bash
echo 'export BEDROCK_ACCESS_KEY="你的AccessKey"' >> ~/.zshrc
echo 'export BEDROCK_SECRET_KEY="你的SecretKey"' >> ~/.zshrc
echo 'export BEDROCK_REGION="us-east-1"' >> ~/.zshrc
source ~/.zshrc
```

### 3. 配置 AWS 凭证 / Configure AWS Credentials

确保本地已配置 AWS 凭证（用于访问 AWS 资源）：
```bash
aws configure
# 或设置环境变量
export AWS_ACCESS_KEY_ID=xxx
export AWS_SECRET_ACCESS_KEY=xxx
export AWS_DEFAULT_REGION=us-east-1
```

> 注意：Bedrock 的 AK/SK 和 AWS 资源访问的凭证可以不同。Bedrock 需要全球 AWS 账号。

### 4. 启动服务 / Start Services

```bash
# 后端 (端口 8000) / Backend (port 8000)
uvicorn src.main:app --reload --port 8000

# 前端 (端口 5173) / Frontend (port 5173)
cd frontend
npm run dev
```

### 5. 访问 / Access

打开浏览器访问 / Open browser: http://localhost:5173

默认账号 / Default credentials：`admin` / `admin123`

## 目录结构 / Directory Structure

```
aws-aiops-agent/
├── src/
│   ├── api/                    # API 路由
│   │   ├── routes.py           # 拓扑 API
│   │   ├── workspace_routes.py # 工作空间 API
│   │   ├── alarm_routes.py     # 告警 API
│   │   ├── case_routes.py      # 案例 API
│   │   ├── billing_routes.py   # 账单 API
│   │   ├── investigation_routes.py  # 事件调查 API
│   │   ├── health_routes.py    # 健康通知 API
│   │   ├── config_routes.py    # 配置 API
│   │   ├── export_routes.py    # 导出 API
│   │   └── auth_routes.py      # 认证 API
│   ├── agents/                 # AI Agent
│   │   ├── alarm_analyzer.py   # 告警分析 Agent
│   │   ├── billing_analyzer.py # 账单分析 Agent
│   │   ├── case_analyzer.py    # 案例分析 Agent
│   │   ├── investigation_agent.py  # 事件调查 Agent
│   │   └── health_agent.py     # 健康通知 Agent
│   ├── collectors/             # 数据收集器
│   │   ├── vpc_collector.py    # VPC 资源收集
│   │   ├── alarm_collector.py  # 告警收集
│   │   ├── billing_collector.py # 账单收集
│   │   └── case_collector.py   # 案例收集
│   ├── services/               # 业务服务
│   │   ├── workspace_service.py
│   │   ├── config_service.py
│   │   ├── auth_service.py
│   │   ├── case_service.py
│   │   ├── export_service.py
│   │   ├── alarm_monitor_service.py
│   │   └── dynamodb_service.py
│   ├── models/                 # 数据模型
│   │   ├── topology.py
│   │   └── workspace.py
│   ├── visualizer/             # 图表生成
│   │   └── diagram_generator.py
│   └── main.py                 # 应用入口
├── frontend/
│   └── src/
│       ├── api/                # API 调用
│       │   ├── topology.js
│       │   ├── workspace.js
│       │   ├── alarm.js
│       │   ├── case.js
│       │   ├── billing.js
│       │   ├── investigation.js
│       │   ├── health.js
│       │   ├── config.js
│       │   └── export.js
│       ├── auth/               # 认证
│       │   ├── auth.js
│       │   └── cognito.js
│       ├── components/         # Vue 组件
│       │   ├── TopologyFlow.vue
│       │   ├── WorkspaceManager.vue
│       │   ├── AlarmPanel.vue
│       │   ├── AlarmManager.vue
│       │   ├── CaseManager.vue
│       │   ├── InvestigationPanel.vue
│       │   ├── HealthPanel.vue
│       │   ├── BillingAnalyzer.vue
│       │   ├── SystemConfig.vue
│       │   ├── ExportDialog.vue
│       │   └── Login.vue
│       ├── i18n/               # 国际化
│       │   ├── index.js        # i18n 配置
│       │   ├── zh.js           # 中文翻译
│       │   ├── en.js           # 英文翻译
│       │   └── useLocale.js    # 语言切换 Hook
│       ├── App.vue
│       └── main.js
├── data/                       # 数据存储
│   ├── config.json             # 系统配置
│   ├── users.json              # 用户数据
│   ├── sessions.json           # 会话数据
│   ├── snapshots/              # 拓扑快照
│   └── workspaces/             # 工作空间数据
├── scripts/                    # 脚本
│   └── create_tables.py        # DynamoDB 表创建
└── requirements.txt
```

## 配置说明 / Configuration

### AI 模型配置 / AI Model Configuration

在"系统配置"中选择 LLM 提供商：

- **AWS Bedrock**：需要 Global AWS 账号的 AK/SK，固定使用 us-east-1
- **Ollama**：自部署的本地模型服务
- **硅基流动**：国内 API 服务

### 存储后端 / Storage Backend

通过环境变量 `STORAGE_BACKEND` 配置：
- `local`（默认）：本地文件存储
- `dynamodb`：DynamoDB 存储

## API 端点 / API Endpoints

### 拓扑相关 / Topology
- `GET /api/v1/regions` - 获取支持的区域列表（含双语名称）
- `GET /api/v1/vpcs` - 获取 VPC 列表
- `GET /api/v1/topology/{vpc_id}` - 获取 VPC 拓扑
- `GET /api/v1/topology/{vpc_id}/diagram` - 获取拓扑架构图

### 事件调查 / Investigation
- `POST /api/v1/investigation/chat` - 与调查 Agent 对话（支持 lang 参数）
- `POST /api/v1/investigation/chat/stream` - 流式对话（支持 lang 参数）
- `POST /api/v1/investigation/chat/clear` - 清除对话历史
- `GET /api/v1/investigation/chat/history` - 获取对话历史
- `GET /api/v1/investigation/summary` - 获取调查摘要
- `POST /api/v1/investigation/create-case` - 从调查创建案例

### 健康通知 / Health
- `POST /api/v1/health/chat` - 与健康 Agent 对话（支持 lang 参数）
- `POST /api/v1/health/chat/stream` - 流式对话（支持 lang 参数）
- `POST /api/v1/health/chat/clear` - 清除对话历史
- `GET /api/v1/health/chat/history` - 获取对话历史
- `GET /api/v1/health/summary` - 获取健康状态摘要

### 账单分析 / Billing
- `POST /api/v1/billing/chat` - 与账单 Agent 对话（支持 lang 参数）
- `POST /api/v1/billing/chat/stream` - 流式对话（支持 lang 参数）
- `POST /api/v1/billing/chat/clear` - 清除对话历史
- `GET /api/v1/billing/summary` - 获取账单摘要

### 其他 / Others
- `GET /health` - 健康检查

## 注意事项 / Notes

1. AI 分析功能需要配置 LLM 模型
2. 账单分析需要在 AWS 控制台启用 Cost Explorer
3. 案例管理需要 AWS Support 订阅
4. Bedrock 模型需要在 us-east-1 区域启用模型访问权限
5. AWS Health API 完整功能需要 Business 或 Enterprise Support 计划
6. 事件调查和健康通知功能支持中国区和 Global 区域
7. 语言设置保存在浏览器本地存储中，刷新页面后保持

## 许可证 / License

MIT License
