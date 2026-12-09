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
          <!-- 原本的 Agent 詢問 -->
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

          <!-- 開始錄音 -->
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

          <!-- 停止錄音 -->
          <v-btn
            color="error"
            :disabled="!isRecording"
            @click="stopRecording"
          >
            停止錄音
          </v-btn>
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
// Agent Answer
// ============================================================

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
// Start Recording
// ============================================================

const startRecording = async () => {
  errorMessage.value = ''

  try {
    // --------------------------------------------------------
    // 取得瀏覽器麥克風
    // --------------------------------------------------------

    mediaStream =
      await navigator.mediaDevices.getUserMedia({
        audio: true
      })

    audioChunks = []

    // --------------------------------------------------------
    // 建立 MediaRecorder
    // --------------------------------------------------------

    mediaRecorder =
      new MediaRecorder(
        mediaStream
      )

    // --------------------------------------------------------
    // 收集錄音資料
    // --------------------------------------------------------

    mediaRecorder.ondataavailable = (
      event
    ) => {
      if (event.data.size > 0) {
        audioChunks.push(
          event.data
        )
      }
    }

    // --------------------------------------------------------
    // 停止錄音後送到 Whisper
    // --------------------------------------------------------

    mediaRecorder.onstop = async () => {
      await sendAudioToStt()
    }

    // --------------------------------------------------------
    // 開始錄音
    // --------------------------------------------------------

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

  // ----------------------------------------------------------
  // 關閉麥克風
  // ----------------------------------------------------------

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
    // --------------------------------------------------------
    // 建立 WebM 音訊
    // --------------------------------------------------------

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

    // --------------------------------------------------------
    // FormData
    // --------------------------------------------------------

    const formData =
      new FormData()

    formData.append(
      'audio',
      audioBlob,
      'voice.webm'
    )

    // --------------------------------------------------------
    // 呼叫 Python Voice API
    // --------------------------------------------------------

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

    // --------------------------------------------------------
    // 解析 Response
    // --------------------------------------------------------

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
    // Whisper 結果填回原本 question
    //
    // 注意：
    // 第一階段先「不自動 askAgent()」
    // 讓使用者確認辨識結果後，
    // 再手動按「詢問」
    // --------------------------------------------------------

    question.value =
      result.text || ''

    console.log(
      '[AgentChat] Recognized text:',
      question.value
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
  // ----------------------------------------------------------
  // Voice cleanup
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