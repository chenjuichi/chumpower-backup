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

    <!-- 燈號控制面板 -->
    <DraggablePanel v-show="toggle_exclusive === 2" :initX="panelX" :initY="panelY" :isDraggable="true" ref="draggablePanel">
      <LedLights :activeColor="activeColor" />
    </DraggablePanel>

    <ConfirmDialog ref="confirmRef" />

    <div ref="tableWrapRef" class="table-area">
      <!-- data table -->
      <v-data-table
        :headers="headers"
        :items="materials_and_assembles_by_user"

        :search="tableSearch"
        :custom-filter="customFilter"

        fixed-header
        density="comfortable"
        style="font-family: '微軟正黑體', sans-serif; margin-top:10px;"
        :items-per-page-options="footerOptions"
        item-key="name"
        v-model:items-per-page="pagination.itemsPerPage"
        v-model:page="pagination.page"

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
        <template v-slot:item.data-table-select="{ internalItem }">
<!--
          <v-checkbox-btn
            :model-value="isSelected(internalItem)"
            :disabled="
              (
                !internalItem.raw.waiting_send ||
                internalItem.raw.receive_qty == 0
              ) &&
              warehouse_in_all_pass == '待完工'
            "

            color="primary"

            @update:model-value="toggleSelect(internalItem)"

            :class="{
              'blue-text': internalItem.raw.waiting_send
            }"
          />
          -->
          <!--20260809版-->
<!--
<v-checkbox-btn
  :model-value="isSelected(internalItem)"

  :disabled="
    internalItem.raw.checkbox_disable === true
    ||
    (
      (
        !internalItem.raw.waiting_send
        || Number(internalItem.raw.receive_qty || 0) === 0
      )
      && warehouse_in_all_pass == '待完工'
    )
  "

  color="primary"

  @update:model-value="
    value => toggleSelect(
      internalItem,
      value
    )
  "

  :class="{
    'blue-text':
      internalItem.raw.waiting_send
  }"
/>
-->
<!--20260810版-->
<!--
<v-checkbox-btn
  :model-value="isSelected(internalItem)"

  :disabled="
    internalItem.raw.can_send_to_warehouse !== true
    ||
    internalItem.raw.checkbox_disable === true
    ||
    (
      (
        !internalItem.raw.waiting_send
        || Number(internalItem.raw.receive_qty || 0) === 0
      )
      && warehouse_in_all_pass == '待完工'
    )
  "

  color="primary"

  @update:model-value="
    value => toggleSelect(
      internalItem,
      value
    )
  "

  :class="{
    'blue-text':
      internalItem.raw.waiting_send
  }"
/>
-->
<!--20260910版-->
<v-checkbox-btn
  :model-value="isSelected(internalItem)"

  :disabled="
    internalItem.raw.can_send_to_warehouse !== true
    ||
    internalItem.raw.checkbox_disable === true
    ||
    (

      !internalItem.raw.waiting_send


      && warehouse_in_all_pass == '待完工'
    )
  "

  color="primary"

  @update:model-value="
    value => toggleSelect(
      internalItem,
      value
    )
  "

  :class="{
    'blue-text':
      internalItem.raw.waiting_send
  }"
/>
        </template>

        <!-- 客製化 top 區域 -->
        <template v-slot:top>
          <v-card>
            <v-card-title
              class="d-flex align-center pe-2"
              style="font-weight:700;"
            >
              <div style="display:flex; position:relative; left: 20px;">
                <div>組裝區完成生產報工</div>
              </div>

              <v-divider class="mx-2" inset vertical style="position:relative; left: 20px;"></v-divider>

              <!--客製化 員工選單-->
              <div
                class="employee-select"
                style="position:relative; width:160px; transform:translateX(30px);">
                <v-text-field
                  v-model="selectedEmployee"
                  @keyup.enter="handleEmployeeSearch"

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

              <!--客製化 手動推車/AGV切換按鍵-->
              <div class="button-container">
                <v-btn-toggle >
                  <v-btn
                    variant="outlined"
                    :style="{
                      background: toggle_exclusive === 1 ? '#e67e22' : '#e7e9eb',
                      color: toggle_exclusive === 1 ? '#fff' : '#000',
                      fontWeight: '700'
                    }"
                    @click="setActive(1)"
                  >
                    <v-icon right color="#003171">mdi-forklift</v-icon>
                    <span>手動推車</span>
                  </v-btn>

                  <v-btn
                    variant="outlined"
                    :style="{
                      background: toggle_exclusive === 2 ? '#27ae60' : '#e7e9eb',
                      color: toggle_exclusive === 2 ? '#fff' : '#000',
                      fontWeight: '700'
                    }"
                    @click="setActive(2)"
                  >
                    <span>AGV送料</span>
                    <v-icon right color="#003171">mdi-truck-flatbed</v-icon>
                  </v-btn>
                </v-btn-toggle>
              </div>

              <!--客製化 備料送出按鍵-->
              <v-btn
                :disabled="!hasSelectedSendableRows"
                color="primary"
                variant="outlined"
                style="position:relative; left:50px; top:0px; font-weight:700; padding-left:8px;
                      padding-right:8px;"
                @click="onClickTrans"
                ref="sendButton"
              >
                <v-icon left color="blue">mdi-account-arrow-right-outline</v-icon>
                <span>{{ transport_message }}</span>
              </v-btn>

              <div style="display: flex; flex-direction: column; align-items: center;">
                <TransportLoading
                  v-show="isCallForklift"
                  mode="forklift"
                  status="sending"
                  :width="transportWidth"
                  :top="transportTop"
                  :left="transportLeft"
                  :durationSec="6"
                />
                <v-row
                  class="ma-0 toolbar-row"
                  align="center"
                  no-gutters
                  style="position:relative; top:27px;left:70px; height:48px; flex:0 1 auto;"
                >
                  <!--客製化搜尋/barcode輸入框-->
                  <v-col cols="12" md="12" class="d-flex justify-space-between align-center" style="gap:5px;">
                    <v-text-field
                      v-model="search"
                      label="資料搜尋"
                      variant="outlined"
                      density="compact"
                      hide-details
                      single-line
                      class="top-input"
                      clearable
                    >
                      <template #prepend-inner>
                        <v-progress-circular
                          v-if="isSearchLoading"
                          indeterminate
                          size="20"
                          width="2"
                        />
                        <v-icon v-else>
                          mdi-magnify
                        </v-icon>
                      </template>
                    </v-text-field>

                    <v-text-field
                      id="bar_code"
                      v-model="bar_code"
                      label="條碼"

                      prepend-inner-icon="mdi-barcode"
                      :value="bar_code"
                      ref="barcodeInput"
                      @keyup.enter="handleBarCode"

                      @keydown="handleKeyDownForBarCode"

                      hide-details
                      single-line

                      variant="outlined"
                      class="barcode-input top-input"
                    />
                  </v-col>
                </v-row>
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
              <div style="right:50px; position:relative;">{{ column.title }}</div>
              <div style="min-width: 24px;">
                <!-- 僅在滑鼠移入或者正在排序的情況下顯示圖標 -->
                <v-icon v-if="sortBy.includes('order_num') && isHovering" style="margin-left: 2px;">
                  {{ sortDesc[sortBy.indexOf('order_num')] ? 'mdi-arrow-down' : 'mdi-arrow-up' }}
                </v-icon>
              </div>
            </div>
            <div style="right:50px; position:relative; color:#0000FF; font-size:12px; margin-top:2px; font-weight: 600; text-align: center; padding-right: 22px;">
              (工序)
            </div>
          </v-hover>
        </template>

        <!-- 客製化 '物料編號' (material_num) 欄位的表頭 -->
        <template v-slot:header.material_num="{ column }">
          <div style="left:20px; position:relative;">{{ column.title }}</div>
        </template>

        <!-- 客製化 '作業數量' (req_qty) 欄位的表頭 -->
        <template v-slot:header.req_qty="{ column }">
          <div style="text-align: center;">
            <div>需求</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '領取數量' (ask_qty) 欄位的表頭 -->
        <template v-slot:header.ask_qty="{ column }">
          <div style="text-align: center;">
            <div>領取</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '應完成總數量' (must_receive_end_qty) 欄位的表頭 -->
        <template v-slot:header.must_receive_end_qty="{ column }">
          <div style="text-align: center;">
            <div>應完成</div>
            <div>總數量</div>
          </div>
        </template>

        <!-- 客製化 '已完成總數' (total_completed_qty_num) 欄位的表頭 -->
        <template v-slot:header.total_completed_qty_num="{ column }">
          <div style="text-align: center;">
            <div>已完成</div>
            <div>總數量</div>
          </div>
        </template>

        <!-- 客製化 '完成數量' (receive_qty) 欄位的表頭 -->
        <template v-slot:header.receive_qty="{ column }">
          <div style="text-align: center;">
            <div>完成</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 客製化 '異常數量' (abnormal_qty) 欄位的表頭 -->
        <template v-slot:header.abnormal_qty="{ column }">
          <div style="text-align: center;">
            <div>異常</div>
            <div>數量</div>
          </div>
        </template>

        <!-- 自訂 index 欄位的資料欄位 -->
        <template v-slot:item.index="{ item }">
          <!-- 空白顯示 -->
        </template>

        <!-- 自訂 '訂單編號' 欄位的資料欄位 -->
        <template v-slot:item.order_num="{ item }">
          <div style="display: flex; align-items: center;">

            <!-- ====================================================== -->
            <!-- 1. 待送出（缺料） -->
            <!-- ====================================================== -->
          <!--
            <div
              v-if="
                item.waiting_send &&
                item.input_end_disable &&
                item.isLackMaterial != 99
              "
              style="
                color: blue;
                margin-right: 2px;
                right: 50px;
                position: relative;
              "
            >
          -->
<!--20260810版-->
<!--
<div
  v-if="
    item.waiting_send &&
    item.input_end_disable &&
    item.is_lack_batch_order === true
  "
  style="
    color: blue;
    margin-right: 2px;
    right: 50px;
    position: relative;
  "
>
-->
<!--20260820版-->
<!--
  item.is_lack_batch_order === true &&
    item.all_batches_end_finished !== true
-->
<div
  v-if="
    item.waiting_send &&
    item.input_end_disable &&

    item.bom_all_ready !== true
  "
  style="
    color: blue;
    margin-right: 2px;
    right: 50px;
    position: relative;
  "
>
  <!-- 訂單編號 + 缺料 -->
  <div>
    {{ item.order_num }}&nbsp;&nbsp;

    <span
      style="
        color: red;
        font-weight: 700;
        font-size: 12px;
      "
    >
      缺料
    </span>
  </div>

  <!-- 工序名稱 -->
  <div
    style="
      color: #a6a6a6;
      font-size: 12px;
    "
  >
    {{ item.assemble_work }}

    <!-- 工序 -->
    <span
      v-if="item.schedule_name"
      style="
        font-weight: 600;
        font-size: 12px;
        color: black;
      "
    >
      [{{ item.schedule_name }}]
    </span>

    <!-- 異常返工 -->
    <span
      v-if="isAbnormalReworkRow(item)"
      class="abnormal-process-text"
    >
      -異常
    </span>
  </div>
</div>

            <!-- ====================================================== -->
            <!-- 2. 待送出 -->
            <!-- ====================================================== -->
          <!--
            <div
              v-else-if="
                item.waiting_send &&
                item.input_end_disable &&
                item.isLackMaterial == 99
              "
              style="
                color: blue;
                margin-right: 20px;
                right: 50px;
                position: relative;
              "
            >
          -->
<!--20260810版-->
<div
  v-else-if="
    item.waiting_send &&
    item.input_end_disable
  "
  style="
    color: blue;
    margin-right: 20px;
    right: 50px;
    position: relative;
  "
>

              <!-- 訂單編號 -->
              <div>
                {{ item.order_num }}
              </div>

              <!-- 工序名稱 -->
              <div
                style="
                  color: #a6a6a6;
                  font-size: 12px;
                "
              >
                {{ item.assemble_work }}

                <!-- 工序 -->
                <span
                  v-if="item.schedule_name"
                  style="
                    font-weight: 600;
                    font-size: 12px;
                    color: black;
                  "
                >
                  [{{ item.schedule_name }}]
                </span>

                <!-- 異常返工 -->
                <span
                  v-if="isAbnormalReworkRow(item)"
                  class="abnormal-process-text"
                >
                  -異常
                </span>
              </div>
            </div>


            <!-- ====================================================== -->
            <!-- 3. 尚未完成 / 進行中 / 已完成 -->
            <!-- ====================================================== -->
            <div
              v-else
              style="
                right: 50px;
                position: relative;
                justify-content: flex-start;
              "
            >
              <!-- 訂單編號 -->
              <div>
                {{ item.order_num.trim() }}
              </div>

              <!-- 工序名稱 -->
              <div
                style="
                  color: #a6a6a6;
                  font-size: 12px;
                "
              >
                {{ item.assemble_work }}

                <!-- 工序 -->
                <span
                  v-if="item.schedule_name"
                  style="
                    font-weight: 600;
                    font-size: 12px;
                    color: black;
                  "
                >
                  [{{ item.schedule_name }}]
                </span>

                <!-- 異常返工 -->
                <span
                  v-if="isAbnormalReworkRow(item)"
                  class="abnormal-process-text"
                >
                  -異常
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
        <template v-slot:item.must_receive_end_qty="{ item }">
          {{ item.must_receive_end_qty }}
        </template>

        <!-- 自訂 '完成數量' 輸入欄位 -->
        <template v-slot:item.receive_qty="{ item }">
          <div style="position: relative; display: inline-block;">
            <v-text-field
              v-model="item.receive_qty"
              dense
              hide-details
              style="max-width: 60px; text-align: center; z-index: 1;"
              :id="`receiveQtyID-${item.assemble_id}`"
              @keydown="handleKeyDown"
              @update:modelValue="checkReceiveQty(item)"
              @update:focused="(focused) => checkTextEditField(focused, item)"
              @keyup.enter="updateItem2(item)"

              :disabled="isEndInputLocked(item)"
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

        <!-- 自訂 '異常數量' 輸入欄位 -->
        <template v-slot:item.abnormal_qty = "{ item }">
          <div style="position: relative; display: inline-block;">
            <v-text-field
              v-model="item.abnormal_qty"
              dense
              hide-details
              style="max-width: 60px; text-align: center; z-index: 1;"
              :id="`abnormalQtyID-${item.assemble_id}`"
              @keydown="handleKeyDown"

              @update:modelValue="(value) => onAbnormalQtyUpdate(item, value)"
              @update:focused="(focused) => checkAbnormalField(focused, item)"

              :disabled="isAbnormalReportLocked(item)"
            />
            <!-- 20261119版, modify-->
            <!--:disabled="item.input_abnormal_disable || item.alarm_enable === false"-->

            <span
              v-show="item.abnormal_tooltipVisible"
              style="position: absolute; left: 60px; top: 0; z-index: 2; background-color: white; padding: 0; min-width: 120px; white-space: nowrap; color:red; text-align: left; font-weight: 700;"
            >
              {{ abnormal_qty_alarm }}
            </span>
          </div>
        </template>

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
                :key="makeKey(item)"

                :fontSize="16"
                :autoStart="false"
                :show="true"

                :ref="el => setTimerEl(item, el)"

                :initialMs="getInitialMs(item)"

                :isPaused="isPausedOf(item)"

                :displayMs="closedDisplayMs(item)"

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
              :disabled="item.isAssembleStationShow && item.input_end_disable"
              :style="{ background: isPausedOf(item) ? '#4CAF50' : '#FFEB3B', color: isPausedOf(item) ? '#fff' : '#000' }"

              @click="onPauseToggle(item)"
              style="font-size:13px; font-weight:700; font-family: '微軟正黑體', sans-serif;"
            >
          -->
            <v-btn
              size="small"
              density="comfortable"
              variant="tonal"
              :prepend-icon = "getIcon(isPausedOf(item))"
              :disabled="isEndTimerLocked(item)"
              :style="{ background: isPausedOf(item) ? '#4CAF50' : '#FFEB3B', color: isPausedOf(item) ? '#fff' : '#000' }"

              @click="onPauseToggle(item)"
              style="font-size:13px; font-weight:700; font-family: '微軟正黑體', sans-serif;"
            >


              <v-icon start style="font-weight:700;">mdi-timer-outline</v-icon>
              {{ isPausedOf(item) ? '開始' : '暫停' }}
            </v-btn>

            <!-- 自訂 '結束' 按鍵欄位 -->
            <v-btn
              size="small"
              density="comfortable"
              class="mr-2"
              variant="tonal"

              :disabled="isEndInputLocked(item)"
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
            <v-btn
              size="small"
              density="comfortable"
              variant="tonal"

              @click="onClickAbnormal(item)"
              style="padding: 0 5px !important;"
              :style="getBtnStyle(item)"
              :disabled="isAbnormalReportLocked(item)"
            >
            <!-- 20261119版, modify-->
            <!--:disabled="item.input_abnormal_disable || item.alarm_enable === false"-->
              異 常
              <v-icon start :style="getBtnStyle(item)">mdi-alert-circle-outline</v-icon>
            </v-btn>
          </div>
        </template>

        <template #no-data>
          <strong><span style="color: red;">目前沒有資料</span></strong>
        </template>
      </v-data-table>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, defineComponent, computed, watch, onMounted, onBeforeUnmount, onUnmounted, onBeforeMount, onDeactivated } from 'vue';
