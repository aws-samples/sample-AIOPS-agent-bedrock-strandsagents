# 实现计划：飞书通知集成

## 概述

本计划将飞书通知集成功能分解为可执行的编码任务，按照增量开发的方式组织，确保每个步骤都能构建在前一步骤的基础上。

## 任务

- [ ] 1. 创建飞书通知核心模块
  - [ ] 1.1 创建数据模型和配置类
    - 在 `src/models/` 下创建 `notification_models.py`
    - 定义 `FeishuConfig`、`DailyReportConfig`、`AlarmNotificationConfig`、`CaseNotificationConfig`、`NotificationConfig` 模型
    - 定义 `DailyReportData`、`AlarmData`、`HealthEventData`、`CaseData` 数据模型
    - 定义 `FeishuCardMessage` 卡片消息结构
    - _需求: 1.1, 1.6, 2.1, 2.2, 2.7, 3.4, 3.7, 4.5, 5.2_

  - [ ] 1.2 实现飞书 API 客户端
    - 在 `src/services/` 下创建 `feishu_client.py`
    - 实现 `FeishuClient` 类，包含 `send_card`、`send_text`、`test_connection` 方法
    - 实现 Webhook URL 验证函数 `validate_webhook_url`
    - 实现 HTTP 请求发送和错误处理
    - _需求: 1.2, 1.3, 1.4, 1.5_

  - [ ]* 1.3 编写 Webhook URL 验证属性测试
    - **Property 1: Webhook URL 验证正确性**
    - **验证: 需求 1.2**

- [ ] 2. 实现消息格式化器
  - [ ] 2.1 创建消息格式化模块
    - 在 `src/services/` 下创建 `message_formatter.py`
    - 实现 `MessageFormatter` 类
    - 实现 `format_daily_report` 方法，生成运维日报卡片
    - 实现 `format_alarm_notification` 方法，生成告警通知卡片
    - 实现 `format_health_event` 方法，生成健康事件卡片
    - 实现 `format_case_update` 方法，生成案例更新卡片
    - 实现文本截断函数 `truncate_text`
    - 实现颜色映射函数 `get_severity_color`
    - _需求: 2.4, 2.5, 3.5, 4.3, 6.1, 6.2, 6.3, 6.4_

  - [ ]* 2.2 编写消息格式化属性测试
    - **Property 2: 通知内容完整性**
    - **Property 3: 卡片格式有效性**
    - **Property 6: 卡片元数据完整性**
    - **Property 7: 文本截断正确性**
    - **验证: 需求 2.4, 3.5, 4.3, 6.1, 6.2, 6.3, 6.4**

- [ ] 3. 检查点 - 确保核心模块测试通过
  - 确保所有测试通过，如有问题请询问用户

- [ ] 4. 实现通知服务核心
  - [ ] 4.1 创建飞书通知服务
    - 在 `src/services/` 下创建 `feishu_notification_service.py`
    - 实现 `FeishuNotificationService` 类
    - 实现 `send_daily_report` 方法，集成 `AlarmCollector`、健康状态 API、`BillingCollector`
    - 实现 `send_alarm_notification` 方法
    - 实现 `send_health_event` 方法
    - 实现 `send_case_update` 方法
    - 实现 `check_and_notify_cases` 方法，检查案例状态并发送通知
    - 实现严重级别过滤逻辑 `filter_by_severity`
    - 实现超时检测逻辑 `check_case_timeout`
    - _需求: 2.3, 2.6, 3.1, 3.2, 3.3, 3.6, 4.1, 4.2_

  - [ ]* 4.2 编写通知服务属性测试
    - **Property 4: 严重级别过滤正确性**
    - **Property 5: 超时检测正确性**
    - **验证: 需求 3.3, 4.2**

- [ ] 5. 实现通知调度器
  - [ ] 5.1 创建通知调度模块
    - 在 `src/services/` 下创建 `notification_scheduler.py`
    - 使用 `APScheduler` 实现 `NotificationScheduler` 类
    - 实现 `schedule_daily_report` 方法，支持每日/每周调度
    - 实现 `schedule_case_check` 方法，定期检查案例状态
    - 实现 `start` 和 `stop` 方法
    - 实现配置热更新逻辑
    - _需求: 2.1, 2.2, 2.3, 4.4, 5.4_

  - [ ]* 5.2 编写调度器单元测试
    - 测试定时任务配置
    - 测试任务启动/停止
    - _需求: 2.1, 2.2, 4.4_

