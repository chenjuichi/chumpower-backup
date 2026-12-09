<template>
  <div :class="['page_contain', { 'no-footer': !showFooter }]" :style="containerStyle" :key="componentKey">
    <!-- Snackbar -->
    <v-snackbar v-model="snackbar" location="top right" timeout="2000" :color="snackbar_color">
      {{ snackbar_info }}
      <template v-slot:actions>
        <v-btn color="#adadad" @click="snackbar = false">
          <v-icon dark>mdi-close-circle</v-icon>
        </v-btn>
      </template>
    </v-snackbar>

    <ConfirmDialog ref="confirmRef" />

    <div ref="tableWrapRef" class="table-area">
      <!-- data table -->
      <v-data-table
        :headers="headers"
        :items="materials_and_assembles_by_user"

        :search="search"
        :custom-filter="customFilter"

        fixed-header
        density="comfortable"
        style="font-family: '微軟正黑體', sans-serif; margin-top:10px;"
        :items-per-page-options="footerOptions"
        item-key="name"
        items-per-page="5"

        item-value="index"
        show-select
        :value="selectedItems"

        :sort-by.sync="sortBy"
        :sort-desc.sync="sortDesc"

        class="elevation-10 custom-table"
      >
        <!-- 客製化 '選擇框' 欄位表頭 -->
        <template v-slot:header.data-table-select>
          <span class="custom-header">送料</span>
        </template>

        <!-- 自定義每行的選擇框 -->
        <!--
        <template v-slot:item.data-table-select="{ internalItem }">
          <v-checkbox-btn
            :model-value="isSelected(internalItem)"
            :disabled="(!internalItem.raw.isAssembleStationShow || (internalItem.raw.receive_qty == 0 && internalItem.raw.abnormal_qty == 0)) && warehouse_in_all_pass=='待完工'"
            color="primary"
            @update:model-value="toggleSelect(internalItem)"
            :class="{ 'blue-text': internalItem.raw.isAssembleStationShow}"
          />
        </template>
        -->
        <template v-slot:item.data-table-select="{ internalItem }">
          <v-checkbox-btn
            :model-value="isSelected(internalItem)"
            :disabled="!internalItem.raw.end_report_done"
            color="primary"
            @update:model-value="toggleSelect(internalItem)"
            :class="{ 'blue-text': internalItem.raw.isAssembleStationShow}"
          />
        </template>

        <!-- 客製化 top 區域 -->
        <template v-slot:top>
          <v-card>
            <v-card-title
              class="d-flex align-center pe-2 process-end-top-title"
              style="font-weight:700;"
            >
              <div style="display: flex; flex-direction: column;">
                <div>加工區完成生產報工</div>
              </div>

              <v-divider class="mx-2" inset vertical></v-divider>

              <!--客製化 員工選單-->
              <div
                class="employee-select"
                style="position: relative; left: 45px; width: 160px;"
              >
                <v-text-field
                  v-model="selectedEmployee"
                  @keyup.enter="handleEmployeeSearch"
                  :disabled="c_isBlinking || materials_and_assembles_by_user.length === 0"
                  variant="outlined"
                  density="comfortable"
                  style="
                    min-width: 160px;
                    width: 160px;
                    position: absolute;
                    z-index: 2;
                    transition: opacity 0.3s ease, visibility 0.3s ease;
                  "
                  :style="{ opacity: showMenu ? 1 : 0, visibility: showMenu ? 'visible' : 'hidden' }"
                />

                <!-- v-select 用於選擇員工 -->
                <v-select
                  v-model="inputSelectEmployee"
                  :items="formattedDesserts"
                  item-title="display"
                  item-value="emp_id"
                  :placeholder="placeholderTextForEmployee"
                  variant="outlined"
                  density="comfortable"
                  @update:modelValue="updateEmployeeFieldFromSelect"
                  :disabled="c_isBlinking || materials_and_assembles_by_user.length === 0"
                  style="
                    min-width: 160px;
                    width: 160px;
                    position: relative;
                    top: 23px;
                    z-index: 1;
                    transition: opacity 0.3s ease, visibility 0.3s ease;
                  "
                  :style="{ opacity: showMenu ? 1 : 0, visibility: showMenu ? 'visible' : 'hidden' }"
                />
              </div>

              <!--客製化 備料送出按鍵, 20260806版-->
              <v-btn
                :disabled="c_isBlinking || isCallForklift"
                @click="onClickTrans"
                ref="sendButton"
                color="primary"
                variant="outlined"
                style="
                  position:relative;
                  left:50px;
                  top:0px;
                  font-weight:700;
                  padding-left:8px;
                  padding-right:8px;
                "
              >
                <template v-slot:prepend>
                  <v-icon color="blue">mdi-account-arrow-right-outline</v-icon>
                  加工完成人工送出
                </template>
              </v-btn>

              <div style="display: flex; flex-direction: column; align-items: center;">
              <!--
                <span
                  style="position:relative; top:30px; left:180px;"
                  :style="{
                    'fontSize': '14px',
                    'display': 'inline-block',
                    'min-width': '120px',
                    'visibility': isCallForklift ? 'visible' : 'hidden',
                  }"
                >
                  加工完成人工送出進行中...
                </span>
              -->

  <TransportLoading
    v-show="isCallForklift"
    mode="forklift"
    status="sending"
    :width="transportWidth"
    :top="transportTop"
    :left="transportLeft"
    :durationSec="6"
  />

                <!--客製化搜尋-->
                <v-text-field
                  id="search_input"

                  v-model="search"
                  label="資料搜尋"
                  prepend-inner-icon="mdi-magnify"
                  variant="outlined"
                  hide-details
                  single-line
                  style="position: relative; top: 55px; right: -50px; min-width: 150px;"
                  density="compact"
                />

                <!-- 客製化barcode輸入 -->
                <v-text-field
                  id="bar_code"
                  v-model="bar_code"
                  label="條碼"
                  :value="bar_code"
                  ref="barcodeInput"
                  @keyup.enter="handleBarCode"
                  hide-details
                  prepend-icon="mdi-barcode"
                  style="min-width:200px; position: relative; top: 25px; left:280px;"
                  class="align-center"
                  density="compact"
                />
              </div>
            </v-card-title>
          </v-card>
        </template>

        <!-- 客製化 '訂單編號' (order_num) 欄位的表頭 -->
        <template v-slot:header.order_num="{ column }">
          <v-hover v-slot="{ isHovering, props }">
            <div
              v-bind="props"
              style="display: flex; align-items: center; justify-content: center; cursor: pointer;"
              @click="toggleSort('order_num')"
            >
              <div style="right:10px; position:relative;">{{ column.title }}</div>
              <div style="min-width: 24px;">
                <!-- 僅在滑鼠移入或者正在排序的情況下顯示圖標 -->
                <v-icon v-if="sortBy.includes('order_num') && isHovering" style="margin-left: 2px;">
                  {{ sortDesc[sortBy.indexOf('order_num')] ? 'mdi-arrow-down' : 'mdi-arrow-up' }}
                </v-icon>
              </div>
            </div>
            <div style="right:10px; position:relative; color:#0000FF; font-size:12px; margin-top:2px; font-weight: 400; text-align: center; padding-right: 22px;">
              (工序)
            </div>
          </v-hover>
        </template>

        <!-- 客製化 '物料編號' (material_num) 欄位的表頭 -->
        <template v-slot:header.material_num="{ column }">
          <div style="left:20px; position:relative;">{{ column.title }}</div>
        </template>

        <!-- 客製化 '需求數量' (req_qty) 欄位的表頭 -->
        <template v-slot:header.req_qty="{ column }">
          <!--<div style="text-align: center;">-->
          <div class="qty-header-space"> <!--20260905版-->
            <div>需求</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '領取數量' (ask_qty) 欄位的表頭 -->
        <template v-slot:header.ask_qty="{ column }">
          <!--<div style="text-align: center;">-->
          <div class="qty-header-space"> <!--20260905版-->
            <div>領取</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '應完成總數量' (must_receive_end_qty) 欄位的表頭 -->
        <template v-slot:header.must_receive_end_qty="{ column }">
          <!--<div style="text-align: center; width:90px;">-->
          <div class="qty-header-space"> <!--20260905版-->
            <div>應完成</div>
            <div>總數量</div>
          </div>
        </template>

        <!-- 客製化 '已完成總數量' (total_completed_qty_num) 欄位的表頭 -->
        <template v-slot:header.total_completed_qty_num="{ column }">
          <!--<div style="text-align: center; width:90px;">-->
          <div class="qty-header-space"> <!--20260905版-->
            <div>已完成</div>
            <div>總數量</div>
          </div>
        </template>

        <!-- 客製化 '完成數量' (receive_qty) 欄位的表頭 -->
        <template v-slot:header.receive_qty="{ column }">
          <!--<div style="text-align: center;">-->
          <div class="qty-header"><!--20260905版-->
            <div>完成</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '廢品數量' (abnormal_qty) 欄位的表頭 -->
        <template v-slot:header.abnormal_qty="{ column }">
          <!--<div style="text-align: center;">-->
          <div class="qty-header"><!--20260905版-->
            <div>廢品</div>
            <div>數量</div>
          </div>
        </template>

        <template v-slot:header.delivery_date>
          <div style="position:relative; right:30px;">
            交期
          </div>
        </template>

        <!-- 客製化 '編輯' (input_action) 欄位的表頭 -->
        <template v-slot:header.input_action>
          <div class="edit-header-nowrap">
            編輯
          </div>
        </template>



        <!-- 自訂 index 欄位的資料欄位 -->
        <template v-slot:item.index="{ item }">
          <!-- 空白顯示 -->
        </template>

        <!-- 自訂 '訂單編號(工序)' 欄位的資料欄位 -->
        <template v-slot:item.order_num="{ item }">
          <div style="display:flex; align-items:center; width:150px;">
            <div
              :style="{
                color: isProcessEndDone(item) ? 'blue' : '',
                marginRight: '20px'
              }"
            >
              <div>{{ item.order_num }}</div>
              <div style="color:#0000FF; font-size:12px; font-weight:400;">
                {{ item.assemble_work }}
                <span style="color:#FF2C2C; font-weight:600;">
                  {{ item.isStockIn }}
                </span>
              </div>
            </div>
          </div>
        </template>

        <!-- 自訂 '物料編號' 欄位的資料欄位 -->
        <template v-slot:item.material_num="{ item }">
          <div>
            <div>{{ item.material_num }}</div>
            <div :style="getStatusStyle(item.assemble_process_num)">{{ item.assemble_process }}</div>
          </div>
        </template>

        <!-- 自訂 '應完成數量'欄位 -->
        <!--
        <template v-slot:item.must_receive_end_qty="{ item }">
          {{ item.must_receive_end_qty }}
        </template>
        -->

        <!-- 20260905版, 自訂 '已完成總數量'欄位 -->
        <template v-slot:item.total_completed_qty_num="{ item }">
          <div class="qty-cell"> <!--20260905版-->
            {{ item.total_completed_qty_num }}
          </div>
        </template>


        <!--20260813版-->
        <template v-slot:item.must_receive_end_qty="{ item }">
          <div class="qty-cell"> <!--20260905版-->
            {{
              item.display_must_receive_end_qty
                ?? item.must_receive_end_qty
            }}
          </div>
        </template>

        <!-- 自訂 '完成數量' 輸入欄位 -->
        <template v-slot:item.receive_qty="{ item }">
          <!--<div style="position: relative; display: inline-block;">-->
          <div class="qty-input-cell"> <!--20260905版-->
            <v-text-field
              v-model="item.receive_qty"
              dense
              hide-details

              class="qty-input"

              :id="`receiveQtyID-${item.assemble_id}`"
              @keydown="handleKeyDown"
              @update:modelValue="checkReceiveQty(item)"
              @update:focused="(focused) => checkTextEditField(focused, item)"
              @keyup.enter="updateItem2(item)"
              :disabled="item.input_end_disable"
            />
            <span
              v-show="item.tooltipVisible"
              style="
                position: absolute;
                left: 60px;
                top: 0;
                z-index: 2;
                background-color: white;
                padding: 0;
                min-width: 120px;
                white-space: nowrap;
                color:red;
                text-align: left;
                font-weight: 700;"
            >
              {{ receive_qty_alarm }}
            </span>
          </div>
        </template>

        <!-- 自訂 '廢品數量' 輸入欄位 -->
        <template v-slot:item.abnormal_qty = "{ item }">
          <!--<div style="position: relative; display: inline-block;">-->
          <div class="qty-input-cell">  <!--20260905版-->
            <!--
            <v-text-field
              v-model="item.abnormal_qty"
              dense
              hide-details
              style="max-width: 60px; text-align: center; z-index: 1;"
              :id="`abnormalQtyID-${item.assemble_id}`"
              @keydown="handleKeyDown"

              @update:modelValue="(value) => onAbnormalQtyUpdate(item, value)"
              @update:focused="(focused) => checkAbnormalField(focused, item)"

              :disabled="item.input_abnormal_disable"
            />
            -->
            <!--20260805版-->
            <v-text-field
              v-model="item.abnormal_qty"
              dense
              hide-details

              class="qty-input"

              :id="`abnormalQtyID-${item.assemble_id}`"

              @keydown="handleKeyDown"
              @update:modelValue="(value) => onAbnormalQtyUpdate(item, value)"
              @update:focused="(focused) => checkAbnormalField(focused, item)"
              @keyup.enter="commitAbnormalQtyPreview(item)"
              :disabled="item.input_abnormal_disable"
            />
            <span
              v-show="item.abnormal_tooltipVisible"
              style="
              position: absolute;
              left: 60px;
              top: 0;
              z-index: 2;
              background-color: white;
              min-width: 120px;
              white-space: nowrap;
              color:red;
              text-align: left;
              font-weight: 700;"
            >
              {{ abnormal_qty_alarm }}
            </span>
          </div>
        </template>

        <!-- 20260905版 add：廢品原因 -->
        <template v-slot:item.scrap_message="{ item }">
          <div class="scrap-message-cell">
            <v-tooltip location="bottom">
              <template #activator="{ props }">
                <span
                  class="ellipsis-cell"
                  v-bind="props"
                >
                  {{ item.scrap_message || '' }}
                </span>
              </template>

              <div class="tooltip-content">
                {{ item.scrap_message || '' }}
              </div>
            </v-tooltip>
          </div>
        </template>

        <!-- 20260905版 add：編輯廢品原因 -->
        <template v-slot:item.input_action="{ item }">
          <v-icon
            small

            :style="{
              color: Number(item.abnormal_qty || 0) > 0
              ? 'blue' : '#bdbdbd',

              cursor: Number(item.abnormal_qty || 0) > 0
              ? 'pointer' : 'not-allowed'
            }"
            :title="
              Number(item.abnormal_qty || 0) > 0
                ? '編輯廢品原因'
                : '沒有廢料數量'
            "
            @click="
              Number(item.abnormal_qty || 0) > 0 &&
              editScrapMessage(item)
            "
          >
            mdi-pencil
          </v-icon>
        </template>

        <template v-slot:item.delivery_date="{ item }">
          <div class="delivery-date-cell">
            {{ item.delivery_date }}
          </div>
        </template>

        <!-- 自訂 '結束' 按鍵欄位 -->
        <!--
        z-index: 2;
                transition: opacity 0.3s ease, visibility 0.3s ease;
                "
              :style="{
                opacity: enableDialogBtn ? 1 : 0,
                visibility: enableDialogBtn ? 'visible' : 'hidden'}"
        -->

        <template v-slot:item.action="{ item }">
          <div class="action-cell">
            <!--計時器-->
            <span
              style="
                color:#4000ff;
                width:88px;
                min-width:88px;
                font-variant-numeric:tabular-nums;"
            >
<TimerDisplay
  :key="`${makeKey(item)}:${item.process_id || 0}:${item.process_elapsed_time || 0}:${item.process_end_time || ''}`"

  :fontSize="16"
  :autoStart="false"
  :show="true"

  :ref="el => setTimerEl(item, el)"

  :initialMs="
    closedDisplayMs(item) != null
      ? closedDisplayMs(item)
      : getInitialMs(item)
  "

  :isPaused="
    closedDisplayMs(item) != null
      ? true
      : isPausedOf(item)
  "

  @update:time="ms => onTickOf(makeKey(item), item, ms)"

  class="me-2"
  style="min-width:88px; display:inline-block;"
/>
            </span>

            <!-- 自訂 暫停/開始 按鍵欄位-->
          <!--
            <v-btn
              size="small"
              density="comfortable"
              variant="tonal"
              :prepend-icon = "getIcon(isPausedOf(item))"
              :disabled="!item.process_id"
              :style="{ background: isPausedOf(item) ? '#4CAF50' : '#FFEB3B', color: isPausedOf(item) ? '#fff' : '#000' }"

              @click="onPauseToggle(item)"
              style="font-size:13px; font-weight:700; font-family: '微軟正黑體', sans-serif;"
            >
              <v-icon start style="font-weight:700;">mdi-timer-outline</v-icon>
              {{ isPausedOf(item) ? '開始' : '暫停' }}
            </v-btn>
          -->

<v-btn
  size="small"
  density="comfortable"
  variant="tonal"

  :prepend-icon="getIcon(isPausedOf(item))"

  :disabled="
    !item.process_id ||
    !!item.process_end_time ||
    !!item.end_report_done
  "

  :style="{
    background: isPausedOf(item) ? '#4CAF50' : '#FFEB3B',
    color: isPausedOf(item) ? '#fff' : '#000',
    opacity:
      (
        !item.process_id ||
        !!item.process_end_time ||
        !!item.end_report_done
      )
        ? 0.5
        : 1,
    cursor:
      (
        !item.process_id ||
        !!item.process_end_time ||
        !!item.end_report_done
      )
        ? 'not-allowed'
        : 'pointer'
  }"

  @click="onPauseToggle(item)"

  style="font-size:13px; font-weight:700; font-family:'微軟正黑體',sans-serif;"
>
  <v-icon start style="font-weight:700;">
    mdi-timer-outline
  </v-icon>

  {{ isPausedOf(item) ? '開始' : '暫停' }}
