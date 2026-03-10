# 用 AI Agent 重新定义 亚马逊云科技 运维：从告警轰炸到智能决策

> 当你的 亚马逊云科技 账户同时出现 CloudWatch 告警、RDS 维护通知、Support 案例更新和成本异常时，你需要的不是更多的监控面板，而是一个能帮你把这些信息关联起来的智能助手。

## 为什么要做这个项目

运维工程师的日常大概是这样的：

1. 早上打开 CloudWatch，发现 3 个告警
2. 切到 Health Dashboard，看到 RDS 有维护通知
3. 再看 Support 案例，有 2 个待回复
4. 最后查 Cost Explorer，发现本月成本比上月涨了 25%

这些信息散落在不同的 亚马逊云科技 控制台页面，而且它们之间可能存在关联——比如 RDS 维护导致了数据库连接告警，进而影响了应用性能。但要把这些点连起来，全靠运维人员的经验和手动排查。

AIOps Agent 助手就是为了解决这个问题：用 AI Agent 把分散的运维数据聚合起来，自动发现关联，辅助决策。


## 系统架构

![系统架构图](architecture-diagram-en.drawio.png)

整个系统采用前后端分离架构，后端是 Python + FastAPI，前端是 Vue 3 单页应用。核心设计思路是分层架构：

```
前端 (Vue 3 + Element Plus)
    ↓ HTTP/SSE
API 路由层 (FastAPI)
    ↓
服务层 (业务逻辑 + 数据聚合)
    ↓
AI Agent 层 (Strands SDK)  ←→  数据收集层 (Boto3)
    ↓                              ↓
LLM (Bedrock/Ollama/SiliconFlow)   亚马逊云科技 API
```

后端按领域划分为 10 个 API Router，每个领域对应一个独立的路由文件。这种组织方式让代码结构清晰，新增功能时只需要添加对应的路由、Agent 和收集器。

## 核心技术实现

### 1. AI Agent 设计：Strands SDK + 工具方法模式

