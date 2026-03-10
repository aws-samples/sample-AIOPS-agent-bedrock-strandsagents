# 需求文档

## 简介

运维驾驶舱（Ops Dashboard）是 AWS AIOps 智能运维平台的统一视图功能，旨在为运维人员提供一个集中化的监控和管理界面。该功能聚合来自告警、健康事件、案例管理和账单分析等多个模块的关键指标，通过智能排序和 AI 关联分析，帮助运维人员快速识别和处理最紧急的问题。

作为运维人员，关心的核心是："我的系统现在怎么样？有什么问题需要我处理？"

当前系统已经有很多功能模块，但它们是分散的——告警在一个地方、健康状态在另一个地方、案例又在别处。运维人员需要在多个面板之间切换，这增加了认知负担。

构建一个**运维驾驶舱（Ops Dashboard）**的概念，核心理念是：

1. 统一视图 - "一眼看全局"

把告警数量、健康事件、待处理案例、成本异常等关键指标聚合到一个仪表盘
用颜色/数字快速传达状态：红色=紧急、黄色=需关注、绿色=正常
2. 优先级排序 - "先处理什么"

自动根据严重性、影响范围、持续时间对问题排序
运维人员打开系统就知道最紧急的事是什么
3. 关联分析 - "这些问题有关系吗"

一个 EC2 告警、一个 RDS 性能问题、一个用户投诉案例，可能是同一个根因
AI 帮助识别关联，避免重复排查
4. 工作流驱动 - "从发现到解决"

问题 → 调查 → 处理 → 记录 → 关闭，形成闭环
每个问题都有状态追踪

## 术语表

- **Dashboard（驾驶舱）**：聚合展示多维度运维数据的统一视图界面
- **Issue（问题项）**：需要运维人员关注的事项，包括告警、健康事件、待处理案例、成本异常等
- **Priority_Score（优先级分数）**：系统根据严重性、影响范围、持续时间计算的问题紧急程度数值
- **Correlation_Group（关联组）**：AI 识别出可能具有相同根因的多个问题的集合
- **Issue_Status（问题状态）**：问题在处理流程中的当前阶段，包括 new（新建）、acknowledged（已确认）、in_progress（处理中）、resolved（已解决）
- **Summary_Card（摘要卡片）**：展示单一维度关键指标的 UI 组件
- **Aggregator（聚合器）**：后端服务，负责从多个数据源收集和整合数据
- **Correlation_Engine（关联引擎）**：AI 驱动的分析模块，负责识别问题之间的关联关系

## 需求

### 需求 1：全局概览

**用户故事：** 作为运维人员，我希望在一个页面上看到所有关键运维指标的摘要，以便快速了解系统整体健康状况。

#### 验收标准

1. WHEN 用户打开驾驶舱页面 THEN Dashboard SHALL 显示告警摘要卡片，包含 ALARM 状态的告警数量和按命名空间分组的统计
2. WHEN 用户打开驾驶舱页面 THEN Dashboard SHALL 显示健康事件摘要卡片，包含 RDS 维护、EC2 事件、Health API 事件的数量
3. WHEN 用户打开驾驶舱页面 THEN Dashboard SHALL 显示案例摘要卡片，包含待处理案例数量和需要客户响应的案例数量
4. WHEN 用户打开驾驶舱页面 THEN Dashboard SHALL 显示成本摘要卡片，包含本月成本、环比变化和成本预测
5. WHEN 任一数据源返回错误 THEN Dashboard SHALL 在对应卡片上显示错误状态，但不影响其他卡片的正常展示
6. WHEN 用户点击任一摘要卡片 THEN Dashboard SHALL 导航到对应的详情页面

### 需求 2：问题列表与优先级排序

**用户故事：** 作为运维人员，我希望系统自动对所有问题按紧急程度排序，以便我能立即处理最重要的事项。

#### 验收标准

