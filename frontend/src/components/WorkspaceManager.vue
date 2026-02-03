<template>
  <div class="workspace-manager">
    <!-- 工作空间列表 -->
    <div class="workspace-sidebar">
      <div class="sidebar-header">
        <h3>{{ t('workspace.title') }}</h3>
        <el-button type="primary" size="small" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
        </el-button>
      </div>
      
      <div class="workspace-list">
        <div 
          v-for="ws in workspaces" 
          :key="ws.id"
          :class="['workspace-item', { active: currentWorkspace?.id === ws.id }]"
          @click="selectWorkspace(ws)"
        >
          <div class="ws-name">{{ ws.name }}</div>
          <div class="ws-meta">{{ ws.region }} · {{ ws.vpc_ids?.length || 0 }} VPCs</div>
        </div>
        <div v-if="!workspaces.length" class="empty-tip">
          {{ t('common.noData') }}
        </div>
      </div>
    </div>
    
    <!-- 工作空间详情 -->
    <div class="workspace-content" v-if="currentWorkspace">
      <div class="content-header">
        <div class="header-info">
          <h2>{{ currentWorkspace.name }}</h2>
          <span class="ws-desc">{{ currentWorkspace.description || t('common.noData') }}</span>
        </div>
        <div class="header-actions">
          <el-button @click="showEditDialog = true">{{ t('common.edit') }}</el-button>
          <el-button type="danger" @click="handleDeleteWorkspace">{{ t('common.delete') }}</el-button>
        </div>
      </div>
      
      <!-- 快照管理 -->
      <el-card class="snapshots-card">
        <template #header>
          <div class="card-header">
            <span>{{ t('workspace.snapshot') }}</span>
            <el-button type="primary" size="small" @click="showSnapshotDialog = true">
              <el-icon><Camera /></el-icon> {{ t('workspace.createSnapshot') }}
            </el-button>
          </div>
        </template>
        
        <el-table :data="snapshots" v-loading="loadingSnapshots">
          <el-table-column prop="name" :label="t('common.name')" />
          <el-table-column prop="vpc_id" label="VPC ID" width="150" />
          <el-table-column :label="t('common.type')" width="100">
            <template #default="{ row }">{{ row.node_count }}</template>
          </el-table-column>
          <el-table-column :label="t('workspace.createdAt')" width="180">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column :label="t('common.actions')" width="250">
            <template #default="{ row }">
              <el-button size="small" @click="viewSnapshot(row)">{{ t('common.view') }}</el-button>
              <el-button size="small" @click="exportSnapshot(row)">{{ t('common.export') }}</el-button>
              <el-button size="small" @click="selectForCompare(row)">{{ t('common.view') }}</el-button>
              <el-button size="small" type="danger" @click="handleDeleteSnapshot(row)">{{ t('common.delete') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
      
      <!-- 快照对比 -->
      <el-card v-if="compareResult" class="compare-card">
        <template #header>
          <div class="card-header">
            <span>{{ compareResult.snapshot_a_name }} → {{ compareResult.snapshot_b_name }}</span>
            <el-button size="small" @click="compareResult = null">{{ t('common.close') }}</el-button>
          </div>
        </template>
        
        <div class="compare-summary">
          <el-tag type="success">+ {{ compareResult.summary.total_added }}</el-tag>
          <el-tag type="danger">- {{ compareResult.summary.total_removed }}</el-tag>
          <el-tag type="warning">~ {{ compareResult.summary.total_modified }}</el-tag>
        </div>
        
        <el-collapse v-if="compareResult.added.length || compareResult.removed.length || compareResult.modified.length">
          <el-collapse-item :title="t('common.add')" v-if="compareResult.added.length">
            <div v-for="item in compareResult.added" :key="item.resource_id" class="change-item added">
              <span class="change-type">{{ typeLabels[item.resource_type] }}</span>
              <span class="change-name">{{ item.resource_name || item.resource_id }}</span>
            </div>
          </el-collapse-item>
          <el-collapse-item :title="t('common.delete')" v-if="compareResult.removed.length">
            <div v-for="item in compareResult.removed" :key="item.resource_id" class="change-item removed">
              <span class="change-type">{{ typeLabels[item.resource_type] }}</span>
              <span class="change-name">{{ item.resource_name || item.resource_id }}</span>
            </div>
          </el-collapse-item>
          <el-collapse-item :title="t('common.edit')" v-if="compareResult.modified.length">
            <div v-for="item in compareResult.modified" :key="item.resource_id" class="change-item modified">
              <span class="change-type">{{ typeLabels[item.resource_type] }}</span>
              <span class="change-name">{{ item.resource_name || item.resource_id }}</span>
            </div>
          </el-collapse-item>
        </el-collapse>
      </el-card>
    </div>
    
    <div class="workspace-content empty" v-else>
      <el-empty :description="t('common.noData')" />
    </div>

    <!-- 创建工作空间对话框 -->
    <el-dialog v-model="showCreateDialog" :title="t('workspace.create')" width="500">
      <el-form :model="newWorkspace" label-width="80px">
        <el-form-item :label="t('common.name')">
          <el-input v-model="newWorkspace.name" :placeholder="t('workspace.name')" />
        </el-form-item>
        <el-form-item :label="t('common.region')">
          <el-select v-model="newWorkspace.region">
            <el-option-group :label="locale === 'zh' ? '中国' : 'China'">
              <el-option :label="locale === 'zh' ? '北京' : 'Beijing'" value="cn-north-1" />
              <el-option :label="locale === 'zh' ? '宁夏' : 'Ningxia'" value="cn-northwest-1" />
            </el-option-group>
            <el-option-group label="Global">
              <el-option :label="locale === 'zh' ? '美东 - 弗吉尼亚' : 'US East - Virginia'" value="us-east-1" />
              <el-option :label="locale === 'zh' ? '美东 - 俄亥俄' : 'US East - Ohio'" value="us-east-2" />
              <el-option :label="locale === 'zh' ? '美西 - 加利福尼亚' : 'US West - California'" value="us-west-1" />
              <el-option :label="locale === 'zh' ? '美西 - 俄勒冈' : 'US West - Oregon'" value="us-west-2" />
              <el-option :label="locale === 'zh' ? '东京' : 'Tokyo'" value="ap-northeast-1" />
              <el-option :label="locale === 'zh' ? '首尔' : 'Seoul'" value="ap-northeast-2" />
              <el-option :label="locale === 'zh' ? '新加坡' : 'Singapore'" value="ap-southeast-1" />
              <el-option :label="locale === 'zh' ? '悉尼' : 'Sydney'" value="ap-southeast-2" />
              <el-option :label="locale === 'zh' ? '孟买' : 'Mumbai'" value="ap-south-1" />
              <el-option :label="locale === 'zh' ? '爱尔兰' : 'Ireland'" value="eu-west-1" />
              <el-option :label="locale === 'zh' ? '伦敦' : 'London'" value="eu-west-2" />
              <el-option :label="locale === 'zh' ? '法兰克福' : 'Frankfurt'" value="eu-central-1" />
            </el-option-group>
          </el-select>
        </el-form-item>
        <el-form-item :label="t('common.description')">
          <el-input v-model="newWorkspace.description" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="handleCreateWorkspace">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
    
    <!-- 编辑工作空间对话框 -->
    <el-dialog v-model="showEditDialog" :title="t('common.edit')" width="500">
      <el-form :model="editWorkspace" label-width="80px">
        <el-form-item :label="t('common.name')">
          <el-input v-model="editWorkspace.name" />
        </el-form-item>
        <el-form-item :label="t('common.description')">
          <el-input v-model="editWorkspace.description" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="handleUpdateWorkspace">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
    
    <!-- 创建快照对话框 -->
    <el-dialog v-model="showSnapshotDialog" :title="t('workspace.createSnapshot')" width="500">
      <el-form :model="newSnapshot" label-width="80px">
        <el-form-item label="VPC">
          <el-select v-model="newSnapshot.vpc_id" :placeholder="t('topology.selectVpc')" style="width: 100%">
            <el-option v-for="vpc in vpcs" :key="vpc.id" :label="`${vpc.name || vpc.id} (${vpc.cidr})`" :value="vpc.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('common.name')">
          <el-input v-model="newSnapshot.name" :placeholder="t('workspace.snapshotName')" />
        </el-form-item>
        <el-form-item :label="t('common.description')">
          <el-input v-model="newSnapshot.description" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSnapshotDialog = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="creatingSnapshot" @click="handleCreateSnapshot">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
    
    <!-- 选择对比快照对话框 -->
    <el-dialog v-model="showCompareDialog" :title="t('common.view')" width="400">
      <p>{{ compareBase?.name }}</p>
      <el-select v-model="compareTargetId" :placeholder="t('workspace.snapshot')" style="width: 100%">
        <el-option 
          v-for="snap in snapshots.filter(s => s.id !== compareBase?.id)" 
          :key="snap.id" 
          :label="snap.name" 
          :value="snap.id" 
        />
      </el-select>
      <template #footer>
        <el-button @click="showCompareDialog = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="handleCompare">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
    
    <!-- 导出对话框 -->
    <ExportDialog 
      :show="showExportDialog"
      mode="snapshot"
      :workspace-id="currentWorkspace?.id"
      :snapshot-id="exportingSnapshot?.id"
      @close="showExportDialog = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  listWorkspaces, createWorkspace, updateWorkspace, deleteWorkspace,
  listSnapshots, createSnapshot, deleteSnapshot, getSnapshot, compareSnapshots 
} from '../api/workspace'
import { getVpcs } from '../api/topology'
import ExportDialog from './ExportDialog.vue'

const { t, locale } = useI18n()

const emit = defineEmits(['view-snapshot'])

const workspaces = ref([])
const currentWorkspace = ref(null)
const snapshots = ref([])
const vpcs = ref([])
const loadingSnapshots = ref(false)
const creatingSnapshot = ref(false)

const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const showSnapshotDialog = ref(false)
const showCompareDialog = ref(false)
const showExportDialog = ref(false)
const exportingSnapshot = ref(null)

const newWorkspace = reactive({ name: '', region: 'cn-north-1', description: '' })
const editWorkspace = reactive({ name: '', description: '' })
const newSnapshot = reactive({ vpc_id: '', name: '', description: '' })

const compareBase = ref(null)
const compareTargetId = ref('')
const compareResult = ref(null)

const typeLabelsZh = {
  vpc: 'VPC', subnet: '子网', igw: 'IGW', nat: 'NAT', ec2: 'EC2',
  route_table: '路由表', security_group: '安全组', vpc_endpoint: 'Endpoint',
  vpc_peering: 'Peering', alb: 'ALB', nlb: 'NLB', clb: 'CLB',
  tgw_attachment: 'TGW', nacl: 'NACL'
}

const typeLabelsEn = {
  vpc: 'VPC', subnet: 'Subnet', igw: 'IGW', nat: 'NAT', ec2: 'EC2',
  route_table: 'Route Table', security_group: 'Security Group', vpc_endpoint: 'Endpoint',
  vpc_peering: 'Peering', alb: 'ALB', nlb: 'NLB', clb: 'CLB',
  tgw_attachment: 'TGW', nacl: 'NACL'
}

const typeLabels = computed(() => locale.value === 'zh' ? typeLabelsZh : typeLabelsEn)

async function loadWorkspaces() {
  try {
    workspaces.value = await listWorkspaces()
  } catch (e) {
    ElMessage.error('加载工作空间失败')
  }
}

async function selectWorkspace(ws) {
  currentWorkspace.value = ws
  compareResult.value = null
  loadingSnapshots.value = true
  try {
    snapshots.value = await listSnapshots(ws.id)
    vpcs.value = await getVpcs(ws.region)
  } catch (e) {
    ElMessage.error('加载数据失败')
  } finally {
    loadingSnapshots.value = false
  }
}

async function handleCreateWorkspace() {
  if (!newWorkspace.name) {
    ElMessage.warning('请输入名称')
    return
  }
  try {
    const ws = await createWorkspace(newWorkspace)
    workspaces.value.unshift(ws)
    showCreateDialog.value = false
    newWorkspace.name = ''
    newWorkspace.description = ''
    ElMessage.success('创建成功')
    selectWorkspace(ws)
  } catch (e) {
    ElMessage.error('创建失败')
  }
}

async function handleUpdateWorkspace() {
  try {
    const ws = await updateWorkspace(currentWorkspace.value.id, editWorkspace)
    Object.assign(currentWorkspace.value, ws)
    const idx = workspaces.value.findIndex(w => w.id === ws.id)
    if (idx >= 0) workspaces.value[idx] = ws
    showEditDialog.value = false
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error('保存失败')
  }
}

async function handleDeleteWorkspace() {
  try {
    await ElMessageBox.confirm('确定删除此工作空间及所有快照？', '确认删除')
    await deleteWorkspace(currentWorkspace.value.id)
    workspaces.value = workspaces.value.filter(w => w.id !== currentWorkspace.value.id)
    currentWorkspace.value = null
    snapshots.value = []
    ElMessage.success('删除成功')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

async function handleCreateSnapshot() {
  if (!newSnapshot.vpc_id) {
    ElMessage.warning('请选择 VPC')
    return
  }
  creatingSnapshot.value = true
  try {
    const snap = await createSnapshot(currentWorkspace.value.id, newSnapshot)
    snapshots.value.unshift(snap)
    showSnapshotDialog.value = false
    newSnapshot.vpc_id = ''
    newSnapshot.name = ''
    newSnapshot.description = ''
    ElMessage.success('快照创建成功')
  } catch (e) {
    ElMessage.error('创建快照失败')
  } finally {
    creatingSnapshot.value = false
  }
}

async function handleDeleteSnapshot(snap) {
  try {
    await ElMessageBox.confirm('确定删除此快照？', '确认删除')
    await deleteSnapshot(currentWorkspace.value.id, snap.id)
    snapshots.value = snapshots.value.filter(s => s.id !== snap.id)
    ElMessage.success('删除成功')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

async function viewSnapshot(snap) {
  try {
    const full = await getSnapshot(currentWorkspace.value.id, snap.id)
    emit('view-snapshot', full)
  } catch (e) {
    ElMessage.error('加载快照失败')
  }
}

function selectForCompare(snap) {
  compareBase.value = snap
  compareTargetId.value = ''
  showCompareDialog.value = true
}

function exportSnapshot(snap) {
  exportingSnapshot.value = snap
  showExportDialog.value = true
}

async function handleCompare() {
  if (!compareTargetId.value) {
    ElMessage.warning('请选择对比快照')
    return
  }
  try {
    compareResult.value = await compareSnapshots(
      currentWorkspace.value.id, 
      compareBase.value.id, 
      compareTargetId.value
    )
    showCompareDialog.value = false
  } catch (e) {
    ElMessage.error('对比失败')
  }
}

function formatDate(dateStr) {
  return new Date(dateStr).toLocaleString('zh-CN')
}

watch(showEditDialog, (val) => {
  if (val && currentWorkspace.value) {
    editWorkspace.name = currentWorkspace.value.name
    editWorkspace.description = currentWorkspace.value.description || ''
  }
})

onMounted(loadWorkspaces)
</script>

<style scoped>
.workspace-manager {
  display: flex;
  height: 100%;
  background: #f5f7fa;
}

.workspace-sidebar {
  width: 250px;
  background: white;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  border-bottom: 1px solid #e4e7ed;
}

.sidebar-header h3 {
  margin: 0;
  font-size: 16px;
}

.workspace-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.workspace-item {
  padding: 12px;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 8px;
  transition: all 0.2s;
}

.workspace-item:hover {
  background: #f5f7fa;
}

.workspace-item.active {
  background: #ecf5ff;
  border: 1px solid #409eff;
}

.ws-name {
  font-weight: 600;
  font-size: 14px;
}

.ws-meta {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.empty-tip {
  text-align: center;
  color: #909399;
  padding: 20px;
  font-size: 13px;
}

.workspace-content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}

.workspace-content.empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.header-info h2 {
  margin: 0 0 5px 0;
}

.ws-desc {
  color: #909399;
  font-size: 13px;
}

.snapshots-card, .compare-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.compare-summary {
  margin-bottom: 15px;
}

.compare-summary .el-tag {
  margin-right: 10px;
}

.change-item {
  padding: 8px 12px;
  margin-bottom: 5px;
  border-radius: 4px;
  display: flex;
  align-items: center;
}

.change-item.added { background: #f0f9eb; }
.change-item.removed { background: #fef0f0; }
.change-item.modified { background: #fdf6ec; }

.change-type {
  font-size: 12px;
  color: #666;
  margin-right: 10px;
  min-width: 60px;
}

.change-name {
  font-size: 13px;
}
</style>