项目使用 [Strands Agents SDK](https://github.com/strands-agents/sdk-python) 构建 AI Agent。每个 Agent 本质上是一个带有工具集的 LLM 对话实例，Agent 可以根据用户的问题自主决定调用哪些工具来获取信息。

以事件调查 Agent 为例，它注册了 40+ 个工具方法，覆盖 EC2、RDS、Lambda、VPC、安全组等几乎所有常见 亚马逊云科技 资源：

```python
from strands import Agent, tool

class InvestigationAgent:
    def __init__(self):
        self.agent: Optional[Agent] = None
        self._config_version: Optional[str] = None
    
    def _ensure_agent(self):
        """延迟初始化 + 配置变更检测"""
        current_version = self._get_config_version()
        if self.agent is None or self._config_version != current_version:
            model = create_model_from_config()
            self.agent = Agent(
                model=model,
                system_prompt=self._get_system_prompt(self._lang),
                tools=[
                    self.list_ec2_instances,
                    self.describe_ec2_instance,
                    self.get_ec2_metrics,
                    self.list_rds_instances,
                    # ... 40+ 工具方法
                ]
            )
            self._config_version = current_version
    
    @tool
    def list_ec2_instances(self, state: str = "all") -> str:
        """列出 EC2 实例
        Args:
            state: 实例状态过滤 (running/stopped/all)
        """
        ec2 = boto3.client("ec2", region_name=self._region)
        response = ec2.describe_instances(...)
        # 格式化返回结果供 LLM 理解
        result = f"找到 {len(instances)} 个 EC2 实例:\n"
        for inst in instances:
            result += f"  - {inst['id']} ({inst['name']}): {inst['type']}, {inst['state']}\n"
        return result
```

这里有几个关键设计决策：

- **延迟初始化 + 版本检测**：Agent 不在构造函数中创建，而是在首次调用时初始化。同时通过 `_config_version` 追踪 LLM 配置变化，配置变更时自动重建 Agent。这样用户在前端切换 LLM 提供商后，下次对话会自动使用新模型。

- **工具方法返回纯文本**：`@tool` 装饰器标注的方法返回格式化的字符串而非结构化数据。这是因为返回值直接作为 LLM 的上下文输入，纯文本更容易被模型理解和推理。

- **区域动态切换**：每个工具方法内部使用 `self._region` 创建 Boto3 client，支持用户在前端切换 亚马逊云科技 区域后，Agent 自动查询对应区域的资源。


### 2. 多 LLM 后端支持

项目支持三种 LLM 后端，通过工厂函数统一创建：

```python
def create_model_from_config():
    """根据配置创建模型"""
    config = get_config_service().get_config()
    llm_config = config.llm
    
    if llm_config.provider == "bedrock":
        from strands.models import BedrockModel
        boto_session = boto3.Session(
            aws_access_key_id=bedrock_cfg.access_key,
            aws_secret_access_key=bedrock_cfg.secret_key,
            region_name="us-east-1"  # Bedrock 强制 us-east-1
        )
        return BedrockModel(boto_session=boto_session, model_id=model_id)
    
    elif llm_config.provider == "ollama":
        from strands.models import OllamaModel
        return OllamaModel(host=ollama_cfg.host, model=ollama_cfg.model)
    
    elif llm_config.provider == "siliconflow":
        from strands.models.openai import OpenAIModel
        return OpenAIModel(
            client_args={"api_key": sf_cfg.api_key, "base_url": sf_cfg.base_url},
            model_id=sf_cfg.model
        )
```

值得注意的是 Bedrock 的凭证和 亚马逊云科技 资源访问凭证是独立的。Bedrock 需要 Global 亚马逊云科技 账号（通常在 us-east-1），而资源访问可能在中国区（cn-north-1）。这个设计让中国区用户也能使用 Claude 等模型进行分析。

### 3. 运维驾驶舱：并行数据聚合 + AI 关联分析

运维驾驶舱是整个系统的核心功能，它把告警、健康事件、Support 案例、成本数据聚合到一个统一视图中。

![事件调查流程](investigation-flow-v2.png)

数据聚合使用 `asyncio.gather` 并行收集四个数据源：

```python
class DashboardAggregator:
    async def aggregate_all(self) -> DashboardData:
        """并行聚合所有数据源"""
        results = await asyncio.gather(
            self._collect_alarms(),
            self._collect_health_events(),
            self._collect_cases(),
            self._collect_billing(),
            return_exceptions=True  # 单个数据源失败不影响其他
        )
        
        # 每个数据源独立处理错误
        for result in results:
            if isinstance(result, Exception):
                errors[source] = str(result)
            else:
                issues.extend(result.issues)
```

`return_exceptions=True` 是一个关键设计——任何单个数据源的失败（比如没有 Support 订阅导致案例 API 报错）不会影响其他数据源的展示。

所有数据源的数据被转换为统一的 `Issue` 模型：

```python
class Issue(BaseModel):
    id: str                          # 唯一标识
    type: IssueType                  # alarm / health_event / case / cost_anomaly
    title: str
    description: str
    severity: IssueSeverity          # critical / high / medium / low
    status: IssueStatus              # new / acknowledged / in_progress / resolved
    priority_score: int              # 0-100 优先级分数
    resource_id: Optional[str]       # 关联的 亚马逊云科技 资源 ID
    resource_type: Optional[str]     # EC2 / RDS / Lambda 等
    vpc_id: Optional[str]            # 用于关联分析
    subnet_id: Optional[str]         # 用于关联分析
    created_at: datetime
    duration_minutes: int
    raw_data: Dict[str, Any]         # 保留原始数据
```

统一模型的好处是下游的关联分析引擎不需要关心数据来源，只需要基于 `Issue` 的字段进行分析。


### 4. AI 关联分析引擎

关联引擎是驾驶舱的"大脑"，它分析问题之间的关联关系，帮助运维人员快速定位根因。分析分三个维度：

```python
class CorrelationEngine:
    def analyze_correlations(self, issues: List[Issue], lang: str) -> List[CorrelationGroup]:
        # 第一步：按时间窗口分组（默认 30 分钟）
        time_groups = self._group_by_time_window(issues)
        
        for time_group in time_groups:
            if len(time_group) < 2:
                continue
            
            # 第二步：分析资源关联（同 VPC / 同子网）
            resource_correlation = self._analyze_resource_correlation(time_group)
            
            # 第三步：分析服务依赖关联（EC2 → RDS 等）
            dependency_correlation = self._analyze_service_dependency(time_group)
            
            # 生成根因分析和置信度
            if resource_correlation or dependency_correlation:
                root_cause = self._generate_root_cause_analysis_simple(...)
                confidence = self._calculate_confidence(...)
                groups.append(CorrelationGroup(...))
```

服务依赖关联基于预定义的依赖图谱：

```python
service_dependencies = {
    "EC2": ["RDS", "Lambda", "ELB", "ALB", "NLB"],
    "RDS": ["EC2"],
    "Lambda": ["EC2", "RDS", "DynamoDB", "S3"],
    "ALB": ["EC2", "Lambda"],
}
```

当同一时间窗口内出现 EC2 告警和 RDS 告警，且它们在同一个 VPC 中时，引擎会识别出这是一个关联事件，并生成类似"EC2 和 RDS 之间存在服务依赖关系，建议检查数据库连接和性能"的分析。

### 5. 流式对话：SSE 实现实时响应

AI 对话采用 Server-Sent Events (SSE) 实现流式输出，用户不需要等待 Agent 完成所有工具调用后才看到响应：

后端使用 FastAPI 的 `StreamingResponse`：

```python
@router.post("/chat/stream")
async def chat_with_investigation_stream(req: ChatRequest):
    async def generate():
        async for chunk in agent.investigate_stream(req.message, req.session_id):
            encoded = json.dumps(chunk, ensure_ascii=False)
            yield f"data: {encoded}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )
```

前端通过 `fetch` + `ReadableStream` 消费 SSE 流，实时更新对话界面：

```javascript
// 流式输出 - 收到新内容时实时更新 UI
await chatWithInvestigationStream(
    msg, sessionId, region, locale,
    (chunk) => {
        // onChunk: 每收到一段文本就追加到消息中
        streamingContent.value += chunk
        messages.value[assistantMsgIndex].content = streamingContent.value
        scrollToBottom()
    },
    () => { /* onDone: 标记流式结束 */ },
    (error) => { /* onError: 错误处理 */ }
)
```


### 6. VPC 拓扑可视化：20+ 种资源类型

VPC 拓扑收集器是项目中最"重"的数据收集模块，它通过 Boto3 调用 10+ 个 亚马逊云科技 服务 API，收集 VPC 内的所有网络资源并构建拓扑图：

```python
class VpcCollector:
    def collect_topology(self, vpc_id: str) -> VpcTopology:
        nodes, edges = [], []
        
        # 按层次收集 18 种资源类型
        # 1. VPC → 2. Subnet → 3. IGW → 4. NAT → 5. Route Table
        # 6. EC2 → 7. Security Group → 8. VPC Endpoint → 9. VPC Peering
        # 10. ALB/NLB → 11. CLB → 12. Transit Gateway → 13. NACL
        # 14. RDS/Aurora → 15. ElastiCache → 16. ECS → 17. EKS → 18. Lambda
        
        # 每种资源收集后建立与 VPC/Subnet 的边关系
        for inst in self._collect_ec2_instances(vpc_id):
            nodes.append(inst["node"])
            edges.append(TopologyEdge(
                source=inst["node"].id, 
                target=inst["subnet_id"], 
                relation="in_subnet"
            ))
        
        return VpcTopology(vpc_id=vpc_id, nodes=nodes, edges=edges)
```

拓扑数据使用图模型（节点 + 边）表示，前端提供两种渲染方式：
- **静态架构图**：后端使用 `diagrams` 库生成 PNG
- **交互式拓扑图**：前端使用 Vue Flow 渲染，支持拖拽、缩放、点击查看详情

### 7. 配置服务：单例 + 环境变量覆盖

配置管理采用"文件配置 + 环境变量覆盖"的双层策略：

```python
class ConfigService:
    def _load_config(self) -> SystemConfig:
        # 第一层：从 JSON 文件加载
        config = SystemConfig()
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                config = SystemConfig(**json.load(f))
        
        # 第二层：环境变量覆盖（优先级更高）
        if os.getenv("BEDROCK_ACCESS_KEY"):
            config.llm.bedrock.access_key = os.getenv("BEDROCK_ACCESS_KEY")
        if os.getenv("LLM_PROVIDER"):
            config.llm.provider = os.getenv("LLM_PROVIDER")
        
        return config
```

这个设计的好处是：
- 开发环境通过 `.env` 文件配置，方便本地调试
- 生产环境通过环境变量注入敏感信息，不需要把密钥写入文件
- 前端的"系统配置"页面修改的是 JSON 文件，不会覆盖环境变量

## 前端设计

前端是一个 Vue 3 单页应用，使用 Tab 导航组织 8 个功能模块：

```
运维驾驶舱 | 实时拓扑 | 工作空间 | 告警管理 | 案例管理 | 事件调查 | 健康通知 | 账单分析 | 系统配置
```

![页面截图](AIOps-Agent-Demo-images/截屏2026-02-03%2015.38.44.png)

每个功能模块对应一个 Vue 组件，API 调用模块与后端路由一一对应。国际化使用 Vue I18n，支持中英文切换，语言偏好保存在 `localStorage`。

![页面截图](AIOps-Agent-Demo-images/截屏2026-02-03%2015.40.56.png)

运维驾驶舱组件展示了前端的典型模式——摘要卡片 + 问题列表 + 关联分析，支持自动刷新和新问题提醒：

```vue
<script setup>
// 自动刷新 + 新问题检测
const previousIssueIds = ref(new Set())
const newIssueIds = ref([])

function identifyNewIssues(currentIssues) {
    if (previousIssueIds.value.size === 0) {
        previousIssueIds.value = new Set(currentIssues.map(i => i.id))
        return
    }
    // 对比前后两次数据，找出新增的问题
    const newIds = currentIssues
        .filter(i => !previousIssueIds.value.has(i.id))
        .map(i => i.id)
    
    if (newIds.length > 0) {
        ElMessage.warning(`发现 ${newIds.length} 个新问题`)
    }
}
</script>
```

![事件调查对话](AIOps-Agent-Demo-images/截屏2026-02-03%2015.41.43.png)

事件调查面板是 AI 交互的核心界面，左侧提供快捷操作按钮和案例创建功能，右侧是流式对话窗口。调查结果可以一键生成 Support 案例。

![告警分析](AIOps-Agent-Demo-images/截屏2026-02-03%2015.43.01.png)


## 问题状态管理

驾驶舱中的每个问题都有完整的生命周期管理：

```
NEW → ACKNOWLEDGED → IN_PROGRESS → RESOLVED
```

状态变更会记录操作人、时间和备注，持久化到 JSON 文件。已解决的问题在 24 小时后自动从列表中消失。外部状态变化（如 CloudWatch 告警恢复为 OK）会自动同步：

```python
class IssueStateService:
    def sync_external_state(self, issue_id, external_status, source):
        """同步外部状态变化"""
        external_status_map = {
            "OK": IssueStatus.RESOLVED,        # CloudWatch 告警恢复
            "ALARM": IssueStatus.NEW,           # 新告警
            "resolved": IssueStatus.RESOLVED,   # Support 案例关闭
            "opened": IssueStatus.IN_PROGRESS,  # 案例处理中
        }
        mapped_status = external_status_map.get(external_status)
        return self.update_state(issue_id, mapped_status, f"system:{source}")
```

## 项目总结

这个项目的核心价值在于：

1. **数据聚合**：把散落在 CloudWatch、Health Dashboard、Support、Cost Explorer 的运维数据统一到一个视图
2. **AI 关联分析**：自动发现问题之间的时间、资源、服务依赖关联，辅助根因定位
3. **对话式调查**：通过自然语言与 AI Agent 交互，Agent 自主调用 亚马逊云科技 API 收集信息并分析
4. **多 LLM 支持**：Bedrock、Ollama、SiliconFlow 三种后端可切换，适配不同环境

技术栈选择上，FastAPI + Vue 3 的组合开发效率很高，Strands SDK 让 Agent 开发变得简单直接，Pydantic v2 保证了数据模型的类型安全。

如果你也在做 亚马逊云科技 运维相关的工作，希望这个项目的设计思路能给你一些启发。
