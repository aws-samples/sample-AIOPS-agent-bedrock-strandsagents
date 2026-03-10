# 设计文档

## 概述

飞书通知集成功能为 AWS AIOps 智能运维平台提供自动化消息推送能力。该功能通过飞书自定义机器人 Webhook API 将运维信息推送到飞书群，支持定时巡检报告、实时告警推送、案例状态变更通知等场景。

### 设计目标

1. **可靠性**：确保消息可靠送达，失败时自动重试
2. **可配置性**：支持灵活的通知规则配置
3. **可扩展性**：易于添加新的通知类型
4. **低耦合**：与现有系统组件松耦合集成

## 架构

### 系统架构图

```mermaid
graph TB
    subgraph "数据源"
        AC[AlarmCollector<br/>告警收集器]
        HC[HealthRoutes<br/>健康状态API]
        CS[CaseService<br/>案例服务]
        BC[BillingCollector<br/>账单收集器]
    end
    
    subgraph "飞书通知服务"
        FNS[FeishuNotificationService<br/>通知服务核心]
        NS[NotificationScheduler<br/>通知调度器]
        MF[MessageFormatter<br/>消息格式化器]
        FC[FeishuClient<br/>飞书API客户端]
    end
    
    subgraph "配置管理"
        CFG[ConfigService<br/>配置服务]
        NR[NotificationRules<br/>通知规则]
    end
    
    subgraph "API层"
        API[NotificationRoutes<br/>通知API路由]
    end
    
    subgraph "前端"
        UI[NotificationConfig.vue<br/>通知配置界面]
    end
    
    AC --> FNS
    HC --> FNS
    CS --> FNS
    BC --> FNS
    
    FNS --> MF
    MF --> FC
    NS --> FNS
    
    CFG --> FNS
    CFG --> NS
    NR --> FNS
    
    API --> FNS
    API --> NS
    API --> CFG
    
    UI --> API
    
    FC -->|POST| Feishu[飞书Webhook]
```

### 数据流

```mermaid
sequenceDiagram
    participant Scheduler as 调度器
    participant Service as 通知服务
    participant Collectors as 数据收集器
    participant Formatter as 消息格式化
    participant Client as 飞书客户端
    participant Feishu as 飞书API
    
    Note over Scheduler: 定时任务触发
    Scheduler->>Service: 触发日报生成
    Service->>Collectors: 收集运维数据
    Collectors-->>Service: 返回数据
    Service->>Formatter: 格式化为卡片消息
    Formatter-->>Service: 返回卡片JSON
    Service->>Client: 发送消息
    Client->>Feishu: POST Webhook
    Feishu-->>Client: 响应结果
    Client-->>Service: 返回发送状态
```

## 组件和接口

### 1. FeishuClient（飞书API客户端）

负责与飞书 Webhook API 通信。

```python
class FeishuClient:
    """飞书 Webhook 客户端"""
    
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        self.timeout = 10  # 秒
    
    async def send_card(self, card: dict) -> FeishuResponse:
        """发送卡片消息"""
        pass
    
    async def send_text(self, text: str) -> FeishuResponse:
        """发送文本消息"""
        pass
    
    async def test_connection(self) -> bool:
        """测试 Webhook 连接"""
        pass
```

### 2. MessageFormatter（消息格式化器）

将运维数据格式化为飞书卡片消息。

```python
class MessageFormatter:
    """消息格式化器"""
    
    def format_daily_report(self, data: DailyReportData) -> dict:
        """格式化运维日报卡片"""
        pass
    
    def format_alarm_notification(self, alarm: AlarmData) -> dict:
        """格式化告警通知卡片"""
        pass
    
    def format_health_event(self, event: HealthEventData) -> dict:
        """格式化健康事件卡片"""
        pass
    
    def format_case_update(self, case: CaseData) -> dict:
        """格式化案例更新卡片"""
        pass
```

### 3. NotificationScheduler（通知调度器）

管理定时任务。

```python
class NotificationScheduler:
    """通知调度器"""
    
    def __init__(self, notification_service: FeishuNotificationService):
        self.service = notification_service
        self.scheduler = AsyncIOScheduler()
    
    def schedule_daily_report(self, hour: int, minute: int):
        """设置每日报告定时任务"""
        pass
    
    def schedule_case_check(self, interval_minutes: int = 30):
        """设置案例检查定时任务"""
        pass
    
    def start(self):
        """启动调度器"""
        pass
    
    def stop(self):
        """停止调度器"""
        pass
```

### 4. FeishuNotificationService（通知服务核心）

协调各组件完成通知发送。