import { onBeforeRouteLeave } from 'vue-router';

import TimerDisplay from "./TimerDisplayBegin.vue";
import { useProcessTimer } from "../mixins/useProcessTimerBegin.js";
import ConfirmDialog from "./confirmDialog";

//import ForkliftLoading from "./ForkliftLoading.vue";
import TransportLoading from './TransportLoading.vue'

import LedLights from './LedLights.vue';
import DraggablePanel from './DraggablePanel.vue';

import { useRoute } from 'vue-router';

import { useRouter } from 'vue-router';
const router = useRouter();

const search = ref('');
const tableSearch = ref('');
const isSearchLoading = ref(false);
let searchTimer = null;

import { myMixin } from '../mixins/common.js';
import { useSocketio } from '../mixins/SocketioService.js';

import { materials_and_assembles_by_user }  from '../mixins/crud.js';
import { currentAGV }  from '../mixins/crud.js';

import { desserts2 }  from '../mixins/crud.js';
import { socket_server_ip }  from '../mixins/crud.js';

import { apiOperation}  from '../mixins/crud.js';

// 使用 apiOperation 函式來建立 API 請求
const listSocketServerIP = apiOperation('get', '/listSocketServerIP');
const listUsers2 = apiOperation('get', '/listUsers2');

const updateAssembleMustReceiveQtyByMaterialIDAndDate = apiOperation('post', '/updateAssembleMustReceiveQtyByMaterialIDAndDate');
const copyNewAssemble = apiOperation('post', '/copyNewAssemble');
const copyAssembleForDifference = apiOperation('post', '/copyAssembleForDifference');
const copyNewIdAssemble = apiOperation('post', '/copyNewIdAssemble');
const updateAssembleMustReceiveQtyByAssembleID = apiOperation('post', '/updateAssembleMustReceiveQtyByAssembleID');
const getMaterialsAndAssemblesByUser = apiOperation('post', '/getMaterialsAndAssemblesByUser');
const getCountMaterialsAndAssemblesByUser = apiOperation('post', '/getCountMaterialsAndAssemblesByUser');
const getMaterialsAndAssemblesAndTime = apiOperation('post', '/getMaterialsAndAssemblesAndTime');
//const getEndOkByMaterialIdAndStepCode  = apiOperation('post', '/getEndOkByMaterialIdAndStepCode');
const updateAssemble = apiOperation('post', '/updateAssemble');
const updateMaterial = apiOperation('post', '/updateMaterial');
//const addAssembleScheduleRows = apiOperation('post', '/addAssembleScheduleRows');
const updateAssembleFieldByAssembleID = apiOperation('post', '/updateAssembleFieldByAssembleID');
const updateMaterialRecord = apiOperation('post', '/updateMaterialRecord');
const createProcess = apiOperation('post', '/createProcess');
const updateAGV = apiOperation('post', '/updateAGV');
const getAGV = apiOperation('post', '/getAGV');
const updateAssembleProcessStep  = apiOperation('post', '/updateAssembleProcessStep');
const sendAssembleToWarehouse = apiOperation('post', '/sendAssembleToWarehouse');
const updateAssmbleDataByMaterialID = apiOperation('post', '/updateAssmbleDataByMaterialID');
const updateProcessData = apiOperation('post', '/updateProcessData');
const updateAssembleTableData = apiOperation('post', '/updateAssembleTableData');

//=== component name ==
defineComponent({
  name: 'PickReportForAssembleEnd'
});

// === mix ==
const { initAxios } = myMixin();

//=== props ===
const props = defineProps({ showFooter: Boolean });

//=== data ===
// 結束已領料工單對話框相關
const endTitle = ref('完成組裝生產工單');
const endMessage = ref('確定？');
const confirmRef = ref(null);

const tableWrapRef = ref(null);
const tableWidth = ref(0);
const transportLeft = ref(0);
const transportWidth = ref(0);
const transportTop   = ref(0);

let resizeObserver = null;

const transport_message = ref('組裝完成自動送出')

const history = ref(false);               // 設定歷史紀錄為不顯示

const waitingSendRows = ref([]);

const isCallAGV = ref(false);             // 確認是否已經按了callAGV按鍵, true:已經按鍵了, 不能重複按鍵
const showMenu = ref(false);                  // 控制員工選單顯示
const placeholderTextForEmployee = ref('請選擇員工');
const inputSelectEmployee = ref(null);
const toggle_exclusive = ref(2);              // 控制選擇的按鈕, 預設AGV

const isCallForklift = ref(false);            // 確認是否已經呼叫了CallForklift(), true:已經按鍵了, 不能重複按鍵

//const isVisible = ref(true);                // 設定初始狀態為顯示
const isFlashLed = ref(false);                // 控制是否閃爍Led
//let intervalIdForLed = null;
const background = ref('#ffff00');

const hoveredItemIndexForReqQty = ref(null);  // 追蹤目前懸停在哪一筆資料上的 index

const inputIDs = ref([]);
const selectedItems = ref([]);          // 儲存選擇的項目 (基於 id)

// 保存按下 AGV 送出當下的資料。
// 不依賴後續可能被刷新或改變的 selectedItems。
const agvPendingEntries = ref([])

// 避免 station3_agv_end 重複執行
const isFinishingAGV = ref(false)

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

const headers = [
  { title: '  ', sortable: false, key: 'index', width: 30, class: 'hidden-column' },
  { title: '訂單編號', sortable: true, key: 'order_num', width:280 },
  { title: '物料編號', sortable: false, key: 'material_num', width:170 },
  { title: '需求數量', sortable: false, key: 'req_qty', width:70 },
  //{ title: '備料數量', sortable: false, key: 'delivery_qty', width:100 }, // 2025-06-13 mark, 改順序
  { title: '領取數量', sortable: false, key: 'ask_qty', width:70 },
  { title: '應完成總數量', sortable: false, key: 'must_receive_end_qty', width:70 },       // 2025-06-13 add, 改順序
  { title: '已完成總數量', sortable: false, key: 'total_completed_qty_num', width:70 },
  { title: '完成數量', sortable: false, key: 'receive_qty', width:70 },
  { title: '異常數量', sortable: false, key: 'abnormal_qty', width:70 },             // 2025-06-13 add, 改順序
  //{ title: '說明', align: 'start', sortable: false, key: 'comment' },
  { title: '交期', sortable: false, key: 'delivery_date', width:130 },
  { title: '', sortable: false, key: 'action', width:300 },
];

const app_user_id = 'user_chumpower';
const clientAppName = 'PickReportForAssembleEnd';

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

const currentUser = ref(null);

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
const panelY = ref(5);                        // led顯示面板y位置, 值越大, 越往下
const activeColor = ref('green')              // 預設亮綠燈, 區域閒置
const panel_flag = ref(false)                 // 允許拖曳的開關

// 獲取元件引用
const draggablePanel = ref(null);
const sendButton = ref(null);

const screenSizeInInches = ref(null);

const qtyInput = ref({});

let abnormalBusy = false

//== timerDisplay用 ==
const restoredKeys = new Set();

const timerMap = new Map();
const timerRefMap = new Map();
const timerElMap = new Map();

const lastTickMsMap = reactive(new Map())   // key: item.id, value: 畫面最後一次 @update:time 的毫秒數
const frozenMsMap   = reactive(new Map())   // key: item.id, value: 按結束時要凍結顯示的毫秒數

const pausedMap = reactive(new Map())       // key -> boolean

let __disposedAll = false;

const lastKeys = ref(new Set());

let _endReloadLock = false;
let _endReloadPromise = null;

const getUid = () => (currentUser.value?.empID ? String(currentUser.value?.empID) : '')

const keyOf = (row, uId) => `${row.id}:${row.assemble_id}:${processTypeOf(row)}:${uId}`

const makeKey = (row) => keyOf(row, getUid())     // keyOf + getUid，避免 undefined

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

// 20260716版
async function handleSyncKey(syncKey) {
  const u = getUid()
  if (!u) return

  // ✅ 1) 先重撈，讓 b 出現在 End 清單
  await getMaterialsAndAssemblesByUser({ user_id: u })

  console.log(
  '[121100020631][END DEBUG]',
  materials_and_assembles_by_user.value
    ?.filter(row => String(row.order_num) === '121100020631')
    ?.map(row => ({
      order_num: row.order_num,
      material_id: row.material_id,
      assemble_id: row.assemble_id,

      waiting_send: row.waiting_send,

      is_lack_batch_order: row.is_lack_batch_order,
      all_batches_end_finished: row.all_batches_end_finished,

      batch_count: row.batch_count,
      end_finished_batch_count: row.end_finished_batch_count,

      bom_all_ready_raw: row.bom_all_ready_raw,
      bom_all_ready: row.bom_all_ready,

      has_pending_assem: row.has_pending_assem,
      can_send_to_warehouse: row.can_send_to_warehouse,

      checkbox_disable: row.checkbox_disable,
      select_disable: row.select_disable,
      send_disable: row.send_disable,

      waiting_message: row.waiting_message,
    }))
)

  await nextTick()

  const rows = materials_and_assembles_by_user.value || []
  const row = rows.find(r => makeKey(r, u) === syncKey)

  if (row) {
    if (shouldRestoreEndTimer(row)) {
      await ensureRestored(row, true)
    } else {
      // 已完成或已入庫時，呼叫一次以清除可能殘留的 timer
      await ensureRestored(row, false)
    }
  }
}

// === watch ===

watch(search, (newValue) => {
  // 每次繼續輸入時，取消前一次尚未執行的搜尋
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }

  isSearchLoading.value = true;

  // 輸入停止 300ms 後才真正篩選
  searchTimer = setTimeout(async () => {
    tableSearch.value = String(newValue || '').trim();

    // 等待 v-data-table 完成篩選與畫面更新
    await nextTick();

    // 再等瀏覽器完成一至兩次畫面繪製
    await new Promise(resolve => {
      requestAnimationFrame(() => {
        requestAnimationFrame(resolve);
      });
    });

    isSearchLoading.value = false;
    searchTimer = null;
  }, 300);
});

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

watch(() => pagination.itemsPerPage, (val) => {
  if (!currentUser.value?.empID) return
  //if (!currentUser.value) return

    currentUser.value.setting_items_per_page = Number(val) || 10

    localStorage.setItem('loginedUser', JSON.stringify(currentUser.value))
    sessionStorage.setItem('auth_user', JSON.stringify(currentUser.value))
  },
  { immediate: true }
)

//== timerDisplay用 ==

// 20260716版
watch(
  () => [
    materials_and_assembles_by_user.value,
    currentUser.value?.empID
  ],
  async ([rows, empID]) => {
    if (!empID) return
    if (!Array.isArray(rows) || rows.length === 0) return

    for (const row of rows) {
      const k = makeKey(row)

      // 已完成／待送出／已入庫列：
      // 即使以前 restored 過，也要清除殘留 timer
      if (!shouldRestoreEndTimer(row)) {
        try {
          await ensureRestored(row)
        } catch (error) {
          console.warn(
            '[End][watch] clear invalid timer failed',
            k,
            error
          )
        }

        restoredKeys.add(k)
        frozenMsMap?.delete?.(k)
        continue
      }

      // 真正 active 的資料只 restore 一次
      if (restoredKeys.has(k)) {
        continue
      }

      try {
        await ensureRestored(row)
        restoredKeys.add(k)

        // active row 不應保留舊的凍結值
        frozenMsMap?.delete?.(k)
      } catch (error) {
        // 失敗時不要加 restoredKeys，下一次可再重試
        console.warn(
          '[End][watch] ensureRestored failed',
          {
            key: k,
            assemble_id: row.assemble_id,
            error,
          }
        )
      }
    }
  },
  {
    immediate: true,
    deep: false
  }
)

//=== computed ===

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

//const c_isBlinking = computed(() => selectedItems.value.length === 0);

/*
const hasSelectedSendableRows = computed(() => {
  const selectedIdx = Array.isArray(selectedItems.value)
    ? selectedItems.value
    : []

  return selectedIdx.some(idx => {
    const row = materials_and_assembles_by_user.value.find(
      item => item.index === idx
    )

    return canSendToWarehouse(row)
  })
})
*/

// ===============================================
// 統一 table index 型別
// 避免 row.index 是 Number
// selectedItems 是 String
// ===============================================
const normalizeRowIndex = value =>
  String(value ?? '').trim()

