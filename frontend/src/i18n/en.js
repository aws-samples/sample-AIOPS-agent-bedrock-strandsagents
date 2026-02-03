export default {
  // Common
  common: {
    confirm: 'Confirm',
    cancel: 'Cancel',
    save: 'Save',
    delete: 'Delete',
    edit: 'Edit',
    add: 'Add',
    search: 'Search',
    refresh: 'Refresh',
    loading: 'Loading...',
    success: 'Success',
    failed: 'Failed',
    error: 'Error',
    warning: 'Warning',
    info: 'Info',
    yes: 'Yes',
    no: 'No',
    close: 'Close',
    submit: 'Submit',
    reset: 'Reset',
    export: 'Export',
    import: 'Import',
    download: 'Download',
    upload: 'Upload',
    view: 'View',
    details: 'Details',
    actions: 'Actions',
    status: 'Status',
    name: 'Name',
    type: 'Type',
    description: 'Description',
    time: 'Time',
    date: 'Date',
    region: 'Region',
    all: 'All',
    none: 'None',
    unknown: 'Unknown',
    noData: 'No Data'
  },

  // Navigation
  nav: {
    topology: 'VPC Topology',
    alarms: 'Alarms',
    cases: 'Cases',
    investigation: 'Investigation',
    health: 'Health',
    billing: 'Billing',
    workspace: 'Workspace',
    config: 'Settings'
  },

  // Login
  login: {
    title: 'Login',
    username: 'Username',
    password: 'Password',
    remember: 'Remember me',
    submit: 'Sign In',
    logout: 'Sign Out',
    welcome: 'Welcome back'
  },

  // Workspace
  workspace: {
    title: 'Workspace Management',
    create: 'Create Workspace',
    name: 'Workspace Name',
    region: 'Region',
    description: 'Description',
    createdAt: 'Created At',
    snapshot: 'Snapshot',
    createSnapshot: 'Create Snapshot',
    viewSnapshot: 'View Snapshot',
    deleteSnapshot: 'Delete Snapshot',
    loadSnapshot: 'Load Snapshot',
    snapshotName: 'Snapshot Name',
    snapshotDesc: 'Snapshot Description',
    noSnapshots: 'No Snapshots'
  },

  // VPC Topology
  topology: {
    title: 'VPC Network Topology',
    selectVpc: 'Select VPC',
    noVpc: 'No VPC in this region',
    legend: 'Legend',
    nodeTypes: {
      vpc: 'VPC',
      subnet: 'Subnet',
      igw: 'Internet Gateway',
      nat: 'NAT Gateway',
      ec2: 'EC2 Instance',
      rds: 'RDS Database',
      aurora: 'Aurora Cluster',
      redis: 'ElastiCache Redis',
      memcached: 'ElastiCache Memcached',
      ecs: 'ECS Service',
      eks: 'EKS Cluster',
      lambda: 'Lambda Function',
      alb: 'Application Load Balancer',
      nlb: 'Network Load Balancer',
      clb: 'Classic Load Balancer',
      securityGroup: 'Security Group',
      routeTable: 'Route Table',
      nacl: 'Network ACL',
      vpcEndpoint: 'VPC Endpoint',
      vpcPeering: 'VPC Peering',
      tgwAttachment: 'Transit Gateway'
    },
    properties: {
      cidr: 'CIDR',
      az: 'Availability Zone',
      state: 'State',
      public: 'Public Subnet',
      instanceType: 'Instance Type',
      privateIp: 'Private IP',
      publicIp: 'Public IP',
      engine: 'Engine',
      endpoint: 'Endpoint',
      port: 'Port'
    },
    investigate: 'Investigate',
    relatedResources: 'Related Resources',
    noRelated: 'No Related Resources'
  },

  // Alarms
  alarm: {
    title: 'Alarm Management',
    summary: 'Alarm Summary',
    list: 'Alarm List',
    alarming: 'Alarming',
    ok: 'OK',
    insufficientData: 'Insufficient Data',
    noAlarms: 'No Alarms',
    analyze: 'Analyze',
    analyzing: 'Analyzing...',
    analysisResult: 'Analysis Result',
    monitor: 'Alarm Monitor',
    startMonitor: 'Start Monitor',
    stopMonitor: 'Stop Monitor',
    monitorStatus: 'Monitor Status',
    running: 'Running',
    stopped: 'Stopped',
    autoAnalyze: 'Auto Analyze',
    snsNotify: 'SNS Notification'
  },

  // Cases
  case: {
    title: 'Support Cases',
    list: 'Case List',
    create: 'Create Case',
    caseId: 'Case ID',
    subject: 'Subject',
    status: 'Status',
    severity: 'Severity',
    category: 'Category',
    service: 'Service',
    createdAt: 'Created At',
    communications: 'Communications',
    addComment: 'Add Comment',
    resolve: 'Resolve',
    reopen: 'Reopen',
    noCases: 'No Cases',
    includeResolved: 'Include Resolved',
    snsConfig: 'SNS Configuration',
    selectTopic: 'Select SNS Topic'
  },

  // Investigation
  investigation: {
    title: 'Investigation',
    placeholder: 'Describe the issue you want to investigate, e.g., Check EC2 instance i-xxx status',
    send: 'Send',
    sending: 'Sending...',
    clearHistory: 'Clear History',
    investigating: 'Investigating...',
    investigationFailed: 'Investigation Failed',
    suggestions: 'Quick Questions',
    suggestionList: [
      'Check EC2 instance status in current region',
      'Analyze RDS database performance',
      'View VPC network configuration',
      'Check security group rules'
    ]
  },

  // Health
  health: {
    title: 'Health Dashboard',
    events: 'Health Events',
    noEvents: 'No Health Events',
    eventType: 'Event Type',
    service: 'Service',
    region: 'Region',
    startTime: 'Start Time',
    endTime: 'End Time',
    statusCode: 'Status Code',
    chat: 'AI Analysis',
    chatPlaceholder: 'Ask questions about health events...'
  },

  // Billing
  billing: {
    title: 'Billing Analysis',
    summary: 'Cost Summary',
    byService: 'By Service',
    byRegion: 'By Region',
    trend: 'Cost Trend',
    forecast: 'Cost Forecast',
    optimization: 'Optimization',
    totalCost: 'Total Cost',
    currency: 'USD',
    period: 'Period',
    startDate: 'Start Date',
    endDate: 'End Date',
    chat: 'AI Analysis',
    chatPlaceholder: 'Ask questions about billing...'
  },

  // Settings
  config: {
    title: 'System Settings',
    llm: 'LLM Configuration',
    provider: 'Provider',
    providers: {
      bedrock: 'AWS Bedrock',
      ollama: 'Ollama (Local)',
      siliconflow: 'SiliconFlow'
    },
    model: 'Model',
    accessKey: 'Access Key',
    secretKey: 'Secret Key',
    apiKey: 'API Key',
    host: 'Host',
    testConnection: 'Test Connection',
    saveConfig: 'Save',
    users: 'User Management',
    addUser: 'Add User',
    username: 'Username',
    password: 'Password',
    role: 'Role',
    roles: {
      admin: 'Admin',
      user: 'User'
    }
  },

  // Export
  export: {
    title: 'Export Data',
    format: 'Format',
    formats: {
      json: 'JSON',
      csv: 'CSV',
      excel: 'Excel'
    },
    destination: 'Destination',
    local: 'Local Download',
    s3: 'Upload to S3',
    selectBucket: 'Select S3 Bucket',
    fileName: 'File Name',
    exporting: 'Exporting...',
    exportSuccess: 'Export Successful',
    exportFailed: 'Export Failed'
  }
}
