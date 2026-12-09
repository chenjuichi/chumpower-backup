<template>
  <div class="mes-risk-download">
    <h3>MES AI Agent 風險報表下載</h3>

    <label for="risk-file-name">Excel 檔名</label>

    <input
      id="risk-file-name"
      v-model.trim="filename"
      type="text"
      autocomplete="off"
      spellcheck="false"
      placeholder="employee_order_risk_...xlsx"
      class="filename-input"
    />

    <p v-if="filename && !validFilename" class="error">
      Excel 檔名格式不正確。
    </p>

    <button
      type="button"
      :disabled="!validFilename || downloading"
      @click="downloadExcel"
    >
      {{ downloading ? '下載中...' : '下載 Excel' }}
    </button>

    <p v-if="error" class="error" role="alert">
      {{ error }}
    </p>

    <p v-if="success" class="success" role="status">
      {{ success }}
    </p>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { apiOperationB } from '@/mixins/crudB'

const filename = ref('')
const downloading = ref(false)
const error = ref('')
const success = ref('')

const props = defineProps({
  reportFilename: {
    type: String,
    default: ''
  }
})

const validFilename = computed(() =>
  /^employee_order_risk_\d{8}_\d{6}\.xlsx$/.test(
    filename.value
  )
)

watch(
  () => props.reportFilename,
  (value) => {
    if (
      /^employee_order_risk_\d{8}_\d{6}\.xlsx$/.test(value)
    ) {
      filename.value = value
    }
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

    const response = await apiOperationB(
      'post',
      '/downloadRiskExcel'
    )({
      filename: name
    })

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
      error.value = `Excel 下載失敗：${err.message}`
    }
  } finally {
    downloading.value = false
  }
}
</script>

<style scoped>
.mes-risk-download {
  max-width: 650px;
  padding: 18px;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.filename-input {
  display: block;
  width: 100%;
  box-sizing: border-box;
  padding: 8px;
  margin: 8px 0 12px;
}

button {
  padding: 8px 18px;
  cursor: pointer;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.error {
  color: #b00020;
}

.success {
  color: #18794e;
}
</style>