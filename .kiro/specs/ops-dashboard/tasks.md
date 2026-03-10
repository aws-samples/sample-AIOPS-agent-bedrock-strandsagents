# 实现计划：运维驾驶舱（Ops Dashboard）

## 概述

本计划将运维驾驶舱功能分解为可增量实现的任务，从后端数据模型和聚合层开始，逐步构建 AI 关联分析、状态管理，最后实现前端界面。

## 任务

- [ ] 1. 创建数据模型和基础结构
  - [x] 1.1 创建 Issue 相关的 Pydantic 模型
    - 在 `src/models/` 下创建 `dashboard_models.py`
    - 定义 IssueType、IssueSeverity、IssueStatus 枚举
    - 定义 Issue、IssueState、StateChange、CorrelationGroup、SummaryCard、DashboardOverview 模型
    - _Requirements: 2.4, 4.1_
  
  - [ ]* 1.2 编写数据模型的属性测试
    - **Property 10: 状态枚举完整性**
    - **Validates: Requirements 4.1**

- [ ] 2. 实现 DashboardAggregator 数据聚合器
  - [x] 2.1 创建 DashboardAggregator 类
    - 在 `src/services/` 下创建 `dashboard_aggregator.py`
    - 实现 `aggregate_all()` 方法，并行调用现有 API
    - 实现各数据源到 Issue 的转换方法
    - _Requirements: 2.1, 1.1, 1.2, 1.3, 1.4_
  
  - [x] 2.2 实现优先级分数计算
    - 实现 `calculate_priority_score()` 方法
    - 按权重计算：严重性 40%、影响范围 30%、持续时间 30%
    - _Requirements: 2.2_
  
  - [ ]* 2.3 编写优先级计算的属性测试
    - **Property 4: 优先级分数计算**
    - **Validates: Requirements 2.2**
  
  - [x] 2.4 实现问题排序和优先级标签
    - 实现按 priority_score 降序排序
    - 实现优先级标签映射（紧急/重要/一般）
    - _Requirements: 2.3, 2.5, 2.6, 2.7_
  
  - [ ]* 2.5 编写排序和标签映射的属性测试
    - **Property 5: 问题列表排序**
    - **Property 6: 优先级标签映射**
    - **Validates: Requirements 2.3, 2.5, 2.6, 2.7**
  
  - [x] 2.6 实现问题筛选功能
    - 支持按类型、优先级、状态筛选
    - _Requirements: 2.8_
  
  - [ ]* 2.7 编写筛选功能的属性测试
    - **Property 7: 问题筛选**
    - **Validates: Requirements 2.8**
  
  - [x] 2.8 实现错误隔离机制
    - 单个数据源失败不影响其他数据源
    - 返回部分成功的结果和错误信息
    - _Requirements: 1.5_
  
  - [ ]* 2.9 编写错误隔离的属性测试
    - **Property 2: 错误隔离**
    - **Validates: Requirements 1.5**

- [x] 3. 检查点 - 确保聚合器测试通过
  - 运行所有测试，确保通过
  - 如有问题请询问用户

- [ ] 4. 实现 IssueStateService 状态管理服务
  - [x] 4.1 创建 IssueStateService 类
    - 在 `src/services/` 下创建 `issue_state_service.py`
    - 实现状态的 CRUD 操作
    - 实现状态历史记录
    - _Requirements: 4.1, 4.2, 4.6_
  
  - [x] 4.2 实现状态持久化
    - 使用 JSON 文件存储状态
    - 实现 `_persist()` 和 `_load()` 方法
    - _Requirements: 4.3_
  
  - [ ]* 4.3 编写状态持久化的属性测试
    - **Property 11: 状态持久化 Round-Trip**
    - **Validates: Requirements 4.3**
  
  - [x] 4.4 实现已解决问题的可见性逻辑
    - resolved 状态的问题保留 24 小时可见
    - _Requirements: 4.4_
  
  - [ ]* 4.5 编写状态历史的属性测试
    - **Property 14: 状态历史完整性**
    - **Validates: Requirements 4.2, 4.6**
  
  - [x] 4.6 实现外部状态同步
    - 监听外部数据源状态变化
    - 自动更新内部状态
    - _Requirements: 4.5_