</v-btn>

            <!-- 自訂 '結束' 按鍵欄位 -->
            <v-btn
              size="small"
              density="comfortable"
              class="mr-2"
              variant="tonal"
              :disabled="item.input_end_disable"
              @click="onClickEnd(item)"
              color="indigo-darken-4"
              style="
                font-size: 13px;
                font-weight: 700;
                font-family: '微軟正黑體', sans-serif;
                padding: 0 5px !important;
              "
            >
              結 束
              <v-icon color="indigo-darken-4" start>mdi-close-circle-outline</v-icon>
            </v-btn>

            <!-- 自訂 '異常' 按鍵欄位 -->
          <!--
            <v-btn
              size="small"
              density="comfortable"
              variant="tonal"

              @click="onClickAbnormal(item)"
              style="padding: 0 5px !important;"
              :style="getBtnStyle(item)"
              :disabled="item.input_abnormal_disable"
            >
              異 常
              <v-icon start :style="getBtnStyle(item)">mdi-alert-circle-outline</v-icon>
            </v-btn>
          -->
          </div>
        </template>

        <template #no-data>
          <strong><span style="color: red;">目前沒有資料</span></strong>
        </template>
      </v-data-table>

      <!-- 20260904 add：廢品原因 Dialog -->
      <v-dialog
        v-model="scrapDlg.open"
        max-width="500"
      >
        <v-card>
          <v-card-title class="text-h6 font-weight-bold">
            編輯廢品原因
          </v-card-title>

          <v-card-text>
            <v-text-field
              v-model.trim="scrapDlg.message"
              label="廢品原因"
              maxlength="20"
              counter="20"
              clearable
              autofocus

              class="scrap-reason-input"

              variant="underlined"
              density="comfortable"

              @keyup.enter="saveScrapMessage"
            />
          </v-card-text>

          <v-card-actions>
            <v-spacer />

            <v-btn
              color="grey"
              variant="text"
              @click="closeScrapDialog"
            >
              取消
            </v-btn>

            <v-btn
              color="primary"
              variant="tonal"
              :disabled="!String(scrapDlg.message || '').trim()"
              @click="saveScrapMessage"
            >
              確定
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>

    </div>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, defineComponent, computed, watch, onMounted, onBeforeUnmount, onUnmounted, onBeforeMount, onDeactivated } from 'vue';
import { onBeforeRouteLeave } from 'vue-router';

import TimerDisplay from "./TimerDisplayProcess.vue";
import { useProcessTimer } from "../mixins/useProcessTimerProcess.js";
import ConfirmDialog from "./confirmDialog";

//import ForkliftLoading from "./ForkliftLoading.vue";
import TransportLoading from './TransportLoading.vue'

import { useRoute } from 'vue-router';
const search = ref('');

import { useRouter } from 'vue-router';
const router = useRouter();

import { myMixin } from '../mixins/common.js';
import { useSocketio } from '../mixins/SocketioService.js';

import { desserts2 }  from '../mixins/crud.js';
import { socket_server_ip }  from '../mixins/crud.js';

//=== tables維護用 api ==

import { apiOperation }  from '../mixins/crud.js';

// 使用 apiOperation 函式來建立 API 請求
const listSocketServerIP = apiOperation('get', '/listSocketServerIP');
const listUsers2 = apiOperation('get', '/listUsers2');

const copyNewIdAssemble = apiOperation('post', '/copyNewIdAssemble');
const updateAssembleMustReceiveQtyByAssembleID = apiOperation('post', '/updateAssembleMustReceiveQtyByAssembleID');
const getMaterialsAndAssemblesAndTime = apiOperation('post', '/getMaterialsAndAssemblesAndTime');
const updateAGV = apiOperation('post', '/updateAGV');
const getAGV = apiOperation('post', '/getAGV');
const updateAssembleTableData = apiOperation('post', '/updateAssembleTableData');
const sendProcessToWarehouse = apiOperation('post', '/sendProcessToWarehouse')

//=== p_tables維護用 api ==
import { p_apiOperation }  from '../mixins/p_crud.js';

import { materials_and_assembles_by_user }  from '../mixins/p_crud.js';

const createProcess = p_apiOperation('post', '/createProcessP');
const copyAssembleForDifference = p_apiOperation('post', '/copyAssembleForDifferenceP');
const copyNewAssemble = p_apiOperation('post', '/copyNewAssembleP');
const getMaterialsAndAssemblesByUser = p_apiOperation('post', '/getMaterialsAndAssemblesByUserP');
const getCountMaterialsAndAssemblesByUser = p_apiOperation('post', '/getCountMaterialsAndAssemblesByUserP');
const updateAssembleMustReceiveQtyByMaterialIDAndDate = p_apiOperation('post', '/updateAssembleMustReceiveQtyByMaterialIDAndDateP');
const updateAssemble = p_apiOperation('post', '/updateAssembleP');
const updateMaterial = p_apiOperation('post', '/updateMaterialP');
const updateMaterialRecord = p_apiOperation('post', '/updateMaterialRecordP');
const updateAssmbleDataByMaterialID = p_apiOperation('post', '/updateAssmbleDataByMaterialIDP');
const updateProcessData = p_apiOperation('post', '/updateProcessDataP');
const updateAssembleProcessStep  = p_apiOperation('post', '/updateAssembleProcessStepP');
const previewProcessAbnormalQty = p_apiOperation('post', '/previewProcessAbnormalQtyP');

//=== component name ==
defineComponent({
  name: 'PickReportForProcessEnd'
});

// === mix ==
const { initAxios } = myMixin();

//=== props ===
const props = defineProps({ showFooter: Boolean });

//=== data ===
// 結束已領料工單對話框相關
const endTitle = ref('完成加工生產工單');
const endMessage = ref('確定？');
const confirmRef = ref(null);

// 20260904 add：廢品原因 dialog
const scrapDlg = reactive({
  open: false,
  target: null,
  message: '',
});

const tableWrapRef = ref(null);
const sendButton = ref(null);
const tableWidth = ref(0);
const transportLeft = ref(0);
const transportWidth = ref(0);
const transportTop   = ref(0);

let resizeObserver = null;

//const transport_message = ref('加工完成人工送出')

const history = ref(false);               // 設定歷史紀錄為不顯示

//const isCallAGV = ref(false);             // 確認是否已經按了callAGV按鍵, true:已經按鍵了, 不能重複按鍵
const showMenu = ref(true);                  // 控制員工選單顯示
const placeholderTextForEmployee = ref('請選擇員工');
const inputSelectEmployee = ref(null);
const toggle_exclusive = ref(1);       // 控制選擇的按鈕, AGV:2, 人推車:1

const isCallForklift = ref(false);            // 確認是否已經呼叫了CallForklift(), true:已經按鍵了, 不能重複按鍵

const inputIDs = ref([]);
const selectedItems = ref([]);          // 儲存選擇的項目 (基於 id)

const showBackWarning = ref(true);

const bar_code = ref('');
const barcodeInput = ref(null);

const route = useRoute();               // Initialize router

const footerOptions = [
  { value: 5, title: '5' },
  { value: 10, title: '10' },
  //{ value: 25, title: '25' },
  { value: -1, title: '全部' }
];

/*
const headers = [
  { title: '  ', sortable: false, key: 'index', width: 30, class: 'hidden-column' },
  { title: '訂單編號', sortable: true, key: 'order_num', width:260 },
  { title: '物料編號', sortable: false, key: 'material_num', width:170 },
  { title: '需求數量', sortable: false, key: 'req_qty', width:70 },
  { title: '領取數量', sortable: false, key: 'ask_qty', width:70 },
  { title: '應完成總數量', sortable: false, key: 'must_receive_end_qty', width:90 },       // 2025-06-13 add, 改順序
  { title: '已完成總數量', sortable: false, key: 'total_completed_qty_num', width:90 },
  { title: '完成數量', sortable: false, key: 'receive_qty', width:120 },
  { title: '廢料數量', sortable: false, key: 'abnormal_qty', width:120 },             // 2025-06-13 add, 改順序

  // 20260905版
  { title: '廢品原因', sortable: false, key: 'scrap_message', width:120 },
  { title: '編輯', sortable: false, key: 'input_action', width:80 },

  { title: '交期', sortable: false, key: 'delivery_date', width:120 },
  { title: '', sortable: false, key: 'action', width:190 },
];
*/
// 20260905版
const headers = [
  { title: '  ', sortable: false, key: 'index', width: 30, class: 'hidden-column' },

  { title: '訂單編號', sortable: true, key: 'order_num', width: 250 },
  { title: '物料編號', sortable: false, key: 'material_num', width: 170 },

  // 20260905：數量欄增加水平間距
  { title: '需求數量', sortable: false, key: 'req_qty', width: 60, align: 'center' },
  { title: '領取數量', sortable: false, key: 'ask_qty', width: 60, align: 'center' },
  { title: '應完成總數量', sortable: false, key: 'must_receive_end_qty', width: 100, align: 'center' },
  { title: '已完成總數量', sortable: false, key: 'total_completed_qty_num', width: 100, align: 'center' },

  { title: '完成數量', sortable: false, key: 'receive_qty', width: 80, align: 'center' },
  { title: '廢品數量', sortable: false, key: 'abnormal_qty', width: 80, align: 'center' },

  { title: '廢品原因', sortable: false, key: 'scrap_message', width: 90, align: 'center' },
  { title: '編輯', sortable: false, key: 'input_action', width: 60, align: 'center' },

  { title: '交期', sortable: false, key: 'delivery_date', width: 110, align: 'center' },
  { title: '', sortable: false, key: 'action', width: 190, align: 'center' },
];
//

const app_user_id = 'user_chumpower';
const clientAppName = 'PickReportForProcessEnd';

const { socket, setupSocketConnection } = useSocketio(socket_server_ip.value, app_user_id, clientAppName);

// 排序欄位及方向（需為陣列）
const sortBy = ref(['order_num'])
const sortDesc = ref([false])

const receive_qty_alarm = ref('');
const abnormal_qty_alarm = ref('');

const order_num_on_agv_blink=ref('');

const selectedEmployee = ref(null);

const outputStatus = ref({
  step1: null,
  step2: null
});

const currentUser = ref({});

const componentKey = ref(0)                 // key值用於強制重新渲染

const periodTime = ref('');                 // 記錄時間間距

const agv1StartTime = ref(null);            // 等待agv計時開始
const agv1EndTime = ref(null);
const agv2StartTime = ref(null);            // 運行agv計時開始
const agv2EndTime = ref(null);

const forklift2StartTime = ref(null);       // 堆高機運行計時開始
const forklift2EndTime = ref(null);         // 堆高機運行計時結束

const pagination = reactive({
  itemsPerPage: 5,                          // 預設值, rows/per page
  page: 1,
});

const snackbar = ref(false);
const snackbar_info = ref('');
const snackbar_color = ref('red accent-2');   // default: 'red accent-2'

const warehouse_in_all_pass=ref('待完工');

const panelX = ref(830);                      // led顯示面板x位置, 值越大, 越往右
const panelY = ref(11);                       // led顯示面板y位置, 值越大, 越往下
const activeColor = ref('green')              // 預設亮綠燈, 區域閒置
const panel_flag = ref(false)                 // 允許拖曳的開關

// 獲取元件引用
const draggablePanel = ref(null);

const screenSizeInInches = ref(null);

const qtyInput = ref({});

let abnormalBusy = false

//== timerDisplay用 ==
const restoredKeys = new Set();

const timerMap = new Map();
const timerRefMap = new Map();
const timerElMap = new Map();

const lastTickMsMap = reactive(new Map())  // key: item.id, value: 畫面最後一次 @update:time 的毫秒數
const frozenMsMap   = reactive(new Map())  // key: item.id, value: 按結束時要凍結顯示的毫秒數

const pausedMap = reactive(new Map())  // key -> boolean

let __disposedAll = false;
const lastKeys = ref(new Set());

const getUid = () => (currentUser.value?.empID ? String(currentUser.value.empID) : '')

const keyOf = (row, uId) => `${row.id}:${row.assemble_id}:${processTypeOf(row)}:${uId}`

// makeKey 一律走 keyOf + getUid，避免 undefined
const makeKey = (row) => keyOf(row, getUid())

function debugTimerMounts() {
  console.log('[End][timerElMap] size=', timerElMap.size)
  for (const [k, el] of timerElMap.entries()) {
    console.log('[End][timerElMap]', k, 'mounted=', !!el)
  }
}

function debugRows(tag) {
  console.log(`\n[End][Rows] ${tag} count=`, materials_and_assembles_by_user.value?.length || 0)
  for (const r of (materials_and_assembles_by_user.value || [])) {
    const k = makeKey(r)
    console.log(
      '[End][Row]',
      'order=', r.order_num,
      'work=', r.work_num,
      'material=', r.id,
      'assemble=', r.assemble_id,
      'step=', r.process_step_code,
      'pType=', processTypeOf(r),
      'key=', k,
      'input_end_disable=', r.input_end_disable,
      'alarm_enable=', r.alarm_enable,
    )
  }
}

function freezeRowTimer(item, msOverride = null) {
  const k = makeKey(item)
  const ms = msOverride ?? (lastTickMsMap.get(k) ?? getInitialMs(item) ?? 0)
  frozenMsMap.set(k, ms)
  return ms
}

const lastSyncTs = ref(0)

function parseSyncVal(v) {
  if (!v) return null
  const [key, tsStr] = String(v).split('|')
  const ts = Number(tsStr || 0)
  if (!key || !Number.isFinite(ts)) return null
  return { key, ts }
}

async function handleSyncKey(syncKey) {
  const u = getUid()
  if (!u) return

  // ✅ 1) 先重撈，讓 b 出現在 End 清單
  await getMaterialsAndAssemblesByUser({ user_id: u })

  await nextTick();
  console.log(
    '[End][timerElMap] after fetch keys=',
    Array.from(timerElMap.keys())
  )

  //debugRows('after fetch')

  await nextTick()

  const rows = materials_and_assembles_by_user.value || []
  const row = rows.find(r => makeKey(r, u) === syncKey)

  if (row) {
    await ensureRestored(row, u)     // ✅ 關鍵：讓 b 在 End 跑起來
  }
}

// === watch ===

// 監視 selectedItems 的變化，並將其儲存到 localStorage
watch(selectedItems, (newItems) => {
  console.log("watch(), newItems:", newItems)
  localStorage.setItem('selectedItems', JSON.stringify(newItems));
  },
  { deep: true }
);

// 當輸入滿 12 碼，就自動處理條碼
watch(bar_code, (newVal) => {
  if (newVal.length === 12) {
    handleBarCode();
  }
})

//== timerDisplay用 ==
// 在每次資料更新後，對新出現的 row 補做一次 ensureRestored(row)
watch(
  () => [materials_and_assembles_by_user.value, currentUser.value?.empID],
  async ([rows, empID]) => {
//watch(materials_and_assembles_by_user, async (rows) => {
  if (!empID) return;
  if (!rows?.length) return

  // 只處理「新出現」的 row
  for (const row of rows) {
    const k = makeKey(row)
    if (restoredKeys.has(k)) continue

    restoredKeys.add(k)

    // 只 restore 一次：把 b 的 processId/isPaused/elapsed 拉回來
    //await ensureRestored(row, empID)
    await ensureRestored(row)

    //// 如果這筆其實已經開始在跑，保險起見清掉凍結
    //frozenMsMap?.delete?.(k)
    //
    if (!isRowClosed(row)) {
      frozenMsMap.delete(k)
    }
  }
}, { immediate: true })

//=== computed ===

const userId = computed(() => currentUser.value.empID ?? '')

const containerStyle = computed(() => ({
  bottom: props.showFooter ? '60px' : '0',
}));

const routeName = computed(() => route.name);

const formattedDesserts = computed(() =>
  desserts2.value.map(emp => ({
    ...emp,
    display: `${emp.emp_id} ${emp.emp_name}`,
  }))
);

const c_isBlinking = computed(() => selectedItems.value.length === 0);

