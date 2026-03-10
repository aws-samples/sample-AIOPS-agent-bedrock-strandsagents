export default {
  // 通用
  common: {
    confirm: '确认',
    cancel: '取消',
    save: '保存',
    delete: '删除',
    edit: '编辑',
    add: '添加',
    search: '搜索',
    refresh: '刷新',
    loading: '加载中...',
    success: '成功',
    failed: '失败',
    error: '错误',
    warning: '警告',
    info: '信息',
    yes: '是',
    no: '否',
    close: '关闭',
    submit: '提交',
    reset: '重置',
    export: '导出',
    import: '导入',
    download: '下载',
    upload: '上传',
    view: '查看',
    details: '详情',
    actions: '操作',
    status: '状态',
    name: '名称',
    type: '类型',
    description: '描述',
    time: '时间',
    date: '日期',
    region: '区域',
    all: '全部',
    none: '无',
    unknown: '未知',
    noData: '暂无数据'
  },

  // 导航菜单
  nav: {
    dashboard: '驾驶舱',
    topology: 'VPC 拓扑',
    alarms: '告警管理',
    cases: '案例管理',
    investigation: '事件调查',
    health: '健康通知',
    billing: '账单分析',
    workspace: '工作空间',
    config: '系统配置'
  },

  // 登录
  login: {
    title: '登录',
    username: '用户名',
    password: '密码',
    remember: '记住我',
    submit: '登录',
    logout: '退出登录',
    welcome: '欢迎回来'
  },

  // 工作空间
  workspace: {
    title: '工作空间管理',
    create: '创建工作空间',
    name: '工作空间名称',
    region: '区域',
    description: '描述',
    createdAt: '创建时间',
    snapshot: '快照',
    createSnapshot: '创建快照',
    viewSnapshot: '查看快照',
    deleteSnapshot: '删除快照',
    loadSnapshot: '加载快照',
    snapshotName: '快照名称',
    snapshotDesc: '快照描述',
    noSnapshots: '暂无快照'
  },

  // VPC 拓扑
  topology: {
    title: 'VPC 网络拓扑',
    selectVpc: '选择 VPC',
    noVpc: '当前区域没有 VPC',
    legend: '图例',
    nodeTypes: {
      vpc: 'VPC',
      subnet: '子网',
      igw: 'Internet Gateway',
      nat: 'NAT Gateway',
      ec2: 'EC2 实例',
      rds: 'RDS 数据库',
      aurora: 'Aurora 集群',
      redis: 'ElastiCache Redis',
      memcached: 'ElastiCache Memcached',
      ecs: 'ECS 服务',
      eks: 'EKS 集群',
      lambda: 'Lambda 函数',
      alb: '应用负载均衡器',
      nlb: '网络负载均衡器',
      clb: '经典负载均衡器',
      securityGroup: '安全组',
      routeTable: '路由表',
      nacl: '网络 ACL',
      vpcEndpoint: 'VPC 端点',
      vpcPeering: 'VPC 对等连接',
      tgwAttachment: 'Transit Gateway'
    },
    properties: {
      cidr: 'CIDR',
      az: '可用区',
      state: '状态',
      public: '公有子网',
      instanceType: '实例类型',
      privateIp: '私有 IP',
      publicIp: '公有 IP',
      engine: '引擎',
      endpoint: '端点',
      port: '端口'
    },
    investigate: '深入调查',
    relatedResources: '关联资源',
    noRelated: '无关联资源'
  },

  // 告警
  alarm: {
    title: '告警管理',
    summary: '告警摘要',
    list: '告警列表',
    alarming: '告警中',
    ok: '正常',
    insufficientData: '数据不足',
    noAlarms: '当前没有告警',
    analyze: '分析告警',
    analyzing: '分析中...',
    analysisResult: '分析结果',
    monitor: '告警监控',
    startMonitor: '启动监控',
    stopMonitor: '停止监控',
    monitorStatus: '监控状态',
    running: '运行中',
    stopped: '已停止',
    autoAnalyze: '自动分析',
    snsNotify: 'SNS 通知'
  },

  // 案例管理
  case: {
    title: '支持案例',
    list: '案例列表',
    create: '创建案例',
    caseId: '案例 ID',
    subject: '主题',
    status: '状态',
    severity: '严重程度',
    category: '类别',
    service: '服务',
    createdAt: '创建时间',
    communications: '沟通记录',
    addComment: '添加评论',
    resolve: '解决案例',
    reopen: '重新打开',
    noCases: '暂无案例',
    includeResolved: '包含已解决',
    snsConfig: 'SNS 配置',
    selectTopic: '选择 SNS 主题'
  },

  // 事件调查
  investigation: {
    title: '事件调查',
    placeholder: '描述您要调查的问题，例如：检查 EC2 实例 i-xxx 的状态',
    send: '发送',
    sending: '发送中...',
    clearHistory: '清空历史',
    investigating: '调查中...',
    investigationFailed: '调查失败',
    suggestions: '快捷问题',
    suggestionList: [
      '检查当前区域的 EC2 实例状态',
      '分析 RDS 数据库性能',
      '查看 VPC 网络配置',
      '检查安全组规则'
    ]
  },

  // 健康通知
  health: {
    title: '健康通知',
    events: '健康事件',
    noEvents: '暂无健康事件',
    eventType: '事件类型',
    service: '服务',
    region: '区域',
    startTime: '开始时间',
    endTime: '结束时间',
    statusCode: '状态码',
    chat: '智能分析',
    chatPlaceholder: '询问关于健康事件的问题...',
    // HealthPanel 新增
    summary: '健康状态摘要',
    pendingEvents: '待处理事件',
    rdsMaintenance: 'RDS 维护',
    ec2Events: 'EC2 事件',
    serviceEvents: '服务事件',
    consoleNotifications: '控制台通知',
    noPendingEvents: '没有待处理的事件',
    regions: {
      usEast1: '美东 (弗吉尼亚)',
      usWest2: '美西 (俄勒冈)',
      apNortheast1: '东京',
      apSoutheast1: '新加坡'
    },
    welcome: {
      greeting: '你好！我是 AWS 健康通知助手。',
      canHelp: '我可以帮你查看：',
      item1: 'AWS 服务健康事件和故障通知',
      item2: 'RDS 数据库待处理的维护操作',
      item3: 'EC2 实例计划事件（退役、维护等）',
      item4: '计划中的服务变更和升级',
      instruction: '请描述你想了解的内容，或使用左侧快捷按钮。'
    },
    querying: '正在查询...',
    queryFailed: '查询失败',
    error: '错误',
    chatCleared: '对话已清除',
    quickActions: {
      healthSummary: '查看健康摘要',
      rdsMaintenance: 'RDS 待维护',
      ec2Events: 'EC2 计划事件',
      plannedChanges: '计划中的变更',
      ongoingEvents: '进行中的事件',
      upcomingEvents: '即将发生的事件'
    },
    quickPrompts: {
      healthSummary: '查看当前 AWS 服务健康状态摘要',
      rdsMaintenance: '查看 RDS 数据库待处理的维护操作',
      ec2Events: '查看 EC2 实例的计划事件，如退役或维护',
      plannedChanges: '查看计划中的服务变更和升级',
      ongoingEvents: '查看当前进行中的健康事件',
      upcomingEvents: '查看即将发生的健康事件'
    }
  },

  // 账单分析
  billing: {
    title: '账单分析',
    summary: '费用摘要',
    byService: '按服务',
    byRegion: '按区域',
    trend: '费用趋势',
    forecast: '费用预测',
    optimization: '优化建议',
    totalCost: '总费用',
    currency: 'USD',
    period: '时间段',
    startDate: '开始日期',
    endDate: '结束日期',
    chat: '智能分析',
    chatPlaceholder: '询问关于账单的问题...',
    // BillingAnalyzer 新增
    thisMonth: '本月成本',
    lastMonth: '上月成本',
    forecastCost: '预测成本',
    serviceDistribution: '服务成本分布（最近30天）',
    service: '服务',
    cost: '成本 (USD)',
    percent: '占比',
    dailyTrend: '日成本趋势（最近7天）',
    welcome: {
      greeting: '你好！我是账单分析助手。',
      canAsk: '你可以问我：',
      item1: '分析一下我的账单',
      item2: '哪些服务花费最多？',
      item3: '有什么优化建议？',
      item4: '预测下个月的成本'
    },
    analyzing: '正在分析...',
    analysisFailed: '分析失败',
    error: '错误',
    chatCleared: '对话已清除',
    quickQuestions: {
      analyze: '分析账单',
      optimize: '优化建议',
      forecast: '成本预测',
      mostExpensive: '哪个服务最贵'
    }
  },

  // 系统配置
  config: {
    title: '系统配置',
    llm: 'LLM 配置',
    provider: '提供商',
    providers: {
      bedrock: 'AWS Bedrock',
      ollama: 'Ollama (本地)'
    },
    model: '模型',
    accessKey: 'Access Key',
    secretKey: 'Secret Key',
    apiKey: 'API Key',
    host: '服务地址',
    testConnection: '测试连接',
    saveConfig: '保存配置',
    users: '用户管理',
    addUser: '添加用户',
    username: '用户名',
    password: '密码',
    role: '角色',
    roles: {
      admin: '管理员',
      user: '普通用户'
    }
  },

  // 导出
  export: {
    title: '导出数据',
    format: '导出格式',
    formats: {
      json: 'JSON',
      csv: 'CSV',
      excel: 'Excel'
    },
    destination: '导出目标',
    local: '本地下载',
    s3: '上传到 S3',
    selectBucket: '选择 S3 桶',
    fileName: '文件名',
    exporting: '导出中...',
    exportSuccess: '导出成功',
    exportFailed: '导出失败'
  },

  // 运维驾驶舱
  dashboard: {
    title: '运维驾驶舱',
    overview: '全局概览',
    
    // 摘要卡片
    summaryCards: {
      alarms: '告警',
      healthEvents: '健康事件',
      cases: '案例',
      costAnomalies: '成本异常'
    },
    
    // 问题类型
    issueTypes: {
      alarm: '告警',
      health_event: '健康事件',
      case: '案例',
      cost_anomaly: '成本异常'
    },
    
    // 问题状态
    issueStatus: {
      new: '新建',
      acknowledged: '已确认',
      in_progress: '处理中',
      resolved: '已解决'
    },
    
    // 优先级标签
    priority: {
      urgent: '紧急',
      important: '重要',
      normal: '一般',
      label: '优先级'
    },
    
    // 严重性
    severity: {
      critical: '严重',
      high: '高',
      medium: '中',
      low: '低'
    },
    
    // 关联分析
    correlation: {
      title: '关联分析',
      correlatedIssues: '关联问题',
      issues: '个问题',
      rootCauseAnalysis: '根因分析',
      investigationSuggestion: '调查建议',
      correlationType: {
        resource: '资源关联',
        time: '时间关联',
        dependency: '依赖关联'
      },
      confidence: '置信度',
      noCorrelation: '未发现关联',
      analyzing: '正在分析关联...',
      analysisFailed: '关联分析失败',
      fallbackMode: '已切换到普通列表模式'
    },
    
    // 刷新控制
    refresh: {
      manual: '手动刷新',
      auto: '自动刷新',
      interval: '刷新间隔',
      seconds: '秒',
      lastUpdated: '最后更新',
      refreshing: '刷新中...'
    },
    
    // 筛选
    filter: {
      title: '筛选',
      byType: '按类型',
      byPriority: '按优先级',
      byStatus: '按状态',
      clearAll: '清除筛选',
      noResults: '没有符合条件的问题'
    },
    
    // 问题列表
    issueList: {
      title: '问题列表',
      source: '来源',
      duration: '持续时间',
      minutes: '分钟',
      hours: '小时',
      days: '天',
      createdAt: '创建时间',
      updatedAt: '更新时间',
      newIssue: '新问题',
      resolvedSection: '已解决',
      noIssues: '暂无问题',
      viewDetails: '查看详情',
      updateStatus: '更新状态'
    },
    
    // 状态管理
    stateManagement: {
      statusHistory: '状态历史',
      changedBy: '操作人',
      changedAt: '变更时间',
      comment: '备注',
      addComment: '添加备注',
      confirmStatusChange: '确认状态变更',
      statusChangeSuccess: '状态更新成功',
      statusChangeFailed: '状态更新失败'
    },
    
    // 错误消息
    errors: {
      loadFailed: '数据加载失败',
      partialLoadFailed: '部分数据加载失败',
      refreshFailed: '刷新失败',
      updateFailed: '更新失败',
      correlationFailed: '关联分析失败',
      networkError: '网络错误，请检查连接',
      timeout: '请求超时，请重试',
      serverError: '服务器错误',
      unknownError: '未知错误'
    },
    
    // 提示信息
    tips: {
      clickToNavigate: '点击跳转到详情页',
      dragToReorder: '拖拽调整顺序',
      newIssueAlert: '发现新问题',
      autoRefreshEnabled: '自动刷新已启用',
      autoRefreshDisabled: '自动刷新已禁用'
    }
  }
}
