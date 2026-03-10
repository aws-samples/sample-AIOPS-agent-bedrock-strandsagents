# 需求文档

## 简介

飞书通知集成功能为 AWS AIOps 智能运维平台提供自动化消息推送能力，将运维信息（告警、健康事件、案例状态、巡检报告）通过飞书自定义机器人 Webhook 推送到飞书群，帮助运维人员及时获取关键运维信息。

## 术语表

- **Feishu_Notification_Service**: 飞书通知服务，负责消息格式化和发送
- **Notification_Scheduler**: 通知调度器，负责定时任务管理
- **Notification_Rule**: 通知规则，定义哪些事件触发通知
- **Interactive_Card**: 飞书卡片消息，一种富文本消息格式
- **Webhook_URL**: 飞书自定义机器人的回调地址
- **Daily_Report**: 运维日报，包含当日运维状态摘要
- **Severity_Level**: 告警严重级别（紧急/重要/一般）

## 需求

### 需求 1：飞书 Webhook 配置管理

**用户故事：** 作为系统管理员，我希望能够配置飞书 Webhook 连接信息，以便系统能够向飞书群发送消息。

#### 验收标准

1. THE System_Config SHALL 提供飞书 Webhook URL 配置项
2. WHEN 管理员输入 Webhook URL THEN THE System_Config SHALL 验证 URL 格式是否符合飞书 Webhook 规范
3. THE System_Config SHALL 提供 Webhook 连接测试功能
4. WHEN 管理员点击测试连接 THEN THE Feishu_Notification_Service SHALL 发送测试消息并返回结果
5. IF Webhook URL 无效或连接失败 THEN THE System_Config SHALL 显示明确的错误信息
6. THE System_Config SHALL 支持启用/禁用飞书通知功能的总开关

### 需求 2：定时巡检报告

**用户故事：** 作为运维人员，我希望每天定时收到运维日报，以便快速了解当前运维状态。

#### 验收标准

1. THE Notification_Scheduler SHALL 支持配置每日发送时间（默认早上 9:00）
2. THE Notification_Scheduler SHALL 支持配置发送频率（每日/每周）
3. WHEN 到达配置的发送时间 THEN THE Feishu_Notification_Service SHALL 自动发送运维日报
4. THE Daily_Report SHALL 包含以下内容：RDS 待维护事件数量及详情、EC2 计划事件数量及详情、当前 ALARM 状态告警汇总、过去 24 小时成本异常（如有）
5. THE Daily_Report SHALL 使用飞书 Interactive_Card 格式，包含清晰的分类标题和数据展示
6. IF 所有监控项均正常 THEN THE Daily_Report SHALL 显示"一切正常"的汇总信息
7. THE System_Config SHALL 支持启用/禁用定时巡检报告功能

### 需求 3：实时告警推送

**用户故事：** 作为运维人员，我希望在发生重要告警时立即收到飞书通知，以便及时响应。

#### 验收标准

1. WHEN CloudWatch 告警状态变为 ALARM THEN THE Feishu_Notification_Service SHALL 立即发送告警通知
2. WHEN AWS Health 事件发生（如 EC2 退役通知）THEN THE Feishu_Notification_Service SHALL 立即发送健康事件通知
3. THE Notification_Rule SHALL 支持按严重级别过滤（紧急/重要/一般）
4. THE System_Config SHALL 允许配置只推送指定严重级别以上的告警
5. THE 告警通知 SHALL 使用飞书 Interactive_Card 格式，包含：告警名称、状态、触发时间、相关资源、告警原因
6. IF 告警恢复（状态变为 OK）THEN THE Feishu_Notification_Service SHALL 发送恢复通知
7. THE System_Config SHALL 支持启用/禁用实时告警推送功能

### 需求 4：案例状态变更通知

**用户故事：** 作为运维人员，我希望在 AWS Support 案例有更新时收到通知，以便及时跟进。

#### 验收标准

1. WHEN AWS Support 案例有新回复 THEN THE Feishu_Notification_Service SHALL 发送案例更新通知
2. WHEN 案例超过 24 小时未响应 THEN THE Feishu_Notification_Service SHALL 发送提醒通知
3. THE 案例通知 SHALL 包含：案例编号、主题、当前状态、最新回复摘要
4. THE Notification_Scheduler SHALL 定期检查案例状态（每 30 分钟）
5. THE System_Config SHALL 支持启用/禁用案例状态通知功能

### 需求 5：通知规则配置

**用户故事：** 作为系统管理员，我希望能够灵活配置通知规则，以便控制哪些事件需要推送。

#### 验收标准

1. THE System_Config SHALL 提供通知规则配置界面
2. THE Notification_Rule SHALL 支持按事件类型配置（告警/健康事件/案例/日报）
3. THE Notification_Rule SHALL 支持按严重级别配置告警过滤
4. WHEN 通知规则变更 THEN THE Feishu_Notification_Service SHALL 立即应用新规则
5. THE System_Config SHALL 显示当前生效的通知规则摘要

### 需求 6：消息格式化

**用户故事：** 作为运维人员，我希望收到的飞书消息格式清晰易读，以便快速获取关键信息。

#### 验收标准

1. THE Feishu_Notification_Service SHALL 使用飞书 Interactive_Card 格式发送所有通知
2. THE Interactive_Card SHALL 包含适当的颜色标识（红色-紧急、橙色-警告、绿色-正常）
3. THE Interactive_Card SHALL 包含时间戳和来源标识
4. THE Feishu_Notification_Service SHALL 对长文本内容进行截断处理（最大 500 字符）
5. IF 消息发送失败 THEN THE Feishu_Notification_Service SHALL 记录错误日志并在下次重试