const todayStr = computed(() => {
  const today = new Date()
  const year = today.getFullYear()
  const month = String(today.getMonth() + 1).padStart(2, '0')
  const day = String(today.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
})

// 控制面板樣式，包括邊框顏色和層級 (z-index)
const panelStyle = computed(() => ({
  cursor: panel_flag.value ? 'move' : 'default',
  border: panel_flag.value ? '2px solid blue' : '2px solid transparent',
  zIndex: panel_flag.value ? 9999 : 1, // 當可拖曳時，將面板提升至最上層
}))

//=== mounted ===
onMounted(async () => {
  console.log("PickReportForAssembleEnd.vue, mounted()...");

  //+++
  const dpi = window.devicePixelRatio || 1;
  const widthInPx = screen.width;
  const heightInPx = screen.height;

  // 實驗推估：假設密度為 96 DPI（一般桌機）
  const dpiEstimate = 96 * dpi;

  const widthInInches = widthInPx / dpiEstimate;
  const heightInInches = heightInPx / dpiEstimate;

  const diagonalInches = Math.sqrt(
    widthInInches ** 2 + heightInInches ** 2
  ).toFixed(1);

  screenSizeInInches.value = diagonalInches;

  console.log(`估算螢幕尺寸約為：${diagonalInches} 吋`);
  //+++

  // ###
  await nextTick()           // 等 DOM 真正 render 完
  calcTransportRange()

  resizeObserver = new ResizeObserver(() => {
    updateTableWidth()
  })

  resizeObserver.observe(tableWrapRef.value)
  // ###

  // 阻止直接後退，但保留 Vue Router 的 state
  window.history.replaceState(window.history.state, '', document.URL);
  window.addEventListener('popstate', handlePopState);

  console.log("current routeName:", routeName.value);

  //user define
  let userRaw = sessionStorage.getItem('auth_user');

  if (!userRaw) {
    userRaw = localStorage.getItem('loginedUser');
    if (userRaw) {
      sessionStorage.setItem('auth_user', userRaw);
    }
  }

  currentUser.value = userRaw ? JSON.parse(userRaw) : null;

  if (currentUser.value?.empID) {
  //if (currentUser.value) {
    currentUser.value.setting_items_per_page = pagination.itemsPerPage;
    currentUser.value.setting_lastRoutingName = routeName.value;

    localStorage.setItem('loginedUser', JSON.stringify(currentUser.value));
    sessionStorage.setItem('auth_user', JSON.stringify(currentUser.value));
  }
  console.log("currentUser:", currentUser.value, currentUser.value.perm, currentUser.value.empID);

  initialize();

  //// ###
  //await nextTick();
  //await consumeSyncSignalOnce();

  window.addEventListener('storage', onStorageSync);

  // ✅ End 分頁「剛打開」時，即使沒收到事件，也補吃一次
  const key = consumeSyncSignalOnce()
  if (key) {
    await handleSyncKey(key)
  }
  //// ###

  // 取得每個 v-text-field 的唯一 ID
  inputIDs.value.forEach((item) => {
    const myIdField = document.getElementById(`receiveQtyID-${item.id}-${item.assemble_id}`);
    myIdField && (myIdField.addEventListener('keydown', handleKeyDown));
  });

  //intervalIdForLed = setInterval(() => {
  //  isVisible.value = !isVisible.value;       // 每秒切換顯示狀態
  //}, 500);

  // 從 localStorage 中恢復 selectedItems
  let savedItems = localStorage.getItem('selectedItems');
  if (savedItems) {
    selectedItems.value = JSON.parse(savedItems);
  }

  // 自動 focus
  if (barcodeInput.value) {
    barcodeInput.value.focus();
  }

  //處理socket連線
  console.log('等待socket連線...');
  try {
    await setupSocketConnection();

    // 20260730 add
    // 避免重新進入頁面或 Socket 重連時重複註冊
    socket.value.off('process-end-completed', handleProcessEndCompleted)

    socket.value.on('process-end-completed', handleProcessEndCompleted)

    socket.value.on('station2_error', async () => {
      console.log("receive station2_error socket...");
      activeColor.value = 'green'  // 預設亮綠燈, 區域閒置
    });

    socket.value.on('station3_trans_end', async (data) => {
      console.log("收到 station3_trans_ready訊息...", data);

      // 20260813版 add
      // =========================================================
      // 沒有真的執行堆高機送料，就完全忽略這個事件。
      // 必須放在 station3_trans_over 之前。
      // =========================================================
      if (!isCallForklift.value) {
        console.warn(
          "[station3_trans_end] " +
          "目前沒有執行堆高機送出，忽略事件"
        )

        return
      }

      // 確認是本頁真正發起的送料後，
      // 才回覆 Socket
      //
      socket.value.emit('station3_trans_over');
      console.log('送出 station3_trans_over 訊息...');

      // 記錄 forklift 在站與站之間運行結束時間
      forklift2EndTime.value = new Date();
      console.log('forklift end time:', forklift2EndTime.value);

      /*
      // 取乾淨且去重的 index 陣列
      const selectedIdx = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
      if (selectedIdx.length === 0) {
        console.warn('沒有選取任何項目');
        return;
      }
      */
      // 20260813版
      // =========================================================
      // 只有使用者真的按下「堆高機送出」後，
      // 才允許 station3_trans_end 改 Warehouse 狀態。
      //
      // 避免 localStorage 中殘留 selectedItems，
      // 在一般「加工結束」後被誤送到 Warehouse。
      // =========================================================
      //if (!isCallForklift.value) {
      //  console.warn(
      //    "[station3_trans_end] " +
      //    "目前沒有執行堆高機送出，忽略事件"
      //  )
      //
      //  return
      //}

      const selectedIdx =
        Array.isArray(selectedItems.value)
          ? [
              ...new Set(
                selectedItems.value
              )
            ]
          : []

      if (selectedIdx.length === 0) {
        console.warn(
          "[station3_trans_end] " +
          "沒有有效的待送出工單"
        )

        return
      }
      //

      // === 步驟1：狀態欄位更新（成品站 / 等待入庫 / 關閉組裝站顯示 / 手動搬運標記 等）===
      for (const idx of selectedIdx) {
        const rec = materials_and_assembles_by_user.value.find(kk => kk.index === idx);
        if (!rec) {
          console.warn('找不到資料，index =', idx);
          continue;
        }
        console.log('targetItem:', rec);

        const current_material_id = Number(rec.id || 0)
        const current_assemble_id = Number(rec.assemble_id || 0)
        //const current_material_id = rec.id;
        //const current_assemble_id = rec.assemble_id;

        try {
          // Material：成品站/等待入庫/等待組裝中/目標途程=成品站
          await updateMaterialRecord({
            id: current_material_id,
            show1_ok: 3,    // 成品站
            show2_ok: 6,    // 等待入庫作業
            show3_ok: 3,    // 等待組裝中
            //whichStation: 3,
          });

          // Assemble（by material_id）：同步三個狀態
          await updateAssmbleDataByMaterialID({
            material_id: current_material_id,
            delivery_qty: 0,
            record_name1: 'show1_ok',
            record_data1: 3,
            record_name2: 'show2_ok',
            record_data2: 10,
            record_name3: 'show3_ok',
            record_data3: 3,            // 等待組裝中
          });

          // 關閉組裝站顯示
          await updateAssembleMustReceiveQtyByMaterialIDAndDate({
            material_id: current_material_id,
            assemble_id: current_assemble_id,
            create_at: rec.create_at,

            record_name: 'isAssembleStationShow',
            record_data: false,
          });

          //
          //await sendProcessToWarehouse({
          //  id: current_material_id,
          //  assemble_id: current_assemble_id,
          //  mode: 'manual'
          //});
          /*
          // 20260813版
          await sendProcessToWarehouse({
            id: current_material_id,
            assemble_id: current_assemble_id,
            mode: 'manual',

            user_id:
              rec.process_user_id
              || rec.user_id
              || currentUser.value?.empID
              || '',

            process_type:
              Number(rec.process_type || 0),
          })
          */
          // ============================================================
          // 20260824
          // PEnd 送出
          //
          // 前段加工送出成功後：
          // 通知 PMaterial 自動 refresh。
          //
          // 例如：
          // 作業 50 完成、PEnd 送出
          //      ↓
          // PMaterial 自動重抓 /listMaterialsP
          //      ↓
          // 作業 60 才立即顯示
          // ============================================================

          const sendOk = await sendProcessToWarehouse({
            id: current_material_id,
            assemble_id: current_assemble_id,
            mode: 'manual',

            user_id:
              rec.process_user_id
              || rec.user_id
              || currentUser.value?.empID
              || '',

            process_type:
              Number(rec.process_type || 0),
          })

          // ============================================================
          // 只有後端確定送出成功，才通知其他 PMaterial 畫面
          // ============================================================
          if (sendOk) {
            console.log(
              '[PEnd] sendProcessToWarehouse success, emit process-material-refresh:',
              {
                order_num: rec.order_num,
                material_id: current_material_id,
                assemble_id: current_assemble_id,
              }
            )

            socket.emit('process-material-refresh', {
                order_num:
                  rec.order_num,

                material_id:
                  current_material_id,

                assemble_id:
                  current_assemble_id,
            })

          }
          //

          // must_allOk_qty 用收料數（轉數值）
          await updateMaterial({
            id: current_material_id,
            record_name: 'must_allOk_qty',
            record_data: Number(rec.receive_qty) || 0,
          });

          // 搬運方式2：false = 手動(堆高機)
          await updateMaterial({
            id: current_material_id,
            record_name: 'move_by_automatic_or_manual_2',
            record_data: false,
          });
        } catch (e) {
          console.error('步驟1 更新失敗：material_id =', current_material_id, e);
        }
      }
      console.log('trans_end 處理步驟1...');

      // === 時間安全計算：確保 end >= start ===
      const startDate = new Date(forklift2StartTime.value || Date.now());
      const endDate   = new Date(forklift2EndTime.value   || Date.now());
      const startMs   = +startDate;
      const endMs     = Math.max(+endDate, startMs);

      const transStartTime   = formatDateTime(new Date(startMs));
      const transEndTime     = formatDateTime(new Date(endMs));
      const transPeriodTime  = calculatePeriodTime(new Date(startMs), new Date(endMs));

      console.log('forklift 運行 Start Time:', transStartTime);
      console.log('forklift 運行 End   Time:', transEndTime);
      console.log('forklift 運行 Period    :', transPeriodTime);

      // === 步驟2：建立 Process（成品區）＋ 完成數量寫回 ===
      for (const idx of selectedIdx) {
        const rec = materials_and_assembles_by_user.value.find(kk => kk.index === idx);
        if (!rec) continue;
        console.log('targetItem:', rec);

        try {
          // 2-1. 建立「組裝區 → 成品區（堆高機）」流程
          await createProcess({
            begin_time: transStartTime,
            end_time: transEndTime,
            periodTime: transPeriodTime,
            user_id: currentUser.value?.empID ?? '',
            order_num: rec.order_num,
            id: rec.id,
            // 每次送出都要綁這一批 assemble
            assemble_id: Number(rec.assemble_id || 0),
            process_type: 6,         // 在成品區（堆高機）
            normal_work_time: true,
          });
          console.log('步驟2-1...');

          // 2-2. 本批完成數量（組裝完成）
          await updateMaterial({
            id: rec.id,
            record_name: 'assemble_qty',
            record_data: Number(rec.delivery_qty) || 0,
          });
          console.log('步驟2-2...');

          // 2-3. 累計完成數量（避免字串相加）
          const total = (Number(rec.total_assemble_qty) || 0) + (Number(rec.delivery_qty) || 0);
          await updateMaterial({
            id: rec.id,
            record_name: 'total_assemble_qty',
            record_data: total,
          });
          console.log('步驟2-3...');

          // 2-4. 在組裝站顯示狀態（依你原本流程設為 true）
          await updateMaterial({
            id: rec.id,
            record_name: 'isAssembleStationShow',
            record_data: true,
          });
          console.log('步驟2-4...');
        } catch (e) {
          console.error('步驟2 更新失敗：material_id =', rec.id, e);
        }
      }

      // 插入延遲 3 秒
      await delay(3000);

      // 清理選取
      selectedItems.value = [];
      if (localStorage.getItem('selectedItems')) {
        localStorage.removeItem('selectedItems');
      }

      //待待
      window.location.reload(true);   // true:強制從伺服器重新載入, false:從瀏覽器快取中重新載入頁面（較快，可能不更新最新內容,預設)

    })

    socket.value.on('kuka_server_not_ready', (data) => {
      let temp_msg= data?.message || 'kuka端伺服器未準備好';
      console.warn(temp_msg);
      showSnackbar(temp_msg, 'red accent-2');
    });

    socket.value.on('triggerLogout', async (data) => {
      console.log("收到 triggerLogout 強迫登出訊息，empID:", data.empID, "目前 empID:", currentUser.value.empID);

      if (data.empID && data.empID === currentUser.value.empID) {
        console.log("本裝置符合 empID，執行強制登出流程");

        let payload = {
          itemsPerPage: 0,
          seeIsOk: '0',
          lastRoutingName: 'Main',
          empID: currentUser.value.empID,
        };

        try {
          await updateSetting(payload);
        } finally {
          localStorage.setItem('Authenticated', false);
          removelocalStorage();
          //#
          sessionStorage.removeItem('auth_user');  // 刪掉使用者
          //#
          const resolvedRoute = router.resolve({ name: 'LoginRegister' });
          const path = resolvedRoute.href;
          console.log('triggerLogout socket...', path)
          router.replace({ path });
        }
      } else {
        console.log("本裝置 empID 不符，忽略此 triggerLogout");
      }
    });
  } catch (error) {
    console.error('Socket連線失敗:', error);
  }
});

/*
onBeforeUnmount(() => {
  // 移除 storage 事件
  window.removeEventListener('storage', onStorageSync)

  // ###
  if (resizeObserver && tableWrapRef.value) {
    resizeObserver.unobserve(tableWrapRef.value)
    resizeObserver.disconnect()
    resizeObserver = null
  }
  // ###
})
*/
onBeforeUnmount(() => {
  console.log('PickReportForProcessEnd, onBeforeUnmount()')

  // 移除 storage 事件
  window.removeEventListener('storage', onStorageSync)

  // ###
  if (resizeObserver && tableWrapRef.value) {
    resizeObserver.unobserve(tableWrapRef.value)
    resizeObserver.disconnect()
    resizeObserver = null
  }
  // ###

  if (socket.value) {
    socket.value.off(
      'process-end-completed',
      handleProcessEndCompleted
    )
  }
  /*
  // 保留你原本其他清理程式
  for (const timer of timerMap.values()) {
    timer?.dispose?.()
  }

  timerMap.clear()
  timerElMap.clear()
  timerRefMap.clear()
  restoredKeys.clear()
  frozenMsMap.clear()
  pausedMap.clear()
  lastTickMsMap.clear()
  */

  originalMustReceiveEndQtyMap.clear()
})


//=== unmounted ===
onUnmounted(() => {   // 清除計時器（當元件卸載時）
  window.removeEventListener('popstate', handlePopState);

  window.removeEventListener('storage', onStorageSync);

  //clearInterval(intervalId);

  disposeAllTimersOnce();
});

onBeforeRouteLeave(() => { disposeAllTimersOnce(); });
//onUnmounted(() => { disposeAllTimersOnce(); });
onDeactivated(() => { disposeAllTimersOnce(); });

//=== created ===

onBeforeMount(() => {
  console.log("Employer, created()...")

  pagination.itemsPerPage = currentUser.value.setting_items_per_page;

  initAxios();
  //initialize();
});

//=== method ===
const updateTableWidth = () => {
  if (!tableWrapRef.value) return
  tableWidth.value = tableWrapRef.value.clientWidth
}

/**
 * 計算動畫起點：
 * = 按鍵右邊界 + 10px
 * 再換算成「相對於 table 的 left」
 */

const calcTransportRange = () => {
  if (!sendButton.value || !tableWrapRef.value) return

  const btnEl = sendButton.value.$el ?? sendButton.value      // 取得 DOM 實體
  const btnRect = btnEl.getBoundingClientRect()               // 取得整個畫面（viewport）座標
  const wrapRect = tableWrapRef.value.getBoundingClientRect() // 取得「動畫定位容器（table-area）」的位置

  /*
  btnRect = {
    left, right, top, bottom, width, height
  }

  wrapRect = {
    left, top, width, height
  }

  這些座標都是「相對於瀏覽器視窗（viewport）」，不是相對於 v-data-table
  */

  const GAP_X = 10
  const ICON_H = 44         // forklift / agv 的高度
  const TRACK_OFFSET = 6

  // 起點：按鍵右側 + 10（換算成 table-area 內座標）
  // 從 table-area 的左邊開始算 → 到「按鍵右邊 + 10px」
  const startX = btnRect.right - wrapRect.left + GAP_X
  // 終點：table-area 的右邊界（用 width 即可）
  const endX   = wrapRect.width

  const topY =
    btnRect.top
    + btnRect.height
    - ICON_H
    - TRACK_OFFSET
    - wrapRect.top

  transportLeft.value  = Math.round(startX)
  transportWidth.value = Math.max(0, Math.round(endX - startX))
  transportTop.value   = Math.max(0, Math.round(topY))

}

//== timerDisplay用 ==
const syncStorageKey = () => {
  const u = getUid()
  return u ? `PROCESS_PR_END_SYNC_${u}` : null
}

async function onStorageSync(e) {
  const k = syncStorageKey()
  if (!k) return
  if (e.key !== k) return
  if (!e.newValue) return

  const parsed = parseSyncVal(e.newValue)
  if (!parsed) return
  if (parsed.ts <= lastSyncTs.value) return

  lastSyncTs.value = parsed.ts
  await handleSyncKey(parsed.key)
}

// ✅ End 打開時/資料更新時，都可以呼叫它
function consumeSyncSignalOnce() {
  const k = syncStorageKey()
  if (!k) return null

  const raw = localStorage.getItem(k)
  const parsed = parseSyncVal(raw)
  if (!parsed) return null

  // 只處理「比上次新的」
  if (parsed.ts <= lastSyncTs.value) return null

  lastSyncTs.value = parsed.ts
  return parsed.key
}


function onTimeUpdate(key, row, ms) {
  console.log('%c[TD] tick', 'color:#6A1B9A', key, ms)  // ← 應該會一直印
  lastTickMsMap.set(key, Number(ms) || 0)
}

/*
function isRowClosed(row) {
  const t = getT(row);
  return !!t?.endTime?.value || !!row?.end_time
}

// 從資料列取「最後的有效秒數」轉毫秒（依你的欄位擇一）
// 優先順序：elapsed_ms(毫秒) > *_ms 欄位 > *_time(秒)*1000 > 沒有就 0
function finalMsFromRow(item) {
  const candidates = [
    item?.elapsed_ms,
    item?.elapsedActive_time_ms,
    item?.elapsed_time_ms,
    (item?.elapsedActive_time ?? item?.elapsed_time) * 1000,
  ]
  for (const v of candidates) {
    const n = Number(v)
    if (Number.isFinite(n) && n >= 0) return n
  }
  return null
}

// 4) 從 localStorage 還原（刷新後用）
function pickMsFromLocalStorage(row) {
  const keys = []
  if (row?.process_id) {
    keys.push(`cp:lastClosedMs:pid:${row.process_id}`)
  }
  const asm = row?.assemble_id ?? 0
  const psc = row?.process_step_code ?? row?.process_type
  if (row?.id && psc != null) {
    keys.push(`cp:lastClosedMs:mat:${row.id}:pt:${psc}:asm:${asm}`)
  }
  for (const k of keys) {
    try {
      const raw = localStorage.getItem(k)
      if (!raw) continue
      const obj = JSON.parse(raw)
      if (obj && Number.isFinite(Number(obj.ms))) return Number(obj.ms)
    } catch {}
  }
  return null
}

function closedDisplayMs(item) {
  if (!item) return null

  // 先用 key（比只用 id 安全一點）
  //const key = keyOf(item, currentUser.value.empID)
  const key = makeKey(item)

  // 1) 若這一筆「已經被我們手動凍結」(例如按完結束當下)
  if (frozenMsMap.has(key)) {
    return frozenMsMap.get(key)
  }

  // 2) 只有「真的結束」的 row 才顯示固定時間
  if (isRowClosed(item)) {
    // 2-a. 先看 row 自己帶來的 period_time / elapsedActive_time
    const fromRow = finalMsFromRow(item)
    if (fromRow != null) return fromRow

    // 2-b. 再退而求其次，才用 localStorage 的 lastClosedMs
    const fromLocal = pickMsFromLocalStorage(item)
    if (fromLocal != null && fromLocal !== undefined) {
      return fromLocal
    }
  }

  // 3) 其他情況 → 視為「進行中」，讓 TimerDisplay 用 live elapsedMs
  return null
}
*/
function isRowClosed(row) {
  return !!(
    row?.end_report_done ||
    row?.process_end_time ||
    row?.end_time ||
    row?.isShowLastTime ||
    Number(row?.input_end_disable) === 1
  )
}

function finalMsFromRow(item) {
  const candidates = [
    Number(item?.process_elapsed_time) * 1000,
    Number(item?.elapsedActive_time) * 1000,
    Number(item?.elapsed_time) * 1000,
    item?.elapsed_ms,
    item?.elapsedActive_time_ms,
    item?.elapsed_time_ms,
  ]

  for (const v of candidates) {
    const n = Number(v)
    if (Number.isFinite(n) && n > 0) return n
  }

  return null
}

function pickMsFromLocalStorage(row) {
  const keys = []

  if (row?.process_id) {
    keys.push(`cp:lastClosedMs:pid:${row.process_id}`)
  }

  const asm = row?.assemble_id ?? 0
  const psc = row?.process_step_code ?? row?.process_type

  if (row?.id && psc != null) {
    keys.push(`cp:lastClosedMs:mat:${row.id}:pt:${psc}:asm:${asm}`)
  }

  for (const k of keys) {
    try {
      const raw = localStorage.getItem(k)
      if (!raw) continue

      const obj = JSON.parse(raw)
      if (obj && Number.isFinite(Number(obj.ms))) {
        return Number(obj.ms)
      }
    } catch {}
  }

  return null
}

function closedDisplayMs(item) {
  if (!item) return null

  const key = makeKey(item)

  if (frozenMsMap.has(key)) {
    return frozenMsMap.get(key)
  }

  if (!isRowClosed(item)) {
    return null
  }

  const fromRow = finalMsFromRow(item)
  if (fromRow != null) {
    frozenMsMap.set(key, fromRow)
    return fromRow
  }

  const fromLocal = pickMsFromLocalStorage(item)
  if (fromLocal != null) {
    frozenMsMap.set(key, fromLocal)
    return fromLocal
  }

  return null
}

function frozenMsOf(row) {

  //const key = `${row.id}:${row.assemble_id}:${processTypeOf(row)}:${currentUser.value.empID}`
  const key = makeKey(row)

  return frozenMsMap.has(key) ? frozenMsMap.get(key) : null
}

function disposeAllTimersOnce() {
  if (__disposedAll) return;
  __disposedAll = true;

  try {
    for (const t of timerMap.values()) {
      try { t?.dispose?.(); } catch (_e) {}
    }
  } finally {
    timerMap.clear();
  }

  // 若不存在 pollId 變數，下面不會有副作用；存在就清掉
  try {
    if (typeof pollId !== 'undefined' && pollId) {
      clearInterval(pollId);
      // @ts-ignore
      pollId = null;
    }
  } catch (_e) {}
}

const isPausedOf = (row) => {
  const t = getT(row)
  // 沒有 t 就視為「不暫停」（讓它照常跑）
  return t?.isPaused?.value ?? false
}

const getT = (row) => useRowTimer(row, getUid())

function getTByKey(key) {
   return timerMap.get(key) ?? makeStub()
}

function isRowPaused(row) {
  // 未結束的列一律讓它跑（避免 b 被默認 pause）
  if (!isRowClosed(row)) return false
  return !!useRowTimer(row, getUid()).isPaused.value
}

function pauseLabel(row) {
  return isRowPaused(row) ? '開始' : '暫停'
}

function getInitialMs(row) {
  const t = useRowTimer(row, getUid())
  return Number(t?.elapsedMs?.value ?? 0)
}

/*
async function ensureRestored(row, force = false) {
  const k = makeKey(row)
  console.log('[End][ensureRestored] enter', k, 'emp=', currentUser.value?.empID)

  if (!currentUser.value?.empID) return
  const uid = getUid()
  if (!uid) return null

  const t = useRowTimer(row, uid)
  if (!t) return null

  if (!force && t.__restoredOnce) return t
  t.__restoredOnce = true

  console.log('[End][ensureRestored][before]', k, 'paused=', isPausedOf(row))

  const pType = processTypeOf(row)
  await t.restoreProcess(row.id, pType, uid, row.assemble_id || 0)

  // 如果 restoreProcess 會回傳/設定暫停狀態，這裡就印出來
  console.log('[End][ensureRestored][after]', k, 'paused=', isPausedOf(row))

  return t
}
*/
async function ensureRestored(row, force = false) {
  const k = makeKey(row)

  // ✅ 已結束 / 待送出列：只顯示固定工時，不要 restoreProcess
  if (isRowClosed(row)) {
    const ms = finalMsFromRow(row)
    if (ms != null) {
      frozenMsMap.set(k, ms)
    }
    return getT(row)
  }

  if (!currentUser.value?.empID) return null

  const uid = getUid()
  if (!uid) return null

  const t = useRowTimer(row, uid)
  if (!t) return null

  if (!force && t.__restoredOnce) return t
  t.__restoredOnce = true

  const pType = processTypeOf(row)
  await t.restoreProcess(row.id, pType, uid, row.assemble_id || 0)

  return t
}

/*
// 依 row.process_step_code → process_type
function processTypeOf(row) {
  const step = Number(row.process_step_code ?? 0)
  //const work = row.assemble_work
  //if (step === 3 || (step === 0 && work.includes('B109'))) return 21  // 組裝
  //if (step === 2 || (step === 0 && work.includes('B110'))) return 22  // 檢驗
  //if (step === 1 || (step === 0 && work.includes('B106'))) return 23  // 雷射
  return step
}
*/
function processTypeOf(row) {
  const step = Number(row?.process_step_code ?? 0)
  if (step > 0) return step

  const ptype = Number(row?.process_type ?? 0)
  if (ptype > 0) return ptype

  return 0
}

function makeStub() {
  const isPaused = ref(true)
  return {
    isPaused,
    timerRef: { value: null },
    onTick: () => {},
    startProcess: async () => {},
    toggleTimer: async () => {},
    processId: ref(null),
  }
}

function setTimerEl(row, el) {
  if (!row || !row.id) {
    console.warn('[End][setTimerEl] row invalid', row)
    return
  }

  const k = makeKey(row)

  // ✅ 先記錄：這筆 row 的 TimerDisplay 是否真的掛上來
  timerElMap.set(k, el || null)

  console.log('[End][setTimerEl]', el ? 'MOUNT' : 'UNMOUNT', k)

  // ✅ 再綁回你原本的 timerRef
  const t = getT(row)
  if (!t) {
    console.warn('[End][setTimerEl] getT(row)=null', k)
    return
  }
  t.timerRef.value = el || null
}

const setPausedOf = (row, v) => {
  const t = getT(row)
  if (!t?.isPaused) return
  t.isPaused.value = !!v
  console.log('[End][setPausedOf]', makeKey(row), 'set to', t.isPaused.value)
}

// 轉接 onTick（避免直接把函式呼叫結果當 handler）
const onTickOf = (key, row, ms) => {
  console.log("onTickOf..")

  lastTickMsMap.set(key, Number(ms) || 0)

  const t = getTByKey(key)
  t?.onTick?.(ms)
}

function useRowTimer(row, uId) {
  // 🔐 防呆：row 或 id 不存在，回 stub
  if (!row || !row.id) {
    return makeStub()
  }

  const key = makeKey(row)

  if (!timerMap.has(key)) {
    const timerRef = ref(null)
    const t = useProcessTimer(() => timerRef.value)     // hook
    // 這裡 t 內通常有：isPaused(ref)、elapsedMs(ref)、processId(ref)、onTick(fn)...
    timerMap.set(key, { ...t, timerRef })
  }
  return timerMap.get(key)
}

const getIcon = (isPaused) => {
  return isPaused ? "mdi-play" : "mdi-pause"
}

//===

const ensureStarted = async (row) => {
//async function ensureStarted(row) {
  //const t = useRowTimer(row, currentUser.value.empID);
  const t = getT(row);

  if (!t.processId.value) {
    const pType = processTypeOf(row)
    await t.startProcess(row.id, pType, currentUser.value.empID, row.assemble_id)

    // 後端回傳 is_paused = false 時：一定要讓 isPausedOf(row) 變 false
    setPausedOf(row, !!t.isPaused.value === true ? true : false)

    // 或直接 setPausedOf(row, false)
  }
  return t
}

const onPauseToggle = async (row) => {
  const k = makeKey(row)
  console.log('[End][paused][before]', k, 'isPaused=', isPausedOf(row))

  const t = await ensureRestored(row)   // 或 ensureStarted(row) 也行
  if (!t) return

  // ✅ 核心：一定要走後端 toggle，讓 is_pause 寫進 DB
  await t.toggleTimer()

  console.log('[End][paused][after]', k, 'isPaused=', t.isPaused.value)
}

const initialize = async () => {
  try {
    console.log("initialize()...");

    await listSocketServerIP();
    console.log("initialize, socket_server_ip:", socket_server_ip.value)

    // 使用 async/await 等待 API 請求完成，確保順序正確
    //let payload = {
    //  user_id: currentUser.value.empID,
    //  //history: history.value,
    //};
    await getMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID });

    await nextTick();
    console.log(
      '[End][timerElMap] after fetch keys=',
      Array.from(timerElMap.keys())
    )

    //debugRows('after fetch')

    await getCountMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID });

    // 為materials_and_assembles_by_user每個物件增加 pickEnd 屬性，初始為空陣列 []
    materials_and_assembles_by_user.value.forEach(item => {
      item.pickEnd = [];
    });

    //== timerDisplay用 ==
    await nextTick()

    // 把正確的時間 & 暫停狀態直接推到 <TimerDisplay />
    for (const row of materials_and_assembles_by_user.value) {
      //await ensureRestored(row, currentUser.value.empID)   // 還原「目前是否在跑、已經跑了幾秒」
      await ensureRestored(row);
    }
    //===

    await listUsers2();

  } catch (error) {
    console.error("Error during initialize():", error);
  }
};