```python
class FeishuNotificationService:
    """飞书通知服务"""
    
    def __init__(self, config: FeishuConfig):
        self.config = config
        self.client = FeishuClient(config.webhook_url)
        self.formatter = MessageFormatter()
    
    async def send_daily_report(self, region: str) -> bool:
        """发送运维日报"""
        pass
    
    async def send_alarm_notification(self, alarm: dict) -> bool:
        """发送告警通知"""
        pass
    
    async def send_health_event(self, event: dict) -> bool:
        """发送健康事件通知"""
        pass
    
    async def send_case_update(self, case: dict) -> bool:
        """发送案例更新通知"""
        pass
    
    async def check_and_notify_cases(self) -> int:
        """检查案例状态并发送通知"""
        pass
```

### 5. API 路由

```python
# notification_routes.py
router = APIRouter(prefix="/api/v1/notification", tags=["notification"])

@router.post("/test")
async def test_webhook():
    """测试 Webhook 连接"""
    pass

@router.post("/send/daily-report")
async def send_daily_report_now(region: str):
    """立即发送运维日报"""
    pass

@router.get("/config")
async def get_notification_config():
    """获取通知配置"""
    pass

@router.put("/config")
async def update_notification_config(config: NotificationConfigUpdate):
    """更新通知配置"""
    pass

@router.get("/rules")
async def get_notification_rules():
    """获取通知规则"""
    pass

@router.put("/rules")
async def update_notification_rules(rules: NotificationRulesUpdate):
    """更新通知规则"""
    pass
```

## 数据模型

### 配置模型

```python
class FeishuConfig(BaseModel):
    """飞书通知配置"""
    enabled: bool = False
    webhook_url: str = ""
    
class DailyReportConfig(BaseModel):
    """日报配置"""
    enabled: bool = True
    send_hour: int = 9  # 发送小时（0-23）
    send_minute: int = 0  # 发送分钟（0-59）
    frequency: str = "daily"  # daily 或 weekly
    weekday: int = 1  # 周几发送（1-7，仅 weekly 时有效）

class AlarmNotificationConfig(BaseModel):
    """告警通知配置"""
    enabled: bool = True
    min_severity: str = "warning"  # critical, warning, info
    notify_on_recovery: bool = True

class CaseNotificationConfig(BaseModel):
    """案例通知配置"""
    enabled: bool = True
    check_interval_minutes: int = 30
    remind_after_hours: int = 24

class NotificationConfig(BaseModel):
    """完整通知配置"""
    feishu: FeishuConfig = FeishuConfig()
    daily_report: DailyReportConfig = DailyReportConfig()
    alarm: AlarmNotificationConfig = AlarmNotificationConfig()
    case: CaseNotificationConfig = CaseNotificationConfig()
```

### 消息数据模型

```python
class DailyReportData(BaseModel):
    """日报数据"""
    report_date: str
    region: str
    rds_maintenance: List[dict]
    ec2_events: List[dict]
    alarms: List[dict]
    cost_anomalies: List[dict]
    total_issues: int

class AlarmData(BaseModel):
    """告警数据"""
    name: str
    state: str
    severity: str
    resource: str
    reason: str
    timestamp: str

class HealthEventData(BaseModel):
    """健康事件数据"""
    service: str
    event_type: str
    region: str
    status: str
    description: str
    start_time: str

class CaseData(BaseModel):
    """案例数据"""
    case_id: str
    display_id: str
    subject: str
    status: str
    severity: str
    last_reply_summary: str
    hours_since_last_update: float
```

### 飞书卡片消息结构

```python
class FeishuCardMessage(BaseModel):
    """飞书卡片消息"""
    msg_type: str = "interactive"
    card: dict
    
    @staticmethod
    def create_card(
        title: str,
        title_color: str,  # red, orange, green, blue
        elements: List[dict],
        note: str = ""
    ) -> dict:
        """创建卡片结构"""
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": title_color
            },
            "elements": elements
        }
```

## 正确性属性

*正确性属性是指在系统所有有效执行中都应该保持为真的特征或行为——本质上是关于系统应该做什么的形式化陈述。属性作为人类可读规范和机器可验证正确性保证之间的桥梁。*



### Property 1: Webhook URL 验证正确性

*对于任意* 字符串输入，Webhook URL 验证函数应该：
- 当输入符合飞书 Webhook URL 格式（`https://open.feishu.cn/open-apis/bot/v2/hook/{token}`）时返回有效
- 当输入不符合格式时返回无效

**验证: 需求 1.2**

### Property 2: 通知内容完整性

*对于任意* 运维数据输入：
- 日报通知必须包含：RDS 维护事件、EC2 计划事件、告警汇总、成本异常信息
- 告警通知必须包含：告警名称、状态、触发时间、相关资源、告警原因
- 案例通知必须包含：案例编号、主题、当前状态、最新回复摘要