- [ ] 6. 检查点 - 确保服务层测试通过
  - 确保所有测试通过，如有问题请询问用户

- [ ] 7. 实现 API 路由
  - [ ] 7.1 创建通知 API 路由
    - 在 `src/api/` 下创建 `notification_routes.py`
    - 实现 `POST /api/v1/notification/test` - 测试 Webhook 连接
    - 实现 `POST /api/v1/notification/send/daily-report` - 立即发送日报
    - 实现 `GET /api/v1/notification/config` - 获取通知配置
    - 实现 `PUT /api/v1/notification/config` - 更新通知配置
    - 实现 `GET /api/v1/notification/rules` - 获取通知规则
    - 实现 `PUT /api/v1/notification/rules` - 更新通知规则
    - _需求: 1.3, 1.4, 5.1, 5.4, 5.5_

  - [ ] 7.2 更新配置服务
    - 修改 `src/services/config_service.py`，添加 `NotificationConfig` 支持
    - 更新 `data/config.json` 结构
    - _需求: 1.1, 1.6_

  - [ ] 7.3 注册路由到主应用
    - 修改 `src/main.py`，注册 `notification_routes`
    - 初始化 `NotificationScheduler` 并在应用启动时启动调度器
    - _需求: 2.3_

- [ ] 8. 实现前端配置界面
  - [ ] 8.1 创建通知配置 API 模块
    - 在 `frontend/src/api/` 下创建 `notification.js`
    - 实现 `getNotificationConfig`、`updateNotificationConfig` 函数
    - 实现 `testWebhook`、`sendDailyReportNow` 函数
    - 实现 `getNotificationRules`、`updateNotificationRules` 函数
    - _需求: 1.3, 5.1_

  - [ ] 8.2 创建通知配置组件
    - 在 `frontend/src/components/` 下创建 `NotificationConfig.vue`
    - 实现飞书 Webhook 配置表单（URL 输入、测试连接按钮、启用开关）
    - 实现日报配置表单（发送时间、频率选择、启用开关）
    - 实现告警通知配置表单（严重级别过滤、恢复通知开关、启用开关）
    - 实现案例通知配置表单（检查间隔、超时阈值、启用开关）
    - 实现通知规则摘要显示
    - 实现立即发送日报按钮
    - _需求: 1.1, 1.3, 1.6, 2.1, 2.2, 2.7, 3.4, 3.7, 4.5, 5.1, 5.2, 5.3, 5.5_

  - [ ] 8.3 集成到系统配置页面
    - 修改 `frontend/src/components/SystemConfig.vue`，添加通知配置 Tab 或区块
    - 添加国际化文本到 `frontend/src/i18n/zh.js` 和 `frontend/src/i18n/en.js`
    - _需求: 5.1_

- [ ] 9. 检查点 - 确保前后端集成正常
  - 确保所有测试通过，如有问题请询问用户

- [ ] 10. 添加依赖和文档
  - [ ] 10.1 更新项目依赖
    - 在 `requirements.txt` 中添加 `APScheduler`、`httpx`（异步 HTTP 客户端）
    - 在 `requirements.txt` 中添加 `hypothesis`（属性测试库）
    - _需求: 无_

  - [ ]* 10.2 编写集成测试
    - 创建 `tests/test_notification_integration.py`
    - 测试完整的通知发送流程（使用 mock）
    - 测试 API 端点
    - _需求: 1.4, 2.3, 3.1, 4.1_

- [ ] 11. 最终检查点 - 确保所有测试通过
  - 确保所有测试通过，如有问题请询问用户

## 备注

- 标记 `*` 的任务为可选任务，可跳过以加快 MVP 开发
- 每个任务都引用了具体的需求以确保可追溯性
- 检查点用于确保增量验证
- 属性测试验证通用正确性属性
- 单元测试验证具体示例和边界情况