const customFilter =  (value, query, item)  => {
  return value != null &&
    query != null &&
    typeof value === 'string' &&
    value.toString().toLocaleUpperCase().indexOf(query) !== -1
}

const handleBarCode = () => {
  if (bar_code.value.length !== 12) {
    console.warn('條碼長度不正確')
    return
  }

  console.log('處理條碼：', bar_code.value)
  let myBarcode = materials_and_assembles_by_user.value.find(m => m.order_num == bar_code.value);

  // 在這裡做條碼比對、查詢、上傳等邏輯
  if (myBarcode) {
    console.log('找到條碼對應項目:', myBarcode.id);

    // focus到對應項目的欄位
    focusItemField(myBarcode);
  } else {
    showSnackbar('找不到對應條碼資料！', 'red accent-2');
    console.warn('找不到對應條碼資料!')
  }
}

const focusItemField = async (item) => {
  console.log("focusItemField()...");

  await nextTick() // 確保 DOM 已更新
  // 找到外層 v-text-field DOM
  const wrapper = document.getElementById(`receiveQtyID-${item.id}-${item.assemble_id}`);
  if (wrapper) {
    // 聚焦到 v-text-field 本身
    console.log("wrapper ok...")
    wrapper.focus();

    // 往內找真正的 <input> 元素
    const input = wrapper.querySelector('input');
    if (input) {
      input.focus();

      // 模擬按下 Enter 鍵事件
      const enterEvent = new KeyboardEvent('keyup', {
        key: 'Enter',
        code: 'Enter',
        keyCode: 13,
        which: 13,
        bubbles: true,
      });
      input.dispatchEvent(enterEvent);
    }
  } else {
    console.warn(`找不到欄位: receiveQtyID-${item.index}`)
  }
}

const handlePopState = () => {
  // ✅ 正確方式：保留 Vue Router 的 state
  ////history.pushState(history.state, '', document.URL)
  //window.history.pushState(history.state, '', document.URL)
  // 重新把這一筆 entry 的 state 改回 Router 給的 state
  window.history.replaceState(window.history.state, '', document.URL);

  if (showBackWarning.value) {
    showSnackbar('後退功能已禁用，請使用頁面內的導航按鍵', 'red accent-2')
    showBackWarning.value = false
  }
}

/*
const checkReceiveQty = (item) => {
  console.log("checkReceiveQty(),", item);

  //item.receive_qty = Number(item.receive_qty || 0);
  const total = Number(item.receive_qty) || 0;            //完成數量

  //const temp = Number(item.must_receive_end_qty)          //應完成總數量
  // 20260813版
  const temp = Number(
    item.display_must_receive_end_qty
    ?? item.must_receive_end_qty
    ?? 0
  )
  //

  //const completed = Number(item.total_completed_qty_num)  //已完成總數量
  //const diff = Number(item.abnormal_qty)                  //廢料數量
  const tmp = temp

  if (total > tmp) {
    receive_qty_alarm.value = '完成數量錯誤!';
    item.tooltipVisible = true;     // 顯示 Tooltip
    setTimeout(() => {
      item.tooltipVisible = false;  // 2秒後隱藏 Tooltip
      item.receive_qty = '';        // 清空輸入欄位
    }, 2000);
    console.error('完成數量錯誤!');
  } else {
    item.tooltipVisible = false;
  }
};
*/

/*
// 20260908版
const checkReceiveQty = (item) => {
  console.log(
    "checkReceiveQty(),",
    item
  )

  // 本次輸入完成數量
  const completedQty = Number(
    item.receive_qty || 0
  )

  // 應完成總數量
  const mustReceiveQty = Number(
    item.display_must_receive_end_qty
    ?? item.must_receive_end_qty
    ?? 0
  )

  // 已完成總數量
  const alreadyCompletedQty = Number(
    item.total_completed_qty_num
    ?? item.total_completed_qty
    ?? 0
  )

  // 廢品數量
  const abnormalQty = Number(
    item.abnormal_qty || 0
  )

  // ------------------------------------------------------
  // 本次最多還可以完成：
  //
  // 應完成總數量
  // - 已完成總數量
  // - 廢品數量
  // ------------------------------------------------------
  const remainingQty = Math.max(
    mustReceiveQty -
    alreadyCompletedQty -
    abnormalQty,
    0
  )

  console.log(
    "[checkReceiveQty]",
    {
      mustReceiveQty,
      alreadyCompletedQty,
      abnormalQty,
      remainingQty,
      completedQty
    }
  )

  if (
    !Number.isFinite(completedQty) ||
    completedQty < 0 ||
    completedQty > remainingQty
  ) {
    receive_qty_alarm.value =
      `完成數量不可超過 ${remainingQty}!`

    item.tooltipVisible = true

    setTimeout(() => {
      item.tooltipVisible = false
      item.receive_qty = ''
    }, 2000)

    console.error(
      '完成數量錯誤!',
      {
        mustReceiveQty,
        alreadyCompletedQty,
        abnormalQty,
        remainingQty,
        completedQty
      }
    )

    return
  }

  item.tooltipVisible = false
}
*/
// 20260909版
const checkReceiveQty = (item) => {
  console.log(
    "checkReceiveQty(),",
    item
  )

  const completedQty = Number(
    item.receive_qty || 0
  )

  const mustReceiveQty = Number(
    item.display_must_receive_end_qty
    ?? item.must_receive_end_qty
    ?? 0
  )

  // 目前這一列可完成量，
  // 已經由後端計算完成，
  // 不可再扣 total_completed_qty / abnormal_qty
  const remainingQty = Math.max(
    mustReceiveQty,
    0
  )

  console.log(
    "[checkReceiveQty]",
    {
      mustReceiveQty,
      remainingQty,
      completedQty
    }
  )

  if (
    !Number.isFinite(completedQty) ||
    completedQty < 0 ||
    completedQty > remainingQty
  ) {
    receive_qty_alarm.value =
      `完成數量不可超過 ${remainingQty}!`

    item.tooltipVisible = true

    setTimeout(() => {
      item.tooltipVisible = false
      item.receive_qty = ''
    }, 2000)

    console.error(
      '完成數量錯誤!',
      {
        mustReceiveQty,
        remainingQty,
        completedQty
      }
    )

    return
  }

  item.tooltipVisible = false
}
//

/*
const onAbnormalQtyUpdate = (item, value) => {
  item.abnormal_qty = value;

  // 當 item.code = '109' 時，組裝途程, 自動同步到 item.isAssembleFirstAlarm_qty
  if (item.code === '109') {
    item.isAssembleFirstAlarm_qty = value;
  }

  // 保留原本的檢查邏輯
  checkAbnormalQty(item);
};
*/

/*
// 20260805版
const onAbnormalQtyUpdate = (
  item,
  value
) => {
  item.abnormal_qty = value

  if (item.code === '109') {
    item.isAssembleFirstAlarm_qty =
      value
  }

  // 輸入過程只驗證，不在每次輸入時扣數量
  checkAbnormalQty(item)
}
//
*/

/*
// 20260905版
const onAbnormalQtyUpdate = async (
  item,
  value
) => {
  item.abnormal_qty = value

  if (item.code === '109') {
    item.isAssembleFirstAlarm_qty =
      value
  }

  // 20260905：
  // 廢品數量調整為 0 時，
  // 立即清除廢品原因（畫面 + DB）
  if (Number(value || 0) === 0) {

    // 畫面立即清空
    item.scrap_message = ''

    try {
      await updateAssemble({
        assemble_id: item.assemble_id,
        record_name: 'scrap_message',
        record_data: '',
      })
    } catch (error) {
      console.error(
        'clear scrap_message error:',
        error
      )
    }
  }

  // 原本檢查邏輯
  checkAbnormalQty(item)
}
*/
// 20260906版
const onAbnormalQtyUpdate = async (item, value) => {
  if (!item) return

  item.abnormal_qty = value

  if (item.code === '109') {
    item.isAssembleFirstAlarm_qty =
      value
  }

  // 廢品數量輸入為 0
  // 畫面上的廢品原因立即清空
  //
  // DB 寫入統一由
  // commitAbnormalQtyPreview()
  // 在 Enter / blur 時處理
  if (Number(value || 0) === 0) {
    item.scrap_message = ''
  }

  // 原本驗證
  checkAbnormalQty(item)
}
//

/*
const checkAbnormalQty = (item) => {
  console.log("checkAbnormalQty(),", item);

  item.abnormal_qty = Number(item.abnormal_qty || 0);

  //const total = Number(item.receive_qty) + Number(item.abnormal_qty);
  const total = Number(item.abnormal_qty) || 0;   //異常數量
  const temp = Number(item.must_receive_end_qty) - Number(item.receive_qty);  //應完成數量 - 完成數量
  if (total > temp) {
    //console.log("total, temp, step1...");
    abnormal_qty_alarm.value = '廢品數量錯誤!';
    item.abnormal_tooltipVisible = true;     // 顯示 Tooltip
    setTimeout(() => {
      item.abnormal_tooltipVisible = false;  // 2秒後隱藏 Tooltip
      item.abnormal_qty = '';        // 清空輸入欄位
    }, 2000);
    console.error('廢品數量錯誤!');
  } else {
    item.abnormal_tooltipVisible = false;
  }
};
*/
// 20260805版
const checkAbnormalQty = (
  item
) => {
  if (!item) return

  console.log(
    'checkAbnormalQty()',
    item
  )

  const abnormalQty = Number(
    item.abnormal_qty || 0
  )

  /*
  const originalMustQty =
    getOriginalMustReceiveEndQty(item)

  const completedQty = Number(
    item.receive_qty || 0
  )

  const availableQty = Math.max(
    originalMustQty -
      completedQty,
    0
  )
  */

  /*
  // 20260908版
  const originalMustQty =
    getOriginalMustReceiveEndQty(item)

  const alreadyCompletedQty = Number(
    item.total_completed_qty_num
    ?? item.total_completed_qty
    ?? 0
  )

  const completedQty = Number(
    item.receive_qty || 0
  )

  const availableQty = Math.max(
    originalMustQty -
    alreadyCompletedQty -
    completedQty,
    0
  )
  //
  */

  // 20261126103, modify
  const originalTarget = Number(item.original_must_receive_end_qty ?? 0)
  const alreadyCompletedQty = Number(item.total_completed_qty_num ?? 0)
  const completedQty = Number(item.receive_qty || 0)

  const batchCapacity = originalTarget > 0
    ? originalTarget - alreadyCompletedQty
    : getOriginalMustReceiveEndQty(item)

  const availableQty = Math.max(batchCapacity - completedQty, 0)
  //

  if (
    !Number.isFinite(abnormalQty) ||
    abnormalQty < 0 ||
    abnormalQty > availableQty
  ) {
    abnormal_qty_alarm.value =
      '廢品數量錯誤!'

    item.abnormal_tooltipVisible =
      true

    setTimeout(() => {
      item.abnormal_tooltipVisible =
        false

      item.abnormal_qty = ''
    }, 2000)

    return
  }

  item.abnormal_tooltipVisible =
    false
}
//

