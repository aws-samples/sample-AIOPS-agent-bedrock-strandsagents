---
inclusion: always
---

# 项目结构

```
src/                        # Python 后端
  main.py                   # FastAPI 应用入口，挂载所有路由
  api/                      # API 路由处理（每个领域一个 FastAPI APIRouter）
    routes.py               # 拓扑接口（/api/v1/*）
    alarm_routes.py         # 告警接口
    billing_routes.py       # 账单接口
    case_routes.py          # 案例管理接口
    investigation_routes.py # 事件调查对话接口
    health_routes.py        # 健康通知接口
    dashboard_routes.py     # 运维驾驶舱接口
    config_routes.py        # 系统配置接口
    auth_routes.py          # 认证接口
    export_routes.py        # 导出接口
  agents/                   # AI Agent 类（使用 Strands SDK）
    alarm_analyzer.py       # CloudWatch 告警分析
    billing_analyzer.py     # 成本分析
    case_analyzer.py        # Support 案例分析
    investigation_agent.py  # 事件调查
    health_agent.py         # 健康事件分析
    correlation_engine.py   # 跨领域问题关联
  collectors/               # AWS 数据收集器（Boto3 封装）
    vpc_collector.py        # VPC 资源收集
    alarm_collector.py      # CloudWatch 告警收集
    billing_collector.py    # Cost Explorer 数据
    case_collector.py       # Support 案例收集
  services/                 # 业务逻辑层
    config_service.py       # 系统配置（JSON 文件 + 环境变量覆盖）
    auth_service.py         # 用户认证
    workspace_service.py    # 工作空间/快照管理
    dashboard_aggregator.py # 运维驾驶舱数据聚合
    issue_state_service.py  # 问题状态跟踪
    alarm_monitor_service.py
    case_service.py
    export_service.py
    dynamodb_service.py
  models/                   # Pydantic 数据模型
    topology.py             # VpcTopology、TopologyNode、TopologyEdge
    workspace.py            # 工作空间模型
    dashboard_models.py     # Issue、CorrelationGroup、SummaryCard
  visualizer/               # 图表生成
    diagram_generator.py

frontend/                   # Vue 3 单页应用
  src/
    main.js                 # 应用启动（Element Plus、i18n）
    App.vue                 # 根组件，Tab 导航
    api/                    # Axios API 模块（每个后端领域一个文件）
    auth/                   # 认证工具（本地 + Cognito）
    components/             # Vue 单文件组件（每个功能面板一个组件）
    i18n/                   # 语言文件（zh.js、en.js）及配置

data/                       # 运行时数据（JSON 文件存储）
  config.json               # 系统配置
  users.json                # 用户账号
  sessions.json             # 认证会话
  workspaces/               # 已保存的工作空间
  snapshots/                # 拓扑快照

tests/                      # 后端 pytest 测试
scripts/                    # 工具脚本（如 DynamoDB 建表）
```

## 架构模式
- 后端采用分层架构：API 路由 → 服务层 → 收集器/Agent → AWS API
- 所有 API 路由以 `/api/v1/` 为前缀，按领域组织
- AI Agent 使用 Strands SDK，工具方法用 `@tool` 装饰器标注
- Agent 延迟初始化，LLM 配置变更时自动重建（版本检查模式）
- 配置服务使用单例模式，支持文件配置 + 环境变量覆盖
- 前端为单页应用，Tab 导航，每个功能对应一个组件
- 前端 API 模块与后端路由分组一一对应
- 国际化使用 Vue I18n Composition API（`useI18n()`）
