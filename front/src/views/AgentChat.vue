<template>
  <v-container fluid class="agent-page">
    <v-card class="pa-4 agent-main-card">
      <v-card-title>
        銓寶工業 AI 助理
      </v-card-title>

      <v-card-text>
        <!-- ==================================================
             問題輸入
        =================================================== -->
        <v-textarea
          v-model="question"
          label="請輸入問題"
          rows="3"
          auto-grow
          :disabled="loading || isTranscribing"
        />

        <!-- ==================================================
             操作按鍵
        =================================================== -->
        <!--<div class="d-flex align-center ga-2 flex-wrap">-->
        <div class="agent-action-row">
          <v-btn
            color="primary"
            :loading="loading"
            :disabled="
              loading ||
              isRecording ||
              isTranscribing ||
              !question.trim()
            "
            @click="askAgent"
          >
            詢問
          </v-btn>

          <v-btn
            color="success"
            :disabled="
              loading ||
              isRecording ||
              isTranscribing
            "
            @click="startRecording"
          >
            🎤 開始錄音
          </v-btn>

          <v-btn
            color="error"
            :disabled="!isRecording"
            @click="stopRecording"
          >
            停止錄音
          </v-btn>

          <v-btn
            color="info"
            :disabled="!answer"
            @click="speakAnswer(answer)"
          >
            🔊 朗讀回答
          </v-btn>

          <v-btn
            color="warning"
            @click="stopSpeaking"
          >
            ⏹ 停止朗讀
          </v-btn>

          <v-btn
            color="purple"
            :disabled="wakeWordEnabled"
            @click="startWakeWord"
          >
            🎙 啟用 Hello AI
          </v-btn>

          <v-btn
            class="agent-stop-hello-btn"
            color="grey"
            :disabled="!wakeWordEnabled"
            @click="stopWakeWord"
          >
            停止 Hello AI
          </v-btn>
        </div>

        <!-- ==================================================
             Hello AI 狀態
        =================================================== -->
        <v-alert
          v-if="wakeWordEnabled"
          type="info"
          variant="tonal"
          class="mt-3"
        >
          {{ wakeWordStatus }}
        </v-alert>

        <!-- ==================================================
             Voice 狀態
        =================================================== -->
        <div
          v-if="isRecording"
          class="mt-3"
        >
          🎤 錄音中...
        </div>

        <div
          v-if="isTranscribing"
          class="mt-3"
        >
          Whisper 語音辨識中...
        </div>

        <!-- ==================================================
             錯誤訊息
        =================================================== -->
        <v-alert
          v-if="errorMessage"
          type="error"
          class="mt-4"
        >
          {{ errorMessage }}
        </v-alert>

        <!-- ==================================================
             Agent 回答
        =================================================== -->
        <v-card
          v-if="answer"
          class="mt-4 pa-4"
          variant="outlined"
        >
          <div style="white-space: pre-wrap;">
            {{ answer }}
          </div>
        </v-card>

        <!-- Agent 產生 Excel 後，自動顯示下載元件 -->
        <MesRiskExcelDownload
          v-if="riskExcelFilename"
          :report-filename="riskExcelFilename"
          class="mt-4"
        />
      </v-card-text>
    </v-card>


    <!-- ======================================================
         Voice 工單確認 Dialog
    ======================================================= -->
    <v-dialog
      v-model="orderConfirmDialog"
      max-width="560"
      persistent
    >
      <v-card>
        <v-card-title>
          語音工單確認
        </v-card-title>

        <v-card-text>
          <v-alert
            type="warning"
            variant="tonal"
            class="mb-4"
          >
            語音辨識的工單號碼可能有誤，
            請確認要使用的工單。
          </v-alert>

          <div class="mb-3">
            <strong>
              原始語音辨識：
            </strong>

            <div class="mt-1">
              {{ originalVoiceText }}
            </div>
          </div>

          <div class="mb-3">
            <strong>
              辨識工單：
            </strong>

            {{ spokenOrderNum }}
          </div>

          <div>
            <strong>
              建議工單：
            </strong>

            {{ suggestedOrderNum }}
          </div>
        </v-card-text>

        <v-card-actions>
          <v-spacer />

          <v-btn
            variant="text"
            @click="keepOriginalVoiceText"
          >
            保留原辨識
          </v-btn>

          <v-btn
            color="primary"
            @click="useSuggestedOrderNum"
          >
            使用 {{ suggestedOrderNum }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>


    <!-- ======================================================
         多個候選工單 Dialog
    ======================================================= -->
    <v-dialog
      v-model="orderCandidatesDialog"
      max-width="560"
      persistent
    >
      <v-card>
        <v-card-title>
          請選擇工單
        </v-card-title>

        <v-card-text>
          <v-alert
            type="warning"
            variant="tonal"
            class="mb-4"
          >
            找到多個相近工單，
            請選擇正確的工單。
          </v-alert>

          <div class="mb-3">
            <strong>
              語音辨識工單：
            </strong>

            {{ spokenOrderNum }}
          </div>

          <v-radio-group
            v-model="selectedCandidate"
          >
            <v-radio
              v-for="item in orderCandidates"
              :key="item"
              :label="item"
              :value="item"
            />
          </v-radio-group>
        </v-card-text>

        <v-card-actions>
          <v-spacer />

          <v-btn
            variant="text"
            @click="keepOriginalCandidateText"
          >
            保留原辨識
          </v-btn>

          <v-btn
            color="primary"
            :disabled="!selectedCandidate"
            @click="useSelectedCandidate"
          >
            使用選取工單
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>


<script setup>
import { onBeforeUnmount, onMounted, ref} from 'vue'

import MesRiskExcelDownload from '../components/MesRiskExcelDownload.vue'

import { useSocketio} from '../mixins/SocketioService'


// ============================================================
// Agent
// ============================================================

//const question = ref('工單 999900018843 目前狀態如何？')
const question = ref('')

const answer = ref('')
const errorMessage = ref('')
const loading = ref(false)


// ============================================================
// Voice / STT
// ============================================================

const isRecording = ref(false)
const isTranscribing = ref(false)

let mediaRecorder = null
let mediaStream = null
let audioChunks = []


// ============================================================
// Voice Activity Detection
// ============================================================

let audioContext = null
let analyser = null
let microphoneSource = null

let silenceTimer = null
let voiceCheckTimer = null

// 聲音音量門檻
const VOICE_THRESHOLD = 12

// 開始錄音後的保護時間
const VOICE_GRACE_TIME = 1200

// 說完後持續靜音多久自動停止
const SILENCE_DURATION = 1500


// ============================================================
// Voice Order Resolver
// ============================================================

const orderConfirmDialog = ref(false)

const orderCandidatesDialog = ref(false)

const originalVoiceText = ref('')

const spokenOrderNum = ref('')

const suggestedOrderNum = ref('')

const orderCandidates = ref([])

const selectedCandidate = ref('')


// ============================================================
// Wake Word
// ============================================================

const wakeWordEnabled = ref(false)

const wakeWordListening = ref(false)

const wakeActivated = ref(false)

const wakeWordStatus = ref('尚未啟用 Hello AI')

let wakeRecognition = null


// ============================================================
// Excel 檔名狀態
// ============================================================

const riskExcelFilename = ref('')

const RISK_EXCEL_PATTERN = /employee_order_risk_\d{8}_\d{6}\.xlsx/

function extractRiskExcelFilename(answer) {
  if (typeof answer !== 'string') {
    return ''
  }

  const match = answer.match(RISK_EXCEL_PATTERN)

  return match ? match[0] : ''
}


// ============================================================
// Start Wake Word
// ============================================================

const startWakeWord = () => {
  if (wakeWordListening.value) {
    return
  }

  const SpeechRecognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition

  if (!SpeechRecognition) {
    errorMessage.value =
      '目前瀏覽器不支援語音喚醒測試'

    return
  }

  wakeRecognition =
    new SpeechRecognition()

  wakeRecognition.lang =
    'en-US'

  wakeRecognition.continuous =
    true

  wakeRecognition.interimResults =
    true

  wakeRecognition.onstart = () => {
    wakeWordEnabled.value = true

    wakeWordListening.value = true

    wakeWordStatus.value = '等待 Hello AI...'

    console.log('[WAKE] Listening...')
  }

  wakeRecognition.onresult = (
    event
  ) => {
    let transcript = ''

    for (
      let i = event.resultIndex;
      i < event.results.length;
      i++
    ) {
      transcript +=
        event.results[i][0].transcript
    }

    const normalized =
      transcript
        .toLowerCase()
        .replace(/[.,!?]/g, '')
        .trim()

    console.log('[WAKE] Heard:', normalized)

    if (
      normalized.includes(
        'hello ai'
        //'hi'
      )
    ) {
      handleWakeWordDetected()
    }
  }

  wakeRecognition.onerror = (
    event
  ) => {
    console.error('[WAKE] Error:', event.error)

    if (
      event.error !== 'aborted'
    ) {
      errorMessage.value =
        'Hello AI 偵測錯誤：' +
        event.error
    }
  }

  wakeRecognition.onend = () => {
    console.log('[WAKE] Recognition ended')

    wakeWordListening.value =
      false

    // Hello AI 已喚醒，
    // 準備進入問題錄音。
    if (wakeActivated.value) {
      console.log('[WAKE] Wake activated, waiting for question')

      return
    }

    // 一般 SpeechRecognition 自己停止，
    // 才重新啟動等待 Hello AI。
    if (
      wakeWordEnabled.value &&
      !isRecording.value &&
      !isTranscribing.value &&
      !loading.value
    ) {
      setTimeout(() => {
        try {
          wakeRecognition?.start()
        } catch (error) {
          console.warn('[WAKE] Restart failed:', error)
        }
      }, 500)
    }
  }

  try {
    wakeRecognition.start()
  } catch (error) {
    console.error('[WAKE] Start failed:', error)
  }
}


// ============================================================
// Stop Wake Word
// ============================================================

const stopWakeWord = () => {
  wakeWordEnabled.value = false

  wakeWordListening.value = false

  wakeActivated.value = false

  wakeWordStatus.value = 'Hello AI 已停止'

  if (wakeRecognition) {
    try {
      wakeRecognition.stop()
    } catch (error) {
      console.warn('[WAKE] Stop failed:', error)
    }
  }

  console.log('[WAKE] Disabled')
}


// ============================================================
// Wake Word Detected
// ============================================================

const handleWakeWordDetected = () => {
  // SpeechRecognition interim result
  // 有可能重複回傳 Hello AI。
  if (wakeActivated.value) {
    return
  }

  console.log('[WAKE] Hello AI detected')

  wakeActivated.value = true

  wakeWordStatus.value = '🟢 AI 已喚醒'

  // 先停止 Wake Recognition，
  // 避免和 MediaRecorder 搶麥克風。
  if (wakeRecognition) {
    try {
      wakeRecognition.stop()
    } catch (error) {
      console.warn('[WAKE] Stop after wake failed:', error)
    }
  }

  // 等待 Wake Recognition 釋放麥克風。
  setTimeout(async () => {
    if (
      !wakeWordEnabled.value
    ) {
      return
    }

    if (
      isRecording.value ||
      isTranscribing.value ||
      loading.value
    ) {
      return
    }

    wakeWordStatus.value = '🎤 請說問題...'

    console.log('[WAKE] Starting question recording')

    try {
      await startRecording()
    } catch (error) {
      console.error('[WAKE] Failed to start recording:', error)

      wakeWordStatus.value = '錄音啟動失敗'
    }
  }, 500)
}


// ============================================================
// Resume Wake Word
// ============================================================

const resumeWakeWord = () => {
  if (!wakeWordEnabled.value) {
    return
  }

  // 還有工作正在進行時，
  // 不可以重新開啟 Wake Recognition。
  if (
    isRecording.value ||
    isTranscribing.value ||
    loading.value
  ) {
    return
  }

  wakeActivated.value = false

  wakeWordStatus.value = '等待 Hello AI...'

  console.log('[WAKE] Returning to Hello AI waiting')

  setTimeout(() => {
    if (!wakeWordEnabled.value) {
      return
    }

    if (wakeWordListening.value) {
      return
    }

    if (
      isRecording.value ||
      isTranscribing.value ||
      loading.value
    ) {
      return
    }

    try {
      wakeRecognition?.start()
    } catch (error) {
      console.warn('[WAKE] Resume failed:', error)
    }
  }, 500)
}


// ============================================================
// Socket.IO
// ============================================================

const {
  socket,
  setupSocketConnection
} = useSocketio(
  '',
  'AI_TEST',
  'AgentChat'
)


// ============================================================
// TTS Voice
// ============================================================

let selectedChineseVoice = null


// ============================================================
// Load TTS Voices
// ============================================================

const loadTtsVoices = () => {
  if (
    !('speechSynthesis' in window)
  ) {
    return
  }

  const voices =
    window.speechSynthesis
      .getVoices()

  console.log('[TTS] Total voices:', voices.length)

  console.table(
    voices.map(
      (voice, index) => ({
        index,
        name: voice.name,
        lang: voice.lang,
        localService:
          voice.localService,
        default:
          voice.default
      })
    )
  )

  // 優先選 zh-TW
  selectedChineseVoice =
    voices.find(
      voice =>
        voice.lang
          ?.toLowerCase() ===
        'zh-tw'
    )

  // 沒有 zh-TW 才使用其他中文
  if (!selectedChineseVoice) {
    selectedChineseVoice =
      voices.find(
        voice =>
          voice.lang
            ?.toLowerCase()
            .startsWith('zh')
      )
  }

  if (selectedChineseVoice) {
    console.log(
      '[TTS] Selected voice:',
      selectedChineseVoice.name,
      selectedChineseVoice.lang
    )
  } else {
    console.warn(
      '[TTS] No Chinese voice found'
    )
  }
}


// ============================================================
// Speak Text
// ============================================================

const speakText = (
  text,
  rate = 1
) => {
  return new Promise(
    resolve => {
      if (!text?.trim()) {
        resolve()
        return
      }

      const utterance =
        new SpeechSynthesisUtterance(
          text
        )

      if (selectedChineseVoice) {
        utterance.voice =
          selectedChineseVoice
      }

      utterance.lang = 'zh-TW'
      utterance.rate = rate
      utterance.pitch = 1
      utterance.volume = 1

      utterance.onstart = () => {
        console.log(
          '[TTS] Voice:',
          utterance.voice?.name,
          utterance.voice?.lang,
          'rate=',
          rate
        )
      }

      utterance.onend = () => {
        resolve()
      }

      utterance.onerror = (
        event
      ) => {
        console.error(
          '[TTS] Error:',
          event
        )

        resolve()
      }

      window.speechSynthesis.speak(
        utterance
      )
    }
  )
}


// ============================================================
// Speak Order Number
// ============================================================

const speakOrderNumber = async (
  orderNumber
) => {
  const digitMap = {
    '0': '零',
    '1': '一',
    '2': '二',
    '3': '三',
    '4': '四',
    '5': '五',
    '6': '六',
    '7': '七',
    '8': '八',
    '9': '九'
  }

  const chineseDigits =
    orderNumber
      .split('')
      .map(
        digit =>
          digitMap[digit] || digit
      )

  // ----------------------------------------------------------
  // 每 2 碼形成一組
  //
  // 999900018843
  //
  // 九九，九九，零零，零一，八八，四三
  // ----------------------------------------------------------

  const groups = []

  for (
    let i = 0;
    i < chineseDigits.length;
    i += 2
  ) {
    groups.push(
      chineseDigits
        .slice(i, i + 2)
        .join('')
    )
  }

  const speechOrderNumber =
    groups.join('，')

  console.log(
    '[TTS] Order number:',
    orderNumber,
    '=>',
    speechOrderNumber
  )

  // Hanhan 工單專用速度
  await speakText(
    speechOrderNumber,
    0.7
  )
}

// ============================================================
// TTS
// ============================================================

const speakAnswer = async (text) => {
  if (!text) {
    return
  }

  if (
    !('speechSynthesis' in window)
  ) {
    console.warn(
      '[TTS] Browser does not support speechSynthesis'
    )

    return
  }

  window.speechSynthesis.cancel()

  const speechText = text
    .replace(/\*\*/g, '')
    .replace(/#/g, '')
    .replace(/^- /gm, '')
    .trim()

  if (!speechText) {
    return
  }

  console.log(
    '[TTS] Start:',
    speechText
  )

  // 10 位以上數字視為工單編號
  const parts =
    speechText.split(
      /(\d{10,})/
    )

  for (const part of parts) {
    if (!part) {
      continue
    }

    if (
      /^\d{10,}$/.test(part)
    ) {
      await speakOrderNumber(
        part
      )

      continue
    }

    await speakText(
      part,
      1
    )
  }

  console.log(
    '[TTS] End'
  )

  // ----------------------------------------------------------
  // Hello AI 模式：
  // Agent 回答朗讀完成後，
  // 自動回到等待喚醒。
  // ----------------------------------------------------------

  if (
    wakeWordEnabled.value &&
    wakeActivated.value
  ) {
    resumeWakeWord()
  }
}


// ============================================================
// Stop TTS
// ============================================================

const stopSpeaking = () => {
  if (
    !('speechSynthesis' in window)
  ) {
    return
  }

  window.speechSynthesis.cancel()

  console.log(
    '[TTS] Stopped'
  )
}


// ============================================================
// Agent Answer
// ============================================================

const handleAgentAnswer = (payload) => {
  console.log('[AgentChat] agent-answer', payload)

  loading.value = false

  answer.value = payload?.answer || ''

  errorMessage.value = ''

  // 從 Agent 回覆取得 Excel 檔名
  riskExcelFilename.value =
    extractRiskExcelFilename(answer.value)

  console.log(
    '[AgentChat] riskExcelFilename',
    riskExcelFilename.value
  )

  // 保留原本 TTS 行為
  speakAnswer(answer.value)
}


// ============================================================
// Agent Error
// ============================================================

const handleAgentError = (payload) => {
  console.error('[AgentChat] agent-error', payload)

  loading.value = false
  answer.value = ''

  errorMessage.value =
    payload?.error ||
    'AI Agent 發生錯誤'

  riskExcelFilename.value = ''

  if (
    wakeWordEnabled.value &&
    wakeActivated.value
  ) {
    resumeWakeWord()
  }
}


// ============================================================
// Ask Agent
// ============================================================

const askAgent = () => {
  const text = question.value.trim()

  if (!text) {
    return
  }

  if (
    !socket.value ||
    !socket.value.connected
  ) {
    errorMessage.value =
      'Socket Server 尚未連線'

    return
  }

  loading.value = true
  answer.value = ''
  errorMessage.value = ''

  // 清除上一筆 Excel，避免下載舊報表
  riskExcelFilename.value = ''

  console.log('[AgentChat] agent-question', text)

  socket.value.emit(
    'agent-question',
    {
      question: text
    }
  )
}


// ============================================================
// Replace Order Number
// ============================================================

const replaceOrderNum = (
  text,
  oldOrderNum,
  newOrderNum
) => {
  if (
    !text ||
    !oldOrderNum ||
    !newOrderNum
  ) {
    return text
  }

  return text.replace(
    oldOrderNum,
    newOrderNum
  )
}


// ============================================================
// Handle Order Match
// ============================================================

const handleOrderMatch = (
  text,
  orderMatch
) => {
  originalVoiceText.value =
    text || ''

  if (!orderMatch) {
    question.value =
      text || ''

    return
  }

  const matchType =
    orderMatch.match_type

  spokenOrderNum.value =
    orderMatch.spoken_order_num || ''

  // ----------------------------------------------------------
  // exact
  // ----------------------------------------------------------

  if (matchType === 'exact') {
    question.value =
      text || ''

    console.log(
      '[AgentChat] Order exact:',
      orderMatch.order_num
    )

    return
  }

  // ----------------------------------------------------------
  // suggestion
  // ----------------------------------------------------------

  if (
    matchType === 'suggestion' &&
    orderMatch.order_num
  ) {
    suggestedOrderNum.value =
      orderMatch.order_num

    question.value =
      text || ''

    orderConfirmDialog.value =
      true

    console.log(
      '[AgentChat] Order suggestion:',
      orderMatch
    )

    return
  }

  // ----------------------------------------------------------
  // ambiguous
  // ----------------------------------------------------------

  if (
    matchType === 'ambiguous' &&
    Array.isArray(
      orderMatch.candidates
    ) &&
    orderMatch.candidates.length > 0
  ) {
    orderCandidates.value =
      orderMatch.candidates

    selectedCandidate.value = ''

    question.value =
      text || ''

    orderCandidatesDialog.value =
      true

    console.log(
      '[AgentChat] Order ambiguous:',
      orderMatch
    )

    return
  }

  // ----------------------------------------------------------
  // not_found / no_order_num
  // ----------------------------------------------------------

  question.value =
    text || ''

  console.log(
    '[AgentChat] Order match:',
    matchType
  )
}


// ============================================================
// Use Suggested Order Number
// ============================================================

const useSuggestedOrderNum = () => {
  question.value =
    replaceOrderNum(
      originalVoiceText.value,
      spokenOrderNum.value,
      suggestedOrderNum.value
    )

  console.log(
    '[AgentChat] Corrected question:',
    question.value
  )

  orderConfirmDialog.value =
    false

  if (wakeActivated.value) {
    console.log(
      '[WAKE] Suggested order confirmed, asking Agent'
    )

    wakeWordStatus.value =
      '🤖 AI 查詢中...'

    askAgent()
  }
}


// ============================================================
// Keep Original Voice Text
// ============================================================

const keepOriginalVoiceText = () => {
  question.value =
    originalVoiceText.value

  orderConfirmDialog.value =
    false
}


// ============================================================
// Use Selected Candidate
// ============================================================

const useSelectedCandidate = () => {
  if (!selectedCandidate.value) {
    return
  }

  question.value =
    replaceOrderNum(
      originalVoiceText.value,
      spokenOrderNum.value,
      selectedCandidate.value
    )

  console.log(
    '[AgentChat] Selected candidate:',
    selectedCandidate.value
  )

  orderCandidatesDialog.value =
    false

  if (wakeActivated.value) {
    console.log(
      '[WAKE] Candidate confirmed, asking Agent'
    )

    wakeWordStatus.value =
      '🤖 AI 查詢中...'

    askAgent()
  }
}


// ============================================================
// Keep Original Candidate Text
// ============================================================

const keepOriginalCandidateText = () => {
  question.value =
    originalVoiceText.value

  orderCandidatesDialog.value =
    false
}


// ============================================================
// Stop Voice Detection
// ============================================================

const stopVoiceDetection = () => {
  if (voiceCheckTimer) {
    clearTimeout(
      voiceCheckTimer
    )

    voiceCheckTimer = null
  }

  if (silenceTimer) {
    clearTimeout(
      silenceTimer
    )

    silenceTimer = null
  }

  if (microphoneSource) {
    try {
      microphoneSource.disconnect()
    } catch (error) {
      console.warn(
        '[VAD] Disconnect failed:',
        error
      )
    }

    microphoneSource = null
  }

  analyser = null

  if (audioContext) {
    audioContext
      .close()
      .catch(
        () => {}
      )

    audioContext = null
  }

  console.log(
    '[VAD] Stopped'
  )
}


// ============================================================
// Start Voice Detection
// ============================================================

const startVoiceDetection = (
  stream
) => {
  stopVoiceDetection()

  const AudioContext =
    window.AudioContext ||
    window.webkitAudioContext

  if (!AudioContext) {
    console.warn(
      '[VAD] AudioContext not supported'
    )

    return
  }

  audioContext =
    new AudioContext()

  analyser =
    audioContext.createAnalyser()

  analyser.fftSize = 512

  microphoneSource =
    audioContext.createMediaStreamSource(
      stream
    )

  microphoneSource.connect(
    analyser
  )

  const dataArray =
    new Uint8Array(
      analyser.fftSize
    )

  const startTime =
    Date.now()

  let hasDetectedVoice = false

  const checkVoice = () => {
    if (
      !isRecording.value ||
      !analyser
    ) {
      return
    }

    analyser.getByteTimeDomainData(
      dataArray
    )

    let sum = 0

    for (
      let i = 0;
      i < dataArray.length;
      i++
    ) {
      const value =
        dataArray[i] - 128

      sum +=
        value * value
    }

    const rms =
      Math.sqrt(
        sum /
        dataArray.length
      )

    // --------------------------------------------------------
    // 偵測到聲音
    // --------------------------------------------------------

    if (
      rms >= VOICE_THRESHOLD
    ) {
      if (!hasDetectedVoice) {
        console.log(
          '[VAD] Voice detected'
        )
      }

      hasDetectedVoice = true

      if (silenceTimer) {
        clearTimeout(
          silenceTimer
        )

        silenceTimer = null
      }
    }

    // --------------------------------------------------------
    // 已經講過話，現在進入靜音
    // --------------------------------------------------------

    else if (
      hasDetectedVoice &&
      !silenceTimer
    ) {
      silenceTimer =
        setTimeout(() => {
          silenceTimer = null

          if (
            isRecording.value
          ) {
            console.log(
              '[VAD] Silence detected, stopping recording'
            )

            wakeWordStatus.value =
              '語音輸入完成，辨識中...'

            stopRecording()
          }
        }, SILENCE_DURATION)
    }

    // --------------------------------------------------------
    // 錄音剛開始的保護時間
    // --------------------------------------------------------

    if (
      Date.now() -
        startTime <
      VOICE_GRACE_TIME
    ) {
      if (silenceTimer) {
        clearTimeout(
          silenceTimer
        )

        silenceTimer = null
      }
    }

    voiceCheckTimer =
      window.setTimeout(
        checkVoice,
        100
      )
  }

  console.log(
    '[VAD] Started'
  )

  checkVoice()
}


// ============================================================
// Start Recording
// ============================================================

const startRecording = async () => {
  errorMessage.value = ''

  try {
    mediaStream =
      await navigator.mediaDevices.getUserMedia({
        audio: true
      })

    audioChunks = []

    mediaRecorder =
      new MediaRecorder(
        mediaStream
      )

    mediaRecorder.ondataavailable = (
      event
    ) => {
      if (
        event.data.size > 0
      ) {
        audioChunks.push(
          event.data
        )
      }
    }

    mediaRecorder.onstop =
      async () => {
        await sendAudioToStt()
      }

    mediaRecorder.start()

    isRecording.value = true

    console.log(
      '[AgentChat] Recording started'
    )

    // Hello AI 自動喚醒流程
    // 才啟用 VAD。
    if (wakeActivated.value) {
      startVoiceDetection(
        mediaStream
      )
    }

  } catch (error) {
    console.error(
      '[AgentChat] Microphone error:',
      error
    )

    isRecording.value = false

    errorMessage.value =
      '無法使用麥克風：' +
      error.message
  }
}


// ============================================================
// Stop Recording
// ============================================================

const stopRecording = () => {
  if (!mediaRecorder) {
    return
  }

  if (
    mediaRecorder.state ===
    'inactive'
  ) {
    return
  }

  console.log(
    '[AgentChat] Recording stopped'
  )

  // 先停止 VAD，
  // 防止重複觸發 stopRecording。
  stopVoiceDetection()

  mediaRecorder.stop()

  isRecording.value = false

  if (mediaStream) {
    mediaStream
      .getTracks()
      .forEach(
        track => track.stop()
      )

    mediaStream = null
  }
}


// ============================================================
// Send Audio To Whisper STT
// ============================================================

const sendAudioToStt = async () => {
  isTranscribing.value = true
  errorMessage.value = ''

  try {
    const audioBlob =
      new Blob(
        audioChunks,
        {
          type: 'audio/webm'
        }
      )

    console.log(
      '[AgentChat] Audio size:',
      audioBlob.size
    )

    if (audioBlob.size === 0) {
      throw new Error(
        '錄音資料為空'
      )
    }

    const formData =
      new FormData()

    formData.append(
      'audio',
      audioBlob,
      'voice.webm'
    )

    console.log(
      '[AgentChat] Sending audio to STT...'
    )

    const response =
      await fetch(
        'http://127.0.0.1:5000/api/stt',
        {
          method: 'POST',
          body: formData
        }
      )

    const result =
      await response.json()

    console.log(
      '[AgentChat] STT result:',
      result
    )

    if (!response.ok) {
      throw new Error(
        result.message ||
        'STT API 發生錯誤'
      )
    }

    if (!result.success) {
      throw new Error(
        result.message ||
        '語音辨識失敗'
      )
    }

    // --------------------------------------------------------
    // Whisper + Voice Order Resolver
    // --------------------------------------------------------

    handleOrderMatch(
      result.text || '',
      result.order_match
    )

    console.log(
      '[AgentChat] Recognized text:',
      result.text
    )

    const matchType =
      result.order_match?.match_type

    // --------------------------------------------------------
    // Hello AI 模式 + exact
    //
    // 工單已經由 DB 確認完全存在，
    // 不需要人工確認，直接詢問 Agent。
    // --------------------------------------------------------

    if (
      wakeActivated.value &&
      matchType === 'exact'
    ) {
      console.log(
        '[WAKE] Exact order matched, asking Agent automatically'
      )

      wakeWordStatus.value =
        '🤖 AI 查詢中...'

      // question.value 已經在
      // handleOrderMatch() 裡更新完成。
      askAgent()
    }
    //

  } catch (error) {
    console.error(
      '[AgentChat] STT error:',
      error
    )

    errorMessage.value =
      '語音辨識失敗：' +
      error.message

  } finally {
    isTranscribing.value = false

    audioChunks = []

    // STT 已經真正結束，
    // 此時才能重新等待 Hello AI。
    if (
      wakeWordEnabled.value &&
      wakeActivated.value &&
      !loading.value &&
      !orderConfirmDialog.value &&
      !orderCandidatesDialog.value
    ) {
      resumeWakeWord()
    }
  }
}


// ============================================================
// Mounted
// ============================================================

onMounted(async () => {
  // ==========================================================
  // TTS Voices
  // ==========================================================

  loadTtsVoices()

  if ('speechSynthesis' in window) {
    window.speechSynthesis.onvoiceschanged = () => {
      console.log('[TTS] voiceschanged')
      loadTtsVoices()
    }
  }

  // ==========================================================
  // Socket
  // ==========================================================

  try {
    const currentSocket = await setupSocketConnection()

    currentSocket.on(
      'agent-answer',
      handleAgentAnswer
    )

    currentSocket.on(
      'agent-error',
      handleAgentError
    )

    console.log(
      '[AgentChat] Socket ready:',
      currentSocket.id
    )

  } catch (error) {
    console.error(
      '[AgentChat] Socket connect failed:',
      error
    )

    errorMessage.value =
      '無法連線 Socket Server'
  }
})


// ============================================================
// Before Unmount
// ============================================================

onBeforeUnmount(() => {
  // ----------------------------------------------------------
  // 停止 Wake Word
  // ----------------------------------------------------------

  wakeWordEnabled.value = false
  wakeActivated.value = false

  if (wakeRecognition) {
    try {
      wakeRecognition.stop()
    } catch (error) {
      console.warn(
        '[WAKE] Cleanup failed:',
        error
      )
    }

    wakeRecognition = null
  }


  // ----------------------------------------------------------
  // 停止 TTS
  // ----------------------------------------------------------

  if (
    'speechSynthesis' in window
  ) {
    window.speechSynthesis.cancel()
    window.speechSynthesis.onvoiceschanged = null
  }


  // ----------------------------------------------------------
  // 停止 VAD
  // ----------------------------------------------------------

  stopVoiceDetection()


  // ----------------------------------------------------------
  // 停止錄音
  // ----------------------------------------------------------

  if (
    mediaRecorder &&
    mediaRecorder.state !==
      'inactive'
  ) {
    mediaRecorder.stop()
  }

  if (mediaStream) {
    mediaStream
      .getTracks()
      .forEach(
        track => track.stop()
      )

    mediaStream = null
  }


  // ----------------------------------------------------------
  // Socket cleanup
  // ----------------------------------------------------------

  if (!socket.value) {
    return
  }

  socket.value.off(
    'agent-answer',
    handleAgentAnswer
  )

  socket.value.off(
    'agent-error',
    handleAgentError
  )

  socket.value.disconnect()
})

</script>

<style lang="scss" scoped>
.agent-page {
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: 16px 24px;
}

.agent-main-card {
  width: 100%;
  min-width: 0;
}

.agent-action-row {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 10px;

  width: 100%;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;

  padding: 4px 0 10px;
}

.agent-action-row > * {
  flex: 0 0 auto;
}

.agent-stop-hello-btn {
  min-width: 180px;
}
</style>