const handleKeyDown = (event) => {
  const inputChar = event.key;

  const caps = event.getModifierState && event.getModifierState('CapsLock');
  console.log("CapsLock is: ", caps); // true when CapsLock is on

  // 允許左右方向鍵、backspace 和 delete 鍵
  if (['ArrowLeft', 'ArrowRight', 'Backspace', 'Delete'].includes(inputChar)) {
    return;
  }

  // 使用正規化運算式檢查是否為數字且長度不超過3
  if (!/^\d$/.test(inputChar)) {
    event.preventDefault();  // 阻止非數字輸入或超過長度的輸入
  }

  const inputValue = event.target.value || ''; // 確保 inputValue 是字符串

  // 檢查輸入的長度是否超過5，及輸入數字小於10000, 阻止多餘的輸入, 2025-07-02 modify
  if (inputValue.length > 5 && inputValue < 10000) {
    event.preventDefault();
    return;
  }

  // 偵測是否按下 Enter 鍵
  if (event.key === 'Enter' || event.keyCode === 13) {
    console.log('Return key pressed');
    // 如果需要，這裡可以執行其他操作，或進行額外的驗證
    //checkReceiveQty(event.target.item);  // 檢查接收數量的驗證
  }
};

const getStatusStyle = (status) =>{
  const colorMap = {
    0: '#ff0018',
    1: '#0000f9',
    2: '#669999',
    3: '#009acc',
    4: '#008018',
    5: '#86007d',
    6: '#ffa52c',
    7: '#008018',
  };

  return {
    color: colorMap[status],
    fontWeight: '600',
    fontSize: '12px',
  };
};

const getBtnStyle = (item) => {
  return {
    fontSize: '13px',
    fontWeight: '700',
    fontFamily: "'微軟正黑體', sans-serif",
    marginLeft: '0px !important',
    //paddingLeft: '4px',
    //paddingRright: '4px',
    background: computed(() => {
      if (item.process_step_code == 3) {
        return item.isAssembleFirstAlarm ? '#e8eaf6' : '#ff0000'
      } else {
        return item.alarm_enable ? '#e8eaf6' : '#ff0000'
      }
    }).value,

    color: computed(() => {
      if (item.process_step_code == 3) {
        return item.isAssembleFirstAlarm ? '#000' : '#fff'
      } else {
        return item.alarm_enable ? '#000' : '#fff'
      }
    }).value,
  }
}

//const setActive = (value) => {
//  toggle_exclusive.value = value;       // 設置當前活動按鈕
//  if (toggle_exclusive.value == 1) {
//    showMenu.value = true;
//    transport_message.value = '組裝料件人工送出'
//  } else {
//    showMenu.value = false;
//    transport_message.value = '組裝料件自動送出'
//  }
//}

const updateEmployeeFieldFromSelect = () => {
  console.log("更新 TextField: ", inputSelectEmployee.value);
  const selected = desserts2.value.find(emp => emp.emp_id === inputSelectEmployee.value);
  if (selected) {
    selectedEmployee.value = `${selected.emp_id} ${selected.emp_name}`;
    console.log("已更新選中員工: ", selectedEmployee.value);

    inputSelectEmployee.value = placeholderTextForEmployee.value;
  } else {
    selectedEmployee.value = ''; // 清空值，防止未選擇時顯示錯誤內容
  }

  // 確保 placeholder 保持靜態文字
  placeholderTextForEmployee.value = "請選擇員工";
};

// 根據輸入搜尋員工編號
const handleEmployeeSearch = () => {
  console.log("handleEmployeeSearch()...");

  let selected = desserts2.value.find(emp => emp.emp_id.replace(/^0+/, '') === selectedEmployee.value);
  if (selected) {
    selectedEmployee.value = `${selected.emp_id} ${selected.emp_name}`;
    console.log("已更新選中員工: ", selectedEmployee.value);

    inputSelectEmployee.value = placeholderTextForEmployee.value;
  } else {
    selectedEmployee.value = ''; // 清空值，防止未選擇時顯示錯誤內容
  }

  // 確保 placeholder 保持靜態文字
  placeholderTextForEmployee.value = "請選擇員工";
};

const isSelected = (item) => {
  // 安全檢查，確保 item 和 item.columns 存在
  if (!item || !item.columns || typeof item.columns.index === 'undefined') {
    return false; // 預設未被選中
  }
  return selectedItems.value.includes(item.columns.index); // 根據 columns.index 檢查是否被選中
};

const toggleSelect = (item) => {
  // 檢查是否已呼叫 AGV
  //if (isCallAGV.value) {
  //  showSnackbar('已呼叫 AGV，工單不能改變！', 'red accent-2');
  //  return;     // 不改變選擇狀態
  //}

  let nn = selectedItems.value.indexOf(item.columns.index);
  if (nn === -1) {
    selectedItems.value.push(item.columns.index);  // 若未選中，則添加 columns.index
  } else {
    selectedItems.value.splice(nn, 1);       // 若已選中，則移除 columns.index
  }
};

// 20260806版
const onClickTrans = async () => {
  await nextTick()      // 確保 DOM 是最新位置
  calcTransportRange()

  //if (toggle_exclusive.value == 1) {
  await  callForklift();
  //} else {
  //  callAGV();
  //}
};

const callForklift = async () => {
  /*
  console.log("callForklift()...");

  const selectedIdx = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
  if (selectedIdx.length === 0) {
    showSnackbar('請選擇送料的工單!', 'red accent-2');
    return;
  }
  if (isCallForklift.value) {
    showSnackbar('請不要重複按鍵!', 'red accent-2');
    return;
  }

  if (!selectedEmployee.value) {
    showSnackbar('請先選擇領料送出的員工!', 'red accent-2');
    return;
  }
  */
  //
    console.log(
    'callForklift()...',
    {
      isCallForklift:
        isCallForklift.value,

      selectedEmployee:
        selectedEmployee.value,

      selectedItems:
        [...selectedItems.value],
    }
  )

  // --------------------------------------------------------
  // 1. 真正執行中才阻擋
  // --------------------------------------------------------
  if (isCallForklift.value) {
    showSnackbar(
      '送料作業執行中，請勿重複按鍵!',
      'orange-darken-2'
    )

    return
  }

  // --------------------------------------------------------
  // 2. 先檢查送料員工
  // --------------------------------------------------------
  const employeeId = String(
    selectedEmployee.value || ''
  ).trim()

  if (!employeeId) {
    showSnackbar(
      '請先選擇送料的員工!',
      'red accent-2'
    )

    return
  }

  // --------------------------------------------------------
  // 3. 等待 checkbox 狀態完成同步
  // --------------------------------------------------------
  await nextTick()

  const selectedIdx = Array.isArray(
    selectedItems.value
  )
    ? [
        ...new Set(
          selectedItems.value
            .map(value => Number(value))
            .filter(
              value =>
                Number.isFinite(value)
            )
        ),
      ]
    : []

  if (selectedIdx.length === 0) {
    showSnackbar(
      '請選擇送料的工單!',
      'red accent-2'
    )

    return
  }

  // --------------------------------------------------------
  // 4. 驗證選取 index 確實找得到資料
  // --------------------------------------------------------
  const selectedRows =
    materials_and_assembles_by_user.value
      .filter(row =>
        selectedIdx.includes(
          Number(row.index)
        )
      )

  if (selectedRows.length === 0) {
    console.error(
      '[callForklift] 選取 index 找不到資料',
      {
        selectedIdx,
        rows:
          materials_and_assembles_by_user
            .value
            .map(row => ({
              index: row.index,
              id: row.id,
              assemble_id:
                row.assemble_id,
            })),
      }
    )

    showSnackbar(
      '選取資料已更新，請重新勾選工單!',
      'red accent-2'
    )

    selectedItems.value = []

    return
  }
  //

  // 所有前置驗證通過後才鎖定
  isCallForklift.value = true;

  try {
    console.log('trans_end 處理步驟1...');

    // 步驟1：更新各種狀態欄位（成品站 / 等待入庫 / 關閉組裝站顯示 / 堆高機標記 / must_allOk_qty）
    for (const idx of selectedIdx) {  // for_loop_a
      const rec = materials_and_assembles_by_user.value.find(kk => kk.index === idx);
      if (!rec) {
        console.warn('找不到資料，index =', idx);
        continue;
      }
      //const mid = rec.id;
      //const current_assemble_id = rec.assemble_id;
      const mid = Number(rec.id || 0)
      const current_assemble_id = Number(rec.assemble_id || 0)

      // 20260813 remove
      //await updateMaterialRecord({
      //  id: mid,
      //  show1_ok: 3,    // 成品站
      //  show2_ok: 6,    // 等待入庫作業
      //  show3_ok: 3,    // 等待組裝中
      //  //whichStation: 3 // 目標途程: 成品站
      //});
      //
      //await updateAssmbleDataByMaterialID({
      //  material_id: mid,
      //  delivery_qty: 0,
      //  record_name1: 'show1_ok',
      //  record_data1: 3,
      //  record_name2: 'show2_ok',
      //  record_data2: 10,
      //  record_name3: 'show3_ok',
      //  record_data3: 3               // 等待組裝中
      //});
      //

      // 堆高機搬運標記（第二段）
      await updateMaterial({
        id: mid,
        record_name: 'move_by_automatic_or_manual_2',
        record_data: false
      });

      //// 關閉組裝站顯示
      //await updateAssembleMustReceiveQtyByMaterialIDAndDate({
      //  material_id: mid,
      //  assemble_id: current_assemble_id,
      //  create_at: rec.create_at,
      //
      //  record_name: 'isAssembleStationShow',
      //  record_data: false
      //});
      //
      //await sendProcessToWarehouse({
      //  id: mid,
      //  assemble_id: current_assemble_id,
      //  mode: 'manual'
      //})
      //20260813版
      await sendProcessToWarehouse({
        id: mid,

        assemble_id:
          current_assemble_id,

        mode: 'manual',

        user_id:
          rec.process_user_id
          || rec.user_id
          || currentUser.value?.empID
          || '',

        process_type:
          Number(
            rec.process_type || 0
          ),
      })
      //

      // must_allOk_qty 以收料數為準（數值化）
      await updateMaterial({
        id: mid,
        record_name: 'must_allOk_qty',
        record_data: Number(rec.receive_qty) || 0
      });

    } //end for_loop_a

    console.log('agv_end 處理步驟2...');

    // 步驟2：建立 Process（成品區）＋ 完成數量/狀態寫回
    for (const idx of selectedIdx) {  // for_loop_b
      const rec = materials_and_assembles_by_user.value.find(kk => kk.index === idx);
      if (!rec) continue;

      await createProcess({
        //user_id: currentUser.value?.empID ?? '',
        user_id: selectedEmployee.value,
        //id: rec.id,
        id: Number(rec.id || 0),
        assemble_id: Number(rec.assemble_id || 0),
        process_type: 6 // 在成品區（堆高機）
      });
      console.log('步驟2-1...');

      await updateMaterial({
        id: rec.id,
        record_name: 'assemble_qty',
        record_data: Number(rec.delivery_qty) || 0
      });
      console.log('步驟2-2...');

      const total = (Number(rec.total_assemble_qty) || 0) + (Number(rec.delivery_qty) || 0);
      await updateMaterial({
        id: rec.id,
        record_name: 'total_assemble_qty',
        record_data: total
      });
      console.log('步驟2-3...');

      //await updateMaterial({
      //  id: rec.id,
      //  record_name: 'isAssembleStationShow',
      //  record_data: true
      //});
      console.log('步驟2-4...');
    } // end for_loop_b

    //// 插入延遲 3 秒
    //await delay(3000);

    // 20260806版
    // ✅ 送出成功後，前端立即移除已送出的列
    const selectedSet = new Set(selectedIdx)
    //const selectedSet = new Set(
    //  selectedRows.map(
    //    row => Number(row.index)
    //  )
    //)

    materials_and_assembles_by_user.value =
      materials_and_assembles_by_user.value.filter(
        row => !selectedSet.has(row.index)
      )

    selectedItems.value = [];
    selectedEmployee.value = null;   // 清空選擇員工

    if (localStorage.getItem('selectedItems')) {
      localStorage.removeItem('selectedItems');
    }

    // ✅ 再重新撈一次後端資料
    await getMaterialsAndAssemblesByUser({
      user_id: currentUser.value.empID
    });

    await nextTick();
    //

    // 清理選取
    //selectedItems.value = [];
    //selectedEmployee.value = null;   // 清空選擇員工
    //if (localStorage.getItem('selectedItems')) {
    //  localStorage.removeItem('selectedItems');
    //}
  } catch (err) {
    console.error('堆高機流程例外：', err);
    showSnackbar('堆高機流程執行失敗，請稍後再試', 'red accent-2');
  } finally {
    //// 一定要解鎖，避免按鈕被鎖死
    //await delay(3000);

    isCallForklift.value = false;
  } // end try_catch_finally

  ////待待
  //window.location.reload(true);   // true:強制從伺服器重新載入, false:從瀏覽器快取中重新載入頁面（較快，可能不更新最新內容,預設)
  //
  // 20260806 搬移至try {}最後
  /*
  // ✅ 送出成功後，前端立即移除已送出的列
  const selectedSet = new Set(selectedIdx)

  materials_and_assembles_by_user.value =
    materials_and_assembles_by_user.value.filter(
      row => !selectedSet.has(row.index)
    )

  selectedItems.value = []
  localStorage.removeItem('selectedItems')

  // ✅ 再重新撈一次後端資料
  await getMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID });
  await nextTick();
  */
  //
  //##
};


// 定義一個延遲函數
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

const updateItem2 = async (item) => {
  console.log("updateItem2(),", item);

  const temp = Number(item.must_receive_end_qty)          //應完成總數量
  const completed = Number(item.total_completed_qty_num)  //已完成總數量

  //item.receive_qty = temp - completed
  //item.receive_qty = temp

  // 檢查是否輸入了空白或 0
  if (!item.receive_qty || Number(item.receive_qty) === 0) {
    item.receive_qty = item.must_receive_end_qty || 0;
  }

  item.isError = true;              // 輸入數值正確後，重置 數字 為 紅色

  if (barcodeInput.value) {
    barcodeInput.value.focus();
  }
};

