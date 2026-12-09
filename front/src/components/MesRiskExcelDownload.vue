<template>
  <div class="mes-risk-download">
    <div class="download-row">
      <div class="report-info">
        <span class="report-icon" aria-hidden="true">📊</span>
        <div class="report-text">
          <div class="report-title">工單風險 Excel 報表</div>
          <div class="report-filename" :title="filename">{{ filename || '尚未取得報表檔名' }}</div>
        </div>
      </div>

      <button
        type="button"
        class="download-button"
        :disabled="!validFilename || downloading"
        @click="downloadExcel"
      >
        {{ downloading ? '下載中...' : '下載 Excel' }}
      </button>
    </div>

    <p v-if="filename && !validFilename" class="error" role="alert">
      Excel 檔名格式不正確。
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="success" class="success" role="status">{{ success }}</p>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { apiOperationB } from '@/mixins/crudB'

const props = defineProps({
  reportFilename: {
    type: String,
    default: ''
  }
})

const filename = ref('')
const downloading = ref(false)
const error = ref('')
const success = ref('')

const validFilename = computed(() =>
  /^employee_order_risk_\d{8}_\d{6}\.xlsx$/.test(filename.value)
)

watch(
  () => props.reportFilename,
  (value) => {
    filename.value = typeof value === 'string' ? value : ''
    error.value = ''
    success.value = ''
  },
  { immediate: true }
)

const downloadExcel = async () => {
  if (!validFilename.value || downloading.value) return

  downloading.value = true
  error.value = ''
  success.value = ''

  try {
    const name = filename.value
    const response = await apiOperationB('post', '/downloadRiskExcel')({ filename: name })

    if (!(response?.data instanceof Blob)) {
      throw new Error('伺服器未回傳 Excel Blob')
    }

    // 避免將 Flask 的錯誤頁面當成 Excel 下載
    const contentType = response.headers?.['content-type'] || ''
    if (!contentType.includes(
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )) {
      throw new Error('伺服器回傳的不是 Excel 檔案')
    }

    const url = window.URL.createObjectURL(response.data)
    try {
      const link = document.createElement('a')
      link.href = url
      link.download = name
      link.style.display = 'none'
      document.body.appendChild(link)
      link.click()
      link.remove()
      success.value = '已送出 Excel 下載要求'
    } finally {
      setTimeout(() => {
        window.URL.revokeObjectURL(url)
      }, 1000)
    }
  } catch (err) {
    const status = err?.response?.status
    if (status === 404) {
      error.value = 'Excel 檔案不存在或檔名不正確'
    } else if (status === 403) {
      error.value = '伺服器拒絕下載'
    } else {
      error.value = `Excel 下載失敗：${err?.message || '未知錯誤'}`
    }
  } finally {
    downloading.value = false
  }
}
</script>

<style scoped>
.mes-risk-download {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  padding: 14px 18px;
  border: 1px solid #dedede;
  border-radius: 10px;
}

.download-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
}

.report-info {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  flex: 1 1 280px;
}

.report-icon { font-size: 28px; line-height: 1; }
.report-text { min-width: 0; }
.report-title { font-size: 16px; font-weight: 600; }
.report-filename {
  margin-top: 4px;
  color: #666;
  font-size: 13px;
  overflow-wrap: anywhere;
}

.download-button {
  flex: 0 0 auto;
  padding: 9px 18px;
  border: 0;
  border-radius: 6px;
  background: #248447;
  color: white;
  font-size: 14px;
  cursor: pointer;
}
.download-button:disabled { cursor: not-allowed; opacity: 0.5; }
.error { color: #b00020; margin: 10px 0 0; }
.success { color: #18794e; margin: 10px 0 0; }
</style>