/*
// 20260725版
const hasSelectedSendableRows = computed(() => {
  const selectedIdx = Array.isArray(
    selectedItems.value
  )
    ? selectedItems.value
        .map(normalizeRowIndex)
        .filter(Boolean)
    : []

  if (selectedIdx.length === 0) {
    return false
  }

  return selectedIdx.some(idx => {
    const row =
      materials_and_assembles_by_user.value.find(
        item =>
          //normalizeRowIndex(item.index) === idx
          normalizeRowIndex(item.index) ===
          normalizeRowIndex(idx)
      )

    if (!row) {
      return false
    }

    // 畫面已被後端標示為待送出，就允許送出。
    // 不要在按鈕 enable 階段再次用 completed_qty 等欄位攔截。
    return isEndWaitingSend(row)
  })
})
*/
// 20260809版
const hasSelectedSendableRows = computed(() => {
  const selectedIdx = Array.isArray(
    selectedItems.value
  )
    ? selectedItems.value
        .map(normalizeRowIndex)
        .filter(Boolean)
    : []

  if (selectedIdx.length === 0) {
    return false
  }

  const selectedRows = selectedIdx
    .map(idx => {
      return (
        materials_and_assembles_by_user.value
          .find(
            item =>
              normalizeRowIndex(
                item.index
              )
              === normalizeRowIndex(idx)
          )
      )
    })
    .filter(Boolean)

  if (selectedRows.length === 0) {
    return false
  }

  // ==========================================================
  // 重要：
  // 選中的任何一筆只要後端標示 send_disable，
  // 整個送出按鈕都不可使用。
  // ==========================================================
  const hasDisabledRow =
    selectedRows.some(row => {
      return (
        row.can_send_to_warehouse !== true
        || row.send_disable === true
        || row.checkbox_disable === true
        || row.select_disable === true
      )
    })

  if (hasDisabledRow) {
    return false
  }

  // 至少要有一筆是 End 待送出資料
  return selectedRows.some(row =>
    isEndWaitingSend(row)
  )
})
//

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
    pagination.itemsPerPage = Number(currentUser.value?.setting_items_per_page) || 10;
    currentUser.value.setting_lastRoutingName = routeName.value;

    localStorage.setItem('loginedUser', JSON.stringify(currentUser?.value));
    sessionStorage.setItem('auth_user', JSON.stringify(currentUser?.value));
  }

  console.log("currentUser:", currentUser.value?.empID || '');

  if (!currentUser.value?.empID) {
    console.warn('[End] mounted skip initialize: empty empID', currentUser.value);
    return;
  }

  initialize();

  //// ###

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

    // --------------------------------------------------
    // 避免重複註冊 AGV Socket listener
    // --------------------------------------------------
    socket.value.off('station2_error')
    socket.value.off('station2_agv_start')
    socket.value.off('station2_agv_begin')
    socket.value.off('station3_agv_end')
    socket.value.off('station2_agv_ready')

    socket.value.on('station2_error', async () => {
      console.log("receive station2_error socket...");
      activeColor.value = 'green'  // 預設亮綠燈, 區域閒置
    });

    socket.value.on('station2_agv_start', async () => {
      console.log('AGV 運行任務開始，press Start按鍵, 收到 station2_agv_start 訊息');

      // 取乾淨且去重的 index 陣列
      const selectedIdx = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
      if (selectedIdx.length === 0) {
        console.warn('沒有選取任何項目');
        return;
      }

      activeColor.value='yellow';  // 物料進站

      for (const idx of selectedIdx) {
        const rec = materials_and_assembles_by_user.value.find(
          //i => i.index === idx
          item =>
                normalizeRowIndex(item.index) ===
                normalizeRowIndex(idx)
        );
        if (!rec) {
          console.warn('找不到資料，index =', idx);
          continue;
        }
        console.log('targetItem:', rec);

        try {
          await updateMaterial({
            id: rec.id,
            record_name: 'show3_ok',
            record_data: 16,            // AGV start
          });
        } catch (e) {
          console.error(`updateMaterial 失敗，material.id=${rec.id}`, e);
        }

        // Assemble：優先用 rec.assemble_id，沒有就退回 rec.id
        const assembleId = rec.assemble_id ?? rec.id;
        try {
          await updateAssemble({
            assemble_id: assembleId,
            record_name: 'show3_ok',
            record_data: 16,
          });
        } catch (e) {
          console.error(`updateAssemble 失敗，assemble_id=${assembleId}`, e);
        }
      }
    });

    //20260725版
    socket.value.on('station2_agv_begin', async () => {
      console.log('AGV暫停, 收到 station2_agv_begin 訊息');

      // 記錄 agv 在站與站之間運行開始時間
      agv2StartTime.value = new Date();
      console.log('AGV Start time:', agv2StartTime.value);

      /*
      // 取乾淨且去重的 index 陣列
      const selectedIdx = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
      if (selectedIdx.length === 0) {
        console.warn('沒有選取任何項目');
        return;
      }
      */
      //
      const pendingEntries =
        Array.isArray(agvPendingEntries.value)
          ? agvPendingEntries.value
          : []

      if (pendingEntries.length === 0) {
        console.warn('[station2_agv_begin] 沒有 AGV 待處理資料')
        return
      }
      //

      //let successCount = 0;

      //for (const idx of selectedIdx) {
      let successCount = 0

      const updatedMaterialIds = new Set()

      /*
      for (const idx of selectedIdx) {
        const rec = materials_and_assembles_by_user.value.find(
          //i => i.index === idx
          item =>
                normalizeRowIndex(item.index) ===
                normalizeRowIndex(idx)
        );
        if (!rec) {
          console.warn('找不到資料，index =', idx);
          continue;
        }
      */
      //
      for (const entry of pendingEntries) {
        const rec =
          materials_and_assembles_by_user.value.find(
            item =>
              Number(item.id || 0) ===
                Number(entry.id || 0) &&
              Number(item.assemble_id || 0) ===
                Number(entry.assemble_id || 0)
          )

        // 即使清單已刷新，也使用保存資料
        const materialId = Number(rec?.id || entry.id || 0)

        const assembleId = Number(rec?.assemble_id || entry.assemble_id || 0)

        if (!materialId || !assembleId) {
          console.warn(
            '[station2_agv_begin] 無效資料:',
            entry
          )
          continue
        }

        console.log('targetItem:', rec);

        /*
        try {
          await updateMaterial({
            id: rec.id,
            record_name: 'show3_ok',
            record_data: 10,          // 10: agv 移動至成品區中
          });
        } catch (e) {
          console.error(`updateMaterial 失敗，material.id=${rec.id}`, e);
        }
        */
        //
        //const materialId = Number(rec.id || 0)

        if (materialId > 0 && !updatedMaterialIds.has(materialId)) {
          try {
            await updateMaterial({
              id: materialId,
              record_name: 'show3_ok',
              record_data: 10,
            })

            updatedMaterialIds.add(materialId)
          } catch (e) {
            console.error(`updateMaterial 失敗，material.id=${materialId}`, e)
          }
        }

        /*
        const assembleId = rec.assemble_id ?? rec.id;
        try {
          await updateAssemble({
            assemble_id: assembleId,
            record_name: 'show3_ok',
            record_data: 10,        // 10: agv 移動至成品區中
          });
          successCount++;
        } catch (e) {
          console.error(`updateAssemble 失敗，assemble_id=${assembleId}`, e);
        }
        */
        //
        //const assembleId = Number(rec.assemble_id || rec.id || 0)

        try {
          await updateAssemble({
            assemble_id: assembleId,
            record_name: 'show3_ok',
            record_data: 10,
          })

          successCount++
        } catch (e) {
          console.error(`updateAssemble 失敗，assemble_id=${assembleId}`, e)
        }
      }

      // 成功至少一筆再更新 AGV 狀態與 UI
      if (successCount > 0) {
        await updateAGV({
          id: 1,
          status: 2,  // 行走中
          station: 3, // 行走至成品區
        });

        background.value = '#10e810';   // 變換黃綠燈顏色
        activeColor.value = 'SeaGreen';  // 物料出站
      } else {
        console.warn('沒有任何資料成功更新，略過 AGV 狀態更新與 UI 變更');
      }
    })

    //20260725版
    //socket.value.on('station3_agv_end', async () => {
    //  console.log('收到 station3_agv_end 訊息, AGV已到達成品區!')
    //
    //20260725版
    socket.value.on('station3_agv_end', async () => {
      console.log('收到 station3_agv_end 訊息, AGV已到達成品區!')

      if (isFinishingAGV.value) {
        console.warn('[station3_agv_end] 已在處理中，忽略重複事件')
        return
      }

      isFinishingAGV.value = true

      try {
        agv2EndTime.value = new Date()

        const startDate = new Date(agv2StartTime.value || Date.now())

        const endDate = new Date(agv2EndTime.value || Date.now())

        const startMs = Number(startDate)
        const endMs = Math.max(Number(endDate), startMs)

        const formattedStartTime = formatDateTime(new Date(startMs))

        const formattedEndTime = formatDateTime(new Date(endMs))

        const agv2PeriodTime = calculatePeriodTime(new Date(startMs), new Date(endMs))

        console.log('AGV 運行 Start Time:', formattedStartTime)

        console.log('AGV 運行 End Time:', formattedEndTime)

        console.log('AGV 運行 Period:', agv2PeriodTime)

        /*
        const selectedIdx = Array.isArray(
          selectedItems.value
        )
          ? [...new Set(selectedItems.value)]
          : []

        if (selectedIdx.length === 0) {
          console.warn('沒有選取任何項目')
          return
        }
        */

        /*
        if (isFinishingAGV.value) {
          console.warn(
            '[station3_agv_end] 已在處理中，忽略重複事件'
          )
          return
        }

        isFinishingAGV.value = true
        */

        const pendingEntries =
          Array.isArray(agvPendingEntries.value)
            ? [...agvPendingEntries.value]
            : []

        console.log('[station3_agv_end] pendingEntries:', pendingEntries)

        if (pendingEntries.length === 0) {
          console.error('[station3_agv_end] 找不到叫車時保存的資料')

          // 即使資料遺失，也不能讓燈一直閃
          isFlashLed.value = false
          activeColor.value = 'green'
          isFinishingAGV.value = false

          showSnackbar('AGV 已到站，但找不到待送出資料，請重新整理確認!', 'red accent-2')

          return
        }
        //

        // ------------------------------------------------------------
        // 找出可送出的資料
        // ------------------------------------------------------------
        /*
        const selectedRows = selectedIdx
          .map(idx =>
            materials_and_assembles_by_user.value.find(
              //item => item.index === idx
              item =>
                    normalizeRowIndex(item.index) ===
                    normalizeRowIndex(idx)
            )
          )
          .filter(Boolean)
          .filter(row => canSendToWarehouse(row))
        */
        //
        const selectedRows =
        pendingEntries.map(entry => {
          const currentRow =
            materials_and_assembles_by_user.value.find(
              row =>
                Number(row.id || 0) ===
                  Number(entry.id || 0) &&
                Number(row.assemble_id || 0) ===
                  Number(entry.assemble_id || 0)
            )

          if (currentRow) {
            return currentRow
          }

          // 畫面資料若已刷新消失，仍保留叫車時資料
          return {
            id: Number(entry.id || 0),
            assemble_id: Number(
              entry.assemble_id || 0
            ),
            order_num:
              entry.order_num || '',

            process_step_code: 0,
            show2_ok: 10,

            isAssembleStationShow: true,
            isWarehouseStationShow: false,

            completed_qty: 1,
          }
        })
        .filter(row =>
          Number(row.id || 0) > 0 &&
          Number(row.assemble_id || 0) > 0
        )
        //

        if (selectedRows.length === 0) {
          console.warn('選取資料沒有可送出的完成列')
          return
        }

        // ------------------------------------------------------------
        // 同一 material_id 只保留一筆。
        //
        // 避免同工單有 b1 / b2 或其他顯示列時，
        // 重複建立 process_type=3。
        // ------------------------------------------------------------
        /*
        const sendableRows = Array.from(
          new Map(
            selectedRows.map(row => [
              Number(row.id),
              row,
            ])
          ).values()
        )
        */
        //
        const sendableRows = Array.from(
          new Map(
            selectedRows.map(row => [
              [
                Number(row.id || 0),
                Number(row.assemble_id || 0),
              ].join('_'),
              row,
            ])
          ).values()
        )
        //

        console.log('[station3_agv_end] sendableRows:',
          sendableRows.map(row => ({
            material_id: row.id,
            assemble_id: row.assemble_id,
            order_num: row.order_num,
            receive_qty: row.receive_qty,
            delivery_qty: row.delivery_qty,
            total_completed_qty_num:
              row.total_completed_qty_num,
          }))
        )

        let successCount = 0
        const successRows = []

        // ============================================================
        // AGV 已抵達成品區
        //
        // 正確順序：
        // 1. createProcess(type=3)
        // 2. sendAssembleToWarehouse()
        //
        // 不可反過來，因為 sendAssembleToWarehouse 可能先把：
        //   isAssembleStationShow = false
        //   isWarehouseStationShow = true
        //
        // 造成 createProcess(type=3) 的後端條件更新不到資料。
        // ============================================================
        for (const rec of sendableRows) {
          const materialId = Number(rec.id || 0)
          const assembleId = Number(
            rec.assemble_id || 0
          )

          if (!materialId || !assembleId) {
            console.warn('[station3_agv_end] 無效 material_id / assemble_id:', {
                material_id: rec.id,
                assemble_id: rec.assemble_id,
                order_num: rec.order_num,
            })
            continue
          }

          try {
            // --------------------------------------------------------
            // 步驟1：建立 AGV 組裝區 -> 成品區 process
            //
            // process_type:
            // 29 = 等待AGV(組裝區)
            // 3  = AGV運行(組裝區->成品區)
            // --------------------------------------------------------
            const processResult = await createProcess({
              begin_time: formattedStartTime,
              end_time: formattedEndTime,
              periodTime: agv2PeriodTime,

              user_id: 'AGV2-2',
              order_num: rec.order_num,

              id: materialId,
              assemble_id: assembleId,

              process_type: 3,
              normal_work_time: true,
            })

            console.log('[station3_agv_end] createProcess type=3 成功:', {
                material_id: materialId,
                assemble_id: assembleId,
                result: processResult,
            })

            // --------------------------------------------------------
            // 步驟2：正式轉為 Warehouse 待入庫
            // --------------------------------------------------------
            const sendResult = await sendAssembleToWarehouse({
              id: materialId,
              assemble_id: assembleId,
              mode: 'agv',
            })

            console.log('[station3_agv_end] sendAssembleToWarehouse 成功:', {
                material_id: materialId,
                assemble_id: assembleId,
                result: sendResult,
            })

            // --------------------------------------------------------
            // 步驟3：同步數量
            //
            // 優先取完成總數量。
            // 不可用：
            //   total_assemble_qty + delivery_qty
            //
            // 否則72會再次累加成144。
            // --------------------------------------------------------
            const completedQty = Math.max(
              Number(
                rec.total_completed_qty_num
              ) || 0,
              Number(rec.total_completed_qty) || 0,
              Number(rec.receive_qty) || 0,
              Number(rec.delivery_qty) || 0,
              0
            )
            /*
            await updateMaterial({
              id: materialId,
              record_name: 'must_allOk_qty',
              record_data: completedQty,
            })

            await updateMaterial({
              id: materialId,
              record_name: 'assemble_qty',
              record_data: completedQty,
            })

            await updateMaterial({
              id: materialId,
              record_name: 'total_assemble_qty',
              record_data: completedQty,
            })
            */
            successCount++

            successRows.push({
              material_id: materialId,
              assemble_id: assembleId,
              order_num: rec.order_num,
            })
          } catch (e) {
            console.error('[station3_agv_end] AGV送達處理失敗:', {
                material_id: materialId,
                assemble_id: assembleId,
                order_num: rec.order_num,
                error: e,
            })
          }  // end try{} loop
        } // end for loop

        // ============================================================
        // 更新 AGV 與畫面
        // ============================================================
        if (successCount > 0) {
          try {
            await updateAGV({
              id: 1,
              status: 1,
              station: 3,
            })
          } catch (e) {
            console.error('更新 AGV 狀態失敗:', e)
          } // end try{} loop

          activeColor.value = 'DarkOrange'

          await delay(3000)

          isFlashLed.value = false

          // ----------------------------------------------------------
          // 此時只是到達 Warehouse、等待入庫，
          // 不可以使用 warehouse-stock-in。
          //
          // warehouse-stock-in 應保留給真正完成入庫時使用。
          // ----------------------------------------------------------
          socket.value?.emit('assemble-delivered-callAGV', {
              source: 'PickReportForAssembleEnd',

              transport: 'agv',

              reason: 'station3_agv_arrived_warehouse',

              material_ids: successRows.map(row => row.material_id),

              assemble_ids: successRows.map(row => row.assemble_id),

              order_nums: successRows.map(row => row.order_num),
          })  // end socket.emit

          selectedItems.value = []

          localStorage.removeItem('selectedItems')
        } else {
          console.warn(
            '沒有任何資料成功轉為待入庫，略過 AGV 狀態與 UI 收尾'
          )
        } // end if-else loop
        /*
        await reloadEndLocked()

        activeColor.value = 'green'

        //
        agvPendingEntries.value = []
        isFinishingAGV.value = false
        isFlashLed.value = false
        //
      })
      */
      //
        await reloadEndLocked()

      } catch (err) {
        console.error('[station3_agv_end] 收尾失敗:', {
            message: err?.message,
            response: err?.response?.data,
            status: err?.response?.status,
            stack: err?.stack,
            error: err,
        })

        showSnackbar(
          err?.response?.data?.message ||
          err?.message ||
          'AGV 到站收尾失敗，請重新整理確認!',
          'red accent-2'
        )

      } finally {
        console.log('[station3_agv_end] 執行 finally，停止閃燈')

        isFlashLed.value = false
        activeColor.value = 'green'

        isFinishingAGV.value = false
        isCallAGV.value = false

        agvPendingEntries.value = []

        selectedItems.value = []
        localStorage.removeItem('selectedItems')
      } //end try{} loop
    })
    //

    // 20260724-25版
    socket.value.on('station3_trans_end', async (data) => {
      console.log("收到 station3_trans_ready訊息...", data);

      socket.value.emit('station3_trans_over');
      console.log('送出 station3_trans_over 訊息...');

      // 記錄 forklift 在站與站之間運行結束時間
      forklift2EndTime.value = new Date();
      console.log('forklift end time:', forklift2EndTime.value);

      // 取乾淨且去重的 index 陣列
      const selectedIdx = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
      if (selectedIdx.length === 0) {
        console.warn('沒有選取任何項目');
        return;
      }

      const sendableIdx = selectedIdx.filter(idx => {
        const row = materials_and_assembles_by_user.value.find(
          //item => item.index === idx
          item =>
                normalizeRowIndex(item.index) ===
                normalizeRowIndex(idx)
        )
        return canSendToWarehouse(row)
      })

      if (sendableIdx.length === 0) {
        console.warn('選取資料沒有可送出的完成列')
        return
      }

      // ========================================================
      // 步驟1：
      // 同一 material 的正常列、異常列一次送給後端。
      // 不可逐筆呼叫 sendAssembleToWarehouse。
      // ========================================================
      console.log('trans_end 處理步驟1：整理勾選的待送出資料...');

      // ========================================================
      // 先取得本次有勾選的 material_id。
      //
      // 使用者只要勾選同工單任一筆待送出列，
      // 就必須把該 material 下所有待送出完成列一起送出，
      // 包含正常列與異常返工列。
      // ========================================================
      const selectedMaterialIds = new Set();

      for (const idx of sendableIdx) {
        const rec =
          materials_and_assembles_by_user.value.find(
            //item => item.index === idx
            item =>
                  normalizeRowIndex(item.index) ===
                  normalizeRowIndex(idx)
          );

        if (!rec) {
          console.warn('[station3_trans_end] 找不到資料，index =', idx);
          continue;
        }

        const materialId = Number(rec.id || 0);

        if (materialId > 0) {
          selectedMaterialIds.add(materialId);
        }
      }

      // ========================================================
      // 從目前 End 清單中，收集這些 material 的「全部待送出列」。
      //
      // 不可只使用 selectedItems，否則可能漏掉：
      //   正常 a2 = 62
      //   a2-異常 = 10
      // ========================================================
      const selectedGroups = new Map();

      for (const rec of materials_and_assembles_by_user.value) {
        const materialId = Number(rec.id || 0);
        const assembleId = Number(rec.assemble_id || 0);

        // 只處理本次勾選到的工單
        if (!selectedMaterialIds.has(materialId)) {
          continue;
        }

        // 必須是 End 的待送出完成列
        if (!canSendToWarehouse(rec)) {
          continue;
        }

        if (!assembleId) {
          console.warn('[station3_trans_end] assemble_id 無效:', rec);
          continue;
        }

        if (!selectedGroups.has(materialId)) {
          selectedGroups.set(materialId, {
            material_id: materialId,
            order_num: rec.order_num,
            assemble_ids: [],
            rows: [],
          });
        }

        const group = selectedGroups.get(materialId);

        group.assemble_ids.push(assembleId);
        group.rows.push(rec);
      }

      // 防止沒有整理到任何資料
      if (selectedGroups.size === 0) {
        console.warn('[station3_trans_end] 沒有可批次送出的資料');
        return;
      }

      // 每一個 material 只呼叫一次
      for (const group of selectedGroups.values()) {
        const assembleIds = [
          ...new Set(group.assemble_ids),
        ];

        console.log('[station3_trans_end] 批次送出:', {
            material_id: group.material_id,
            order_num: group.order_num,
            assemble_ids: assembleIds,
        });

        try {
          const response = await sendAssembleToWarehouse({
            id: group.material_id,
            assemble_ids: assembleIds,
            mode: 'forklift',

            user_id:
              currentUser.value?.empID
              ?? currentUser.value?.emp_id
              ?? '',
          });

          const result = response?.data ?? response;

          if (result?.status === false) {
            throw new Error(
              result?.message
              || `工單 ${group.order_num} 送出失敗`
            );
          }

          // 20260817版 add
          // ========================================================
          // 20260817
          // 堆高機：組裝區 -> 成品區
          //
          // sendAssembleToWarehouse() 負責切換 Warehouse 狀態；
          // createProcess(type=6) 負責 Information 搬運歷程。
          //
          // 同一 material 只建立一次。
          // ========================================================

          const forkliftProcessResult = await createProcess({
            id: group.material_id,

            user_id:
              currentUser.value?.empID
              ?? currentUser.value?.emp_id
              ?? '',

            process_type: 6,

            normal_work_time: true,
          })

          console.log(
            '[station3_trans_end] createProcess type=6:',
            {
              material_id: group.material_id,
              result: forkliftProcessResult,
            }
          )
          //

          console.log('[station3_trans_end] 送出成功:', result );
        } catch (e) {
          console.error('步驟1 更新失敗：material_id =', group.material_id, e);

          throw e;
        }
      }

      console.log('trans_end 處理步驟1完成...');

      // 插入延遲 3 秒
      await delay(3000);

      // 清理選取
      selectedItems.value = [];

      //
      socket.value?.emit('warehouse-stock-in', {
        source: 'PickReportForAssembleEnd',
        transport: 'forklift',
        reason: 'after_sendAssembleToWarehouse',
      })
      //

      if (localStorage.getItem('selectedItems')) {
        localStorage.removeItem('selectedItems');
      }

      //待待
      //window.location.reload(true);   // true:強制從伺服器重新載入, false:從瀏覽器快取中重新載入頁面（較快，可能不更新最新內容,預設)
      await reloadEndLocked();
      // ✅ 回到預設亮綠燈/區域閒置, 這樣「送達」完刷新資料後，就會回到閒置綠燈
      activeColor.value = 'green';
    })

    socket.value.on('station2_agv_ready', async () => {
      console.log('AGV 已在組裝區裝卸站, 收到 station2_agv_ready 訊息...');

      order_num_on_agv_blink.value = '';

      // 記錄等待 agv 到站結束時間
      agv1EndTime.value = new Date();
      console.log('AGV End time:', agv1EndTime.value);

      // 時間安全計算：確保 end >= start
      const startDate = new Date(agv1StartTime.value || Date.now());
      const endDate   = new Date(agv1EndTime.value   || Date.now());
      const startMs   = +startDate;
      const endMs     = Math.max(+endDate, startMs);

      const formattedStartTime = formatDateTime(new Date(startMs));
      const formattedEndTime   = formatDateTime(new Date(endMs));
      const agv1PeriodTime     = calculatePeriodTime(new Date(startMs), new Date(endMs));

      console.log('AGV 等待 Start Time:', formattedStartTime);
      console.log('AGV 等待 End   Time:', formattedEndTime);
      console.log('AGV 等待 Period    :', agv1PeriodTime);

      // 20261119版, remove block
      /*
      // 取乾淨且去重的 index 陣列
      const selectedIdx = Array.isArray(selectedItems.value)
        ? [...new Set(selectedItems.value)]
        : [];

      if (selectedIdx.length === 0) {
        console.warn('沒有選取任何項目');
        return;
      }

      // 只取第一筆建立 AGV 等待流程，避免同 material 多筆 B110 造成重複 29
      //const firstRec = materials_and_assembles_by_user.value.find(i =>
      //  selectedIdx.includes(i.index)
      //);

      const normalizedSelectedIdx = selectedIdx
      .map(normalizeRowIndex)
      .filter(Boolean)
      */
      //
      // 20261119版, BUG-02-FIX2
      // 使用叫車當時保存的固定資料，
      // 不再依賴目前畫面的勾選狀態。
      const pendingEntries =
        Array.isArray(agvPendingEntries.value)
          ? [...agvPendingEntries.value]
          : []

      if (pendingEntries.length === 0) {
        console.warn(
          '[station2_agv_ready] 無本次叫車資料，略過事件'
        )
        return
      }
      //

      /*
      // 只取第一筆建立 AGV 等待流程，避免同 material 多筆 B110 造成重複 29
      const firstRec =
        materials_and_assembles_by_user.value.find(i =>
          normalizedSelectedIdx.includes(
            normalizeRowIndex(i.index)
          )
        )

      if (!firstRec) {
        console.warn('找不到可建立 AGV 等待流程的資料');
        return;
      }

      let successCount = 0;

      try {
        await createProcess({
          begin_time: formattedStartTime,
          end_time: formattedEndTime,
          periodTime: agv1PeriodTime,
          user_id: 'AGV2-1',
          order_num: firstRec.order_num,
          id: firstRec.id,         // material id
          process_type: 29,        // 在組裝區等待 AGV
          normal_work_time: true,
        });

        successCount++;
      } catch (e) {
        console.error('createProcess 失敗, material_id =', firstRec.id, e);
      }
      */
      // 20260810版
      // ============================================================
      // 每個被勾選的 material 都要建立一筆
      // 「等待 AGV（組裝區）」Process。
      //
      // 注意：
      // 同一 material 可能有多個 B110 row，
      // 所以必須先依 material_id 去重。
      // ============================================================

      // 20261119版, remove block
      /*
      const selectedRows =
        materials_and_assembles_by_user.value
          .filter(row =>
            normalizedSelectedIdx.includes(
              normalizeRowIndex(
                row.index
              )
            )
          )

      if (selectedRows.length === 0) {
        console.warn(
          '找不到可建立 AGV 等待流程的資料'
        )

        return
      }


      // ============================================================
      // 依 material_id 去重
      // ============================================================

      const materialMap = new Map()

      for (const row of selectedRows) {

        const materialId = Number(
          row.id || 0
        )

        if (materialId <= 0) {
          continue
        }

        if (!materialMap.has(materialId)) {
          materialMap.set(
            materialId,
            row
          )
        }
      }

      const selectedMaterials = [
        ...materialMap.values()
      ]
      */
      //
      // 20261119版, BUG-02-FIX2
      // 僅使用本次叫車的有效資料。
      const selectedRows = pendingEntries.filter(
        row =>
          Number(row.id || 0) > 0 &&
          Number(row.assemble_id || 0) > 0
      )

      if (selectedRows.length === 0) {
        console.warn(
          '[station2_agv_ready] 找不到有效搬運資料'
        )
        return
      }

      // ============================================================
      // 每個 material 選擇最小 assemble_id 作為代表。
      // 同次搬運即使包含多筆 B110，
      // 仍然只建立一筆 type=29。
      // ============================================================

      const materialMap = new Map()

      for (const row of selectedRows) {

        const materialId = Number(row.id)
        const assembleId = Number(row.assemble_id)

        const existedRow = materialMap.get(materialId)

        if (
          !existedRow ||
          assembleId < Number(existedRow.assemble_id)
        ) {
          materialMap.set(materialId, row)
        }
      }

      const selectedMaterials = [
        ...materialMap.values()
      ]
      //

      console.log(
        '[station2_agv_ready] 建立 type=29:',
        selectedMaterials.map(row => ({
          material_id:
            row.id,

          order_num:
            row.order_num,
        }))
      )


      let successCount = 0


      // ============================================================
      // 每一個 material 建立一筆 type=29
      // ============================================================

      for (const rec of selectedMaterials) {

        try {

          const processResult =
            await createProcess({

              begin_time:
                formattedStartTime,

              end_time:
                formattedEndTime,

              periodTime:
                agv1PeriodTime,

              user_id:
                'AGV2-1',

              order_num:
                rec.order_num,

              id:
                Number(rec.id),

              // material 層級，不需要 assemble_id

              // 20261119版, modify
              //assemble_id:
              //  0,
              //
              // 2026119版, BUG-02-FIX2
              // 本次搬運的代表 assemble_id
              assemble_id:
                Number(rec.assemble_id),
              //

              process_type:
                29,

              normal_work_time:
                true,
            })


          console.log(
            '[station2_agv_ready] '
            + 'createProcess type=29 成功:',
            {
              material_id:
                rec.id,

              order_num:
                rec.order_num,

              result:
                processResult,
            }
          )


          successCount++

        } catch (e) {

          console.error(
            '[station2_agv_ready] '
            + 'createProcess type=29 失敗:',
            {
              material_id:
                rec.id,

              order_num:
                rec.order_num,

              error:
                e,
            }
          )
        }
      }


      // ============================================================
      // 至少一個 Process 建立成功才更新 AGV / UI
      // ============================================================

      if (successCount > 0) {

        await updateAGV({
          id: 1,

          status: 0,

          station: 2,
        })


        background.value =
          '#ffff00'

        isFlashLed.value =
          true

        activeColor.value =
          'blue'

      } else {

        console.warn(
          '沒有任何等待 AGV Process 建立成功'
        )
      }
      //

      // 成功才更新 AGV 狀態與 UI
      if (successCount > 0) {
        await updateAGV({
          id: 1,
          status: 0,  // ready
          station: 2, // 在組裝區
        });

        background.value = '#ffff00';
        isFlashLed.value = true;
        activeColor.value = 'blue'; // 機器人進站
      } else {
        console.warn('沒有任何流程寫入成功，略過 AGV 狀態更新與 UI 變更');
      }
    });

    socket.value.on('kuka_server_not_ready', (data) => {
      let temp_msg= data?.message || 'kuka端伺服器未準備好';
      console.warn(temp_msg);
      showSnackbar(temp_msg, 'red accent-2');
    });

    socket.value.on('triggerLogout', async (data) => {
      console.log("收到 triggerLogout 強迫登出訊息，empID:", data.empID, "目前 empID:", currentUser.value?.empID);

      if (data.empID && data.empID === currentUser.value?.empID) {
        console.log("本裝置符合 empID，執行強制登出流程");

        let payload = {
          itemsPerPage: 0,
          seeIsOk: '0',
          lastRoutingName: 'Main',
          empID: currentUser.value?.empID,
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

    socket.value?.on('assemble-batch-released', onAssembleBatchReleased);

    socket.value?.on('assemble-batch-released2', onAssembleEnded);

    socket.value?.on('assemble-delivered-callForklift', onAssembleDeliveredCallForklift);

    socket.value?.on('assemble-delivered-callAGV', onAssembleDeliveredCallAGV);

  } catch (error) {
    console.error('Socket連線失敗:', error);
  } // end try{} loop
});

onBeforeUnmount(() => {
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }

  // 移除 storage 事件
  window.removeEventListener('storage', onStorageSync)

  // ###
  if (resizeObserver && tableWrapRef.value) {
    resizeObserver.unobserve(tableWrapRef.value)
    resizeObserver.disconnect()
    resizeObserver = null
  }
  // ###

  if (!socket.value) return;

  // 移除 AGV listener，避免重新進入頁面後累積
  // --------------------------------------------------
  socket.value.off('station2_error')
  socket.value.off('station2_agv_start')
  socket.value.off('station2_agv_begin')
  socket.value.off('station3_agv_end')
  socket.value.off('station2_agv_ready')

  socket.value?.off('assemble-batch-released', onAssembleBatchReleased);
  socket.value?.off('assemble-batch-released2', onAssembleEnded);
  socket.value?.off('assemble-delivered-callForklift', onAssembleDeliveredCallForklift);
  socket.value?.off('assemble-delivered-callAGV', onAssembleDeliveredCallAGV);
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

  pagination.itemsPerPage = currentUser.value?.setting_items_per_page;

  initAxios();
  //initialize();
});

