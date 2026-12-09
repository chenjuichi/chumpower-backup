<template>
  <v-container>
    <v-card class="pa-4">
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
        <div class="d-flex align-center ga-2 flex-wrap">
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
            color="grey"
            :disabled="!wakeWordEnabled"
            @click="stopWakeWord"
          >
            停止 Hello AI
          </v-btn>

          <v-alert
            v-if="wakeWordEnabled"
            type="info"
            variant="tonal"
            class="mt-3"
          >
            {{ wakeWordStatus }}
          </v-alert>
        </div>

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
import {
  onBeforeUnmount,
  onMounted,
  ref
} from 'vue'

import {
  useSocketio
} from '@/mixins/SocketioService'


// ============================================================
// Agent
// ============================================================

const question = ref(
  '工單 999900018843 目前狀態如何？'
)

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
// Voice Order Resolver
// ============================================================

const orderConfirmDialog = ref(false)

const orderCandidatesDialog = ref(false)

const originalVoiceText = ref('')

const spokenOrderNum = ref('')

const suggestedOrderNum = ref('')

const orderCandidates = ref([])

const selectedCandidate = ref('')

//
// ============================================================
// Wake Word
// ============================================================

const wakeWordEnabled = ref(false)

const wakeWordListening = ref(false)

const wakeActivated = ref(false)

const wakeWordStatus = ref(
  '尚未啟用 Hello AI'
)

let wakeRecognition = null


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

    wakeWordStatus.value =
      '等待 Hello AI...'

    console.log(
      '[WAKE] Listening...'
    )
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

    console.log(
      '[WAKE] Heard:',
      normalized
    )

    if (
      normalized.includes(
        'hello ai'
      )
    ) {
      handleWakeWordDetected()
    }
  }

  wakeRecognition.onerror = (
    event
  ) => {
    console.error(
      '[WAKE] Error:',
      event.error
    )

    // aborted 是我們自己 stop 時可能產生，
    // 不當成真正錯誤。
    if (
      event.error !== 'aborted'
    ) {
      errorMessage.value =
        'Hello AI 偵測錯誤：' +
        event.error
    }
  }

  /*
  wakeRecognition.onend = () => {
    console.log(
      '[WAKE] Recognition ended'
    )

    wakeWordListening.value =
      false

    // 使用者仍然開啟 Wake Word，
    // 而且目前沒有錄音 / STT / Agent / TTS，
    // 才重新開始。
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
          console.warn(
            '[WAKE] Restart failed:',
            error
          )
        }
      }, 500)
    }
  }
  */
  wakeRecognition.onend = () => {
    console.log(
      '[WAKE] Recognition ended'
    )

    wakeWordListening.value =
      false

    // ----------------------------------------------------------
    // 已經聽到 Hello AI
    //
    // 現在準備進入問題錄音，
    // 絕對不能重新啟動 Wake Recognition。
    // ----------------------------------------------------------

    if (wakeActivated.value) {
      console.log(
        '[WAKE] Wake activated, waiting for question'
      )

      return
    }

    // ----------------------------------------------------------
    // 一般 Recognition 自己結束，
    // 才重新等待 Hello AI。
    // ----------------------------------------------------------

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
          console.warn(
            '[WAKE] Restart failed:',
            error
          )
        }
      }, 500)
    }
  }

  try {
    wakeRecognition.start()
  } catch (error) {
    console.error(
      '[WAKE] Start failed:',
      error
    )
  }
}


// ============================================================
// Stop Wake Word
// ============================================================

const stopWakeWord = () => {
  wakeWordEnabled.value = false

  wakeWordListening.value = false

  wakeActivated.value = false

  wakeWordStatus.value =
    'Hello AI 已停止'

  if (wakeRecognition) {
    try {
      wakeRecognition.stop()
    } catch (error) {
      console.warn(
        '[WAKE] Stop failed:',
        error
      )
    }
  }

  console.log(
    '[WAKE] Disabled'
  )
}


// ============================================================
// Wake Word Detected
// ============================================================