/*
const onClickEnd = async (item) => {
  console.log("PickReportForAssembleEnd, onClickEnd(), 按結束鍵", item);

  const remain = Number(item.must_receive_end_qty) || 0
  if (remain <= 0) {
    abnormal_qty_alarm.value = '目前無可扣減的完成數量。'
    item.abnormal_tooltipVisible = true
    setTimeout(() => { rawItem.abnormal_tooltipVisible = false }, 2000)
    return
  }

  item.receive_qty = Number(item.receive_qty || 0);

  // 檢查完成數量欄位是否為空白或輸入了0
  if ((!item.receive_qty || Number(item.receive_qty) === 0) &&
      ( item.abnormal_qty!=item.ask_qty)) {   //ask_qty:領取數量 ,2026-2-4新增
    receive_qty_alarm.value = '完成數量不可為空白或0!'
    item.tooltipVisible = true;     // 顯示 Tooltip 提示
    setTimeout(() => {
      item.tooltipVisible = false;  // 2秒後隱藏 Tooltip
      item.receive_qty = '';        // 清空完成數量欄位
    }, 2000);
    console.error('領取數量不可為空白或0!');
    return;
  }

  const q = Number(item.receive_qty || 0);

  if (!(await confirmRef.value.open({
    title: endTitle.value,
    message: endMessage.value,
    okText: '確定',
    cancelText: '取消',
  }))) return

  let test_alarm_message = item.alarm_message

  // 先凍結畫面要停住的毫秒值（優先用最後 tick；沒有就用初始）
  const k = makeKey(item)
  const lastMs = lastTickMsMap.get(k) ?? getInitialMs(item) ?? 0
  frozenMsMap.set(k, lastMs)

  const t = await ensureStarted(item)         // 確保有開始過（若沒開始會自動 start）
  console.log("t.processId.value:",t.processId.value)

  let myProcessId=t.processId?.value ?? null    //保存目前process id
  await t.closeProcess({
    receive_qty: q,
    alarm_enable: item.alarm_enable,
    isAssembleFirstAlarm: item.isAssembleFirstAlarm,

    //abnormal_qty: item.abnormal_qty,          // 2026-2-4 add

    alarm_message: test_alarm_message,
    assemble_id: item.assemble_id,
    elapsed_ms: lastMs
  });

  t.dispose()  // 再停止一切計時/回寫（避免之後還有 /dialog2UpdateProcessBegin）

  // 取得目前table data record 的 index, targetIndex
  const targetIndex = materials_and_assembles_by_user.value.findIndex(
    (kk) => kk.assemble_id === item.assemble_id
  );

  let current_assemble_id=materials_and_assembles_by_user.value[targetIndex].assemble_id
  let current_material_id=materials_and_assembles_by_user.value[targetIndex].id

  // 1-1.更新記錄, 完成數量
  let current_completed_qty= Number(item.receive_qty);
  console.log("current:", current_completed_qty, current_assemble_id)

  let payload = {
    assemble_id: current_assemble_id,
    record_name: 'completed_qty',
    record_data: current_completed_qty,
  };
  await updateAssemble(payload);

  let current_total_completed_qty=Number(item.total_completed_qty_num);   //組裝區完成數量的總數(已完成總數量)
  let total = current_total_completed_qty + current_completed_qty;
  item.total_completed_qty_num = total;

  item.total_completed_qty ='(' + total.toString().trim() + ')';

  // 1-2.記錄當前已完成總數量
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'total_completed_qty',
    record_data: total,
  };
  await updateAssemble(payload);

  // 新增完成數量與完成數量不同時, 新紀錄的應領取數量
  let d0 = Number(item.must_receive_end_qty)    // 應完成總數量
  let d1 = Number(item.receive_qty)             // 完成數量
  let d2 = Number(item.abnormal_qty)            // 廢料數量
  //let d2 = 0
  //if (item.input_abnormal_disable)
  //  d2 = Number(item.abnormal_qty)
  let difference = d0 - d1 - d2

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'abnormal_qty',
    record_data: d2,             //等待入庫作業
  };
  await updateAssemble(payload);

  if (difference != 0) {
    console.log("有difference...., difference,d0,d1,d2:", difference,d0,d1,d2)
    payload = {
      copy_id: current_assemble_id,
      pre_must_receive_qty: d1,
      must_receive_qty: difference,
      d1: d1,
    }
    await copyAssembleForDifference(payload);

    await reloadEndRowsAndRestoreTimers();

    debugRows('after fetch')
  }

  // 2.取得組裝區目前途程的show2_ok/show3_ok訊息類型(結束)
  //checkInputStr(item.assemble_work);

  // 3.更新組裝區目前途程的show2_ok狀態顯示訊息類型(結束)
  payload = {
    id: current_material_id,
    record_name: 'show2_ok',
    record_data: difference === 0 ? 5 : 4
  };
  await updateMaterial(payload);

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'show2_ok',
    record_data: 5,             //加工作業已完成
  };
  await updateAssemble(payload);

  // 4.更新組裝區目前途程的show3_ok狀態顯示訊息類型(結束)
  //payload = {
  //  id: current_material_id,
  //  record_name: 'show3_ok',
  //  record_data: outputStatus.value.step2
  //};
  //await updateMaterial(payload);

  //payload = {
  //  assemble_id: current_assemble_id,
  //  record_name: 'show3_ok',
  //  record_data: outputStatus.value.step2,
  //};
  //await updateAssemble(payload);

  // 5. 更新組裝區目前途程紀錄, 不能再輸入
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'input_end_disable',
    record_data: true,
  };
  await updateAssemble(payload);

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'input_abnormal_disable',
    record_data: true,
  };
  await updateAssemble(payload);

  //payload = {
  //  assemble_id: current_assemble_id,
  //  record_name: 'input_abnormal_disable',
  //  record_data: true,
  //};
  //await updateAssemble(payload);

  if (targetIndex !== -1) {
    materials_and_assembles_by_user.value[targetIndex] = {
      ...materials_and_assembles_by_user.value[targetIndex],
      receive_qty: current_completed_qty,
      completed_qty: current_completed_qty,
      total_completed_qty_num: total,
      total_completed_qty: '(' + total.toString().trim() + ')',
      input_end_disable: true,
      input_abnormal_disable: true,
      process_step_code: 0,
      //isAssembleStationShow: response || item.assemble_count == 1 ? true : item.isAssembleStationShow,
      isAssembleStationShow: false,
      end_report_done: false,
      show2_ok: 5,
    };
  }

  // 記錄當前完工生產結束時間
  let formattedStartTime = item.currentStartTime  //領料生產報工開始時間
  let endTime = new Date();                                                         // 記錄當前結束時間
  let formattedEndTime = formatDateTime(endTime); //完工生產報工結束時間
  periodTime.value = calculatePeriodTimeStr(formattedStartTime, formattedEndTime);  // 計算時間間隔
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'currentEndTime',
    record_data: formattedEndTime,
  };
  await updateAssemble(payload);

  // 記錄當前紀錄, 目前途程結束
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'process_step_code',
    record_data: 0,
  };
  await updateAssemble(payload);

  // 加工製程 結束時，判斷同一張工單、所有加工製程是否已經 全部結束，
  // 如果是(response: true)，就開放『加工區完成 / 可推車送出』；
  // 如果不是，就讓『下一個加工製程』接手，並調整工時狀態。」

  let response = await updateAssembleProcessStep({
    id: current_material_id,
    assemble_id: current_assemble_id,
  });
  console.log("確認是否為最後工序或只有1個工序...")
  console.log("response || item.assemble_count == 1", response, item.assemble_count)

  if (targetIndex !== -1) {
    materials_and_assembles_by_user.value[targetIndex] = {
      ...materials_and_assembles_by_user.value[targetIndex],
      process_step_code: 0,
      input_end_disable: true,
      input_abnormal_disable: true,
      isAssembleStationShow: !!response || item.assemble_count == 1,
      end_report_done: !!response || item.assemble_count == 1,
    };
  }

  if (response || item.assemble_count == 1) { //當前工單最終途程或當前工單只有1個途程(組裝)
    console.log("take ok...")

    console.log("step5-0...");

    if (targetIndex !== -1) {
      // 用 Vue 的方式確保觸發響應式更新
      materials_and_assembles_by_user.value[targetIndex] = {
        ...materials_and_assembles_by_user.value[targetIndex],
        isAssembleStationShow: true,
        //input_abnormal_disable: true,         // 廢料欄位唯讀
      };
    }

    console.log("step5-1...");

    payload = {
      process_id: myProcessId,
      record_name: 'normal_work_time',
      record_data: 3,                   // 正常工時, 且是最後工序
    };
    await updateProcessData(payload);
  } else {
    console.log("step5-2...");

    payload = {
      process_id: myProcessId,
      record_name: 'normal_work_time',
      record_data: 1,                   // 正常工時
    };
    await updateProcessData(payload);
  }

  // 20260730 add
  // ============================================================
  // 無論部分完成或全部完成，都重新取得 PEnd 資料。
  // 全部完成時，後端應回傳空陣列，PEnd 必須立即移除該列。
  // ============================================================
  await reloadEndRowsAndRestoreTimers()

  // 通知其他已開啟 PBegin／PEnd 的使用者刷新
  socket.value?.emit(
    'process-end-completed',
    {
      material_id:
        Number(current_material_id),

      assemble_id:
        Number(current_assemble_id),

      process_type:
        Number(
          item.process_type ||
          item.process_step_code ||
          0
        ),

      order_num:
        item.order_num,

      completed_by:
        currentUser.value?.empID || ''
    }
)

  //待待
  //window.location.reload(true);   // true:強制從伺服器重新載入, false:從瀏覽器快取中重新載入頁面（較快，可能不更新最新內容,預設)
};
*/
// 20260805版
const onClickEnd = async (item) => {
  console.log(
    "PickReportForProcessEnd, onClickEnd()",
    item
  )

  /*
  const completedQty = Number(
    item.receive_qty || 0
  )

  if (
    !Number.isFinite(completedQty) ||
    completedQty <= 0
  ) {
    receive_qty_alarm.value =
      "完成數量不可為空白或0!"
  */
  // 20261126版, modify
  const completedQty = Number(item.receive_qty || 0)
  const scrapQty = Number(item.abnormal_qty || 0)

  if (
    !Number.isInteger(completedQty) ||
    !Number.isInteger(scrapQty) ||
    completedQty < 0 ||
    scrapQty < 0 ||
    (completedQty === 0 && scrapQty === 0)
  ) {
    receive_qty_alarm.value =
      "完成數量與廢品數量須為非負整數，且至少一項大於 0!"
  //

    item.tooltipVisible = true

    setTimeout(() => {
      item.tooltipVisible = false
      item.receive_qty = ""
    }, 2000)

    return
  }

  /*
  const mustReceiveQty = Number(
    item.must_receive_end_qty || 0
  )
  */
  // 20260813版
  // ------------------------------------------------------
  // 應完成總數量：
  // 優先使用後端提供的顯示/原始總量。
  //
  // 例如：
  // 原始 120，但舊 assemble.must_receive_end_qty=116，
  // 畫面已修正顯示 120。
  // 部分完成差額必須用 120 計算，不能再用舊 116。
  // ------------------------------------------------------
  /*
  const mustReceiveQty = Number(
    item.display_must_receive_end_qty
    ?? item.must_receive_end_qty
    ?? 0
  )
  //

  const abnormalQty = Number(
    item.abnormal_qty || 0
  )

  if (
    completedQty + abnormalQty >
    mustReceiveQty
  ) {
    receive_qty_alarm.value =
      "完成數量與廢料數量不可超過應完成數量!"

    item.tooltipVisible = true

    setTimeout(() => {
      item.tooltipVisible = false
    }, 2000)

    return
  }
  */
  // 20260908版
  const mustReceiveQty = Number(
    item.display_must_receive_end_qty
    ?? item.must_receive_end_qty
    ?? 0
  )

  // 已完成總數量
  const alreadyCompletedQty = Number(
    item.total_completed_qty_num
    ?? item.total_completed_qty
    ?? 0
  )

  // 廢品數量
  const abnormalQty = Number(
    item.abnormal_qty || 0
  )

  // 20261126版, add
  const originalTarget = Number(item.original_must_receive_end_qty ?? 0)

  const batchCapacity = originalTarget > 0
    ? Math.max(originalTarget - alreadyCompletedQty, 0)
    : getOriginalMustReceiveEndQty(item)

  const isScrapOnlyEnd =
    completedQty === 0 &&
    Number.isInteger(abnormalQty) &&
    abnormalQty > 0 &&
    abnormalQty === batchCapacity
  //

  // 本次最多可完成數量
  //const remainingQty = Math.max(
  //  mustReceiveQty -
  //  alreadyCompletedQty -
  //  abnormalQty,
  //  0
  //)
  // 20260909版
  const remainingQty = Math.max(
    mustReceiveQty,
    0
  )
  //

  console.log(
    "[onClickEnd] 完成數量檢查",
    {
      mustReceiveQty,
      alreadyCompletedQty,
      abnormalQty,
      remainingQty,
      completedQty
    }
  )

  if (
    completedQty > remainingQty
  ) {
    receive_qty_alarm.value =
      `完成數量不可超過 ${remainingQty}!`

    item.tooltipVisible = true

    setTimeout(() => {
      item.tooltipVisible = false
    }, 2000)

    return
  }
  //

  // 必須在 process_step_code 改成 0 前保存
  const completedProcessType = Number(
    item.process_type ||
    item.process_step_code ||
    0
  )

  if (completedProcessType <= 0) {
    console.error(
      "[onClickEnd] 找不到原始 process_type",
      item
    )

    showSnackbar("製程資料不完整，請重新整理後再試!", "red accent-2")

    return
  }

  const confirmed =
    await confirmRef.value?.open({
      title: endTitle.value,
      message: endMessage.value,
      okText: "確定",
      cancelText: "取消",
    })

  if (!confirmed) return

  const materialId = Number(
    item.material_id ||
    item.id ||
    0
  )

  const assembleId = Number(
    item.assemble_id || 0
  )

  if (
    materialId <= 0 ||
    assembleId <= 0
  ) {
    showSnackbar(
      "資料不完整，缺少工單或製程編號!",
      "red accent-2"
    )

    return
  }

  // 防止重複按結束
  if (item.__ending) return
  item.__ending = true

  let timerController = null
  let processId = Number(
    item.process_id || 0
  )

  try {
    // 20261126版, add
    if (isScrapOnlyEnd) {
      if (processId <= 0) {
        throw new Error("找不到原加工紀錄，請重新整理後再試")
      }

      const scrapSaved = await commitAbnormalQtyPreview(item)
      if (scrapSaved !== true) {
        throw new Error("廢品數量未儲存，無法結束加工紀錄")
      }
    }
    //

    // ======================================================
    // 1. 凍結目前畫面計時
    // ======================================================
    const timerKey = makeKey(item)

    const elapsedMs =
      lastTickMsMap.get(timerKey) ??
      getInitialMs(item) ??
      0

    frozenMsMap.set(
      timerKey,
      elapsedMs
    )

    // ======================================================
    // 2. 確保 Process 存在，並關閉目前員工的 Process
    // ======================================================
    //timerController =
    //  await ensureStarted(item)
    //
    // 20261126版, modify
    timerController = isScrapOnlyEnd
      ? await ensureRestored(item, true)
      : await ensureStarted(item)

    if (
      isScrapOnlyEnd &&
      Number(timerController?.processId?.value ?? 0) !== processId
    ) {
      throw new Error("無法取得原加工紀錄，請重新整理後再試")
    }
    //

    processId = Number(
      timerController?.processId?.value ||
      processId ||
      0
    )

    //await timerController.closeProcess({
    // 20261126版, modify
    const closeResult = await timerController.closeProcess({
      receive_qty:
        completedQty,

      scrap_only_end: isScrapOnlyEnd, // 20261126版, add

      alarm_enable:
        item.alarm_enable,

      isAssembleFirstAlarm:
        item.isAssembleFirstAlarm,

      alarm_message:
        item.alarm_message || "",

      assemble_id:
        assembleId,

      elapsed_ms:
        elapsedMs,
    })

    //timerController.dispose?.()
    // 20261126版, modify
    if (closeResult?.success !== true) {
      throw new Error(closeResult?.message || "加工紀錄關閉失敗")
    }

    timerController.dispose?.()

    if (isScrapOnlyEnd) {
      await reloadEndRowsAndRestoreTimers()
      showSnackbar("全數報廢，本筆加工紀錄已結束", "green")
      return
    }
    //

    // ======================================================
    // 3. 更新完成數量
    // ======================================================
    //const previousTotal = Number(
    //  item.total_completed_qty_num ||
    //  0
    //)
    //
    //const newTotal =
    //  previousTotal + completedQty
    /*
    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "completed_qty",

      record_data:
        completedQty,
    })

    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "total_completed_qty",

      record_data:
        newTotal,
    })
    */
    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "abnormal_qty",

      record_data:
        abnormalQty,
    })

    // ======================================================
    // 4. 計算是否還有剩餘數量
    // ======================================================

    // 20260827版
    console.log(
      "[PEnd difference DEBUG]",
      {
        order_num: item.order_num,
        material_id: materialId,
        assemble_id: assembleId,

        must_receive_qty:
          item.must_receive_qty,

        must_receive_end_qty:
          item.must_receive_end_qty,

        display_must_receive_end_qty:
          item.display_must_receive_end_qty,

        ask_qty:
          item.ask_qty,

        total_completed_qty_num:
          item.total_completed_qty_num,

        completedQty,
        abnormalQty,
        mustReceiveQty,

        difference:
          mustReceiveQty -
          completedQty -
          abnormalQty,
      }
    )
    //

    //const difference =
    //  mustReceiveQty -
    //  completedQty -
    //  abnormalQty
    // 20260909版
    const difference = mustReceiveQty - completedQty

    if (difference < 0) {
      throw new Error(
        "完成數量加廢料數量超過應完成數量"
      )
    }

    // 部分完成時，保留剩餘數量
    /*
    if (difference > 0) {
      await copyAssembleForDifference({
        copy_id:
          assembleId,

        pre_must_receive_qty:
          completedQty,

        must_receive_qty:
          difference,

        d1:
          completedQty,
      })
    }
    */
    // 20260813版
    let remainingAssembleId = 0

    /*
    if (difference > 0) {
      const copyResp =
        await copyAssembleForDifference({
          copy_id: assembleId,

          pre_must_receive_qty:
            completedQty,

          must_receive_qty:
            difference,

          d1:
            completedQty,
        })

      const copyData =
        copyResp?.data ?? copyResp

      const newIds =
        Array.isArray(
          copyData?.assemble_data
        )
          ? copyData.assemble_data
          : []

      remainingAssembleId =
        Number(
          newIds[0] || 0
        )

      console.log(
        '[partial end]',
        {
          completedQty,
          difference,
          remainingAssembleId,
        }
      )
    }
    */
    // 20260827版
    const copyResp =
      await copyAssembleForDifference({
        copy_id:
          assembleId,

        completed_qty:
          completedQty,

        abnormal_qty:
          abnormalQty,

        // 僅供 debug，
        // 後端不得把這個當真正剩餘量
        frontend_difference:
          difference,
      })

    const copyData =
      copyResp?.data ?? copyResp

    const remainingQty =
      Number(
        copyData?.remaining_qty || 0
      )

    remainingAssembleId =
      Number(
        copyData?.assemble_data?.[0] || 0
      )

    console.log(
      "[partial end backend result]",
      {
        frontendDifference:
          difference,

        remainingQty,

        remainingAssembleId,
      }
    )
    //

    // ======================================================
    // 5. 更新 Material / Assemble 狀態
    // ======================================================
    /*
    await updateMaterial({
      id:
        materialId,

      record_name:
        "show2_ok",

      record_data:
        difference === 0
          ? 5
          : 4,
    })
    */
    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "show2_ok",

      record_data:
        5,
    })

    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "input_disable",

      record_data:
        true,
    })

    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "input_end_disable",

      record_data:
        true,
    })

    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "input_abnormal_disable",

      record_data:
        true,
    })

    const formattedEndTime =
      formatDateTime(
        new Date()
      )

    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "currentEndTime",

      record_data:
        formattedEndTime,
    })

    // 最後才將目前工序改為 0
    await updateAssemble({
      assemble_id:
        assembleId,

      record_name:
        "process_step_code",

      record_data:
        0,
    })

    // ======================================================
    // 6. 後端判斷是否所有加工工序均完成
    //
    // 後端全部完成時也會：
    // - 將資料改為待送出
    // - 關閉其他員工殘留的 P_Process
    // ======================================================
    const stepResult =
      await updateAssembleProcessStep({
        id:
          materialId,

        assemble_id:
          assembleId,
      })

    console.log(
      "[onClickEnd] updateAssembleProcessStepP:",
      stepResult
    )

    //const allStepsCompleted =
    //  stepResult?.status === true ||
    //  stepResult === true ||
    //  Number(item.assemble_count) === 1
    //
    const stepData =
      stepResult?.data ??
      stepResult ??
      {}

    const allStepsCompleted =
      //stepData?.status === true
      stepData?.all_steps_completed === true ||
      (
        stepData?.all_steps_completed ===
          undefined &&
        stepData?.status === true
      )

    console.log(
      '[onClickEnd] stepData',
      stepData
    )

    //
    // ======================================================
    // 依後端判斷整張加工單是否全部完成
    //
    // 全部完成：show2_ok = 5，進入待送出
    // 尚有下一工序：show2_ok = 3，回到 PBegin 等待開始
    // ======================================================
    await updateMaterial({
      id:
        materialId,

      record_name:
        "show2_ok",

      record_data:
        allStepsCompleted
          ? 5
          : 3,
    })
    //

    // ======================================================
    // 7. 更新正常工時類型
    // ======================================================
    if (processId > 0) {
      await updateProcessData({
        process_id:
          processId,

        record_name:
          "normal_work_time",

        record_data:
          allStepsCompleted
            ? 3
            : 1,
      })
    }

    // ======================================================
    // 8. 先重新讀取後端資料
    //
    // Socket 發送失敗，不應影響真正的完工結果。
    // ======================================================
    await reloadEndRowsAndRestoreTimers()

    // 20260813版 add
    // 完工後清除舊的送出勾選。
    // 避免 selectedItems/localStorage 殘留，
    // 被 station3_trans_end 誤認成待搬運工單。
    selectedItems.value = []

    localStorage.removeItem(
      'selectedItems'
    )
    //

    showSnackbar(allStepsCompleted
        ? "加工完成，已轉為待送出!"
        : stepData?.next_assemble_id
          ? "本工序完成，下一道工序已開放!"
          : "本工序已完成!",
      "green"
    )
    /*
    // ======================================================
    // 9. 最後才送 Socket
    //
    // 使用 socket.value.id，不使用未宣告的 socketClientId。
    // Socket 即使失敗，也不顯示「完成失敗」。
    // ======================================================
    try {
      socket.value?.emit(
        "process-end-completed",
        {
          material_id:
            materialId,

          assemble_id:
            assembleId,

          process_type:
            completedProcessType,

          process_id:
            processId,

          order_num:
            String(
              item.order_num || ""
            ),

          user_id:
            String(
              currentUser.value?.empID ||
              ""
            ),

          completed_by:
            String(
              currentUser.value?.empID ||
              ""
            ),

          client_id:
            String(
              socket.value?.id || ""
            ),
        }
      )
    } catch (socketError) {
      // Socket 同步失敗不能推翻資料庫已完成的結果
      console.error(
        "[onClickEnd] Socket emit 失敗",
        socketError
      )
    }
    */
  } catch (error) {
    console.error(
      "[onClickEnd] 完成加工失敗:",
      error
    )

    showSnackbar(
      error?.response?.data?.message ||
      error?.response?.data?.error ||
      error?.message ||
      "完成失敗!",
      "red accent-2"
    )

    // 發生錯誤後重新讀取資料庫，
    // 避免畫面停在半更新狀態
    try {
      await reloadEndRowsAndRestoreTimers()
    } catch (reloadError) {
      console.error(
        "[onClickEnd] 錯誤後重新載入失敗",
        reloadError
      )
    }
  } finally {
    item.__ending = false
  }
}