- [ ] 5. 实现 CorrelationEngine 关联分析引擎
  - [x] 5.1 创建 CorrelationEngine 类
    - 在 `src/agents/` 下创建 `correlation_engine.py`
    - 使用 Strands Agent SDK 实现 AI 分析
    - _Requirements: 3.1, 3.2, 3.5_
  
  - [x] 5.2 实现时间窗口分组
    - 默认 30 分钟时间窗口
    - 将相近时间的问题分组
    - _Requirements: 3.1_
  
  - [ ]* 5.3 编写时间窗口分组的属性测试
    - **Property 8: 时间窗口分组**
    - **Validates: Requirements 3.1**
  
  - [x] 5.4 实现资源关联识别
    - 基于 VPC、子网、安全组识别关联
    - _Requirements: 3.2_
  
  - [ ]* 5.5 编写资源关联识别的属性测试
    - **Property 9: 资源关联识别**
    - **Validates: Requirements 3.2**
  
  - [x] 5.6 实现 AI 根因分析
    - 生成关联说明和调查建议
    - 支持中英文输出
    - _Requirements: 3.3, 3.5, 6.4_
  
  - [x] 5.7 实现错误回退机制
    - AI 分析失败时回退到普通列表模式
    - _Requirements: 3.6_

- [x] 6. 检查点 - 确保后端服务测试通过
  - 运行所有测试，确保通过
  - 如有问题请询问用户

- [ ] 7. 创建 Dashboard API 路由
  - [x] 7.1 创建 dashboard_routes.py
    - 在 `src/api/` 下创建路由文件
    - 实现 GET /api/v1/dashboard/overview
    - 实现 GET /api/v1/dashboard/issues
    - 实现 GET /api/v1/dashboard/issues/{issue_id}
    - 实现 PUT /api/v1/dashboard/issues/{issue_id}/status
    - 实现 GET /api/v1/dashboard/correlations
    - _Requirements: 1.1-1.6, 2.1-2.8, 3.1-3.6, 4.1-4.6_
  
  - [x] 7.2 注册路由到主应用
    - 在 `src/api/routes.py` 中注册 dashboard_routes
    - _Requirements: 1.1_

- [ ] 8. 实现前端国际化配置
  - [x] 8.1 添加驾驶舱相关的中英文翻译
    - 更新 `frontend/src/i18n/zh.js`
    - 更新 `frontend/src/i18n/en.js`
    - _Requirements: 6.1, 6.2, 6.3_

- [ ] 9. 实现前端 API 调用层
  - [x] 9.1 创建 dashboard.js API 模块
    - 在 `frontend/src/api/` 下创建 `dashboard.js`
    - 封装所有 Dashboard API 调用
    - _Requirements: 1.1-1.6, 5.1, 5.2_

- [ ] 10. 实现前端组件
  - [x] 10.1 创建 SummaryCard.vue 组件
    - 实现摘要卡片展示
    - 支持错误状态显示
    - 支持点击导航
    - _Requirements: 1.1-1.6_
  
  - [x] 10.2 创建 IssueItem.vue 组件
    - 实现单个问题项展示
    - 显示类型图标、标题、优先级标签、状态
    - 支持状态更新
    - _Requirements: 2.4, 4.1, 4.2_
  
  - [x] 10.3 创建 CorrelationGroup.vue 组件
    - 实现关联组折叠展示
    - 显示 AI 分析说明
    - _Requirements: 3.3, 3.4_
  
  - [x] 10.4 创建 IssueList.vue 组件
    - 整合关联组和独立问题展示
    - 实现筛选控件
    - _Requirements: 2.3, 2.8, 3.3_
  
  - [x] 10.5 创建 RefreshControl.vue 组件
    - 实现手动刷新按钮
    - 实现自动刷新间隔选择
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [x] 10.6 创建 OpsDashboard.vue 主页面
    - 整合所有子组件
    - 实现数据加载和刷新逻辑
    - 实现新问题标识
    - _Requirements: 1.1-1.6, 5.4, 5.5_

- [ ] 11. 集成到主应用
  - [x] 11.1 更新 App.vue 添加驾驶舱入口
    - 在导航菜单中添加驾驶舱选项
    - 配置路由
    - _Requirements: 1.1_

- [x] 12. 最终检查点 - 确保所有测试通过
  - 运行后端测试
  - 运行前端测试
  - 如有问题请询问用户

## 备注

- 标记 `*` 的任务为可选任务，可跳过以加快 MVP 开发
- 每个任务都引用了具体的需求条款以便追溯
- 检查点用于确保增量验证
- 属性测试验证普遍正确性属性
