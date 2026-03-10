# 设计文档

## 概述

运维驾驶舱（Ops Dashboard）采用前后端分离架构，后端提供数据聚合和 AI 分析 API，前端实现统一的可视化界面。设计充分复用现有的告警、健康、案例、账单 API，通过新增聚合层实现数据整合和智能分析。

### 设计目标

1. **最小侵入**：复用现有 API，不修改已有模块
2. **松耦合**：聚合层与各数据源解耦，单个数据源故障不影响整体
3. **可扩展**：支持未来添加新的数据源
4. **高性能**：并行获取数据，支持增量更新

## 架构

```mermaid
graph TB
    subgraph Frontend
        DC[OpsDashboard.vue]
        SC[SummaryCards]
        IL[IssueList]
        CG[CorrelationGroup]
    end
    
    subgraph Backend
        DR[dashboard_routes.py]
        AGG[DashboardAggregator]
        CE[CorrelationEngine]
        IS[IssueStateService]
    end
    
    subgraph ExistingAPIs
        AA[/api/v1/alarms/summary]
        HA[/api/v1/health/summary]
        CA[/api/v1/cases]
        BA[/api/v1/billing/summary]
    end
    
    DC --> DR
    DR --> AGG
    AGG --> AA
    AGG --> HA
    AGG --> CA
    AGG --> BA
    DR --> CE
    DR --> IS
    CE --> AGG
```

### 数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant FE as 前端
    participant API as Dashboard API
    participant AGG as Aggregator
    participant CE as CorrelationEngine
    participant DS as 数据源APIs
    
    U->>FE: 打开驾驶舱
    FE->>API: GET /api/v1/dashboard/overview
    API->>AGG: aggregate_all()
    par 并行获取
        AGG->>DS: GET /alarms/summary
        AGG->>DS: GET /health/summary
        AGG->>DS: GET /cases
        AGG->>DS: GET /billing/summary
    end
    AGG-->>API: 聚合数据
    API->>CE: analyze_correlations()
    CE-->>API: 关联分析结果
    API-->>FE: 完整响应
    FE-->>U: 渲染界面
