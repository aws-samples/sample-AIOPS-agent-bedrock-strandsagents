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
    dashboard: 'Ops Dashboard',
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
    chatPlaceholder: 'Ask questions about health events...',
    // HealthPanel additions
    summary: 'Health Summary',
    pendingEvents: 'Pending Events',
    rdsMaintenance: 'RDS Maintenance',
    ec2Events: 'EC2 Events',
    serviceEvents: 'Service Events',
    consoleNotifications: 'Console Notifications',
    noPendingEvents: 'No pending events',
    regions: {
      usEast1: 'US East (N. Virginia)',
      usWest2: 'US West (Oregon)',
      apNortheast1: 'Tokyo',
      apSoutheast1: 'Singapore'
    },
    welcome: {
      greeting: 'Hello! I am AWS Health Assistant.',
      canHelp: 'I can help you check:',
      item1: 'AWS service health events and notifications',
      item2: 'Pending RDS maintenance actions',
      item3: 'EC2 scheduled events (retirement, maintenance)',
      item4: 'Planned service changes and upgrades',
      instruction: 'Please describe what you want to know, or use the quick buttons.'
    },
    querying: 'Querying...',
    queryFailed: 'Query failed',
    error: 'Error',
    chatCleared: 'Chat cleared',
    quickActions: {
      healthSummary: 'Health Summary',
      rdsMaintenance: 'RDS Maintenance',
      ec2Events: 'EC2 Events',
      plannedChanges: 'Planned Changes',
      ongoingEvents: 'Ongoing Events',
      upcomingEvents: 'Upcoming Events'
    },
    quickPrompts: {
      healthSummary: 'Show AWS service health status summary',
      rdsMaintenance: 'Show pending RDS maintenance actions',
      ec2Events: 'Show EC2 scheduled events like retirement or maintenance',
      plannedChanges: 'Show planned service changes and upgrades',
      ongoingEvents: 'Show ongoing health events',
      upcomingEvents: 'Show upcoming health events'
    }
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
    chatPlaceholder: 'Ask questions about billing...',
    // BillingAnalyzer additions
    thisMonth: 'This Month',
    lastMonth: 'Last Month',
    forecastCost: 'Forecast',
    serviceDistribution: 'Service Cost Distribution (Last 30 Days)',
    service: 'Service',
    cost: 'Cost (USD)',
    percent: 'Percent',
    dailyTrend: 'Daily Cost Trend (Last 7 Days)',
    welcome: {
      greeting: 'Hello! I am Billing Analysis Assistant.',
      canAsk: 'You can ask me:',
      item1: 'Analyze my billing',
      item2: 'Which services cost the most?',
      item3: 'Any optimization suggestions?',
      item4: 'Forecast next month cost'
    },
    analyzing: 'Analyzing...',
    analysisFailed: 'Analysis failed',
    error: 'Error',
    chatCleared: 'Chat cleared',
    quickQuestions: {
      analyze: 'Analyze billing',
      optimize: 'Optimization tips',
      forecast: 'Cost forecast',
      mostExpensive: 'Most expensive service'
    }
  },

  // Settings
  config: {
    title: 'System Settings',
    llm: 'LLM Configuration',
    provider: 'Provider',
    providers: {
      bedrock: 'AWS Bedrock',
      ollama: 'Ollama (Local)'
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
  },

  // Ops Dashboard
  dashboard: {
    title: 'Ops Dashboard',
    overview: 'Overview',
    
    // Summary Cards
    summaryCards: {
      alarms: 'Alarms',
      healthEvents: 'Health Events',
      cases: 'Cases',
      costAnomalies: 'Cost Anomalies'
    },
    
    // Issue Types
    issueTypes: {
      alarm: 'Alarm',
      health_event: 'Health Event',
      case: 'Case',
      cost_anomaly: 'Cost Anomaly'
    },
    
    // Issue Status
    issueStatus: {
      new: 'New',
      acknowledged: 'Acknowledged',
      in_progress: 'In Progress',
      resolved: 'Resolved'
    },
    
    // Priority Labels
    priority: {
      urgent: 'Urgent',
      important: 'Important',
      normal: 'Normal',
      label: 'Priority'
    },
    
    // Severity
    severity: {
      critical: 'Critical',
      high: 'High',
      medium: 'Medium',
      low: 'Low'
    },
    
    // Correlation Analysis
    correlation: {
      title: 'Correlation Analysis',
      correlatedIssues: 'Correlated Issues',
      issues: 'issues',
      rootCauseAnalysis: 'Root Cause Analysis',
      investigationSuggestion: 'Investigation Suggestion',
      correlationType: {
        resource: 'Resource Correlation',
        time: 'Time Correlation',
        dependency: 'Dependency Correlation'
      },
      confidence: 'Confidence',
      noCorrelation: 'No Correlation Found',
      analyzing: 'Analyzing correlations...',
      analysisFailed: 'Correlation analysis failed',
      fallbackMode: 'Switched to standard list mode'
    },
    
    // Refresh Controls
    refresh: {
      manual: 'Manual Refresh',
      auto: 'Auto Refresh',
      interval: 'Refresh Interval',
      seconds: 'seconds',
      lastUpdated: 'Last Updated',
      refreshing: 'Refreshing...'
    },
    
    // Filters
    filter: {
      title: 'Filters',
      byType: 'By Type',
      byPriority: 'By Priority',
      byStatus: 'By Status',
      clearAll: 'Clear Filters',
      noResults: 'No issues match the criteria'
    },
    
    // Issue List
    issueList: {
      title: 'Issue List',
      source: 'Source',
      duration: 'Duration',
      minutes: 'minutes',
      hours: 'hours',
      days: 'days',
      createdAt: 'Created At',
      updatedAt: 'Updated At',
      newIssue: 'New Issue',
      resolvedSection: 'Resolved',
      noIssues: 'No Issues',
      viewDetails: 'View Details',
      updateStatus: 'Update Status'
    },
    
    // State Management
    stateManagement: {
      statusHistory: 'Status History',
      changedBy: 'Changed By',
      changedAt: 'Changed At',
      comment: 'Comment',
      addComment: 'Add Comment',
      confirmStatusChange: 'Confirm Status Change',
      statusChangeSuccess: 'Status updated successfully',
      statusChangeFailed: 'Failed to update status'
    },
    
    // Error Messages
    errors: {
      loadFailed: 'Failed to load data',
      partialLoadFailed: 'Some data failed to load',
      refreshFailed: 'Refresh failed',
      updateFailed: 'Update failed',
      correlationFailed: 'Correlation analysis failed',
      networkError: 'Network error, please check connection',
      timeout: 'Request timeout, please retry',
      serverError: 'Server error',
      unknownError: 'Unknown error'
    },
    
    // Tips
    tips: {
      clickToNavigate: 'Click to navigate to details',
      dragToReorder: 'Drag to reorder',
      newIssueAlert: 'New issue detected',
      autoRefreshEnabled: 'Auto refresh enabled',
      autoRefreshDisabled: 'Auto refresh disabled'
    }
  }
}