//=== method ===

const updateTableWidth = () => {
  if (!tableWrapRef.value) return
  tableWidth.value = tableWrapRef.value.clientWidth
}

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
  return u ? `PR_END_SYNC_${u}` : null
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

function frozenMsOf(row) {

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

const getT = (row) => useRowTimer(row, currentUser.value?.empID ?? '')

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

// ============================================================
// End 計時器恢復防線
//
// 只有真正存在 active process 的未完成工序，才能 restore timer。
// 已完成、待送出、已送 Warehouse、已入庫的資料都不能恢復計時。
// ============================================================
function shouldRestoreEndTimer(row) {
  if (!row) {
    return false
  }

  const stepCode = Number(
    row.process_step_code || 0
  )

  const show2Ok = Number(
    row.show2_ok || 0
  )

  const show3Ok = Number(
    row.show3_ok || 0
  )

  /*
  const whichStation = Number(
    row.whichStation || 0
  )
  */
  //
  // 20261119版 UI-TIMER-LOCK-01
  // 優先使用該批次 Assemble 的工作站狀態
  const whichStation = Number(
    row.assemble_whichStation ?? row.whichStation ?? 0
  )
  //

  // End 計時器只能認目前登入員工
  // 自己的 Process。
  //
  // 不可再使用：
  // active_process_id
  // process_id
  // show_timer
  const myProcessId = Number(
    row.my_process_id || 0
  )

  const myHasActiveProcess =
    row.my_has_active_process === true ||
    row.my_has_active_process === 1 ||
    row.my_has_active_process === '1'

  const waitingSend =
    row.waiting_send === true ||
    row.waiting_send === 1 ||
    row.waiting_send === '1'

  const materialFinished =
    row.isAllOk === true ||
    row.isAllOk === 1 ||
    row.isAllOk === '1' ||
    show2Ok >= 12 ||
    show3Ok >= 13

  const alreadyWarehouse =
    whichStation === 3 ||
    row.isWarehouseStationShow === true ||
    row.isWarehouseStationShow === 1 ||
    row.isWarehouseStationShow === '1'

  // 計時還原與完成數量輸入分開判斷。
  // input_end_disable 僅鎖定報工，不應抹除本人尚未結束的 Process。
  const rowFinished = stepCode === 0

  // 已入庫
  if (materialFinished) {
    return false
  }

  // F2: whichStation 是站別/物流顯示旗標，不能單獨否決
  // 已存在的本人檢驗 Process 還原。仍保留完成、待送出、
  // input_end_disable 等原有防線；實際切換須由後端再次驗證。
  if (alreadyWarehouse && !(stepCode === 2 && myHasActiveProcess && myProcessId > 0)) {
    return false
  }

  // 已完成或等待送出
  if (waitingSend || rowFinished) {
    return false
  }

  // 必須是未完成工序
  if (stepCode <= 0) {
    return false
  }

  // 必須存在目前登入員工自己的 active Process
  if (
    !myHasActiveProcess ||
    myProcessId <= 0
  ) {
    return false
  }

  return true
}

// 20260716版
async function ensureRestored(row, force = false) {
  if (!row) return null

  const k = makeKey(row)

  console.log(
    '[End][ensureRestored] enter',
    k,
    {
      emp: currentUser.value?.empID,
      assemble_id: row.assemble_id,
      process_step_code: row.process_step_code,

      //active_process_id: row.active_process_id,
      //my_process_id: row.my_process_id,
      //show_timer: row.show_timer,
      my_process_id: row.my_process_id,
      my_has_active_process:
        row.my_has_active_process,
      my_process_user_id:
        row.my_process_user_id,
      waiting_send: row.waiting_send,
      waiting_send: row.waiting_send,

      whichStation: row.whichStation,
      show2_ok: row.show2_ok,
      show3_ok: row.show3_ok,
      isAllOk: row.isAllOk,
    }
  )

  if (!currentUser.value?.empID) {
    return null
  }

  const uid = getUid()
  if (!uid) {
    return null
  }

  const processUserId = String(row.my_process_user_id || '').trim()

  if (processUserId && processUserId !== String(uid).trim()) {
    console.warn(
      '[End][ensureRestored] process user mismatch',
      {
        loginUser: uid,
        processUserId,
        assemble_id: row.assemble_id,
        my_process_id: row.my_process_id,
      }
    )

    return null
  }

  const t = useRowTimer(row, uid)
  if (!t) {
    return null
  }

  // ==========================================================
  // 關鍵修正：
  // 已完成、待送出、Warehouse、已入庫或無 active process，
  // 一律不呼叫 restoreProcess。
  // ==========================================================
  if (!shouldRestoreEndTimer(row)) {
    console.log('[End][ensureRestored] skip timer restore', k, {
        process_step_code: row.process_step_code,

        my_process_id: row.my_process_id,

        my_has_active_process: row.my_has_active_process,

        my_process_user_id: row.my_process_user_id,

        waiting_send: row.waiting_send,

        whichStation: row.whichStation,

        show2_ok: row.show2_ok,

        show3_ok: row.show3_ok,
    })

    // 防止舊 timer 繼續顯示
    try {
      // timerRef 指向 Vue TimerDisplay 元件，不是 setInterval handle。
      // 只停止元件的顯示計時；不清除 ref，避免後續重新掛載失敗。
      t.timerRef?.value?.pause?.()
    } catch (error) {
      console.warn(
        '[End][ensureRestored] clear timer failed',
        k,
        error
      )
    }

    if (t.isPaused) {
      t.isPaused.value = true
    }

    // 清除畫面上的舊凍結／計時資料
    frozenMsMap?.delete?.(k)

    // 標記已檢查，避免 watch 一直重複進入
    t.__restoredOnce = true

    return t
  }

  if (!force && t.__restoredOnce) {
    return t
  }

  const pType = processTypeOf(row)

  // 無法判斷 process type，不可呼叫 restore API
  if (![21, 22, 23].includes(Number(pType))) {
    console.warn(
      '[End][ensureRestored] invalid process type, skip',
      {
        key: k,
        processType: pType,
        process_step_code: row.process_step_code,
        work_num: row.work_num,
        assemble_work: row.assemble_work,
      }
    )

    t.__restoredOnce = true
    return t
  }

  // 確認要 restore 後才標記
  t.__restoredOnce = true

  console.log(
    '[End][ensureRestored][before]',
    k,
    'paused=',
    isPausedOf(row)
  )

  try {
    await t.restoreProcess(
      row.id,
      pType,
      uid,
      row.assemble_id || 0
    )

    const restoredProcessId = Number(t.processId?.value || 0)

    const expectedProcessId = Number(row.my_process_id || 0)

    if (!restoredProcessId || restoredProcessId !== expectedProcessId) {
      t.__restoredOnce = false
      t.dispose?.()
      console.warn('[End][ensureRestored] missing/mismatched restored process', {
        expectedProcessId, restoredProcessId,
        material_id: row.id, assemble_id: row.assemble_id, user_id: uid,
      })
      return null
    }

  } catch (error) {
    // restore 失敗時，允許下一次重新嘗試
    t.__restoredOnce = false

    console.error(
      '[End][ensureRestored] restoreProcess failed',
      {
        key: k,
        material_id: row.id,
        assemble_id: row.assemble_id,
        process_type: pType,
        error,
      }
    )

    throw error
  }

  console.log(
    '[End][ensureRestored][after]',
    k,
    'paused=',
    isPausedOf(row)
  )

  return t
}

// 20260716版
function processTypeOf(row) {
  const step = Number(row?.process_step_code || 0)

  const workNum = String(row?.work_num || row?.assemble_work || '').trim()

  if (
    step === 3 ||
    workNum.includes('B109') ||
    workNum.includes('組裝')
  ) {
    return 21
  }

  if (
    step === 2 ||
    workNum.includes('B110') ||
    workNum.includes('檢驗')
  ) {
    return 22
  }

  if (
    step === 1 ||
    workNum.includes('B106') ||
    workNum.includes('雷射')
  ) {
    return 23
  }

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
  const t = getT(row);

  if (!t.processId.value) {
    const pType = processTypeOf(row)
    // F2: 還原失敗不可改用一般 startProcess，避免意外建立新 Process。
    return null
  }
  return t
}

const onPauseToggle = async (row) => {
  const k = makeKey(row)
  console.log('[End][paused][before]', k, 'isPaused=', isPausedOf(row))

  // F1：不可讓按鈕外觀可操作、實際卻因 processId 為空而靜默返回。
  // 暫不自動建立 Process，避免跨使用者／跨 Assemble 產生重複工序。
  if (isEndTimerLocked(row)) {
    showSnackbar('此工序目前不可恢復計時，請重新整理確認狀態', 'red accent-2')
    return
  }

  if (!shouldRestoreEndTimer(row)) {
    console.warn('[End][F1] no eligible personal active process', {
      key: k,
      login_user: getUid(),
      material_id: row.id,
      assemble_id: row.assemble_id,
      my_process_id: row.my_process_id,
      my_has_active_process: row.my_has_active_process,
      my_process_user_id: row.my_process_user_id,
      process_step_code: row.process_step_code,
    })
    showSnackbar('未找到此員工在本工序的執行中紀錄；未進行計時切換', 'red accent-2')
    return
  }

  try {
    const t = await ensureRestored(row)
    const actualId = Number(t?.processId?.value || 0)
    const expectedId = Number(row.my_process_id || 0)
    if (!actualId || actualId !== expectedId) {
      console.warn('[End][F1] process id unavailable or mismatch', {
        key: k, actualId, expectedId,
      })
      showSnackbar('計時器尚未正確還原，請重新整理後再試', 'red accent-2')
      return
    }

    await t.toggleTimer()
    console.log('[End][paused][after]', k, 'isPaused=', t.isPaused.value)
  } catch (error) {
    console.error('[End][F1] toggle failed', { key: k, error })
    showSnackbar('計時操作失敗，請查看 Console 或聯絡管理人員', 'red accent-2')
  }
}

const initialize = async () => {
  try {
    console.log("initialize()...");

    await listSocketServerIP();
    console.log("initialize, socket_server_ip:", socket_server_ip.value)

    await getMaterialsAndAssemblesByUser({ user_id: currentUser.value?.empID });

    //
    console.log(
  '[121100020631][END DEBUG]',
  materials_and_assembles_by_user.value
    ?.filter(row => String(row.order_num) === '121100020631')
    ?.map(row => ({
      order_num: row.order_num,
      material_id: row.material_id,
      assemble_id: row.assemble_id,

      waiting_send: row.waiting_send,

      is_lack_batch_order: row.is_lack_batch_order,
      all_batches_end_finished: row.all_batches_end_finished,

      batch_count: row.batch_count,
      end_finished_batch_count: row.end_finished_batch_count,

      bom_all_ready_raw: row.bom_all_ready_raw,
      bom_all_ready: row.bom_all_ready,

      has_pending_assem: row.has_pending_assem,
      can_send_to_warehouse: row.can_send_to_warehouse,

      checkbox_disable: row.checkbox_disable,
      select_disable: row.select_disable,
      send_disable: row.send_disable,

      waiting_message: row.waiting_message,
    }))
)
    //

    // 為materials_and_assembles_by_user每個物件增加 pickEnd 屬性，初始為空陣列 []
    materials_and_assembles_by_user.value.forEach(item => {
      item.pickEnd = [];
    });

    await nextTick()

    // 把正確的時間 & 暫停狀態直接推到 <TimerDisplay />
    for (const row of materials_and_assembles_by_user.value) {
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

const checkReceiveQty = (item) => {
  console.log("checkReceiveQty(),", item);

  const total = Number(item.receive_qty) || 0;            //完成數量

  const temp = Number(item.must_receive_end_qty)          //應完成總數量
  const completed = toNum(item.total_completed_qty_num)  //已完成總數量
  const diff = Number(item.abnormal_qty)                  //異常數量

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

const onAbnormalQtyUpdate = (item, value) => {
  item.abnormal_qty = value;

  // 當 item.code = '109' 時，組裝途程, 自動同步到 item.isAssembleFirstAlarm_qty
  if (item.code === '109') {
    item.isAssembleFirstAlarm_qty = value;
  }

  // 保留原本的檢查邏輯
  checkAbnormalQty(item);
};

const checkAbnormalQty = (item) => {
  console.log("checkAbnormalQty(),", item);

  item.abnormal_qty = Number(item.abnormal_qty || 0);

  const total = Number(item.abnormal_qty) || 0;   //異常數量
  const temp = Number(item.must_receive_end_qty) - Number(item.receive_qty);  //應完成數量 - 完成數量
  if (total > temp) {
    abnormal_qty_alarm.value = '異常數量錯誤!';
    item.abnormal_tooltipVisible = true;      // 顯示 Tooltip
    setTimeout(() => {
      item.abnormal_tooltipVisible = false;   // 2秒後隱藏 Tooltip
      item.abnormal_qty = '';                 // 清空輸入欄位
    }, 2000);
    console.error('異常數量錯誤!');
  } else {
    item.abnormal_tooltipVisible = false;
  }
};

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
      return item.input_abnormal_disable ? '#e8eaf6' : '#ff0000'
    }).value,

    color: computed(() => {
      return item.input_abnormal_disable ? '#000' : '#fff'
    }).value,
  }
}

const setActive = (value) => {
  toggle_exclusive.value = value;       // 設置當前活動按鈕
  if (toggle_exclusive.value == 1) {
    showMenu.value = true;
    transport_message.value = '組裝料件人工送出'
  } else {
    showMenu.value = false;
    transport_message.value = '組裝料件自動送出'
  }
}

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

/*
const isSelected = (item) => {
  // 安全檢查，確保 item 和 item.columns 存在
  if (!item || !item.columns || typeof item.columns.index === 'undefined') {
    return false; // 預設未被選中
  }
  return selectedItems.value.includes(item.columns.index); // 根據 columns.index 檢查是否被選中
};
*/
// 20260725版
const isSelected = item => {
  const rowIndex = normalizeRowIndex(
    item?.columns?.index
  )

  if (!rowIndex) {
    return false
  }

  return selectedItems.value
    .map(normalizeRowIndex)
    .includes(rowIndex)
}

/*
const toggleSelect = (item) => {
  // 檢查是否已呼叫 AGV
  if (isCallAGV.value) {
    showSnackbar('已呼叫 AGV，工單不能改變！', 'red accent-2');
    return;     // 不改變選擇狀態
  }

  let nn = selectedItems.value.indexOf(item.columns.index);
  if (nn === -1) {
    selectedItems.value.push(item.columns.index);  // 若未選中，則添加 columns.index
  } else {
    selectedItems.value.splice(nn, 1);       // 若已選中，則移除 columns.index
  }
};
*/

/*
// 20260725版
const toggleSelect = (item) => {
  if (isCallAGV.value) {
    showSnackbar(
      '已呼叫 AGV，工單不能改變！',
      'red accent-2'
    )
    return
  }

  const rowIndex = normalizeRowIndex(
    item?.columns?.index
  )

  if (!rowIndex) {
    console.warn(
      '[toggleSelect] row index 無效:',
      item
    )
    return
  }

  const alreadySelected =
    selectedItems.value
      .map(normalizeRowIndex)
      .includes(rowIndex)

  if (alreadySelected) {
    selectedItems.value =
      selectedItems.value.filter(
        value =>
          normalizeRowIndex(value) !== rowIndex
      )
  } else {
    selectedItems.value = [
      ...selectedItems.value,
      rowIndex,
    ]
  }

  console.log(
    '[toggleSelect] selectedItems:',
    selectedItems.value
  )
}
*/
// 20260809版
const toggleSelect = (item) => {
  const row = item?.raw

  // ==========================================================
  // 缺料分批尚未全部在 End 結束
  // 後端已標示此列不可選取
  // ==========================================================
  if (
    row?.can_send_to_warehouse !== true
    || row?.checkbox_disable === true
    || row?.select_disable === true
  ) {
    showSnackbar(row?.waiting_message || '缺料分批尚未全部完成，不可勾選送料', 'red accent-2')

    return
  }

  // ==========================================================
  // 已呼叫 AGV，不可改選取
  // ==========================================================
  if (isCallAGV.value) {
    showSnackbar(
      '已呼叫 AGV，工單不能改變！',
      'red accent-2'
    )
    return
  }

  const rowIndex = normalizeRowIndex(
    item?.columns?.index
  )

  if (!rowIndex) {
    console.warn(
      '[toggleSelect] row index 無效:',
      item
    )
    return
  }

  const alreadySelected =
    selectedItems.value
      .map(normalizeRowIndex)
      .includes(rowIndex)

  if (alreadySelected) {
    selectedItems.value =
      selectedItems.value.filter(
        value =>
          normalizeRowIndex(value)
          !== rowIndex
      )
  } else {
    selectedItems.value = [
      ...selectedItems.value,
      rowIndex,
    ]
  }

  console.log(
    '[toggleSelect] selectedItems:',
    selectedItems.value
  )
}
//

/*
const onClickTrans = async () => {
  if (toggle_exclusive.value == 1) {
    await nextTick()      // 確保 DOM 是最新位置
    calcTransportRange()

    callForklift();       //人力推車
  } else {
    callAGV();            // KUKA AGV
  }
};
*/

/*
// 20260725版
const onClickTrans = async () => {
  console.log(
    '[onClickTrans] toggle_exclusive:',
    toggle_exclusive.value
  )

  if (Number(toggle_exclusive.value) === 1) {
    await nextTick()
    calcTransportRange()
    await callForklift()
  } else {
    await callAGV()
  }
}
*/
// 20260809版
const onClickTrans = async () => {
  console.log('[onClickTrans] toggle_exclusive:', toggle_exclusive.value)

  const selectedIdx = Array.isArray(selectedItems.value)
    ? selectedItems.value
        .map(normalizeRowIndex)
        .filter(Boolean)
    : []

  const selectedRows = selectedIdx
    .map(idx =>
      materials_and_assembles_by_user.value
        .find(
          row =>
            normalizeRowIndex(
              row.index
            )
            === normalizeRowIndex(idx)
        )
    )
    .filter(Boolean)

  // ==========================================================
  // 缺料分批未全部 End 完成
  // ==========================================================
  const lockedRow =
    selectedRows.find(row =>
      row.can_send_to_warehouse !== true
      || row.send_disable === true
      || row.checkbox_disable === true
      || row.select_disable === true
    )

  if (lockedRow) {
    showSnackbar(
      lockedRow.waiting_message
        || '同訂單尚有備料資料未送至組裝區，不可送出',
      'red accent-2'
    )

    return
  }

  if (selectedRows.length === 0) {
    showSnackbar('請選擇送料的工單!', 'red accent-2')
    return
  }

  if (Number(toggle_exclusive.value) === 1) {
    await nextTick()

    calcTransportRange()

    await callForklift()
  } else {
    await callAGV()
  }
}
//

const callForklift = async () => {
  console.log('callForklift()...');

  // ----------------------------------------------------------
  // 1. 取得勾選 index，先排除重複 index
  // ----------------------------------------------------------
  const selectedIdx = Array.isArray(selectedItems.value)
    ? [...new Set(selectedItems.value)]
    : [];

  if (selectedIdx.length === 0) {
    showSnackbar(
      '請選擇送料的工單!',
      'red accent-2'
    );
    return;
  }

  if (isCallForklift.value) {
    showSnackbar(
      '請不要重複按鍵!',
      'red accent-2'
    );
    return;
  }

  if (!selectedEmployee.value) {
    showSnackbar(
      '請先選擇堆高機人員!',
      'red accent-2'
    );
    return;
  }

  // ----------------------------------------------------------
  // 2. 將選取的 index 轉成完整資料列
  // ----------------------------------------------------------
  const selectedRows = selectedIdx
    .map(idx =>
      materials_and_assembles_by_user.value.find(
        //row => row.index === idx
        item =>
              normalizeRowIndex(item.index) ===
              normalizeRowIndex(idx)
      )
    )
    .filter(Boolean);

  if (selectedRows.length === 0) {
    showSnackbar(
      '找不到選取的工單資料!',
      'red accent-2'
    );
    return;
  }

  // ----------------------------------------------------------
  // 3. material 層級去重
  //
  // row.id 就是 material_id。
  // 同一 material 可能有多個 assemble row，
  // 但 type=6 與 material 欄位只處理一次。
  // ----------------------------------------------------------
  const sentRows = Array.from(
    new Map(
      selectedRows.map(row => [
        Number(row.id),
        row,
      ])
    ).values()
  );

  console.log(
    '[callForklift] selectedRows:',
    selectedRows.map(row => ({
      index: row.index,
      material_id: row.id,
      assemble_id: row.assemble_id,
      order_num: row.order_num,
    }))
  );

  console.log(
    '[callForklift] sentRows after material dedupe:',
    sentRows.map(row => ({
      material_id: row.id,
      assemble_id: row.assemble_id,
      order_num: row.order_num,
    }))
  );

  isCallForklift.value = true;

  try {
    // ========================================================
    // 步驟 1：
    // assemble 層級送出
    //
    // 同一 material 可能有多筆 B110 / assemble_id，
    // 所以 sendAssembleToWarehouse 使用 selectedRows。
    // ========================================================
    console.log(
      'trans_end 處理步驟1：送出 assemble 待入庫狀態...'
    );
    /*
    for (const rec of selectedRows) {
      const mid = Number(rec.id);
      const currentAssembleId = Number(
        rec.assemble_id || 0
      );

      if (!mid) {
        console.warn(
          '[callForklift] material_id 無效:',
          rec
        );
        continue;
      }

      await sendAssembleToWarehouse({
        id: mid,
        assemble_id: currentAssembleId,
        mode: 'manual',
      });
    }
    */
    //
    // ========================================================
    // 步驟 1：
    // 依 material_id 分組，一個工單只呼叫一次 API。
    //
    // 同一 material 下勾選的正常列、異常列，
    // assemble_id 必須一次放進 assemble_ids 傳給後端。
    // ========================================================
    console.log(
      'trans_end 處理步驟1：批次送出 assemble 待入庫狀態...'
    );

    // --------------------------------------------------------
    // 建立：
    // material_id => {
    //   material_id,
    //   assemble_ids: []
    // }
    // --------------------------------------------------------
    const selectedGroups = new Map();

    for (const rec of selectedRows) {
      const materialId = Number(rec.id);
      const assembleId = Number(
        rec.assemble_id || 0
      );

      if (!materialId) {
        console.warn(
          '[callForklift] material_id 無效:',
          rec
        );
        continue;
      }

      if (!assembleId) {
        console.warn(
          '[callForklift] assemble_id 無效:',
          rec
        );
        continue;
      }

      if (!selectedGroups.has(materialId)) {
        selectedGroups.set(materialId, {
          material_id: materialId,
          assemble_ids: [],
          order_num: rec.order_num,
        });
      }

      selectedGroups
        .get(materialId)
        .assemble_ids
        .push(assembleId);
    }

    // --------------------------------------------------------
    // 每個 material 呼叫一次 sendAssembleToWarehouse
    // --------------------------------------------------------
    for (const group of selectedGroups.values()) {
      const assembleIds = [
        ...new Set(group.assemble_ids),
      ];

      console.log(
        '[callForklift] sendAssembleToWarehouse:',
        {
          material_id: group.material_id,
          assemble_ids: assembleIds,
          order_num: group.order_num,
        }
      );

      const response = await sendAssembleToWarehouse({
        id: group.material_id,
        assemble_ids: assembleIds,

        // 後端只接受 agv 或 forklift
        mode: 'forklift',

        user_id:
          selectedEmployee.value?.emp_id
          || selectedEmployee.value?.id
          || selectedEmployee.value,
      });

      const result = response?.data ?? response;

      if (result?.status === false) {
        throw new Error(
          result?.message
          || `工單 ${group.order_num || group.material_id} 送出失敗`
        );
      }

      // 20260817版 add
      const forkliftUserId =
        selectedEmployee.value?.emp_id
        || selectedEmployee.value?.id
        || selectedEmployee.value
        || ''

      const forkliftProcessResult = await createProcess({
        id: group.material_id,

        user_id: forkliftUserId,

        process_type: 6,

        normal_work_time: true,
      })

      console.log(
        '[callForklift] createProcess type=6:',
        {
          material_id: group.material_id,
          result: forkliftProcessResult,
        }
      )
      //
    }

    /*
    // ========================================================
    // 步驟 2：
    // material 層級狀態更新
    //
    // 改用 sentRows，同一 material 只執行一次。
    // ========================================================
    console.log(
      'trans_end 處理步驟2：更新 material 狀態...'
    );

    for (const rec of sentRows) {
      const mid = Number(rec.id);

      if (!mid) {
        console.warn(
          '[callForklift] material_id 無效:',
          rec
        );
        continue;
      }

      // Material：成品站／等待入庫
      await updateMaterialRecord({
        id: mid,
        show1_ok: 3,
        show2_ok: 10,
        show3_ok: 3,
        whichStation: 3,
      });

      // Assemble：同步 material 下相關狀態
      await updateAssmbleDataByMaterialID({
        material_id: mid,
        delivery_qty: 0,

        record_name1: 'show1_ok',
        record_data1: 3,

        record_name2: 'show2_ok',
        record_data2: 10,

        record_name3: 'show3_ok',
        record_data3: 3,
      });

      // 人工堆高機搬運標記
      await updateMaterial({
        id: mid,
        record_name:
          'move_by_automatic_or_manual_2',
        record_data: false,
      });

      // must_allOk_qty 以完成／收料數為準
      await updateMaterial({
        id: mid,
        record_name: 'must_allOk_qty',
        record_data:
          Number(rec.receive_qty) || 0,
      });
    }
    */

    /*
    // ========================================================
    // 步驟 3：
    // 同一 material 只建立一次 type=6
    // ========================================================
    console.log(
      'trans_end 處理步驟3：建立 type=6 process...'
    );

    for (const rec of sentRows) {
      const mid = Number(rec.id);

      const processResult = await createProcess({
        user_id: selectedEmployee.value,
        id: mid,
        process_type: 6,
      });

      console.log(
        '[callForklift] createProcess type=6 result:',
        {
          material_id: mid,
          result: processResult,
        }
      );

      // 後端若回 duplicate=true，屬正常防重複，
      // 不需要中斷後續流程。
    }
    */

    /*
    // ========================================================
    // 步驟 4：
    // 完成數量與 material 顯示狀態
    //
    // 同樣使用 sentRows，避免同一 material 累加多次。
    // ========================================================
    console.log(
      'trans_end 處理步驟4：更新完成數量...'
    );

    for (const rec of sentRows) {
      const mid = Number(rec.id);
      const deliveryQty =
        Number(rec.delivery_qty) || 0;

      await updateMaterial({
        id: mid,
        record_name: 'assemble_qty',
        record_data: deliveryQty,
      });

      const totalAssembleQty =
        (Number(rec.total_assemble_qty) || 0)
        + deliveryQty;

      await updateMaterial({
        id: mid,
        record_name: 'total_assemble_qty',
        record_data: totalAssembleQty,
      });

      await updateMaterial({
        id: mid,
        record_name: 'isAssembleStationShow',
        record_data: true,
      });
    }
    */

    // --------------------------------------------------------
    // 等後端狀態同步
    // --------------------------------------------------------
    await delay(3000);

    // 清理選取
    selectedItems.value = [];
    localStorage.removeItem('selectedItems');

    // 刷新 End
    await reloadEndLocked();

    // --------------------------------------------------------
    // Socket 通知
    // --------------------------------------------------------
    socket.value?.emit(
      'assemble-delivered-callForklift',
      {
        reason: 'send_to_warehouse',

        // material 已去重
        material_ids: sentRows.map(
          row => Number(row.id)
        ),

        // assemble_id 保留所有實際送出的列
        assemble_ids: [
          ...new Set(
            selectedRows
              .map(row => Number(row.assemble_id || 0))
              .filter(id => id > 0)
          ),
        ],

        // 訂單編號去重
        order_nums: [
          ...new Set(
            sentRows
              .map(row => row.order_num)
              .filter(Boolean)
          ),
        ],
      }
    );

  } catch (err) {
    /*
    console.error(
      'trans_end 發生例外：',
      err
    );

    showSnackbar(
      '堆高機流程執行失敗，請稍後再試',
      'red accent-2'
    );
    */
    //
    console.error(
      '[station3_agv_end] 收尾失敗:',
      err
    )

    showSnackbar(
      err?.response?.data?.message ||
      err?.message ||
      'AGV 到站收尾失敗，請重新整理確認!',
      'red accent-2'
    )
    //

  } finally {
    // 保證解鎖
    await delay(3000);
    isCallForklift.value = false;

    isFlashLed.value = false
    activeColor.value = 'green'
    isFinishingAGV.value = false
  }
};

const callAGV = async () => {
  console.log("callAGV()...")

  const selectedRaw = Array.isArray(selectedItems.value) ? [...new Set(selectedItems.value)] : [];
  if (selectedRaw.length === 0) {
    showSnackbar('請選擇送料的工單!', 'red accent-2');
    return;
  }
  if (isCallAGV.value) {
    showSnackbar('請不要重複按鍵!', 'red accent-2');
    return;
  }

  const sentRows = selectedRaw
  .map(idx => materials_and_assembles_by_user.value.find(
    //kk => kk.index === idx
    item =>
          normalizeRowIndex(item.index) ===
          normalizeRowIndex(idx)
  ))
  .filter(Boolean)

  isCallAGV.value = true;
  try {
    // 讀 AGV 狀態
    await getAGV({ agv_id: 1 });
    console.log('hello, 組裝區叫車, AGV 狀態:', currentAGV.value);
    // 若要強制攔截忙碌可解開下列註解
    // if (currentAGV.value?.station !== 2 || currentAGV.value?.status !== 0) {
    //   showSnackbar('AGV 目前忙碌中...', 'red accent-2');
    //   return;
    // }

    // 將 index / id 映射成完整記錄
    /*
    const entries = selectedRaw.map(item => {
      const rec = materials_and_assembles_by_user?.value
        ? materials_and_assembles_by_user.value.find(
          //i => i.index === item
          item =>
                normalizeRowIndex(item.index) ===
                normalizeRowIndex(idx)
        )
        : null;
      // 兼容：若找不到 rec，fallback 用 item 當成 id/assemble_id
      return {
        index: item,
        id: rec?.id ?? item,
        assemble_id: rec?.assemble_id ?? rec?.id ?? item,
        order_num: rec?.order_num ?? null,
      };
    });
    */
    //
    const entries = selectedRaw.map(idx => {
      const rec =
        Array.isArray(
          materials_and_assembles_by_user.value
        )
          ? materials_and_assembles_by_user.value.find(
              row =>
                normalizeRowIndex(row.index) ===
                normalizeRowIndex(idx)
            )
          : null

      if (!rec) {
        console.warn(
          '[callAGV] 找不到勾選資料:',
          {
            idx,
            selectedRaw,
          }
        )
      }

      return {
        index: idx,
        id: Number(rec?.id || 0),
        assemble_id: Number(
          rec?.assemble_id || 0
        ),
        order_num:
          rec?.order_num || null,
      }
    })

    const validEntries = entries.filter(
      entry =>
        entry.id > 0 &&
        entry.assemble_id > 0
    )

    if (validEntries.length === 0) {
      showSnackbar(
        '找不到可叫車的工單資料!',
        'red accent-2'
      )
      return
    }

    //
    // 保存這次叫車的固定資料。
    // station3_agv_end 必須使用這份資料，不能重新依賴畫面勾選。
    agvPendingEntries.value = validEntries.map(
      entry => ({
        index: normalizeRowIndex(entry.index),
        id: Number(entry.id || 0),
        assemble_id: Number(
          entry.assemble_id || 0
        ),
        order_num: entry.order_num || '',
      })
    )

    console.log(
      '[callAGV] 保存待送出資料:',
      agvPendingEntries.value
    )
    //

    // 送出叫車事件（真的帶 payload）
    /*
    socket.value.emit('station2_call', {
      indices: selectedRaw,
      materialIds: entries.map(e => e.id),
      assembleIds: entries.map(e => e.assemble_id),
      orderNums: entries.map(e => e.order_num).filter(Boolean),
    });
    */
    //
    if (!socket.value?.connected) {
      console.error(
        '[callAGV] Socket 尚未連線:',
        socket.value
      )

      showSnackbar(
        'Socket 尚未連線，無法呼叫 AGV!',
        'red accent-2'
      )
      return
    }

    socket.value.emit('station2_call', {
      indices: validEntries.map(
        entry => entry.index
      ),

      materialIds: [
        ...new Set(
          validEntries.map(
            entry => entry.id
          )
        ),
      ],

      assembleIds: [
        ...new Set(
          validEntries.map(
            entry => entry.assemble_id
          )
        ),
      ],

      orderNums: [
        ...new Set(
          validEntries
            .map(entry => entry.order_num)
            .filter(Boolean)
        ),
      ],
    })

    console.log('送出 station2_call 訊息...');

    /*
    socket.value?.emit('assemble-delivered-callAGV', {
      reason: 'waiting_agv',
      material_ids: entries.map(e => e.id),
      assemble_ids: entries.map(e => e.assemble_id),
      order_nums: entries.map(e => e.order_num).filter(Boolean),
    });
    */
    //
    /*
    socket.value?.emit(
      'assemble-delivered-callAGV',
      {
        reason: 'waiting_agv',

        material_ids: [
          ...new Set(
            validEntries.map(
              entry => entry.id
            )
          ),
        ],

        assemble_ids: [
          ...new Set(
            validEntries.map(
              entry => entry.assemble_id
            )
          ),
        ],

        order_nums: [
          ...new Set(
            validEntries
              .map(entry => entry.order_num)
              .filter(Boolean)
          ),
        ],
      }
    )
    */
    //

    /*
    socket.value?.emit('warehouse-stock-in', {
      source: 'PickReportForAssembleEnd',
      transport: 'agv',
      reason: 'send_to_warehouse',
      material_ids: sentRows.map(r => r.id),
      assemble_ids: sentRows.map(r => r.assemble_id),
      order_nums: sentRows.map(r => r.order_num),
    })
    */
    // UI：進入等待運輸
    order_num_on_agv_blink.value = '叫車進站中...';
    activeColor.value = 'red';

    // 記錄等待 agv 開始時間
    agv1StartTime.value = new Date();
    console.log('AGV Start time:', agv1StartTime.value);

    // 逐筆更新 show3_ok = 1（等待 AGV）
    /*
    for (const e of entries) {
      try {
        await updateMaterial({
          id: e.id,
          record_name: 'show3_ok',
          record_data: 1,             // 等待 AGV
        });

        await updateAssemble({
          assemble_id: e.assemble_id,
          record_name: 'show3_ok',
          record_data: 1,             // 等待 AGV
        });
      } catch (err) {
        console.error(`更新等待 AGV 狀態失敗，material_id=${e.id}, assemble_id=${e.assemble_id}`, err);
      }
    }
    */

    for (const e of validEntries) {
      try {
        await updateMaterial({
          id: e.id,
          record_name: 'show3_ok',
          record_data: 1,
        })

        await updateAssemble({
          assemble_id: e.assemble_id,
          record_name: 'show3_ok',
          record_data: 1,
        })
      } catch (err) {
        console.error('更新等待 AGV 狀態失敗:', {
            material_id: e.id,
            assemble_id: e.assemble_id,
            error: err,
        })
      }
    }
  } catch (err) {
    console.error('[callAGV] 組裝區叫車流程例外', {
        message: err?.message,
        response: err?.response?.data,
        status: err?.response?.status,
        stack: err?.stack,
        error: err,
    });

    showSnackbar(
      err?.response?.data?.message ||
      err?.message ||
      '叫車流程執行失敗，請稍後再試',
      'red accent-2'
    );

  } finally {
    // 一定要解鎖，避免按鈕被卡住
    isCallAGV.value = false;
  }
};

// 定義一個延遲函數
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// 僅供「暫停／繼續」按鈕使用；不影響完成數量及結束報工。
// shouldRestoreEndTimer 仍負責已完成、待送出、已入庫及本人 Process 防線。
const isEndTimerLocked = (item) => {
  if (!shouldRestoreEndTimer(item)) return true
  return String(item.my_process_user_id || '') !== getUid()
}

/*
//
const isEndTimerLocked = (item) => {
  if (!shouldRestoreEndTimer(item)) return true
  return String(item.my_process_user_id || '') !== getUid()
}
*/
// 20261119版, UI-TIMER-LOCK-01
// 尚未開始、暫停、未正確還原或已關閉：禁止報工
const isTimerReportLocked = (item) => {
  if (!item) return true

  if (isEndTimerLocked(item)) return true

  const t = getT(item)

  const actualId = Number(t?.processId?.value || 0)
  const expectedId = Number(item.my_process_id || 0)

  return (
    !t ||
    actualId <= 0 ||
    actualId !== expectedId ||
    t.isClosed?.value === true ||
    t.isPaused?.value !== false
  )
}
//

// 異常數量及異常報工共用鎖定條件
const isAbnormalReportLocked = (item) => {
  return (
    isTimerReportLocked(item) ||
    item.input_abnormal_disable ||
    item.alarm_enable === false
  )
}
//

/*
const isEndInputLocked = (item) => {
  const stepCode = Number(item.process_step_code || 0)

  return (
    item.input_end_disable === true ||
    item.input_end_disable === 1 ||
    item.input_end_disable === '1' ||
    item.input_disable === true ||
    item.input_disable === 1 ||
    item.input_disable === '1' ||
    stepCode === 0 ||
    (
      Number(item.isAssembleStationShow) === 1 &&
      [9, 10].includes(Number(item.show2_ok))
    )
  )
}
*/
// 20261118版
//const isEndInputLocked = (item) => {
//  const flag = v => v === true || v === 1 || v === '1'
//
// 20261119版, UI-TIMER-LOCK-01
const isEndInputLocked = (item) => {

  // 尚未開始或計時暫停時，禁止完成報工
  if (isTimerReportLocked(item)) return true

  const flag = v => v === true || v === 1 || v === '1'
//

  const stepCode = Number(item.process_step_code || 0)
  const show2Ok = Number(item.show2_ok || 0)
  const show3Ok = Number(item.show3_ok || 0)
  //const whichStation = Number(item.whichStation || 0)
  const whichStation = Number(item.assemble_whichStation ?? -1)

  // 已完成、待送出、已入庫：維持鎖定
  if (
    stepCode <= 0 ||
    [9, 10, 12, 13].includes(show2Ok) ||
    show2Ok > 13 ||
    show3Ok >= 13 ||
    whichStation === 3 ||
    flag(item.isWarehouseStationShow) ||
    flag(item.waiting_send) ||
    flag(item.isAllOk)
  ) {
    return true
  }

  // 既有旗標均未鎖定，維持原本可操作行為
  if (
    !flag(item.input_end_disable) &&
    !flag(item.input_disable)
  ) {
    return false
  }

  // 特殊情況：
  // 正常 B110 尚有剩餘數量，且本人已有執行中的 Process。
  // 允許完成報工，但不能超過正常批次總量。
  //const isNormalB110 =
  //  String(item.work_num || '').trim() === 'B110' ||
  //  (
  //    String(item.assemble_work || '').startsWith('B110') &&
  //    !flag(item.is_abnormal_process)
  //  )
  //
  const isNormalB110 =
    (
      String(item.work_num || '').trim() === 'B110' ||
      String(item.assemble_work || '').startsWith('B110')
    ) &&
    !flag(item.is_abnormal_process) &&
    String(item.reason || '').trim() !== '異常返工'
  //

  //const remainingQty = Number(item.must_receive_end_qty || 0)
  //const completedTotal = Number(item.total_completed_qty || 0)
  //const requiredTotal = Number(item.total_ask_qty || 0)
  //
  const remainingQty = Number(item.must_receive_end_qty || 0)

  const completedTotal = Number(
    item.assemble_total_completed_qty ?? -1
  )

  const requiredTotal = Number(
    item.total_ask_qty ?? -1
  )
  //

  const hasOwnProcess =
    flag(item.my_has_active_process) &&
    Number(item.my_process_id || 0) > 0 &&
    String(item.my_process_user_id || '') === getUid()

  const canContinueNormalB110 =
    isNormalB110 &&
    !flag(item.is_abnormal_process) &&
    stepCode === 2 &&
    show2Ok === 7 &&
    whichStation === 2 &&
    flag(item.isAssembleStationShow) &&
    hasOwnProcess &&
    remainingQty > 0 &&
    requiredTotal > 0 &&
    completedTotal + remainingQty <= requiredTotal

  return !canContinueNormalB110
}
//

/*
const updateItem2 = async (item) => {
  console.log("updateItem2(),", item);

  if (isEndInputLocked(item)) {
*/
// 20261119版
const updateItem2 = async (item) => {
  console.log("updateItem2(),", item);

  // 20261119版 UI-TIMER-LOCK-01
  if (isTimerReportLocked(item)) {
    return
  }

  if (isEndInputLocked(item)) {
//
    item.receive_qty = ''
    item.tooltipVisible = true
    receive_qty_alarm.value = '此工序已完成，不可再輸入完成數量!'
    setTimeout(() => {
      item.tooltipVisible = false
    }, 2000)
    return
  }

  const temp = Number(item.must_receive_end_qty)          //應完成總數量
  const completed = toNum(item.total_completed_qty_num)  //已完成總數量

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

  if (isEndInputLocked(item)) {
*/
// 20261119版
const onClickEnd = async (item) => {
  console.log("PickReportForAssembleEnd, onClickEnd(), 按結束鍵", item);

  // 20261119版 UI-TIMER-LOCK-01
  if (isTimerReportLocked(item)) {
    showSnackbar(
      '目前未正常計時，不可進行結束報工!',
      'red accent-2'
    )
    return
  }

  if (isEndInputLocked(item)) {
//
    showSnackbar('此工序已完成，不可重複送出!', 'red accent-2')
    return
  }

  item.receive_qty = Number(item.receive_qty || 0);

  // 檢查完成數量欄位是否為空白或輸入了0
  if (!item.receive_qty || Number(item.receive_qty) === 0) {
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
  const mustEndQty = Number(item.must_receive_end_qty || 0)
  const isPartialEnd = q < mustEndQty

  if (q > mustEndQty) {
    receive_qty_alarm.value = `完成數量不可大於應完成總數量 ${mustEndQty}`
    item.tooltipVisible = true
    setTimeout(() => {
      item.tooltipVisible = false
    }, 2000)
    return
  }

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

  const myProcessId = Number(
    item.my_process_id ||
    t.processId?.value ||
    0
  )

  if (myProcessId <= 0) {
    showSnackbar(
      '找不到目前員工的報工紀錄，請重新整理後再試。',
      'red accent-2'
    )

    console.error(
      '[End][onClickEnd] missing my process',
      {
        material_id: item.id,
        assemble_id: item.assemble_id,
        login_user:
          currentUser.value?.empID,
        row_my_process_id:
          item.my_process_id,
        timer_process_id:
          t.processId?.value,
      }
    )

    return
  }

  /*
  await t.closeProcess({
    receive_qty: q,
    alarm_enable: item.alarm_enable,
    isAssembleFirstAlarm: item.isAssembleFirstAlarm,

    alarm_message: test_alarm_message,
    assemble_id: item.assemble_id,
    elapsed_ms: lastMs
  });

  t.dispose()  // 再停止一切計時/回寫（避免之後還有 /dialog2UpdateProcessBegin）
  */
  // 20261118版
  // 關閉 Process 前，先確認目前工序仍存在於畫面資料中
  const preCloseTargetIndex =
    materials_and_assembles_by_user.value.findIndex(
      (row) =>
        Number(row.assemble_id) === Number(item.assemble_id) &&
        Number(row.id) === Number(item.id)
    )

  if (preCloseTargetIndex === -1) {
    showSnackbar(
      '找不到目前工序資料，請重新整理後再試。',
      'red accent-2'
    )
    return
  }

  await t.closeProcess({
    receive_qty: q,
    alarm_enable: item.alarm_enable,
    isAssembleFirstAlarm: item.isAssembleFirstAlarm,

    alarm_message: test_alarm_message,
    assemble_id: item.assemble_id,
    elapsed_ms: lastMs
  });

  t.dispose()  // 再停止一切計時/回寫（避免之後還有 /dialog2UpdateProcessBegin）
  //

  //#

  // 取得目前table data record 的 index, targetIndex
  const targetIndex = materials_and_assembles_by_user.value.findIndex(
    (kk) => Number(kk.assemble_id) === Number(item.assemble_id)
  );

  if (targetIndex === -1) {
    showSnackbar(
      '找不到目前工序資料，請重新整理後再試。',
      'red accent-2'
    )

    console.error(
      '[End][onClickEnd] target row not found',
      {
        material_id: item.id,
        assemble_id: item.assemble_id,
      }
    )
    return
  }

  const currentRow = materials_and_assembles_by_user.value[targetIndex]

  const current_assemble_id =  Number(currentRow.assemble_id)

  const current_material_id =  Number(currentRow.id)

  let current_completed_qty = Number(item.receive_qty);

  let payload = {
    assemble_id: current_assemble_id,
    record_name: 'completed_qty',
    record_data: current_completed_qty,
  };

  await updateAssemble(payload);

  // ------------------------------------------------------------
  // 不可在這裡先更新 total_completed_qty。
  //
  // total_completed_qty 是累計欄位，統一交由後端
  // updateAssembleProcessStep() 計算：
  //
  // previous_total_before_finish + current_done_qty
  //
  // 否則第一次輸入 50 時：
  // 前端先寫 total_completed_qty=50
  // 後端再計算 50+50，結果變成100。
  // ------------------------------------------------------------
  // 不要再呼叫：
  // await updateAssemble({
  //   assemble_id: current_assemble_id,
  //   record_name: 'total_completed_qty',
  //   record_data: current_completed_qty,
  // });
  //


  // 紀錄當前已結束完成數量顯示順序(組裝/檢驗/雷射)
  let temp_qty=1  //組裝
  if (item.process_step_code == 2 )
    temp_qty=2    //檢驗
  if (item.process_step_code == 1 )
    temp_qty=3    //雷射
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'total_ask_qty_end',
    record_data: temp_qty,
  };
  await updateAssemble(payload);

  // 2.取得組裝區目前途程的show2_ok/show3_ok訊息類型(結束)
  checkInputStr(item.assemble_work);

  // 3.更新組裝區目前途程的show2_ok狀態顯示訊息類型(結束)
  payload = {
    id: current_material_id,
    record_name: 'show2_ok',
    record_data: outputStatus.value.step2
  };
  await updateMaterial(payload);

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'show2_ok',
    record_data: outputStatus.value.step2,
  };
  await updateAssemble(payload);

  // 4.更新組裝區目前途程的show3_ok狀態顯示訊息類型(結束)
  payload = {
    id: current_material_id,
    record_name: 'show3_ok',
    record_data: outputStatus.value.step2
  };
  await updateMaterial(payload);

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'show3_ok',
    record_data: outputStatus.value.step2,
  };
  await updateAssemble(payload);

  // 5. 更新組裝區目前途程紀錄, 不能再輸入
  payload = {
    assemble_id: current_assemble_id,
    record_name: 'input_end_disable',
    //record_data: true,
    record_data: !isPartialEnd,
  };
  await updateAssemble(payload);

  payload = {
    assemble_id: current_assemble_id,
    record_name: 'input_abnormal_disable',
    //record_data: true,
    record_data: false,
  };
  await updateAssemble(payload);

  if (targetIndex !== -1) {
    // 用 Vue 的方式確保觸發響應式更新
    materials_and_assembles_by_user.value[targetIndex] = {
      ...materials_and_assembles_by_user.value[targetIndex],

      input_end_disable: !isPartialEnd,
      input_abnormal_disable: false,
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

  // 若組裝區內所有途程結束, 並記錄組裝區內所有途程結束
  // process_step_code、剩餘數量、累計完成量及顯示狀態，
  // 統一交由後端 updateAssembleProcessStep() 判斷。
  let response = await updateAssembleProcessStep({
    id: current_material_id,
    assemble_id: current_assemble_id,
  });

  console.log('updateAssembleProcessStep res =', response);

  // 若 material 全完，再補最後工序標記
  if (response?.status === true && response?.material_done === true) {
    payload = {
      process_id: myProcessId,
      record_name: 'normal_work_time',
      record_data: 3,
    };
    await updateProcessData(payload);

  } else {
    payload = {
      process_id: myProcessId,
      record_name: 'normal_work_time',
      record_data: 1,
    };
    await updateProcessData(payload);
  }

  socket.value?.emit('assemble-batch-released2', {
    material_id: current_material_id,
    assemble_id: current_assemble_id,
    order_num: item.order_num,
    reason: 'end_process'
  })

  if (response?.released_next_group) {
    socket.value?.emit('assemble-batch-released', {
      material_id: current_material_id,
      assemble_id: current_assemble_id,
      created_ids: response.created_ids
    })
  }

  // 不管是不是最後工序，都先重撈，讓後端目前群組規則決定畫面顯示
  await reloadEndLocked();

  const waitingIds = Array.isArray(response?.waiting_ids)
  ? response.waiting_ids.map(Number)
  : []

  console.log('waitingSendRows =', waitingSendRows.value)

  waitingSendRows.value = materials_and_assembles_by_user.value.filter(r =>
    waitingIds.includes(Number(r.assemble_id))
  )

  return;

  //待待
  //window.location.reload(true);   // true:強制從伺服器重新載入, false:從瀏覽器快取中重新載入頁面（較快，可能不更新最新內容,預設)
};

const reloadEndLocked = () => {
  if (_endReloadLock && _endReloadPromise) return _endReloadPromise;

  _endReloadLock = true;
  _endReloadPromise = (async () => {
    try {
      await reloadEndRowsAndRestoreTimers();
    } finally {
      _endReloadLock = false;
      _endReloadPromise = null;
    }
  })();

  return _endReloadPromise;
};

// 20260716版
const reloadEndRowsAndRestoreTimers = async () => {
  await getMaterialsAndAssemblesByUser({
    user_id: currentUser.value?.empID
  })

  console.log(
  '[121100020631][END DEBUG]',
  materials_and_assembles_by_user.value
    ?.filter(row => String(row.order_num) === '121100020631')
    ?.map(row => ({
      order_num: row.order_num,
      material_id: row.material_id,
      assemble_id: row.assemble_id,

      waiting_send: row.waiting_send,

      is_lack_batch_order: row.is_lack_batch_order,
      all_batches_end_finished: row.all_batches_end_finished,

      batch_count: row.batch_count,
      end_finished_batch_count: row.end_finished_batch_count,

      bom_all_ready_raw: row.bom_all_ready_raw,
      bom_all_ready: row.bom_all_ready,

      has_pending_assem: row.has_pending_assem,
      can_send_to_warehouse: row.can_send_to_warehouse,

      checkbox_disable: row.checkbox_disable,
      select_disable: row.select_disable,
      send_disable: row.send_disable,

      waiting_message: row.waiting_message,
    }))
)

  await nextTick()

  const rows = materials_and_assembles_by_user.value || []

  for (const row of rows) {
    try {
      // ensureRestored 內部已經會判斷：
      // active → restore
      // 完成／待送出／已入庫 → 清除 timer
      await ensureRestored(row)
    } catch (error) {
      console.warn('[End] ensureRestored failed', {
          material_id: row.id,
          assemble_id: row.assemble_id,
          error,
      })
    }
  }
}

/*
// 20260731版
const onClickAbnormal = async (rawItem) => {
  if (abnormalBusy) return

  abnormalBusy = true
*/
// 20261119版
const onClickAbnormal = async (rawItem) => {

  // 20261119版 UI-TIMER-LOCK-01
  if (isTimerReportLocked(rawItem)) {
    showSnackbar(
      '目前未正常計時，不可進行異常報工!',
      'red accent-2'
    )
    return
  }

  if (isAbnormalReportLocked(rawItem)) {
    showSnackbar(
      '此工序目前不可進行異常報工!',
      'red accent-2'
    )
    return
  }

  if (abnormalBusy) return

  abnormalBusy = true
//

  // 先做快照，避免中途 reactive 變動
  const item = { ...rawItem }

  try {
    console.log("onClickAbnormal(), 組裝異常資料:", item)

    const parsedQty = Number(item.abnormal_qty)
    const abnormalQty = parsedQty
    const remain = Number(item.must_receive_end_qty) || 0

    // ===== 1) 基本驗證 =====

    if (!Number.isFinite(parsedQty) || parsedQty <= 0) {
      abnormal_qty_alarm.value = '異常數量不可為空白或 0！'
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false;
        rawItem.abnormal_qty = ''
      }, 2000)

      return
    }

    if (abnormalQty > remain) {
      abnormal_qty_alarm.value = `異常數量不可大於應完成數量 ${remain}`
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false
      }, 2000)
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
      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false
      }, 2000)
      return
    }

    // 取得目前按異常鍵的員工工號
    const current_user_id = String(
      currentUser.value?.empID || ''
    ).trim()

    if (!current_user_id) {
      abnormal_qty_alarm.value = '找不到目前登入員工工號，請重新登入後再試。'
      rawItem.abnormal_tooltipVisible = true

      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false
      }, 2000)

      return
    }

    // ===== 2) 夾限 & 計算新值 =====
    if (remain <= 0) {
      abnormal_qty_alarm.value = '目前無可扣減的完成數量。'
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false
      }, 2000)
      return
    }

    const newRemain = remain - abnormalQty
    console.log("注意, 注意, newRemain:", newRemain)

    if (abnormalQty !== parsedQty) {
      abnormal_qty_alarm.value = `異常數量自動調整為 ${abnormalQty}（不可超過剩餘 ${remain}）。`
      rawItem.abnormal_tooltipVisible = true
      setTimeout(() => {
        rawItem.abnormal_tooltipVisible = false
      }, 2000)
    }

    // ===== 3) UI更新，避免前後不一致 =====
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
    // A. 先把 alarm 與 material 狀態落地（你的語意：true=正常、false=異常)
    /*
    await Promise.all([
      updateAssemble({ assemble_id: current_assemble_id, record_name: 'alarm_enable', record_data: true }),
      updateMaterial({ id: current_material_id, record_name: 'isAssembleAlarm', record_data: false }),
    ])
    */
    //
    await Promise.all([
      // 異常狀態
      updateAssemble({
        assemble_id: current_assemble_id,
        record_name: 'alarm_enable',
        record_data: false,
      }),

      // 記錄按異常鍵的員工工號
      //updateAssemble({
      //  assemble_id: current_assemble_id,
      //  record_name: 'user_id',
      //  record_data: current_user_id,
      //}),

      updateMaterial({
        id: current_material_id,
        record_name: 'isAssembleAlarm',
        record_data: false,
      }),
    ])
    //

    console.log("after 注意, 注意, newRemain:", newRemain)

    // 2026118版, remove
    // B. 寫入異常數量 / 鎖住異常欄位 / 更新剩餘
    //await Promise.all([
    //  updateAssemble({ assemble_id: current_assemble_id, record_name: 'abnormal_qty', record_data: abnormalQty }),
    //  updateAssemble({ assemble_id: current_assemble_id, record_name: 'input_abnormal_disable', record_data: true }),
    //  updateAssemble({ assemble_id: current_assemble_id, record_name: 'must_receive_end_qty', record_data: newRemain }),
    //])

  //***
  // C. 產生異常返工/補料單位的「新組裝」應領取數
    //
    //const tt=await addAssembleScheduleRows({
    //  id: current_material_id,
    //  process_steps: {
    //    assemble: default_assemble_steps.value,
    //    check: default_check_steps.value,
    //  },
    //  abnormal_qty: abnormalQty,
    //})
    //
    //console.log('addAssembleScheduleRows res:', tt.status, tt.msg)

    // 1. 原 B110 寫 abnormal_qty
    // 2. 原 B110 input_abnormal_disable = true
    // 3. 原 B110 must_receive_end_qty = newRemain
    // 4. 建立返工 B109 / B110
    /*
    const res = await copyAssembleForDifference({
      copy_id: current_assemble_id,
      must_receive_qty: abnormalQty,
      pre_must_receive_qty: newRemain,
      copy_mode: 'abnormal_click',   // 異常鍵
    })
    */
    //
    //const res = await copyAssembleForDifference({
    //  copy_id: current_assemble_id,
    //  must_receive_qty: abnormalQty,
    //  pre_must_receive_qty: newRemain,
    //  copy_mode: 'abnormal_click',
    //
    //  // 傳入按異常鍵的員工
    //  user_id: current_user_id,
    //})
    // 20261118版
    // 異常資料交由 Flask 在同一交易中處理
    const res = await copyAssembleForDifference({
      copy_id: current_assemble_id,
      must_receive_qty: abnormalQty,
      copy_mode: 'abnormal_click',
      user_id: current_user_id,
    })
    //

    //

    console.log('copyAssembleForDifference res:', res?.status, res?.message)

    socket.value?.emit('assemble-abnormal-created', {
      material_id: current_material_id,
      assemble_id: current_assemble_id,
      order_num: item.order_num,
      created_ids: res?.assemble_data || [],
      reason: 'abnormal_process'
    })

    // ✅ 新的 row 產生後：立刻重撈一次，並 restore timers
    await reloadEndRowsAndRestoreTimers();
    debugRows('after abnormal fetch')

    await nextTick()
    debugTimerMounts()
  } catch (err) {
    console.error('onClickAbnormal 發生錯誤：', err)
    // 簡單回滾策略：重新拉資料覆蓋本地樂觀更新
    await Promise.all([
      getMaterialsAndAssemblesByUser({ user_id: currentUser.value?.empID }),
    ])

    console.log(
  '[121100020631][END DEBUG]',
  materials_and_assembles_by_user.value
    ?.filter(row => String(row.order_num) === '121100020631')
    ?.map(row => ({
      order_num: row.order_num,
      material_id: row.material_id,
      assemble_id: row.assemble_id,

      waiting_send: row.waiting_send,

      is_lack_batch_order: row.is_lack_batch_order,
      all_batches_end_finished: row.all_batches_end_finished,

      batch_count: row.batch_count,
      end_finished_batch_count: row.end_finished_batch_count,

      bom_all_ready_raw: row.bom_all_ready_raw,
      bom_all_ready: row.bom_all_ready,

      has_pending_assem: row.has_pending_assem,
      can_send_to_warehouse: row.can_send_to_warehouse,

      checkbox_disable: row.checkbox_disable,
      select_disable: row.select_disable,
      send_disable: row.send_disable,

      waiting_message: row.waiting_message,
    }))
)

    await nextTick();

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

  } else {
    console.log("進入 focus");
    if (item.receive_qty === 0 || item.receive_qty === '0') {
      item.receive_qty = '';
    }
  }
};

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