const handleWakeWordDetected = () => {
  console.log(
    '[WAKE] Hello AI detected'
  )

  wakeActivated.value = true

  wakeWordStatus.value =
    '🟢 AI 已喚醒'

  // ----------------------------------------------------------
  // 先停止 Wake Recognition
  // ----------------------------------------------------------

  if (wakeRecognition) {
    try {
      wakeRecognition.stop()
    } catch (error) {
      console.warn(
        '[WAKE] Stop after wake failed:',
        error
      )
    }
  }

  // ----------------------------------------------------------
  // 稍微等待 Wake Recognition 釋放麥克風，
  // 再啟動原本的 MediaRecorder。
  // ----------------------------------------------------------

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

    wakeWordStatus.value =
      '🎤 請說問題...'

    console.log(
      '[WAKE] Starting question recording'
    )

    try {
      await startRecording()
    } catch (error) {
      console.error(
        '[WAKE] Failed to start recording:',
        error
      )

      wakeWordStatus.value =
        '錄音啟動失敗'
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
// TTS
// ============================================================

const speakAnswer = (text) => {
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

  // 如果上一段還在朗讀，
  // 先停止。
  window.speechSynthesis.cancel()

  // 移除常見 Markdown，
  // 避免 TTS 朗讀多餘符號。
  const speechText = text
    .replace(/\*\*/g, '')
    .replace(/#/g, '')
    .replace(/^- /gm, '')
    .trim()

  if (!speechText) {
    return
  }

  const utterance =
    new SpeechSynthesisUtterance(
      speechText
    )

  // 台灣繁體中文
  utterance.lang = 'zh-TW'

  // 語速
  utterance.rate = 1

  // 音調
  utterance.pitch = 1

  // 音量
  utterance.volume = 1

  utterance.onstart = () => {
    console.log(
      '[TTS] Start:',
      speechText
    )
  }

  utterance.onend = () => {
    console.log(
      '[TTS] End'
    )
  }

  utterance.onerror = (event) => {
    console.error(
      '[TTS] Error:',
      event
    )
  }

  window.speechSynthesis.speak(
    utterance
  )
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
/*
const handleAgentAnswer = (payload) => {
  console.log(
    '[AgentChat] agent-answer',
    payload
  )

  loading.value = false

  answer.value =
    payload?.answer || ''

  errorMessage.value = ''
}
*/
const handleAgentAnswer = (payload) => {
  console.log(
    '[AgentChat] agent-answer',
    payload
  )

  loading.value = false

  answer.value =
    payload?.answer || ''

  errorMessage.value = ''

  // Agent 回答完成後，
  // 使用瀏覽器本機 TTS 朗讀。
  speakAnswer(
    answer.value
  )
}


// ============================================================
// Agent Error
// ============================================================

const handleAgentError = (payload) => {
  console.error(
    '[AgentChat] agent-error',
    payload
  )

  loading.value = false
  answer.value = ''

  errorMessage.value =
    payload?.error ||
    'AI Agent 發生錯誤'
}


// ============================================================
// Ask Agent
// ============================================================

const askAgent = () => {
  const text =
    question.value.trim()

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

  console.log(
    '[AgentChat] agent-question',
    text
  )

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

  // ----------------------------------------------------------
  // 後端沒有 order_match
  // 保留原 Whisper 結果
  // ----------------------------------------------------------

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
  //
  // 工單完全存在 DB。
  // 不需要確認。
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
  //
  // Whisper 工單可能有誤，
  // Resolver 找到單一高可信候選。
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
  //
  // 找到多個相近候選。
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
  //
  // 第一版：
  // 保留 Whisper 原始辨識文字。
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
      if (event.data.size > 0) {
        audioChunks.push(
          event.data
        )
      }
    }

    mediaRecorder.onstop = async () => {
      await sendAudioToStt()
    }

    mediaRecorder.start()

    isRecording.value = true

    console.log(
      '[AgentChat] Recording started'
    )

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
    //
    // exact:
    //     直接填入 question
    //
    // suggestion:
    //     顯示確認 Dialog
    //
    // ambiguous:
    //     顯示候選 Dialog
    //
    // not_found / no_order_num:
    //     保留原 Whisper 文字
    //
    // 注意：
    // 目前仍然不自動 askAgent()
    // --------------------------------------------------------

    handleOrderMatch(
      result.text || '',
      result.order_match
    )

    console.log(
      '[AgentChat] Recognized text:',
      result.text
    )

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
  }
}


// ============================================================
// Mounted
// ============================================================

onMounted(async () => {
  try {
    const currentSocket =
      await setupSocketConnection()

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
  // 停止 Wake Word
  wakeWordEnabled.value = false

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
  }

  // ----------------------------------------------------------
  // 停止錄音
  // ----------------------------------------------------------

  if (
    mediaRecorder &&
    mediaRecorder.state !== 'inactive'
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