/*
const reloadEndRowsAndRestoreTimers = async () => {
  await getMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID })

  await nextTick();
  console.log(
    '[End][timerElMap] after fetch keys=',
    Array.from(timerElMap.keys())
  )

  await getCountMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID })

  await nextTick();

  // 讓 End 畫面每一列都能「還原目前是否在跑、已跑幾秒」
  //for (const row of materials_and_assembles_by_user.value) {
  //  await ensureRestored(row)
  //}

  //for (const row of materials_and_assembles_by_user.value || []) {
  for (const row of materials_and_assembles_by_user.value) {
    // 只同步：已開始(有 begin_time 或 process_id) 且未結束 的列
    //const started = !!(row.begin_time || row.process_id)
    //const closed  = isRowClosed(row);

    //if (started && !closed) {
    //if (!closed) {
      //await ensureRestored(row, currentUser.value.empID);
      await ensureRestored(row);
    //}
  }
}
*/
//
const reloadEndRowsAndRestoreTimers = async () => {
  const result =
    await getMaterialsAndAssemblesByUser({
      user_id: currentUser.value?.empID || ''
    })

  const rows = result?.materials_and_assembles_by_user

  // API 回傳空資料時，不能保留上一次畫面資料
  /*
  if (Array.isArray(rows)) {
    materials_and_assembles_by_user.value = rows
  } else if (
    result?.status === false
  ) {
    materials_and_assembles_by_user.value = []
  }
  */
  //
  if (Array.isArray(rows)) {

    // ==========================================================
    // 保存每一列第一次載入時的原始應完成數量
    // 後續預覽只能讀這裡，不能讀畫面已修改的 must_receive_end_qty
    // ==========================================================
    for (const row of rows) {

      const key = makeMustQtyKey(row)

      if (!originalMustReceiveEndQtyMap.has(key)) {

        const originalQty = Number(
          row.must_receive_end_qty || 0
        )

        if (originalQty > 0) {
          originalMustReceiveEndQtyMap.set(
            key,
            originalQty
          )
        }
      }
    }

    materials_and_assembles_by_user.value =
      rows
  }
  //

  // 移除不存在列的 Timer 狀態
  const validKeys = new Set(
    (
      materials_and_assembles_by_user.value ||
      []
    ).map(row => makeKey(row))
  )

  for (
    const [key, timer]
    of timerMap.entries()
  ) {
    if (!validKeys.has(key)) {
      timer?.dispose?.()
      timerMap.delete(key)
      timerElMap.delete(key)
      timerRefMap.delete(key)
      restoredKeys.delete(key)
      frozenMsMap.delete(key)
      pausedMap.delete(key)
      lastTickMsMap.delete(key)
    }
  }

  await getCountMaterialsAndAssemblesByUser({
    user_id:
    currentUser.value?.empID || ''
  })

  await nextTick()

  for (const row of (
      materials_and_assembles_by_user.value ||
      []
    )
  ) {
    await ensureRestored(row)
  }
}
//

const onClickAbnormal = async (rawItem) => {
  if (abnormalBusy) return
  abnormalBusy = true

  // 先做快照，避免中途 reactive 變動
  const item = { ...rawItem }

  try {
    console.log("onClickAbnormal(), 組裝異常資料:", item)

    // ===== 1) 基本驗證 =====
    const parsedQty = Number(item.abnormal_qty)
    if (!Number.isFinite(parsedQty) || parsedQty <= 0) {
      abnormal_qty_alarm.value = '異常數量不可為空白或 0！'
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => { rawItem.abnormal_tooltipVisible = false; rawItem.abnormal_qty = '' }, 2000)
      console.error('異常數量不可為空白或 0！')
      return
    }

    // 取 assemble/material 的識別
    const list = materials_and_assembles_by_user.value || []
    const targetIndex = list.findIndex(kk => kk.assemble_id === item.assemble_id)

    // 安全取得 id（targetIndex=-1 也能跑）
    const current_assemble_id = targetIndex !== -1
      ? list[targetIndex].assemble_id
      : (item.assemble_id ?? item.id)
    const current_material_id = targetIndex !== -1
      ? list[targetIndex].id
      : (item.id ?? item.material_id)

    if (!current_assemble_id || !current_material_id) {
      abnormal_qty_alarm.value = '系統資料不完整（缺少組裝/訂單識別），請重整後再試。'
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => { rawItem.abnormal_tooltipVisible = false }, 2000)
      console.error('缺少 assemble_id 或 material_id')
      return
    }

    /*
    // ===== 1.x) 先把「目前這一筆檢驗製程」的計時 & process 關掉（關鍵）=====
    // 只處理「檢驗」那個 step，避免去動到別筆
    if (item.process_step_code === 2 || String(item.assemble_work || '').includes('B110')) {
      //// 1) 先凍結當下畫面上的毫秒值（End.vue 那顆 Timer 要停住）
      //const frozenMs = freezeRowTimer(rawItem)

      //// 2) 確保有一個 process 存在（如果還沒開始會幫你建一筆）
      //const t = await ensureStarted(rawItem)
      //const myProcessId = t.processId?.value ?? null
      //console.log('onClickAbnormal, processId=', myProcessId)

      //// 3) 計算這一筆檢驗實際「正常完成數量」（= 應結 - 異常）
      //const must  = Number(item.must_receive_end_qty) || 0
      //const abQty = parsedQty
      //const goodQty = Math.max(must - abQty, 0)

      //// 4) 關閉這一筆檢驗製程（後端寫 end_time / elapsed_time 等）
      //await t.closeProcess({
      //  receive_qty: goodQty,             // 正常完成的數量
      //  alarm_enable: false,              // 視為異常結束
      //  isAssembleFirstAlarm: true,
      //  alarm_message: item.alarm_message || '',
      //  assemble_id: item.assemble_id,
      //  elapsed_ms: frozenMs,             // 用剛剛凍結的時間
      //})

      //// 5) 關閉後把本地 timer / 自動更新都停掉，避免殘留影響其它列
      //t.dispose?.()
    }
    */

    // ===== 2) 夾限 & 計算新值 =====
    //const remain = Number(item.must_receive_end_qty) || 0
    //
    // 使用預覽前保存的原始應完成數量。
    // 不可使用已預覽扣減後的 item.must_receive_end_qty。
    //const originalMustQty = Number(
    //  item.__originalMustReceiveEndQty ??
    //  item.must_receive_end_qty ??
    //  0
    //)
    const originalMustQty =
    getOriginalMustReceiveEndQty(
      rawItem
    )

    const remain = originalMustQty
    //

    if (remain <= 0) {
      abnormal_qty_alarm.value = '目前無可扣減的完成數量。'
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => { rawItem.abnormal_tooltipVisible = false }, 2000)
      return
    }

    //const abnormalQty = Math.min(parsedQty, remain) // 不超過剩餘
    //const newRemain = Math.max(0, remain - abnormalQty)
    //
    const abnormalQty = Number(rawItem.abnormal_qty || 0)
    const newRemain = Math.max(originalMustQty - abnormalQty, 0)
    //

    console.log("注意, 注意, newRemain:", newRemain)
    if (abnormalQty !== parsedQty) {
      abnormal_qty_alarm.value = `異常數量自動調整為 ${abnormalQty}（不可超過剩餘 ${remain}）。`
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => { rawItem.abnormal_tooltipVisible = false }, 2000)
    }

    // ===== 3) UI 樂觀更新（一次到位，避免前後不一致）=====
    const optimisticRow = {
      ...(targetIndex !== -1 ? list[targetIndex] : rawItem),
      alarm_enable: false,                  // 異常 → 鈴鐺關
      input_abnormal_disable: true,         // 異常欄位唯讀
      abnormal_qty: abnormalQty,            // 顯示夾限後數量
      must_receive_end_qty: newRemain,      // 扣掉異常數量
    }
    if (targetIndex !== -1) {
      materials_and_assembles_by_user.value[targetIndex] = optimisticRow
      console.log("注意, 注意, newRemain:", materials_and_assembles_by_user.value[targetIndex])
    } else {
      Object.assign(rawItem, optimisticRow)
    }

    // ===== 4) 後端更新（盡量併發）=====
    // A. 先把 alarm 與 material 狀態落地（你的語意：true=正常、false=異常）
    await Promise.all([
      updateAssemble({ assemble_id: current_assemble_id, record_name: 'alarm_enable', record_data: false }),
      updateMaterial({ id: current_material_id, record_name: 'isAssembleAlarm', record_data: false }),
    ])

    console.log("after 注意, 注意, newRemain:", newRemain)

    // B. 寫入異常數量 / 鎖住異常欄位 / 更新剩餘
    await Promise.all([
      updateAssemble({ assemble_id: current_assemble_id, record_name: 'abnormal_qty', record_data: abnormalQty }),
      updateAssemble({ assemble_id: current_assemble_id, record_name: 'input_abnormal_disable', record_data: true }),
      updateAssemble({ assemble_id: current_assemble_id, record_name: 'must_receive_end_qty', record_data: newRemain }),
    ])

    // C. 產生異常返工/補料單位的「新組裝」應領取數
    //await copyNewAssemble({
    //  copy_id: current_assemble_id,
    //  must_receive_qty: abnormalQty,
    //  must_receive_end_qty: newRemain,
    //})
    //
    await copyNewAssemble({
      copy_id: current_assemble_id,

      // 返工領取量
      must_receive_qty: abnormalQty,

      // 返工應完成量也應是異常量
      must_receive_end_qty: abnormalQty,
    })
    //

    //// ===== 5) 重新拉資料（避免與後端飄移）=====
    //await Promise.all([
    //  getMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID }),
    //  getCountMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID }),
    //])

    //// ===== 6) == TimerDisplay 用 ==（你補的段落）=====
    //await nextTick()
    //for (const row of materials_and_assembles_by_user.value) {
    //  await ensureRestored(row)   // 還原「目前是否在跑、已經跑了幾秒」
    //}

    // ✅ 新的 row 產生後：立刻重撈一次，並 restore timers
    await reloadEndRowsAndRestoreTimers();
    debugRows('after abnormal fetch')

    await nextTick()
    debugTimerMounts()
  } catch (err) {
    console.error('onClickAbnormal 發生錯誤：', err)
    // 簡單回滾策略：重新拉資料覆蓋本地樂觀更新
    await Promise.all([
      getMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID }),
      getCountMaterialsAndAssemblesByUser({ user_id: currentUser.value.empID }),
    ])

    await nextTick();
    console.log(
      '[End][timerElMap] after fetch keys=',
      Array.from(timerElMap.keys())
    )

    //debugRows('after abnormal fetch when error')

    abnormal_qty_alarm.value = '提交異常失敗，請稍後再試或聯絡系統管理員。'
    rawItem.abnormal_tooltipVisible = true
    setTimeout(() => { rawItem.abnormal_tooltipVisible = false }, 2000)
  } finally {
    // 清空輸入避免殘值
    rawItem.abnormal_qty = ''
    abnormalBusy = false
  }
}

const checkInputStr = (inputStr) => {
  console.log("checkInputStr(),", inputStr)

  if (inputStr.includes('109')) {             //組裝 開始/結束
    outputStatus.value = { step1: 4, step2: 5, };
  } else if (inputStr.includes('106')) {      //雷射 開始/結束
    outputStatus.value = { step1: 8, step2: 9 };
  } else if (inputStr.includes('110')) {      //檢驗 開始/結束
    outputStatus.value = { step1: 6, step2: 7 };
  } else {
    outputStatus.value = { step1: null, step2: null };  // 無匹配時清空結果
  }
  console.log("outputStatus:", outputStatus.value);
};

// 計算兩個時間字串的差值，返回格式化的時間差
const calculatePeriodTimeStr = (startTime, endTime) => {
  const startDate = new Date(startTime);
  const endDate = new Date(endTime);

  // 確保 startTime 和 endTime 都有效
  //if (isNaN(startDate) || isNaN(endDate)) {
  //  return '無效的時間格式';
  //}

  // 計算毫秒差異
  const diffInMs = endDate - startDate;

  // 計算天、時、分、秒
  const diffInSeconds = Math.floor(diffInMs / 1000);
  const days = Math.floor(diffInSeconds / (24 * 60 * 60));
  const hours = Math.floor((diffInSeconds % (24 * 60 * 60)) / (60 * 60));
  const minutes = Math.floor((diffInSeconds % (60 * 60)) / 60);
  const seconds = diffInSeconds % 60;

  // 將時間差格式化為字串
  return `${days} 天, ${hours} 小時, ${minutes} 分鐘, ${seconds} 秒`;
};

// 計算兩個時間之間的間隔，並以 hh:mm:ss 格式返回
const calculatePeriodTime = (start, end) => {
  const diffMs = end - start;                         // 差異時間（毫秒）
  const diffSeconds = Math.floor(diffMs / 1000);      // 轉換為秒

  const hours = Math.floor(diffSeconds / 3600);
  const minutes = Math.floor((diffSeconds % 3600) / 60);
  const seconds = diffSeconds % 60;

  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
};