const toNum = (v, def = 0) => {
  const n = Number(v)
  return Number.isFinite(n) ? n : def
}

// 20260724-25版
const canSendToWarehouse = (item) => {
  if (!item) {
    return false
  }

  const stepCode = Number(
    item.process_step_code || 0
  )

  const show2Ok = Number(
    item.show2_ok || 0
  )

  const completedQty = Math.max(
    Number(item.completed_qty || 0),
    Number(item.total_completed_qty || 0),
    Number(item.allOk_qty || 0),
    Number(item.must_receive_end_qty || 0),
    0
  )

  const isAssembleVisible =
    item.isAssembleStationShow === true ||
    item.isAssembleStationShow === 1 ||
    item.isAssembleStationShow === '1'

  const isWarehouseVisible =
    item.isWarehouseStationShow === true ||
    item.isWarehouseStationShow === 1 ||
    item.isWarehouseStationShow === '1'

  return (
    isAssembleVisible &&
    !isWarehouseVisible &&
    stepCode === 0 &&
    [9, 10].includes(show2Ok) &&
    completedQty > 0
  )
}

const onAssembleBatchReleased = async (payload) => {
  console.log('[End] assemble-batch-released:', payload)

  const currentMaterialId = String(payload?.material_id || '')
  const currentOrderNum = String(payload?.order_num || '')

  const hit = materials_and_assembles_by_user.value.some(row => {
    return (
      String(row.id || '') === currentMaterialId ||
      String(row.order_num || '') === currentOrderNum
    )
  })

  if (!hit) return

  await getMaterialsAndAssemblesByUser({
    user_id: currentUser.value?.empID
  })

  console.log(
  '[121100020631][END DEBUG]',
  materials_and_assembles_by_user.value
    ?.filter(row => String(row.order_num) === '121100020631')
    ?.map(row => ({
      order_num: row.order_num,
      material_id: row.material_id,
      assemble_id: row.assemble_id,

      waiting_send: row.waiting_send,

      is_lack_batch_order: row.is_lack_batch_order,
      all_batches_end_finished: row.all_batches_end_finished,

      batch_count: row.batch_count,
      end_finished_batch_count: row.end_finished_batch_count,

      bom_all_ready_raw: row.bom_all_ready_raw,
      bom_all_ready: row.bom_all_ready,

      has_pending_assem: row.has_pending_assem,
      can_send_to_warehouse: row.can_send_to_warehouse,

      checkbox_disable: row.checkbox_disable,
      select_disable: row.select_disable,
      send_disable: row.send_disable,

      waiting_message: row.waiting_message,
    }))
)
}

