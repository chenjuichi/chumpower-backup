<template>
  <div class="mes-risk-download">
    <h3>MES AI Agent 風險報表下載</h3>
    <p class="notice">請確認 Excel 下載服務已啟動；下載網址由 Vue 環境設定提供。</p>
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
    <p v-if="filename && !validFilename" class="error" role="alert">
      檔名格式不正確，應為 employee_order_risk_ 加上 32 位小寫十六進位字元及 .xlsx。
    </p>
    <button type="button" :disabled="!validFilename" @click="downloadExcel">
      下載 Excel
    </button>
    <p class="hint">此功能不會修改現有登入或其他 MES API。</p>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const downloadBaseUrl = (process.env.VUE_APP_MES_RISK_DOWNLOAD_URL || '').replace(/\/$/, '')
const filename = ref('')
const validFilename = computed(() =>
  /^employee_order_risk_[0-9a-f]{32}\.xlsx$/.test(filename.value)
)

function downloadExcel() {
  if (!validFilename.value) return
  // 使用瀏覽器導航下載，不需要跨來源 fetch/CORS。
  if (!downloadBaseUrl) {
    window.alert('尚未設定 VUE_APP_MES_RISK_DOWNLOAD_URL')
    return
  }
  const url = `${downloadBaseUrl}/api/mes/risk-reports/${filename.value}/download`
  window.location.assign(url)
}
</script>

<style scoped>
.mes-risk-download { max-width: 650px; padding: 18px; border: 1px solid #ddd; border-radius: 8px; }
.notice { color: #925900; }
.filename-input { display: block; width: 100%; box-sizing: border-box; padding: 8px; margin: 8px 0 12px; }
button { padding: 8px 18px; cursor: pointer; }
button:disabled { cursor: not-allowed; opacity: .5; }
.error { color: #b00020; }
.hint { color: #666; font-size: .9em; }
</style>