**验证: 需求 2.4, 3.5, 4.3**

### Property 3: 卡片格式有效性

*对于任意* 通知类型和数据，生成的消息必须是有效的飞书 Interactive Card 格式，包含：
- `msg_type` 字段值为 `"interactive"`
- `card` 对象包含 `header` 和 `elements`
- `header` 包含 `title` 和 `template`（颜色）

**验证: 需求 6.1**

### Property 4: 严重级别过滤正确性

*对于任意* 告警列表和严重级别配置：
- 过滤结果只包含严重级别大于等于配置阈值的告警
- 过滤结果的数量小于等于原始列表数量

**验证: 需求 3.3**

### Property 5: 超时检测正确性

*对于任意* 案例和时间阈值配置：
- 当案例最后更新时间距今超过阈值时，应被标记为需要提醒
- 当案例最后更新时间距今未超过阈值时，不应被标记

**验证: 需求 4.2**

### Property 6: 卡片元数据完整性

*对于任意* 生成的卡片消息：
- 必须包含时间戳信息
- 必须包含来源标识（系统名称）
- 颜色映射正确：紧急→红色、警告→橙色、正常→绿色

**验证: 需求 6.2, 6.3**

### Property 7: 文本截断正确性

*对于任意* 长度的文本输入：
- 截断后的文本长度不超过 500 字符
- 如果原文本超过 500 字符，截断后应以省略号结尾
- 如果原文本不超过 500 字符，应保持原样

**验证: 需求 6.4**

## 错误处理

### 网络错误

1. **Webhook 连接失败**
   - 记录错误日志，包含错误详情
   - 返回明确的错误信息给用户
   - 不影响系统其他功能

2. **消息发送超时**
   - 设置 10 秒超时
   - 超时后记录日志
   - 下次调度时重试

3. **飞书 API 返回错误**
   - 解析错误码和错误信息
   - 记录详细日志
   - 返回用户友好的错误提示

### 数据错误

1. **配置数据无效**
   - 验证配置数据格式
   - 使用默认值作为回退
   - 记录警告日志

2. **运维数据收集失败**
   - 单个数据源失败不影响其他数据源
   - 在日报中标注数据收集失败的部分
   - 记录错误日志

### 调度错误

1. **定时任务执行失败**
   - 记录错误日志
   - 不影响下次调度
   - 提供手动触发接口作为备选

## 测试策略

### 单元测试

单元测试用于验证具体示例和边界情况：

1. **FeishuClient 测试**
   - 测试消息发送成功场景（mock HTTP 响应）
   - 测试连接超时处理
   - 测试无效 Webhook URL 处理

2. **MessageFormatter 测试**
   - 测试各类型消息格式化
   - 测试空数据处理
   - 测试特殊字符处理

3. **NotificationScheduler 测试**
   - 测试定时任务配置
   - 测试任务启动/停止

4. **配置验证测试**
   - 测试有效配置
   - 测试无效配置回退

### 属性测试

属性测试用于验证通用属性在所有输入上的正确性。使用 `hypothesis` 库进行属性测试。

**配置要求**：
- 每个属性测试至少运行 100 次迭代
- 每个测试必须标注对应的设计属性
- 标注格式：**Feature: feishu-notification, Property {number}: {property_text}**

**属性测试列表**：

1. **Property 1 测试**: Webhook URL 验证
   - 生成各种格式的 URL 字符串
   - 验证验证函数的正确性

2. **Property 2 测试**: 通知内容完整性
   - 生成随机运维数据
   - 验证格式化后的消息包含所有必需字段

3. **Property 3 测试**: 卡片格式有效性
   - 生成各种类型的通知数据
   - 验证生成的卡片符合飞书格式规范

4. **Property 4 测试**: 严重级别过滤
   - 生成随机告警列表和过滤配置
   - 验证过滤结果的正确性

5. **Property 5 测试**: 超时检测
   - 生成随机案例数据和时间阈值
   - 验证超时检测的正确性

6. **Property 6 测试**: 卡片元数据完整性
   - 生成各种类型的卡片
   - 验证元数据的完整性和颜色映射

7. **Property 7 测试**: 文本截断
   - 生成各种长度的文本
   - 验证截断逻辑的正确性

### 集成测试

1. **端到端通知流程测试**
   - 使用 mock 飞书 Webhook
   - 测试完整的通知发送流程

2. **调度器集成测试**
   - 测试定时任务触发
   - 测试配置热更新

3. **API 集成测试**
   - 测试所有 API 端点
   - 测试错误响应