const onAssembleEnded = async (payload) => {
  console.log('[End] assemble-batch-released2:', payload)

  // A 員工按結束後，B 員工 End.vue 需要即時重抓
  await reloadEndLocked()
}

const onAssembleDeliveredCallForklift = async (payload) => {
console.log('[End] assemble-delivered-callForklift:', payload)

  // A 員工按送出後，B 員工 End.vue 需要即時重抓
  await reloadEndLocked()
}

const onAssembleDeliveredCallAGV = async (payload) => {
console.log('[End] assemble-delivered-callAGV:', payload)

  // A 員工按送出後，B 員工 End.vue 需要即時重抓
  await reloadEndLocked()
}

const isAbnormalRow = (item) => {
  return item?.is_abnormal_process === true
}

/*
const isEndWaitingSend = (item) => {
  return item?.waiting_send === true ||
    Number(item?.show2_ok) === 9 ||
    Number(item?.assemble_process_num) === 9
}
*/
// 20260725版
const isEndWaitingSend = (item) => {
  if (!item) {
    return false
  }

  const waitingSend =
    item.waiting_send === true ||
    item.waiting_send === 1 ||
    item.waiting_send === '1'

  const show2Ok = Number(
    item.show2_ok || 0
  )

  const stepCode = Number(
    item.process_step_code || 0
  )

  const isAssembleVisible =
    item.isAssembleStationShow === true ||
    item.isAssembleStationShow === 1 ||
    item.isAssembleStationShow === '1'

  const isWarehouseVisible =
    item.isWarehouseStationShow === true ||
    item.isWarehouseStationShow === 1 ||
    item.isWarehouseStationShow === '1'

  return (
    !isWarehouseVisible &&
    (
      waitingSend ||
      (
        isAssembleVisible &&
        stepCode === 0 &&
        [9, 10].includes(show2Ok)
      )
    )
  )
}