const formatDateTime = (date) => {
  if (!date || !(date instanceof Date)) {
    console.error("Invalid date passed to formatDateTime:", date);
    return 'Invalid Date';
  }

  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, '0');  // 月份是從0開始的，所以加1
  const dd = String(date.getDate()).padStart(2, '0');
  const hh = String(date.getHours()).padStart(2, '0');
  const min = String(date.getMinutes()).padStart(2, '0');
  const ss = String(date.getSeconds()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd} ${hh}:${min}:${ss}`;
};

const showSnackbar = (message, color) => {
  snackbar_info.value = message;
  snackbar_color.value = color;
  snackbar.value = true;
};

const checkTextEditField = (focused, item) => {
  if (!focused) { // 當失去焦點時
    console.log("checkTextEditField()...");

    console.log("離開 focus");
    if (item.receive_qty === '' || item.receive_qty === null || item.receive_qty === undefined) {
      item.receive_qty = 0;
    }

    //if (item.receive_qty.trim().length == 0)
    //  item.receive_qty =0;
    // 檢查 item.pickBegin 是否為空陣列
    /*
    if (item.pickEnd.length == 0) {
      item.receive_qty = 0; // 若為空陣列，設置 item.receive_qty 為 0
    } else {
      // 若不是空陣列，將最後一筆值 assign 給 item.receive_qty
      item.receive_qty = item.pickEnd[item.pickEnd.length - 1];
    }
    */
  //}
  } else {
    console.log("進入 focus");
    if (item.receive_qty === 0 || item.receive_qty === '0') {
      item.receive_qty = '';
    }
  }
};

/*
const checkAbnormalField = (focused, item) => {
  if (!focused) { // 當失去焦點時
    console.log("checkAbnormalField()...");

    console.log("離開 focus");
    if (item.abnormal_qty === '' || item.abnormal_qty === null || item.abnormal_qty === undefined) {
      item.abnormal_qty = 0;
    }

  } else {
    console.log("進入 focus");
    if (item.abnormal_qty === 0 || item.abnormal_qty === '0') {
      item.abnormal_qty = '';
    }
  }
};
*/
// 20260805版
/*
const checkAbnormalField = (
  focused,
  item
) => {
  if (!item) return

  if (focused) {
    console.log(
      'checkAbnormalField(): 進入 focus'
    )

    // 只在 Map 尚未保存時，保存目前資料庫原始值。
    getOriginalMustReceiveEndQty(item)

    if (
      item.abnormal_qty === 0 ||
      item.abnormal_qty === '0'
    ) {
      item.abnormal_qty = ''
    }

    return
  }

  console.log(
    'checkAbnormalField(): 離開 focus'
  )

  if (
    item.abnormal_qty === '' ||
    item.abnormal_qty === null ||
    item.abnormal_qty === undefined
  ) {
    item.abnormal_qty = 0
  }

  commitAbnormalQtyPreview(item)
}
*/

/*
const checkAbnormalField = async (
  focused,
  item
) => {
  if (!item) return

  if (focused) {
    if (
      item.abnormal_qty === 0 ||
      item.abnormal_qty === '0'
    ) {
      item.abnormal_qty = ''
    }

    return
  }

  if (
    item.abnormal_qty === '' ||
    item.abnormal_qty === null ||
    item.abnormal_qty === undefined
  ) {
    item.abnormal_qty = 0
  }

  await commitAbnormalQtyPreview(item)
}
//
*/
// 20260906版
const checkAbnormalField = async (focused, item) => {
  if (!item) return

  // =========================================================
  // 進入欄位
  // =========================================================
  if (focused) {

    // 非常重要：
    // 在把 0 改成空白之前，
    // 先記住目前 DB 對應的 abnormal_qty
    getAbnormalQtySaveState(item)

    if (
      item.abnormal_qty === 0 ||
      item.abnormal_qty === '0'
    ) {
      item.abnormal_qty = ''
    }

    return
  }

  // =========================================================
  // 離開欄位
  // =========================================================

  // 空白視為 0
  if (
    item.abnormal_qty === '' ||
    item.abnormal_qty === null ||
    item.abnormal_qty === undefined
  ) {
    item.abnormal_qty = 0
  }

  // 統一由 commit 處理。
  // 若 Enter 已經存過相同值，
  // commit 會自行判斷並直接 return。
  await commitAbnormalQtyPreview(item)
}
//

const toggleSort = (key) => {
  let nn = sortBy.value.indexOf(key)

  if (nn !== -1) {
    // 若目前已經是排序該欄位，則切換排序方向
    sortDesc.value[nn] = !sortDesc.value[nn]
  } else {
    // 否則新增排序欄位，並預設為升序
    sortBy.value = [key]
    sortDesc.value = [false]
  }
}

// 改變拖曳功能
const toggleDrag = () => {
  panel_flag.value = !panel_flag.value
}

// 清除localStorage內容
const removelocalStorage = () => {
  if (localStorage.getItem('loginedUser')) {
    localStorage.removeItem('loginedUser');
  }
  if (localStorage.getItem('Authenticated')) {
    localStorage.removeItem('Authenticated');
  }
};

const isProcessEndDone = (item) => {
  //return (
  //  item.input_end_disable === true || item.isAssembleStationShow === true
  //  //item.input_end_disable === true
  //);

  return Number(item.process_step_code || 0) === 0 && item.end_report_done === true;

};

// 20260730 add
const handleProcessEndCompleted = async (
  payload
) => {
  console.log(
    '[PEnd] process-end-completed',
    payload
  )

  const materialId = Number(
    payload?.material_id || 0
  )

  if (!materialId) {
    console.warn(
      '[PEnd] process-end-completed 缺少 material_id',
      payload
    )

    return
  }

  try {
    // 找出目前畫面中，同一 material 的所有列
    const affectedRows = (
      materials_and_assembles_by_user.value ||
      []
    ).filter(
      row =>
        Number(row.id) === materialId
    )

    // 停止並清除該工單目前殘留的 Timer
    for (const row of affectedRows) {
      const key = makeKey(row)
      const timer = timerMap.get(key)

      timer?.dispose?.()

      timerMap.delete(key)
      timerElMap.delete(key)
      timerRefMap.delete(key)
      restoredKeys.delete(key)
      frozenMsMap.delete(key)
      pausedMap.delete(key)
      lastTickMsMap.delete(key)
    }

    // 重新取得後端資料
    // 若已轉成待送出，該工單會從 PEnd 移除
    await reloadEndRowsAndRestoreTimers()
  } catch (error) {
    console.error(
      '[PEnd] 處理 process-end-completed 失敗',
      error
    )
  }
}

/*
// 20260805 add
const commitAbnormalQtyPreview = async (item) => {
  if (!item) return

  const abnormalQty = Number(item.abnormal_qty || 0)

  if (
    !Number.isFinite(abnormalQty) ||
    abnormalQty < 0
  ) {
    abnormal_qty_alarm.value = '廢品數量格式不正確!'

    item.abnormal_tooltipVisible = true

    return
  }

  try {
    const response = await previewProcessAbnormalQty({
        material_id: Number(
            item.material_id ??
            item.id ??
            0
          ),

        assemble_id: Number(
            item.assemble_id || 0
          ),

        abnormal_qty: abnormalQty,
      })

    const data = response?.data ?? response ?? {}

    if (data?.status !== true) {
      throw new Error(
        data?.message ||
        '廢品數量預覽失敗'
      )
    }

    // 後端計算的剩餘應完成量
    item.must_receive_end_qty = Number(
      data.preview_remaining_qty ||
      0
    )

    // 後端固定原始值
    item.original_must_receive_end_qty = Number(
      data.original_must_receive_end_qty ||
      0
    )

    item.abnormal_tooltipVisible = false

  } catch (error) {
    abnormal_qty_alarm.value =
      error?.response?.data?.message ||
      error?.message ||
      '廢品數量預覽失敗'

    item.abnormal_tooltipVisible = true
  }
}
//
*/
// ------------------------------------------------------------
// 20260906版
//
// PEnd 廢品數量：
//
// 1. Enter 或 blur 都可以進來
// 2. 相同值只存一次
// 3. API 執行中不重複送出
// 4. 先 preview 檢查
// 5. 成功後 abnormal_qty 寫回 DB
// 6. abnormal_qty = 0 時 scrap_message 同步清空
// 7. refresh 後維持 DB 新值
// ------------------------------------------------------------
const commitAbnormalQtyPreview = async (item) => {
  if (!item) return false


  // ==========================================================
  // 1. 整理輸入數量
  // ==========================================================
  const abnormalQty = Number(
    item.abnormal_qty || 0
  )


  if (
    !Number.isFinite(abnormalQty) ||
    abnormalQty < 0
  ) {
    abnormal_qty_alarm.value =
      '廢品數量格式不正確!'

    item.abnormal_tooltipVisible =
      true

    return false
  }


  // ==========================================================
  // 2. 取得本列儲存狀態
  // ==========================================================
  const state =
    getAbnormalQtySaveState(item)


  // ==========================================================
  // 3. 如果前一次 API 還在執行
  //    先等它完成
  //
  // 目的：
  // Enter 後立刻 blur 時，
  // 不允許兩個更新同時競爭。
  // ==========================================================
  if (state.savingPromise) {
    try {
      await state.savingPromise
    } catch (error) {
      // 前一筆失敗沒關係，
      // 後面仍可以重新判斷是否需要保存
    }
  }


  // ==========================================================
  // 4. 如果目前數值就是 DB 最後已保存值
  //    不再呼叫任何 API
  //
  // 例如：
  //
  // Enter：
  // 5 → update → savedQty = 5
  //
  // 接著 blur：
  // 5 === savedQty
  //
  // → 直接 return
  // ==========================================================
  if (
    Number(state.savedQty || 0) ===
    abnormalQty
  ) {
    item.abnormal_tooltipVisible =
      false

    return true
  }


  // ==========================================================
  // 5. 真正執行儲存
  // ==========================================================
  const savePromise = (
    async () => {

      try {

        // -----------------------------------------------------
        // A. 先請後端做廢品數量預覽計算
        // -----------------------------------------------------
        const response =
          await previewProcessAbnormalQty({

            material_id: Number(
              item.material_id ??
              item.id ??
              0
            ),

            assemble_id: Number(
              item.assemble_id ||
              0
            ),

            abnormal_qty:
              abnormalQty,
          })


        const data =
          response?.data ??
          response ??
          {}


        if (data?.status !== true) {
          throw new Error(
            data?.message ||
            '廢品數量預覽失敗'
          )
        }


        // -----------------------------------------------------
        // B. 更新畫面上的「應完成總數量」
        // -----------------------------------------------------
        item.must_receive_end_qty =
          Number(
            data.preview_remaining_qty ||
            0
          )


        item.original_must_receive_end_qty =
          Number(
            data.original_must_receive_end_qty ||
            0
          )


        // -----------------------------------------------------
        // C. 真正寫入 p_assemble.abnormal_qty
        //
        // 這一段就是 refresh 後仍保留新值的關鍵。
        // -----------------------------------------------------
        await updateAssemble({

          assemble_id: Number(
            item.assemble_id ||
            0
          ),

          record_name:
            'abnormal_qty',

          record_data:
            abnormalQty,
        })


        // -----------------------------------------------------
        // D. 廢品數量 = 0
        //
        // 畫面已經在 onAbnormalQtyUpdate()
        // 立即清空。
        //
        // 這裡負責同步清 DB。
        // -----------------------------------------------------
        if (abnormalQty === 0) {

          item.scrap_message = ''

          await updateAssemble({

            assemble_id: Number(
              item.assemble_id ||
              0
            ),

            record_name:
              'scrap_message',

            record_data:
              '',
          })
        }


        // -----------------------------------------------------
        // E. 所有 DB 更新完成後，
        //    才認定這個數量已正式保存
        // -----------------------------------------------------
        state.savedQty =
          abnormalQty


        item.abnormal_qty =
          abnormalQty


        item.abnormal_tooltipVisible =
          false


        console.log(
          '[PEnd] abnormal_qty saved:',
          {
            material_id:
              item.material_id ??
              item.id,

            assemble_id:
              item.assemble_id,

            abnormal_qty:
              abnormalQty,

            scrap_message:
              item.scrap_message ||
              '',
          }
        )


        return true

      } catch (error) {

        console.error(
          '[PEnd] save abnormal_qty error:',
          error
        )


        abnormal_qty_alarm.value =
          error?.response?.data?.message ||
          error?.message ||
          '廢品數量更新失敗'


        item.abnormal_tooltipVisible =
          true


        return false
      }
    }
  )()


  // 記錄目前正在執行的 Promise
  state.savingPromise =
    savePromise


  try {

    return await savePromise

  } finally {

    // 只有目前還是同一個 Promise 時才清除
    if (
      state.savingPromise ===
      savePromise
    ) {
      state.savingPromise =
        null
    }
  }
}

// ------------------------------------------------------------
// 20260906
// PEnd 廢品數量儲存狀態
//
// 功能：
// 1. Enter 儲存後，blur 不再重複儲存
// 2. blur 儲存後，同值不再重複儲存
// 3. API 尚未完成時，不重複送出
// 4. 不同值則依序儲存，避免 API race condition
//
// key:
// material_id + assemble_id
//
// value:
// {
//   savedQty: 最後已確認寫入 DB 的數量,
//   savingPromise: 目前正在執行的 Promise
// }
// ------------------------------------------------------------
const abnormalQtySaveStateMap = new Map()

const makeAbnormalQtySaveKey = (item) => {
  const materialId = Number(
    item?.material_id ??
    item?.id ??
    0
  )

  const assembleId = Number(
    item?.assemble_id ??
    0
  )

  return `${materialId}:${assembleId}`
}

const getAbnormalQtySaveState = (item) => {

  const key =
    makeAbnormalQtySaveKey(item)

  if (
    !abnormalQtySaveStateMap.has(key)
  ) {
    abnormalQtySaveStateMap.set(
      key,
      {
        // 第一次建立時，
        // 畫面值就是目前從 DB 取得的值
        savedQty: Number(
          item?.abnormal_qty || 0
        ),

        savingPromise: null,
      }
    )
  }

  return abnormalQtySaveStateMap.get(
    key
  )
}

// ------------------------------------------------------------
// 保存每一筆加工工序「資料庫原始應完成數量」。
//
// key：material_id + assemble_id
// value：第一次取得的 must_receive_end_qty，例如 384
//
// 預覽時只改畫面，不改這個 Map。
// ------------------------------------------------------------
const originalMustReceiveEndQtyMap = new Map()

const makeMustQtyKey = (item) => {
  const materialId = Number(
    item?.material_id ??
    item?.id ??
    0
  )

  const assembleId = Number(
    item?.assemble_id ??
    0
  )

  return `${materialId}:${assembleId}`
}

const getOriginalMustReceiveEndQty = (
  item
) => {
  if (!item) return 0

  const key = makeMustQtyKey(item)

  if (
    originalMustReceiveEndQtyMap.has(key)
  ) {
    return Number(
      originalMustReceiveEndQtyMap.get(
        key
      ) || 0
    )
  }

  const currentQty = Number(
    item.must_receive_end_qty || 0
  )

  if (currentQty > 0) {
    originalMustReceiveEndQtyMap.set(
      key,
      currentQty
    )
  }

  return currentQty
}
//

//
// 20260904版 add
const editScrapMessage = (item) => {
  if (Number(item.abnormal_qty || 0) <= 0) {
    snackbar_info.value = '請先輸入廢料數量';
    snackbar_color.value = 'red accent-2';
    snackbar.value = true;
    return;
  }

  scrapDlg.target = item;

  scrapDlg.message = String(
    item.scrap_message || ''
  ).slice(0, 20);

  scrapDlg.open = true;
};


// 20260904版 add
const closeScrapDialog = () => {
  scrapDlg.open = false;
  scrapDlg.target = null;
  scrapDlg.message = '';
};


// 20260904版 add
const saveScrapMessage = async () => {
  const item = scrapDlg.target;

  if (!item) {
    return;
  }

  const message = String(
    scrapDlg.message || ''
  ).trim().slice(0, 20);

  // 有廢料時，建議原因不可空白
  if (
    Number(item.abnormal_qty || 0) > 0 &&
    !message
  ) {
    snackbar_info.value = '有廢料時，請輸入廢品原因';
    snackbar_color.value = 'red accent-2';
    snackbar.value = true;
    return;
  }

  try {
    await updateAssemble({
      assemble_id: item.assemble_id,
      record_name: 'scrap_message',
      record_data: message,
    });

    // 前端同步
    item.scrap_message = message;

    snackbar_info.value = '廢品原因更新完成';
    snackbar_color.value = 'success';
    snackbar.value = true;

    closeScrapDialog();

  } catch (error) {
    console.error(
      'saveScrapMessage error:',
      error
    );

    snackbar_info.value = '廢品原因更新失敗';
    snackbar_color.value = 'red accent-2';
    snackbar.value = true;
  }
};
//

</script>

<style lang="scss" scoped>
@import url('https://fonts.googleapis.com/earlyaccess/cwtexyen.css');

@import "../styles/variables.scss";

.page_contain {
  position: fixed;
  left: 0px !important;
  top: 60px !important;       // 確保在導航欄下方
  bottom: 60px !important;    // 確保在頁腳上方
  padding: 0px 10px;
  width: 100vw;               // 視窗寬度
  margin: 0;
  overflow-y: auto;           // 添加 scrollbar，防止內容溢出
  overflow-x: hidden;
}

.no-footer {
  margin-bottom: 0;           // 沒有頁腳時的底部邊距
}

:deep(.v-data-table .v-table__wrapper > table > thead > tr > th.v-data-table__th) {
  background-color: #85aef2;    // 自訂背景顏色
}

:deep(.v-data-table .v-table__wrapper > table > tbody tr:nth-of-type(odd)) {
    background-color: rgba(0, 0, 0, .05);
  }

:deep(.v-data-table-footer) {
  margin-bottom: -10px;
}

:deep(input[type="text"]) {
  min-height: 20px;
  opacity: 1;
  padding: 0px;
  text-align: center;
  color: red;
  min-width:60px;
}

:deep(input#bar_code[type="text"]) {
  color: black !important;
}

.custom-table {
  //border-collapse: collapse;  // 合併邊框
  //border: 1px solid #000;     // 表格的外框
  border-radius: 0 0 20px 20px;
}

/* 20260905：Data Table 不顯示水平 scrollbar */
:deep(.custom-table .v-table__wrapper) {
  overflow-x: hidden !important;
}

.action-cell {
  display: flex;
  align-items: center;
  gap: 6px;             // 按鈕間距
  white-space: nowrap;  // 禁止換行
  //width: 300px;         // 寬度（可視需要調整）
  padding: 0 2px;
  position: relative;
  right:90px;
}

.action-cell .v-btn {
  min-width: 0 !important;      // 取消 64px 的預設
  padding: 0 8px !important;    // 縮小內距
}

.action-cell .v-btn .v-icon {
  margin-inline-start: 4px;     // icon 與文字保留一點距離
}
/*
:deep(.custom-table th:nth-child(9)),
:deep(.custom-table td:nth-child(9)) {
  padding-left: 4px !important;
  padding-right: 4px !important;
  //margin-left:  0px !important;
  margin-right:  5px !important;
}
*/
:deep(.custom-table th:nth-child(5)),
:deep(.custom-table td:nth-child(5)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(6)),
:deep(.custom-table td:nth-child(6)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(7)),
:deep(.custom-table td:nth-child(7)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(8)),
:deep(.custom-table td:nth-child(8)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table td:nth-child(9)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(9)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table td:nth-child(10)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(10)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.custom-table td:nth-child(11)) {
  padding-left: 0 !important;
  //padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(11)) {
  padding-left: 0 !important;
  //padding-right: 0 !important;
}

:deep(.custom-table th:nth-child(10) div) {
  justify-content: center;
}


/*
.custom-table th,
.custom-table td {
  border: 1px solid #000;   // 單元格的邊框
  padding: 8px;             // 單元格的內邊距
  text-align: left;         // 文本對齊
}
*/

// 選擇框
:deep(span.custom-header) {
  display: block;
  width: 80px;      // 設定最小寬度
}

// 客製化 手推車/AGV切換按鍵
.button-container {
  position: relative;
  width: fit-content;     // 可調整寬度以適應按鈕

  top: 0px;
}

.hidden-column {
  display: none;
}

// 限制樣式範圍到特定的 v-data-table
:deep(.v-table__wrapper > table > tbody td:first-child) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.v-table__wrapper > table > tbody td:nth-child(2)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.v-table__wrapper > table > thead th:first-child) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.v-table__wrapper > table > thead th:nth-child(2)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

:deep(.v-table__wrapper > table > thead th:nth-child(9)) {
  padding-left: 4px !important;
  padding-right: 3px !important;
}

:deep(.v-table__wrapper > table > tbody td:nth-child(9)) {
  padding-left: 4px !important;
  padding-right: 3px !important;
}

:deep(.v-table__wrapper > table > thead th:nth-child(10)) {
  padding-left: 3px !important;
  padding-right: 4px !important;
}

:deep(.v-table__wrapper > table > tbody td:nth-child(10)) {
  padding-left: 3px !important;
  padding-right: 4px !important;
}

:deep(.v-table__wrapper > table > thead th:nth-child(3)) {
  padding-left: 0px !important;
  padding-right: 0px !important;
}

:deep(.v-table__wrapper > table > tbody td:nth-child(3)) {
  padding-left: 0px !important;
  padding-right: 0px !important;
}

:deep(.v-table__wrapper > table > thead th:first-child > span) {
  position: relative;
  left: 5px;
}

:deep(.v-table__wrapper > table > tbody td:first-child > span) {
  position: relative;
  left: 5px;
}

.blue-text {
  color: #003171;   // 設置字體顏色為深藍色
  //color: red;
  font-weight: 700;
}

:deep(i.mdi-barcode) {
  color: #000000;
  font-weight: 600;
  font-size: 36px;
  position: relative;
  left: 15px;
}

:deep(.v-switch .v-label) {
  font-weight: 600;
}

:deep(.employee-select .v-field input) {
  color: #1976d2 !important;
}

:deep(.employee-select .v-field input::placeholder) {
  color: #1976d2 !important;
  opacity: 1;
}

.table-area{
  position: relative;   // 讓 overlay 以這個區塊為定位基準
}

// 讓 TransportLoading 浮起來，不佔 layout
.table-area :deep(.wrap){
  position: absolute !important;
  z-index: 50;
  pointer-events: none; /* 避免擋住 table 點擊 */
}

.process-end-top-title {
  height: 86px !important;
  min-height: 86px !important;
  max-height: 86px !important;
  overflow: visible;
}

/* ================================
   PEnd table 欄位統一對齊
   20260905
   ================================ */

.qty-header {
  width: 100%;
  text-align: center;
  line-height: 1.25;
}

.qty-cell {
  width: 100%;
  text-align: center;
}

// 完成數量 / 廢品數量
.qty-input-cell {
  position: relative;
  width: 85%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.qty-input {
  width: 60px;
  max-width: 60px;
}

// v-text-field 內真正的數字置中
.qty-input :deep(input) {
  text-align: center !important;
}

// 廢品原因
.scrap-message-cell {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.scrap-message-cell .ellipsis-cell {
  display: block;
  width: 85px;
  max-width: 85px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  text-align: left;
}

// 編輯鉛筆
.input-action-cell {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}

// 應完成 / 已完成：固定兩行，不允許中文字自行斷行
.qty-header-nowrap {
  width: 100%;
  text-align: center;
  white-space: nowrap;
  line-height: 1.3;
}

// 編輯：固定單行
.edit-header-nowrap {
  width: 100%;
  text-align: center;
  white-space: nowrap;
}


//   PEnd 四個主要數量欄位：
//   水平平均分布，欄與欄之間保留較大空間
.qty-header-space {
  width: 100%;
  min-width: 55px;

  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;

  text-align: center;
  white-space: nowrap;
  line-height: 1.3;
}

.edit-header-nowrap {
  width: 100%;
  text-align: center;
  white-space: nowrap !important;
  word-break: keep-all;
}

.tooltip-content {
  white-space: nowrap;
  font-size: 14px;
  line-height: 1.5;
  text-align: left;
}

.delivery-date-cell {
  width: 100%;
  min-width: 120px;
  text-align: center;
  white-space: nowrap;

  position: relative;
  right: 30px;
}

/* 20260906：廢品原因輸入文字 / 游標往下調整 */
:deep(.scrap-reason-input .v-field__input) {
  padding-top: 20px !important;
  padding-bottom: 4px !important;
  min-height: 48px;
  align-items: center;
}

:deep(.scrap-reason-input input) {
  line-height: 24px !important;
}
</style>

