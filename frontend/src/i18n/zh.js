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
    chatPlaceholder: '询问关于健康事件的问题...'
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
    chatPlaceholder: '询问关于账单的问题...'
  },

  // 系统配置
  config: {
    title: '系统配置',
    llm: 'LLM 配置',
    provider: '提供商',
    providers: {
      bedrock: 'AWS Bedrock',
      ollama: 'Ollama (本地)',
      siliconflow: '硅基流动'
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
  }
}