const isAbnormalReworkRow = (item) => {
  const reason = String(
    item?.reason || ''
  ).trim()

  const abnormalFlag =
    item?.is_abnormal_process === true ||
    item?.is_abnormal_process === 1 ||
    item?.is_abnormal_process === '1'

  return (
    abnormalFlag ||
    reason === '異常返工'
  )
}

const getProcessDisplayName = (item) => {
  const baseName = item.process_step_name || item.step_name || ''

  if (isAbnormalReworkRow(item)) {
    return `${baseName}-異常`
  }

  return baseName
}

const handleKeyDownForBarCode = (event) => {
  const inputChar = event.key;

  //const caps = event.getModifierState && event.getModifierState('CapsLock');
  //console.log("CapsLock is: ", caps); // true when CapsLock is on

  // 允許左右方向鍵、backspace 和 delete 鍵
  if (['ArrowLeft', 'ArrowRight', 'Backspace', 'Delete'].includes(inputChar)) {
    return;
  }

  // 如果按下的鍵不是數字，阻止輸入
  if (!/^\d$/.test(inputChar)) {
    event.preventDefault();  // 阻止非數字輸入
    return;
  }

  const inputValue = event.target.value || ''; // 確保 inputValue 是字串

  // 檢查輸入的長度是否超過12, 阻止多餘的輸入
  if (inputValue.length > 11) {
    event.preventDefault();
    return;
  }

  // 偵測是否按下 Enter 鍵
  //if (event.key === 'Enter' || event.keyCode === 13) {
  //  console.log('Return key pressed');
  //  // 如果需要，可以繼續執行其他操作，或進行額外的驗證
  //  //checkReceiveQty(event.target.item);  // 檢查接收數量的驗證
  //}
};