1. WHEN Aggregator 收集问题数据 THEN Aggregator SHALL 从告警、健康事件、案例、成本异常四个数据源聚合问题项
2. WHEN 计算 Priority_Score THEN Aggregator SHALL 根据以下因素计算分数：严重性（severity）权重 40%、影响范围（scope）权重 30%、持续时间（duration）权重 30%
3. WHEN 问题列表展示 THEN Dashboard SHALL 按 Priority_Score 降序排列所有问题项
4. WHEN 问题项展示 THEN Dashboard SHALL 显示问题类型图标、标题、来源、优先级标签、持续时间和当前状态
5. IF 问题的 Priority_Score 大于等于 80 THEN Dashboard SHALL 将该问题标记为"紧急"并使用红色高亮显示
6. IF 问题的 Priority_Score 在 50 到 79 之间 THEN Dashboard SHALL 将该问题标记为"重要"并使用橙色显示
7. IF 问题的 Priority_Score 小于 50 THEN Dashboard SHALL 将该问题标记为"一般"并使用蓝色显示
8. WHEN 用户选择筛选条件 THEN Dashboard SHALL 支持按问题类型、优先级级别、状态进行筛选

### 需求 3：AI 关联分析

**用户故事：** 作为运维人员，我希望系统能自动识别多个问题之间的关联，以便我能找到问题的根本原因而不是逐个处理症状。

#### 验收标准

1. WHEN Correlation_Engine 分析问题列表 THEN Correlation_Engine SHALL 识别时间窗口内（默认 30 分钟）发生的相关问题
2. WHEN Correlation_Engine 识别关联 THEN Correlation_Engine SHALL 基于以下维度进行分析：资源关联（同一 VPC、同一子网、同一安全组）、时间关联（相近时间发生）、服务依赖关联（如 EC2 和其上运行的 RDS）
3. WHEN 发现 Correlation_Group THEN Dashboard SHALL 将关联的问题项分组展示，并显示 AI 生成的关联说明
4. WHEN 用户展开 Correlation_Group THEN Dashboard SHALL 显示组内所有问题项及其关联关系图
5. WHEN Correlation_Engine 生成关联说明 THEN Correlation_Engine SHALL 提供可能的根因分析和建议的调查方向
6. IF Correlation_Engine 分析失败 THEN Dashboard SHALL 回退到普通列表展示模式，不影响基本功能

### 需求 4：问题状态追踪

**用户故事：** 作为运维人员，我希望能追踪每个问题从发现到解决的完整生命周期，以便确保没有问题被遗漏。

#### 验收标准

1. THE Dashboard SHALL 为每个问题项维护 Issue_Status，支持 new、acknowledged、in_progress、resolved 四种状态
2. WHEN 用户更新问题状态 THEN Dashboard SHALL 记录状态变更时间和操作人
3. WHEN 问题状态变更 THEN Dashboard SHALL 持久化状态到本地存储
4. WHEN 用户将问题标记为 resolved THEN Dashboard SHALL 将该问题移至"已解决"区域，但保留 24 小时可见
5. WHEN 外部数据源的问题状态发生变化（如告警恢复 OK）THEN Dashboard SHALL 自动更新对应问题项的状态
6. WHEN 用户查看问题详情 THEN Dashboard SHALL 显示完整的状态变更历史记录

### 需求 5：数据刷新与实时性

**用户故事：** 作为运维人员，我希望驾驶舱数据保持实时更新，以便我能及时发现新问题。

#### 验收标准

1. THE Dashboard SHALL 支持手动刷新功能，用户点击刷新按钮后重新加载所有数据
2. THE Dashboard SHALL 支持自动刷新功能，默认间隔为 60 秒
3. WHEN 用户修改自动刷新间隔 THEN Dashboard SHALL 支持 30 秒、60 秒、120 秒、300 秒四个选项
4. WHEN 数据正在加载 THEN Dashboard SHALL 显示加载指示器，但不阻塞用户与已加载数据的交互
5. WHEN 新问题出现 THEN Dashboard SHALL 在问题列表顶部显示"新问题"徽章提示

### 需求 6：国际化支持

**用户故事：** 作为运维人员，我希望驾驶舱支持中英文切换，以便不同语言背景的团队成员都能使用。

#### 验收标准

1. THE Dashboard SHALL 支持中文和英文两种语言
2. WHEN 用户切换语言 THEN Dashboard SHALL 立即更新所有界面文本，无需刷新页面
3. THE Dashboard SHALL 继承系统全局的语言设置
4. WHEN AI 生成关联分析说明 THEN Correlation_Engine SHALL 根据当前语言设置生成对应语言的内容