```

## 组件与接口

### 后端组件

#### 1. DashboardAggregator（数据聚合器）

负责从多个数据源收集数据并转换为统一的 Issue 格式。

```python
class DashboardAggregator:
    """驾驶舱数据聚合器"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.region = region
        self.alarm_collector = AlarmCollector(region)
        self.case_service = get_case_service(region)
        self.billing_collector = BillingCollector()
    
    async def aggregate_all(self) -> DashboardData:
        """并行聚合所有数据源"""
        pass
    
    def _convert_alarm_to_issue(self, alarm: dict) -> Issue:
        """将告警转换为统一的 Issue 格式"""
        pass
    
    def _convert_health_event_to_issue(self, event: dict) -> Issue:
        """将健康事件转换为统一的 Issue 格式"""
        pass
    
    def _convert_case_to_issue(self, case: dict) -> Issue:
        """将案例转换为统一的 Issue 格式"""
        pass
    
    def _convert_cost_anomaly_to_issue(self, anomaly: dict) -> Issue:
        """将成本异常转换为统一的 Issue 格式"""
        pass
    
    def calculate_priority_score(self, issue: Issue) -> int:
        """计算优先级分数 (0-100)"""
        pass
```

#### 2. CorrelationEngine（关联分析引擎）

使用 AI 分析问题之间的关联关系。

```python
class CorrelationEngine:
    """AI 驱动的问题关联分析引擎"""
    
    def __init__(self):
        self.agent: Optional[Agent] = None
        self.time_window_minutes = 30
    
    def analyze_correlations(
        self, 
        issues: List[Issue],
        lang: str = "zh"
    ) -> List[CorrelationGroup]:
        """分析问题列表中的关联关系"""
        pass
    
    def _group_by_time_window(self, issues: List[Issue]) -> List[List[Issue]]:
        """按时间窗口分组"""
        pass
    
    def _analyze_resource_correlation(self, issues: List[Issue]) -> Optional[str]:
        """分析资源关联（VPC、子网、安全组）"""
        pass
    
    def _generate_root_cause_analysis(
        self, 
        group: CorrelationGroup,
        lang: str
    ) -> str:
        """生成根因分析说明"""
        pass
```

#### 3. IssueStateService（问题状态服务）

管理问题的状态追踪和持久化。

```python
class IssueStateService:
    """问题状态管理服务"""
    
    def __init__(self, storage_path: str = "data/issue_states.json"):
        self.storage_path = storage_path
        self._states: Dict[str, IssueState] = {}
    
    def get_state(self, issue_id: str) -> Optional[IssueState]:
        """获取问题状态"""
        pass
    
    def update_state(
        self, 
        issue_id: str, 
        status: str, 
        operator: str
    ) -> IssueState:
        """更新问题状态"""
        pass
    
    def get_state_history(self, issue_id: str) -> List[StateChange]:
        """获取状态变更历史"""
        pass
    
    def sync_external_state(self, issue_id: str, external_status: str):
        """同步外部状态变化"""
        pass
    
    def _persist(self):
        """持久化到文件"""
        pass
    
    def _load(self):
        """从文件加载"""
        pass
```

#### 4. Dashboard API Routes

```python
# dashboard_routes.py

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])

@router.get("/overview")
async def get_dashboard_overview(
    region: str = Query(default="cn-north-1"),
    lang: str = Query(default="zh")
) -> DashboardOverview:
    """获取驾驶舱概览数据"""
    pass

@router.get("/issues")
async def get_issues(
    region: str = Query(default="cn-north-1"),
    issue_type: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    lang: str = Query(default="zh")
) -> IssueListResponse:
    """获取问题列表（支持筛选）"""
    pass

@router.get("/issues/{issue_id}")
async def get_issue_detail(
    issue_id: str,
    region: str = Query(default="cn-north-1")
) -> IssueDetail:
    """获取问题详情"""
    pass

@router.put("/issues/{issue_id}/status")
async def update_issue_status(
    issue_id: str,
    req: UpdateStatusRequest,
    region: str = Query(default="cn-north-1")
) -> IssueState:
    """更新问题状态"""
    pass

@router.get("/correlations")
async def get_correlations(
    region: str = Query(default="cn-north-1"),
    lang: str = Query(default="zh")
) -> CorrelationResponse:
    """获取关联分析结果"""
    pass
```

### 前端组件

#### 1. OpsDashboard.vue（主页面）

```vue
<template>
  <div class="ops-dashboard">
    <!-- 摘要卡片区域 -->
    <div class="summary-section">
      <SummaryCard 
        v-for="card in summaryCards" 
        :key="card.type"
        :data="card"
        @click="navigateToDetail(card.type)"
      />
    </div>
    
    <!-- 问题列表区域 -->
    <div class="issues-section">
      <IssueFilters v-model="filters" />
      <IssueList 
        :issues="filteredIssues"
        :correlations="correlations"
        @status-change="handleStatusChange"
      />
    </div>
    
    <!-- 刷新控制 -->
    <RefreshControl 
      v-model:interval="refreshInterval"
      :loading="loading"
      @refresh="fetchData"
    />
  </div>
</template>
```

#### 2. SummaryCard.vue（摘要卡片）

```vue
<template>
  <el-card class="summary-card" :class="cardClass" @click="$emit('click')">
    <div class="card-header">
      <el-icon :size="24"><component :is="icon" /></el-icon>
      <span class="title">{{ title }}</span>
    </div>
    <div class="card-body">
      <div class="main-value">{{ mainValue }}</div>
      <div class="sub-info">{{ subInfo }}</div>
    </div>
    <div v-if="error" class="error-overlay">
      <el-icon><WarningFilled /></el-icon>
      <span>{{ $t('dashboard.loadError') }}</span>
    </div>
  </el-card>
</template>
```

#### 3. IssueList.vue（问题列表）

```vue
<template>
  <div class="issue-list">
    <!-- 关联组展示 -->
    <CorrelationGroup
      v-for="group in correlationGroups"
      :key="group.id"
      :group="group"
      @status-change="$emit('status-change', $event)"
    />
    
    <!-- 独立问题展示 -->
    <IssueItem
      v-for="issue in standaloneIssues"
      :key="issue.id"
      :issue="issue"
      @status-change="$emit('status-change', $event)"
    />
  </div>
</template>
```

#### 4. CorrelationGroup.vue（关联组）

```vue
<template>
  <el-collapse-item :name="group.id">
    <template #title>
      <div class="correlation-header">
        <el-tag type="warning">{{ $t('dashboard.correlatedIssues') }}</el-tag>
        <span class="count">{{ group.issues.length }} {{ $t('dashboard.issues') }}</span>
        <span class="analysis">{{ group.summary }}</span>
      </div>
    </template>
    
    <div class="correlation-content">
      <div class="ai-analysis">
        <el-icon><MagicStick /></el-icon>
        <p>{{ group.rootCauseAnalysis }}</p>
      </div>
      
      <IssueItem
        v-for="issue in group.issues"
        :key="issue.id"
        :issue="issue"
        :compact="true"
        @status-change="$emit('status-change', $event)"
      />
    </div>
  </el-collapse-item>
</template>
```

## 数据模型

### Issue（统一问题模型）

```python
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class IssueType(str, Enum):
    ALARM = "alarm"
    HEALTH_EVENT = "health_event"
    CASE = "case"
    COST_ANOMALY = "cost_anomaly"

class IssueSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class IssueStatus(str, Enum):
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"

class Issue(BaseModel):
    id: str                          # 唯一标识符
    type: IssueType                  # 问题类型
    title: str                       # 问题标题
    description: str                 # 问题描述
    severity: IssueSeverity          # 严重性
    status: IssueStatus              # 当前状态
    priority_score: int              # 优先级分数 (0-100)
    source: str                      # 来源（如 CloudWatch, Health API）
    resource_id: Optional[str]       # 关联资源 ID
    resource_type: Optional[str]     # 资源类型
    vpc_id: Optional[str]            # VPC ID（用于关联分析）
    subnet_id: Optional[str]         # 子网 ID
    created_at: datetime             # 创建时间
    updated_at: datetime             # 更新时间
    duration_minutes: int            # 持续时间（分钟）
    raw_data: dict                   # 原始数据

class IssueState(BaseModel):
    issue_id: str
    status: IssueStatus
    updated_at: datetime
    updated_by: str
    history: List['StateChange']

class StateChange(BaseModel):
    from_status: IssueStatus
    to_status: IssueStatus
    changed_at: datetime
    changed_by: str
    comment: Optional[str]
```

### CorrelationGroup（关联组模型）

```python
class CorrelationGroup(BaseModel):
    id: str                          # 关联组 ID
    issues: List[Issue]              # 组内问题列表
    correlation_type: str            # 关联类型（resource/time/dependency）
    summary: str                     # 关联摘要
    root_cause_analysis: str         # AI 生成的根因分析
    confidence: float                # 置信度 (0-1)
    created_at: datetime
```

### DashboardOverview（概览响应模型）

```python
class SummaryCard(BaseModel):
    type: str                        # 卡片类型
    title: str                       # 标题
    main_value: int                  # 主要数值
    sub_info: str                    # 附加信息
    trend: Optional[str]             # 趋势（up/down/stable）
    error: Optional[str]             # 错误信息

class DashboardOverview(BaseModel):
    summary_cards: List[SummaryCard]
    issues: List[Issue]
    correlations: List[CorrelationGroup]
    last_updated: datetime
```

### 优先级计算算法

```python
def calculate_priority_score(issue: Issue) -> int:
    """
    计算优先级分数 (0-100)
    
    权重分配：
    - 严重性 (severity): 40%
    - 影响范围 (scope): 30%
    - 持续时间 (duration): 30%
    """
    # 严重性分数
    severity_scores = {
        IssueSeverity.CRITICAL: 100,
        IssueSeverity.HIGH: 75,
        IssueSeverity.MEDIUM: 50,
        IssueSeverity.LOW: 25
    }
    severity_score = severity_scores.get(issue.severity, 50)
    
    # 影响范围分数（基于问题类型和资源类型）
    scope_scores = {
        IssueType.ALARM: 70,        # 告警通常影响单个资源
        IssueType.HEALTH_EVENT: 90, # 健康事件可能影响多个资源
        IssueType.CASE: 50,         # 案例影响范围不确定
        IssueType.COST_ANOMALY: 60  # 成本异常影响财务
    }
    scope_score = scope_scores.get(issue.type, 50)
    
    # 持续时间分数（越长越紧急）
    if issue.duration_minutes < 5:
        duration_score = 30
    elif issue.duration_minutes < 30:
        duration_score = 50
    elif issue.duration_minutes < 60:
        duration_score = 70
    elif issue.duration_minutes < 240:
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
```


## 正确性属性

*正确性属性是指在系统所有有效执行中都应该保持为真的特征或行为——本质上是关于系统应该做什么的形式化陈述。属性作为人类可读规范和机器可验证正确性保证之间的桥梁。*

### Property 1: 摘要统计正确性

*For any* 告警列表、健康事件列表、案例列表和成本数据，聚合器生成的摘要卡片中的数量统计应该与原始数据的实际数量一致。

**Validates: Requirements 1.1, 1.2, 1.3, 1.4**

### Property 2: 错误隔离

*For any* 数据源组合，当其中一个数据源返回错误时，其他数据源的摘要卡片应该仍然正常显示，且错误数据源的卡片应该包含错误状态标识。

**Validates: Requirements 1.5**

### Property 3: 数据源聚合完整性

*For any* 告警、健康事件、案例和成本异常的组合，聚合器返回的问题列表应该包含所有四个数据源的问题项，且每个问题项的类型应该正确标识其来源。

**Validates: Requirements 2.1**

### Property 4: 优先级分数计算

*For any* Issue，其 priority_score 应该等于 `severity_score * 0.4 + scope_score * 0.3 + duration_score * 0.3`，且结果应该在 0-100 范围内。

**Validates: Requirements 2.2**

### Property 5: 问题列表排序

*For any* 问题列表，返回的列表应该按 priority_score 降序排列，即对于列表中任意相邻的两个问题 issues[i] 和 issues[i+1]，应该满足 issues[i].priority_score >= issues[i+1].priority_score。

**Validates: Requirements 2.3**

### Property 6: 优先级标签映射

*For any* Issue，其优先级标签应该根据 priority_score 正确映射：score >= 80 映射为"紧急"，50 <= score < 80 映射为"重要"，score < 50 映射为"一般"。

**Validates: Requirements 2.5, 2.6, 2.7**

### Property 7: 问题筛选

*For any* 问题列表和筛选条件（类型、优先级、状态），筛选后的结果应该只包含满足所有筛选条件的问题项，且不遗漏任何满足条件的问题。

**Validates: Requirements 2.8**

### Property 8: 时间窗口分组

*For any* 问题列表，关联引擎应该将创建时间在同一时间窗口（30分钟）内的问题分到同一组，不同时间窗口的问题不应该被分到同一组。

**Validates: Requirements 3.1**

### Property 9: 资源关联识别

*For any* 具有相同 vpc_id 或 subnet_id 的问题集合，关联引擎应该将它们识别为资源关联，并生成包含这些问题的关联组。

**Validates: Requirements 3.2**

### Property 10: 状态枚举完整性

*For any* 状态更新请求，IssueStateService 应该接受且仅接受 new、acknowledged、in_progress、resolved 四种状态值。

**Validates: Requirements 4.1**

### Property 11: 状态持久化 Round-Trip

*For any* Issue 状态更新，更新后持久化到存储，然后重新加载，应该得到与更新后相同的状态值。

**Validates: Requirements 4.3**

### Property 12: 已解决问题可见性

*For any* 被标记为 resolved 的问题，在标记后 24 小时内查询问题列表时应该仍然可见（在已解决区域），超过 24 小时后应该不再可见。

**Validates: Requirements 4.4**

### Property 13: 外部状态同步

*For any* 外部数据源状态变化（如告警从 ALARM 变为 OK），同步后对应问题的内部状态应该反映外部变化。

**Validates: Requirements 4.5**

### Property 14: 状态历史完整性

*For any* 问题的状态变更序列，查询状态历史应该返回所有变更记录，且每条记录包含变更时间和操作人，记录顺序应该与变更顺序一致。

**Validates: Requirements 4.2, 4.6**

### Property 15: 新问题标识

*For any* 两次连续的数据刷新，第二次刷新中新出现的问题（第一次不存在）应该被标记为"新问题"。

**Validates: Requirements 5.5**

### Property 16: AI 输出语言匹配

*For any* 语言设置（zh 或 en），关联引擎生成的分析说明应该使用对应的语言。

**Validates: Requirements 6.4**

## 错误处理

### 数据源错误

| 错误场景 | 处理策略 |
|---------|---------|
| 单个数据源超时 | 返回该数据源的错误状态，其他数据源正常展示 |
| 单个数据源返回错误 | 在对应摘要卡片显示错误提示，记录错误日志 |
| 所有数据源失败 | 显示全局错误提示，提供重试按钮 |
| AWS API 限流 | 实现指数退避重试，最多重试 3 次 |

### 关联分析错误

| 错误场景 | 处理策略 |
|---------|---------|
| AI 模型调用失败 | 回退到普通列表模式，不显示关联分组 |
| 分析超时 | 返回部分结果，标记分析未完成 |
| 无法识别关联 | 正常返回空关联列表，问题以独立方式展示 |

### 状态管理错误

| 错误场景 | 处理策略 |
|---------|---------|
| 状态持久化失败 | 内存中保留状态，下次操作时重试持久化 |
| 状态文件损坏 | 备份损坏文件，重新初始化状态存储 |
| 并发更新冲突 | 使用乐观锁，冲突时提示用户刷新 |

### 前端错误

| 错误场景 | 处理策略 |
|---------|---------|
| API 请求失败 | 显示错误提示，保留上次成功的数据 |
| 自动刷新失败 | 静默失败，下次刷新时重试 |
| WebSocket 断开 | 自动重连，重连期间使用轮询 |

## 测试策略

### 单元测试

单元测试用于验证具体示例和边界情况：

1. **DashboardAggregator 测试**
   - 测试空数据源的处理
   - 测试单个数据源有数据的情况
   - 测试所有数据源都有数据的情况
   - 测试数据源返回错误的情况

2. **优先级计算测试**
   - 测试边界值：score = 0, 50, 79, 80, 100
   - 测试各种严重性级别的计算
   - 测试持续时间边界值

3. **IssueStateService 测试**
   - 测试状态转换的有效性
   - 测试无效状态的拒绝
   - 测试历史记录的正确性

4. **CorrelationEngine 测试**
   - 测试空问题列表
   - 测试单个问题（无关联）
   - 测试明确关联的问题组

### 属性测试

属性测试用于验证普遍性质，每个测试至少运行 100 次迭代：

1. **Property 4: 优先级分数计算**
   - 生成随机 Issue，验证分数计算公式
   - **Feature: ops-dashboard, Property 4: 优先级分数计算**

2. **Property 5: 问题列表排序**
   - 生成随机问题列表，验证排序正确性
   - **Feature: ops-dashboard, Property 5: 问题列表排序**

3. **Property 6: 优先级标签映射**
   - 生成随机分数，验证标签映射
   - **Feature: ops-dashboard, Property 6: 优先级标签映射**

4. **Property 7: 问题筛选**
   - 生成随机问题列表和筛选条件，验证筛选结果
   - **Feature: ops-dashboard, Property 7: 问题筛选**

5. **Property 8: 时间窗口分组**
   - 生成随机时间戳的问题，验证分组正确性
   - **Feature: ops-dashboard, Property 8: 时间窗口分组**

6. **Property 11: 状态持久化 Round-Trip**
   - 生成随机状态更新，验证持久化和加载的一致性
   - **Feature: ops-dashboard, Property 11: 状态持久化 Round-Trip**

7. **Property 14: 状态历史完整性**
   - 生成随机状态变更序列，验证历史记录完整性
   - **Feature: ops-dashboard, Property 14: 状态历史完整性**

### 测试框架

- **后端**: pytest + hypothesis (属性测试)
- **前端**: vitest + @vue/test-utils

### 测试配置

```python
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
addopts = -v --tb=short

# hypothesis 配置
from hypothesis import settings
settings.register_profile("ci", max_examples=100)
settings.register_profile("dev", max_examples=20)
```