const isWarehouseSendDisabled = row => {
  if (!row) {
    return true
  }

  return (
    row.can_send_to_warehouse !== true
    || row.send_disable === true
    || row.checkbox_disable === true
    || row.select_disable === true
  )
}

</script>

<style lang="scss" scoped>
//@import url('https://fonts.googleapis.com/earlyaccess/cwtexyen.css');

@import "../styles/variables.scss";

* {
  font-family:
    "Microsoft JhengHei",
    "微軟正黑體",
    "Noto Sans TC",
    sans-serif;
}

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

.action-cell {
  display: flex;
  align-items: center;
  gap: 6px;             // 按鈕間距
  white-space: nowrap;  // 禁止換行
  width: 300px;         // 寬度（可視需要調整）
  padding: 0 2px;
  position: relative;
  right:40px;
}

.action-cell .v-btn {
  min-width: 0 !important;      // 取消 64px 的預設
  padding: 0 8px !important;    // 縮小內距
}

.action-cell .v-btn .v-icon {
  margin-inline-start: 4px;     // icon 與文字保留一點距離
}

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
  padding-right: 5px !important;
}

:deep(.custom-table th:nth-child(9)) {
  padding-left: 0 !important;
  padding-right: 5px !important;
}

:deep(.custom-table td:nth-child(10)) {
  padding-left: 0 !important;
  padding-right: 5px !important;
}

:deep(.custom-table th:nth-child(10)) {
  padding-left: 0 !important;
  padding-right: 5px !important;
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

// 選擇框
:deep(span.custom-header) {
  display: block;
  width: 80px;            // 設定最小寬度
}

// 客製化 手推車/AGV切換按鍵
.button-container {
  position: relative;
  width: fit-content;     // 可調整寬度以適應按鈕

  top: 0px;
  transform: translateX(40px);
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

:deep(.v-table__wrapper > table > thead th:first-child > span) {
  position: relative;
  left: 5px;
}

:deep(.v-table__wrapper > table > thead th:nth-child(2)) {
  padding-left: 0 !important;
  padding-right: 0 !important;
}

.blue-text {
  color: #003171;   // 設置字體顏色為深藍色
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

.abnormal-process-text {
  color: red;
  font-weight: 700;
  margin-left: 6px;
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

.toolbar-row {
  display: flex;
  align-items: center;

  flex-wrap: nowrap;
  min-width: 0 !important;
  overflow-x: hidden !important;
  overflow-y: hidden !important;
  gap: 16px;
}

.toolbar-row .v-col {
  min-width: 0 !important;
}

.top-input {
  width: 180px;
}

.top-input :deep(.v-field) {
  height: 32px;
  min-height: 32px;
}

.top-input :deep(.v-field__field) {
  height: 32px;
}

.top-input :deep(.v-field__input) {
  min-height: 32px;
  height: 32px;
  padding-top: 0;
  padding-bottom: 0;
  align-items: center;
}

.top-input :deep(input) {
  height: 32px;
  line-height: 32px;
  padding-top: 0;
  padding-bottom: 0;
}

.barcode-input :deep(.v-field__input) {
  padding-left: 12px;
}

.barcode-input :deep(.v-label) {
  margin-left: 30px;
}

</style>

