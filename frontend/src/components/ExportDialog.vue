<template>
  <el-dialog v-model="visible" :title="t('export.title')" width="500" @close="$emit('close')">
    <el-form label-width="100px">
      <el-form-item :label="t('export.destination')">
        <el-radio-group v-model="exportType">
          <el-radio value="download">{{ t('export.local') }}</el-radio>
          <el-radio value="s3">{{ t('export.s3') }}</el-radio>
        </el-radio-group>
      </el-form-item>
      
      <template v-if="exportType === 's3'">
        <el-form-item :label="t('export.selectBucket')" required>
          <el-select v-model="s3Bucket" :placeholder="t('export.selectBucket')" style="width: 100%" :loading="loadingBuckets">
            <el-option v-for="bucket in buckets" :key="bucket.name" :label="bucket.name" :value="bucket.name" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('export.fileName')">
          <el-input v-model="s3Prefix" placeholder="vpc-topology" />
        </el-form-item>
      </template>
    </el-form>
    
    <div v-if="exportResult" class="export-result">
      <el-alert type="success" :closable="false">
        <template #title>{{ t('export.exportSuccess') }}</template>
        <p>Bucket: {{ exportResult.bucket }}</p>
        <p>Key: {{ exportResult.key }}</p>
      </el-alert>
    </div>
    
    <template #footer>
      <el-button @click="$emit('close')">{{ t('common.cancel') }}</el-button>
      <el-button type="primary" :loading="exporting" @click="handleExport">
        {{ exportType === 'download' ? t('common.download') : t('common.export') }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { 
  listBuckets,
  getLiveDownloadUrl, exportLiveToS3,
  getSnapshotDownloadUrl, exportSnapshotToS3 
} from '../api/export'

const { t } = useI18n()

const props = defineProps({
  show: Boolean,
  mode: String, // 'live' 或 'snapshot'
  vpcId: String,
  region: String,
  workspaceId: String,
  snapshotId: String
})

const emit = defineEmits(['close'])

const visible = ref(false)
const exportType = ref('download')
const buckets = ref([])
const s3Bucket = ref('')
const s3Prefix = ref('vpc-topology')
const exporting = ref(false)
const loadingBuckets = ref(false)
const exportResult = ref(null)

watch(() => props.show, async (val) => {
  visible.value = val
  if (val) {
    exportResult.value = null
    loadingBuckets.value = true
    try {
      buckets.value = await listBuckets(props.region || 'us-east-1')
      s3Bucket.value = ''
    } catch (e) {
      console.error('Load buckets failed', e)
      buckets.value = []
    } finally {
      loadingBuckets.value = false
    }
  }
})

async function handleExport() {
  if (exportType.value === 'download') {
    let url
    if (props.mode === 'live') {
      url = getLiveDownloadUrl(props.vpcId, props.region)
    } else {
      url = getSnapshotDownloadUrl(props.workspaceId, props.snapshotId)
    }
    window.open(url, '_blank')
    emit('close')
  } else {
    if (!s3Bucket.value) {
      ElMessage.warning(t('export.selectBucket'))
      return
    }
    
    exporting.value = true
    try {
      let result
      if (props.mode === 'live') {
        result = await exportLiveToS3(props.vpcId, props.region, s3Bucket.value, s3Prefix.value)
      } else {
        result = await exportSnapshotToS3(props.workspaceId, props.snapshotId, s3Bucket.value, s3Prefix.value)
      }
      exportResult.value = result
      ElMessage.success(t('export.exportSuccess'))
    } catch (e) {
      ElMessage.error(t('export.exportFailed') + ': ' + (e.response?.data?.detail || e.message))
    } finally {
      exporting.value = false
    }
  }
}
</script>

<style scoped>
.export-result {
  margin-top: 20px;
}
.export-result p {
  margin: 5px 0;
  font-size: 13px;
}
</style>
