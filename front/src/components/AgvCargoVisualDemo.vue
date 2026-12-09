<template>
  <main class="visual-demo">
    <header><h1>AGV + CargoBox <span class="title-sub">Digital Twin 監控</span></h1>
      <strong>VISUAL_DEMO_ONLY · RACK_LIFT_VISUAL_ONLY · PHYSICAL_NOT_VERIFIED · CARGO_PHYSICAL BLOCKED</strong>
      <strong v-if="mode === 'fixed' || mode === 'ext1'"> · CUSTOM_FIXED_DEMO_ROUTE</strong>
      <p>僅視覺 parent／位置動畫，非物理交接。P01–P22、BLOCKER-1／2／3 與 100mm 門檻均未解除。</p>
    </header>
    <div class="demo-layout">
      <section ref="viewport" class="demo-viewport" aria-label="AGV 3D 展示畫面"></section>
      <aside>
        <label>展示模式 <select v-model="mode" :disabled="!ready" @change="changeMode"><option value="rack">Rack + CargoBox 頂升搬運</option><option value="cargo">CargoBox 單獨搬運</option><option value="fixed">VD-03 完整固定路線展示</option><option value="ext1">EXT1 三貨架位動態搬運展示</option></select></label>
        <p role="status">{{ message }}</p>
        <p v-if="mode !== 'cargo' && mode !== 'ext1'" class="demo-layout-note">DEMO_LAYOUT_OFFSET：J29 (1.2,-1)、E (6,-12.2)、F (5,-12.2)、C7 (-1.5,-11.8)；P5/G 原位。僅展示配置，正式站點不變。離散掃掠穿透配對 0；載架最小非接觸 75mm、空車退出 25mm，未達正式 100mm 要求，非實體安全通過。</p>
        <p v-if="mode === 'ext1'" class="demo-layout-note">EXT1：從 F 面向 P5，左側為 −X；三位外緣間隔 100mm。D-EXT1 (6.5,−14)、E-EXT1 (6.5,−12.2)；外側走廊 X=6.7，前方通道 OUTER-N↔F-EXT1 為 Z=−12.0 直線，E-EXT1 僅參考標記，不經舊折線。離散分析零穿透，但 Lift 接觸接近間隙約 1mm，正式 100mm 與全部阻擋未解除。</p>
        <fieldset class="control-dock" :disabled="!ready"><legend>展示控制</legend>
          <button :disabled="busy" @click="play">播放／重新播放</button>
          <button :disabled="playback !== 'DEMO_PLAYING'" @click="pause">暫停</button>
          <button :disabled="playback !== 'DEMO_PAUSED'" @click="resume">繼續</button>
          <button :disabled="!busy" @click="stop">停止</button>
          <button @click="resetDemo">重設展示</button>
          <button @click="fitView">全路線視角</button>
          <button @click="focusDemo">聚焦 AGV</button>
        </fieldset>
        <section v-if="mode === 'ext1'" aria-label="EXT1 三貨架位設定">
          <label>初始配置 <select aria-label="EXT1 初始配置" v-model="ext1Scenario" :disabled="busy" @change="resetDemo"><option value="random">隨機配置（可用 seed 重現）</option><option v-for="c in ext1Configurations" :key="c.id" :value="c.id">{{ c.id }}：空位 {{ c.empty }}／橘架 {{ c.orange }}</option></select></label>
          <p><label><input type="checkbox" v-model="ext1AutoSeed" :disabled="busy || ext1Scenario !== 'random'" @change="resetDemo">每次重設／播放產生新 seed</label></p>
          <label>Random seed <input aria-label="EXT1 random seed" v-model="ext1Seed" maxlength="64" :disabled="busy || ext1Scenario !== 'random' || ext1AutoSeed" @change="resetDemo"></label>
          <p class="monitor-note">本輪 {{ ext1Snapshot?.configuration }} · seed {{ ext1Snapshot?.seed }}。取消自動 seed 並輸入本輪 seed 可重現隨機配置。</p>
        </section>
        <AgvTaskDashboard v-if="mode === 'ext1'" :demo-task-dashboard="demoTaskDashboard" />
        <template v-if="mode !== 'ext1'">
        <section aria-label="Digital Twin Dashboard" class="twin-dashboard" data-testid="digital-twin-dashboard">
          <div class="panel-heading"><h2>AGV 即時狀態</h2><span :class="['state-pill', playback.toLowerCase()]" data-testid="dt-status">{{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.status : dashboardView.status }}</span></div>
          <p class="monitor-note">{{ mode === 'ext1' ? demoTaskDashboard.status : playback }} · 展示資料，非實機遙測</p>
          <div class="metric-grid">
            <div class="metric"><span>世界 X / Z</span><b data-testid="dt-position">{{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.agv.position : dashboardView.position }}</b><small>m · Y-up</small></div>
            <div class="metric"><span>車體朝向</span><b data-testid="dt-yaw">{{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.agv.heading : dashboardView.yaw }}</b><small>局部 +X 前向</small></div>
            <div class="metric"><span>目前站點 → 下一站</span><b data-testid="dt-station">{{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.agv.station : dashboardView.station }} → {{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.agv.next : dashboardView.next }}</b></div>
            <div class="metric"><span>有效展示時間</span><b data-testid="dt-elapsed">{{ (mode === 'ext1' ? demoTaskDashboard.elapsed : dashboardView.elapsed).toFixed(1) }} s</b><small>暫停時不累計</small></div>
            <div class="metric"><span>Lift 高度</span><b data-testid="dt-lift">{{ mode === 'ext1' && demoTaskDashboard.available ? demoTaskDashboard.agv.lift : dashboardView.lift }}</b><progress :value="mode === 'ext1' ? demoTaskDashboard.agv?.liftValue : dashboardView.liftValue" max="60" aria-label="Lift 0–60mm"></progress></div>
            <div v-if="mode !== 'ext1'" class="metric"><span>已完成搬運</span><b data-testid="dt-trips">{{ dashboardView.trips }}</b><small>依實際展示卸架／完成事件</small></div>
          </div>
          <div v-if="mode === 'ext1' && demoTaskDashboard.available" class="metric-grid task-model-summary" data-testid="task-model-summary">
            <div class="metric"><span>Motion State（實際動畫觀測）</span><b data-testid="task-motion">{{ demoTaskDashboard.agv.motion }}</b></div>
            <div class="metric"><span>完成任務（非落架次數）</span><b data-testid="task-count">{{ demoTaskDashboard.completedTasks }} / {{ demoTaskDashboard.tasks.length }}</b></div>
            <div class="metric"><span>AGV carryingRackId</span><b data-testid="task-carrier">{{ demoTaskDashboard.agv.carrying || 'null · 空車' }}</b></div>
            <div class="metric"><span>資料模型狀態</span><b data-testid="task-run-status">{{ demoTaskDashboard.status }}</b><small>{{ demoTaskDashboard.errorCode || 'VISUAL_DEMO_ONLY' }}</small></div>
          </div>
          <details v-if="mode === 'ext1'" class="state-task-panel" open data-testid="task-state-panel"><summary>搬運任務／貨架狀態</summary>
            <template v-if="demoTaskDashboard.available">
              <p class="monitor-note run-identity">Run：{{ demoTaskDashboard.runId }}</p>
              <article v-for="task in demoTaskDashboard.tasks" :key="task.taskId" class="task-card" :data-task-type="task.type" :data-task-status="task.status">
                <div class="panel-heading"><h3>{{ task.name }}</h3><b :class="['task-status', task.status.toLowerCase()]">{{ task.label }}</b></div>
                <p>{{ task.source }} → {{ task.destination }} · <code>{{ task.status }}</code></p>
                <p>{{ task.rackId }}／{{ task.boxId }}</p><p>目前動作：{{ task.step }}</p>
                <small v-if="task.previousStatus">暫停／停止前：{{ task.previousStatus }}</small>
                <details><summary>任務識別及時間</summary><dl><dt>Task ID</dt><dd>{{ task.taskId }}</dd><dt>開始／完成（模擬時間軸）</dt><dd>{{ task.startedAt || '—' }}／{{ task.completedAt || '尚未完成' }}</dd></dl></details>
              </article>
              <p class="monitor-note">橘箱 Rack 留在 C7 不等於任務完成；須 AGV 返回 H、Lift=0mm、空車。</p>
            </template><p v-else>尚未建立展示資料。</p>
            <p class="monitor-note" data-testid="c7-audit-boundary">C7 目前旋轉180°後前進返回 G，未支援倒車。倒車候選約25mm淨空，正式100mm未通過；獨立待改善，非本Dashboard修改範圍。</p>
          </details>
          <div class="payload-card"><span>Rack 視覺附著</span><b data-testid="dt-rack">{{ mode === 'ext1' ? (demoTaskDashboard.agv?.carrying || '空車') : dashboardView.rack }}</b><span>{{ mode === 'ext1' ? 'AGV 載運料箱' : '貨箱顏色／狀態' }}</span><b data-testid="dt-cargo">{{ mode === 'ext1' ? demoTaskDashboard.payload : dashboardView.cargo }}</b><small>{{ mode === 'ext1' ? '只讀 VD-05-A；各 Rack 的料箱見下表' : attachment }}</small></div>
          <div class="phase-card"><span>目前階段／子動作</span><b data-testid="dt-action">{{ mode === 'ext1' ? demoTaskDashboard.action : dashboardView.action }}</b></div>
          <div v-if="mode !== 'ext1'" class="route-progress"><div><span>全路線移動進度</span><b data-testid="dt-progress">{{ dashboardView.progress.toFixed(1) }}%</b></div><progress :value="dashboardView.progress" max="100" aria-label="全路線進度"></progress><small>{{ dashboardView.distance }}</small></div>
        </section>
        <section v-if="mode === 'ext1'" aria-label="EXT1 貨架位監控" class="payload-card">
          <h2>貨架與儲位監控</h2><p>目標：<b data-testid="ext1-target">{{ demoTaskDashboard.target || '尚未選擇' }}</b> · 載架：{{ demoTaskDashboard.agv?.carrying || '空車' }}</p>
          <div class="state-table-scroll" data-testid="task-slots"><table data-testid="ext1-slots"><thead><tr><th>Slot / X,Z</th><th>占用 Rack</th><th>料箱</th></tr></thead><tbody><tr v-for="slot in demoTaskDashboard.slots" :key="slot.slotId"><td>{{ slot.slotId }} / {{ slot.x.toFixed(2) }},{{ slot.z.toFixed(2) }}</td><td>{{ slot.rackId || '空位' }}</td><td>{{ slot.color }}</td></tr></tbody></table></div>
          <div class="state-table-scroll"><table data-testid="task-racks"><thead><tr><th>Rack</th><th>位置／狀態</th><th>Rack 內料箱</th></tr></thead><tbody><tr v-for="rack in demoTaskDashboard.racks" :key="rack.rackId"><td>{{ rack.rackId }}</td><td>{{ rack.location }} · {{ rack.state }}</td><td>{{ rack.color }} · {{ rack.boxId || '無料箱' }}</td></tr></tbody></table></div>
          <p v-for="record in demoTaskDashboard.racks.filter(r => r.location === 'C7' && r.state === 'GROUNDED')" :key="'c7-' + record.rackId" data-testid="ext1-c7-retained">C7：{{ record.rackId }} · CargoBox：{{ record.color === 'orange' ? '橘色' : record.color }} · {{ record.boxId || '無料箱' }} · {{ record.boxId ? '仍在 Rack 上' : '空架' }}</p>
        </section>
        </template>
        <details v-if="mode !== 'ext1'" class="raw-details" :open="mode === 'cargo'"><summary>單箱操作／原始展示資料</summary>
        <dl><dt>展示流程</dt><dd>{{ playback }} / {{ actionName }}</dd>
          <dt>視覺貨箱</dt><dd>{{ attachment }}</dd>
          <dt>AGV X / Z / Yaw</dt><dd>{{ pose }}</dd>
          <dt>Lift</dt><dd>{{ liftMm.toFixed(1) }} mm / 60 mm</dd>
          <dt>Pickup 距離（需 ≤ 0.65m）</dt><dd>{{ pickupDistance === null ? '—' : pickupDistance.toFixed(2) + ' m' }}</dd></dl>
        <dl v-if="mode !== 'cargo'"><dt>目前站點 → 下一站</dt><dd>{{ currentStation }} → {{ nextStation }}</dd>
          <dt v-if="mode === 'fixed'">搬運趟次</dt><dd v-if="mode === 'fixed'">{{ rackPhase < 5 ? '第1趟 J29 → P5' : rackPhase < 9 ? '第2趟 P5 → C7' : '第3段 空車返回 H' }}（CUSTOM_FIXED_DEMO_ROUTE）</dd>
          <dt>Rack 內料箱</dt><dd>{{ cargoType }}</dd>
          <dt>路線進度</dt><dd>{{ routeDistance.toFixed(3) }} / {{ activeRouteDistance.toFixed(3) }} m（{{ (routeDistance / activeRouteDistance * 100).toFixed(1) }}%）</dd>
          <dt>Rack 視覺狀態</dt><dd>{{ rackAttachment }}</dd><dt>Rack 離地／世界朝向</dt><dd>{{ rackHeightMm.toFixed(1) }} mm / 固定世界 yaw 0°</dd>
          <dt>幾何狀態</dt><dd>幾何未驗證：J29 原始路線、進出與載架轉向可能穿模；非安全許可。</dd>
          <dt>已記錄視覺干涉</dt><dd>{{ visualHits.length }} 個階段／構件配對（逐 Mesh AABB 近似）</dd></dl>
        <details v-if="mode !== 'cargo'"><summary>視覺干涉記錄</summary><p v-for="hit in visualHits" :key="hit.key">Phase {{ hit.phase }}：{{ hit.body }} / {{ hit.part }}，近似穿透 {{ (hit.penetration * 1000).toFixed(1) }}mm（非精確碰撞證明）</p></details>
        <fieldset :disabled="!ready || busy || mode !== 'cargo'"><legend>單箱模式手動操作（局部 +X 前向）</legend>
          <button @click="move(.2)">前進</button><button @click="move(-.2)">後退</button>
          <button @click="turn(Math.PI / 2)">左轉 90°</button><button @click="turn(-Math.PI / 2)">右轉 90°</button>
          <button @click="home">回原點</button>
          <hr><button @click="setLift(liftMm + 10)">Lift 上升</button><button @click="setLift(liftMm - 10)">Lift 下降</button>
          <button @click="setLift(0)">Lift 歸零</button>
          <hr><button :disabled="attachment === 'DEMO_VISUAL_ATTACHED' || pickupDistance === null || pickupDistance > .65" @click="pickup">虛擬 Pickup</button><button :disabled="attachment !== 'DEMO_VISUAL_ATTACHED'" @click="dropoff">虛擬 Dropoff</button>
          <button @click="resetDemo">重設展示</button>
        </fieldset>
        </details>
        <p v-if="mode === 'rack'">H → A → J29 → A → B → C → D → E → F → P5 → F。藍箱一直留在同一座展示貨架上。</p>
        <p v-else-if="mode === 'fixed'">CUSTOM_FIXED_DEMO_ROUTE：H → A → J29 → A → B → C → D → E → F → P5 → F → E → D → C → B → G → C7 → G → B → A → H。P5 藍換橘、C7 視覺卸箱；非原 Sandbox 路線。</p>
        <p v-else-if="mode === 'ext1'">EXT1：J29 藍箱 Rack → 實際空位 → 空車轉場 → 另一座橘箱 Rack → C7 → H。藍箱保留在原藍架，不交換箱體。E/F 舊站點與舊模式不變。</p>
        <p v-else>單箱：起點 (0,0) → 貨箱站 (2,0) → 目的地 (2,-2)。先靠近藍箱至0.65m內才可Pickup；Dropoff只保留世界姿態。</p>
        <p>拖曳旋轉、滾輪縮放、右鍵平移。模式切換與重設只重設展示。P01–P22、BLOCKER-1／2／3、DESIGN_CONTACT_UNVERIFIED 均保留；正式 Rack executor NOT_IMPLEMENTED，Rack-only／Mixed Queue 仍拒絕。</p>
      </aside>
    </div>
    <section v-if="mode !== 'ext1'" class="monitor-bottom" aria-label="任務時間軸與展示事件">
      <div class="timeline-panel"><div class="panel-heading"><h2>任務時間軸</h2><span>{{ dashboardView.trips }}</span></div>
        <ol class="task-timeline" data-testid="demo-timeline"><li v-for="step in taskTimeline" :key="step.phase" :class="step.state"><span class="phase-number">{{ step.phase }}</span><div><b>{{ step.name }}</b><small>{{ step.text }}</small></div></li></ol>
      </div>
      <div class="events-panel"><div class="panel-heading"><h2>展示事件日誌</h2><span>{{ demoEvents.length }} 筆 · 當次播放</span></div>
        <p v-if="!demoEvents.length" class="empty-events">尚未開始；播放後依實際動畫狀態記錄。</p>
        <ol class="demo-events" data-testid="demo-event-log"><li v-for="event in eventRows" :key="event.id"><time>{{ event.elapsed.toFixed(1) }}s</time><div><b>{{ event.label }}</b><small>{{ event.station }} · {{ event.position }}</small></div></li></ol>
      </div>
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, ref } from 'vue';
import * as THREE from 'three';
import AgvTaskDashboard from './AgvTaskDashboard.vue';
import demoStateModel from './agv-demo-state/model.cjs';
import demoDashboardView from './agv-demo-state/dashboard-view.cjs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

// Entirely private demonstration scene. No MES/ownership/queue/storage imports.
defineExpose({stopForModeExit: () => stop()});
const viewport = ref(null), ready = ref(false), message = ref('載入展示模型…');
const liftMm = ref(0), playback = ref('DEMO_IDLE'), attachment = ref('DEMO_VISUAL_DETACHED');
const pose = ref('—'), actionName = ref('待命');
const pickupDistance = ref(null);
const mode = ref('rack'), currentStation = ref('H'), nextStation = ref('A'), routeDistance = ref(0);
const rackAttachment = ref('DEMO_RACK_VISUAL_DETACHED'), rackHeightMm = ref(0), visualHits = ref([]);
const cargoType = ref('blue');
// Display-only observer. No timer, task executor or physical ownership state.
const dashboardSnapshot = ref(null), demoEvents = ref([]);
let dashboardResetting = false, dashboardPrevious = null, dashboardEventCursor = 0, demoElapsed = 0, dashboardSequence = 0, departedP5 = false;
// Private approved CUSTOM_FIXED_DEMO_ROUTE coordinates, not formal station configuration.
const demoStations = Object.freeze({ H: [0, 0], A: [0, -1], B: [0, -11], C: [0, -14], D: [6, -14], E: [6, -12.2], F: [5, -12.2], J29: [.5, -1], P5: [5, -13], G: [-1.5, -11], C7: [-1.5, -11.8] });
// Private J29 visual offset; formal data stay intact.
const rackDemoOffsets = Object.freeze({ J29: [.700, 0], P5: [0, 0], C7: [0, 0] });
function demoPointCoordinates(id) {
  const base = demoStations[id], offset = rackDemoOffsets[id] || [0, 0];
  return [base[0] + offset[0], base[1] + offset[1]];
}
function demoRouteDistance(route) {
  return route.slice(1).reduce((sum, id, i) => {
    const to = demoPointCoordinates(id), from = demoPointCoordinates(route[i]);
    return sum + Math.hypot(to[0] - from[0], to[1] - from[1]);
  }, 0);
}
const rackConfig = Object.freeze({ length: 1.10, width: .80, height: .45, legSize: .04, frameThickness: .035, liftContactY: .290, liftPadThickness: .012, liftBarWidth: .05, liftBarOffset: .24 });
const rackRoute = ['H', 'A', 'J29', 'A', 'B', 'C', 'D', 'E', 'F', 'P5', 'F'];
const totalRackDistance = demoRouteDistance(rackRoute);
const fixedRoute = ['H', 'A', 'J29', 'A', 'B', 'C', 'D', 'E', 'F', 'P5', 'F', 'E', 'D', 'C', 'B', 'G', 'C7', 'G', 'B', 'A', 'H'];
const fixedDistance = demoRouteDistance(fixedRoute);
const activeRouteDistance = computed(() => mode.value === 'ext1' ? ext1TotalDistance.value : mode.value === 'fixed' ? fixedDistance : totalRackDistance);
let customHelpers, turnStartQuaternion = null, turnProgress = 0;
let rack, rackCargoAnchor, carrier, rackHelpers, cargoHelpers, liftRestQuaternion, carriedLiftWorldQuaternion, rackActionIndex = 0, rackElapsed = 0;
let rackDistance = 0, rackLiftHeight = 0, rackPhase = 0, rackEvents = [], hitKeys = new Set();
const stationPoint = id => { const [x, z] = demoPointCoordinates(id); return new THREE.Vector3(x, 0, z); };
const rackActions = [
  { phase: 1, name: 'H → A：空車前往 J29', to: 'A' },
  { phase: 2, name: 'A → J29：連續進入 Rack 底部', to: 'J29' },
  { phase: 3, name: 'J29：頂升 Rack + 藍箱', lift: 60 },
  ...['A', 'B', 'C', 'D', 'E', 'F', 'P5'].map(to => ({ phase: 4, name: `載架前往 ${to}`, to })),
  { phase: 5, name: 'P5：下降並放下 Rack + 藍箱', lift: 0 },
  { phase: 5, name: 'P5：空車 Lift 姿態復歸', restore: true },
  { phase: 6, name: 'P5 → F：空車退出', to: 'F' },
];
// Custom demo only: no dynamic Sandbox connector, formal task or permit is used.
const fixedActions = [
  ...rackActions.filter(action => action.phase <= 4),
  { phase: 5, name: 'P5：下降放架', lift: 0 },
  { phase: 5, name: 'P5：藍箱視覺換成橘箱', color: 'orange' },
  { phase: 5, name: 'P5：重新頂升橘箱貨架', lift: 60 },
  { phase: 5, name: 'P5：車體順時針旋轉180°', turn: -Math.PI },
  ...['F', 'E', 'D', 'C', 'B', 'G', 'C7'].map(to => ({ phase: 6, name: `載橘箱貨架前往 ${to}`, to })),
  { phase: 7, name: 'C7：下降放架', lift: 0 },
  { phase: 8, name: 'C7：橘箱視覺卸除', color: 'none' },
  { phase: 8, name: 'C7：空車 Lift 姿態復歸', restore: true },
  { phase: 8, name: 'C7：空車順時針旋轉180°', turn: -Math.PI },
  { phase: 9, name: 'C7 → G：空車退出（只執行一次）', to: 'G' },
  ...['B', 'A', 'H'].map(to => ({ phase: 10, name: `空車返回 ${to}`, to })),
];
const busy = computed(() => ['DEMO_PLAYING', 'DEMO_PAUSED'].includes(playback.value));
let scene, camera, renderer, controls, observer, agv, lift, cargo, agvModel;
let liftRest, homePosition, homeQuaternion, raf = 0, disposed = false, previousTime = 0, actionIndex = 0, actionElapsed = 0, monitorElapsed = 0;
const box = new THREE.Box3(), size = new THREE.Vector3(), center = new THREE.Vector3();
const source = new THREE.Vector3(2, 0, 0), destination = new THREE.Vector3(2, 0, -2);
const actions = [
  { name: '前往貨箱站', target: source }, { name: '視覺 Pickup', pickup: true },
  { name: 'Lift 視覺上升', lift: 60 }, { name: '運送至目的地', target: destination },
  { name: 'Lift 視覺下降', lift: 0 }, { name: '視覺 Dropoff', dropoff: true },
];
const dashboardStatusNames = { DEMO_IDLE: 'Idle', DEMO_PLAYING: 'Running', DEMO_PAUSED: 'Paused', DEMO_STOPPED: 'Stopped', DEMO_FINISHED: 'Completed' };
const eventRows = computed(() => demoEvents.value.slice().reverse());
const dashboardView = computed(() => {
  const s = dashboardSnapshot.value;
  if (!s) return { status: ready.value ? dashboardStatusNames[playback.value] : 'Loading', position: '—', yaw: '—', station: '—', next: '—', elapsed: 0, lift: '—', liftValue: 0, trips: '—', rack: '—', cargo: '—', action: '等待展示模型', progress: 0, distance: '—' };
  return { status: dashboardStatusNames[s.state], position: `${s.x.toFixed(3)} / ${s.z.toFixed(3)}`, yaw: `${s.yaw.toFixed(1)}°`, station: s.station, next: s.next,
    elapsed: s.elapsed, lift: `${s.liftMm.toFixed(1)} / 60 mm`, liftValue: s.liftMm, trips: `${s.completedTrips} / ${s.mode === 'fixed' || s.mode === 'ext1' ? 2 : 1} 趟`,
    rack: s.mode === 'cargo' ? '單箱模式 · 未使用 Rack' : s.rack, cargo: s.mode === 'ext1' && !s.carryingRackId ? '空車；各 Rack 料箱見貨架位監控' : `${s.cargoColor} · ${s.cargoVisible ? s.mode === 'cargo' ? s.attachment : 'Rack 上方' : '視覺卸除'}`,
    action: s.action, progress: s.progress, distance: `${s.distance.toFixed(3)} / ${s.total.toFixed(3)} m` };
});
const taskTimeline = computed(() => {
  const s = dashboardSnapshot.value; if (!s) return [];
  const plan = s.mode === 'ext1' ? ext1Plan.value : s.mode === 'cargo' ? actions : s.mode === 'fixed' ? fixedActions : rackActions;
  const groups = new Map(); plan.forEach((action, i) => { const phase = action.phase || i + 1; if (!groups.has(phase)) groups.set(phase, { phase, name: action.name, first: i, last: i }); else groups.get(phase).last = i; });
  return [...groups.values()].map(step => {
    let state = 'pending';
    if (s.state === 'DEMO_FINISHED' || s.state !== 'DEMO_IDLE' && s.index > step.last) state = 'completed';
    else if (s.state !== 'DEMO_IDLE' && s.index >= step.first && s.index <= step.last) state = { DEMO_PLAYING: 'running', DEMO_PAUSED: 'paused', DEMO_STOPPED: 'stopped' }[s.state] || 'pending';
    return { ...step, state, text: { pending: '待執行', running: '執行中', paused: '暫停中', stopped: '已停止／保留快照', completed: '✓ 已完成' }[state] };
  });
});
function appendDemoEvent(code, label, s, station = s.station, position) {
  const p = position || [s.x, 0, s.z];
  demoEvents.value.push({ id: ++dashboardSequence, code, label, elapsed: s.elapsed, station, position: `X ${p[0].toFixed(3)} / Z ${p[2].toFixed(3)}` });
  if (demoEvents.value.length > 200) demoEvents.value.shift();
}
function clearDashboard() {
  dashboardSnapshot.value = null; demoEvents.value = []; dashboardPrevious = null; dashboardEventCursor = 0; demoElapsed = 0; dashboardSequence = 0; departedP5 = false;
}
function refreshDashboard() {
  if (mode.value === 'ext1') { refreshExt1Dashboard(); return; }
  if (dashboardResetting || !ready.value || !agv || !lift || !cargo) return;
  const p = agv.getWorldPosition(new THREE.Vector3()), q = agv.getWorldQuaternion(new THREE.Quaternion()), forward = new THREE.Vector3(1, 0, 0).applyQuaternion(q);
  const isCargo = mode.value === 'cargo', plan = isCargo ? actions : mode.value === 'fixed' ? fixedActions : rackActions, index = playback.value === 'DEMO_IDLE' ? 0 : isCargo ? actionIndex : rackActionIndex;
  const nextMove = plan.slice(index).find(a => a.to || a.target);
  const near = (point) => Math.hypot(p.x - point.x, p.z - point.z) < .01;
  const station = isCargo ? near(homePosition) ? 'H' : near(source) ? 'CargoBox' : near(destination) ? 'Destination' : '站間' : currentStation.value;
  const next = playback.value === 'DEMO_FINISHED' ? '—' : isCargo ? nextMove?.target === source ? 'CargoBox' : nextMove ? 'Destination' : '—' : nextMove?.to || '—';
  // Cargo progress is measured against its already-existing two move actions.
  const total = isCargo ? homePosition.distanceTo(source) + source.distanceTo(destination) : activeRouteDistance.value;
  const distance = isCargo ? actions.slice(0, Math.min(index, actions.length)).reduce((sum, a, i) => sum + (a.target ? (i === 0 ? homePosition : source).distanceTo(a.target) : 0), 0)
    + (plan[index]?.target ? (index === 0 ? homePosition : source).distanceTo(plan[index].target) - p.distanceTo(plan[index].target) : 0) : rackDistance;
  const s = { mode: mode.value, state: playback.value, index, x: p.x, z: p.z, yaw: Math.atan2(-forward.z, forward.x) * 180 / Math.PI,
    station, next, elapsed: demoElapsed, liftMm: (lift.position.y - liftRest.y) * 1000, rack: rackAttachment.value, attachment: attachment.value,
    cargoColor: cargoType.value, cargoVisible: cargo.visible, action: playback.value === 'DEMO_IDLE' ? '待命' : playback.value === 'DEMO_FINISHED' || playback.value === 'DEMO_STOPPED' ? actionName.value : plan[index]?.name || actionName.value,
    distance: Math.max(0, Math.min(total, distance)), total, progress: total > 0 ? THREE.MathUtils.clamp(distance / total * 100, 0, 100) : 0,
    completedTrips: isCargo ? Number(playback.value === 'DEMO_FINISHED') : rackEvents.filter(e => e.type === 'DEMO_RACK_DETACH').length };
  const previous = dashboardPrevious;
  if (s.state === 'DEMO_PLAYING' && previous?.state !== s.state) appendDemoEvent(previous?.state === 'DEMO_PAUSED' ? 'RESUMED' : 'STARTED', previous?.state === 'DEMO_PAUSED' ? 'Demo resumed' : 'Demo started', s);
  if (!isCargo) {
    for (; dashboardEventCursor < rackEvents.length; dashboardEventCursor++) {
      const e = rackEvents[dashboardEventCursor], place = e.station || s.station;
      if (e.type === 'DEMO_WAYPOINT') appendDemoEvent(e.station === 'H' ? 'RETURNED_H' : 'ARRIVED', e.station === 'H' ? 'Returned H' : `Arrived ${e.station}`, s, e.station, e.agv);
      else if (e.type === 'DEMO_RACK_ATTACH') { appendDemoEvent('LIFT_RAISED', 'Lift raised', s, place); appendDemoEvent('RACK_ATTACHED', 'Rack attached', s, place); }
      else if (e.type === 'DEMO_RACK_DETACH') { appendDemoEvent('LIFT_LOWERED', 'Lift lowered', s, place); appendDemoEvent('RACK_DETACHED', 'Rack detached', s, place); }
      else if (e.type === 'DEMO_BOX_EXCHANGE') appendDemoEvent('BOX_EXCHANGED', 'Blue box replaced with orange box', s, place);
      else if (e.type === 'DEMO_BOX_REMOVED') appendDemoEvent('BOX_UNLOADED', 'Orange box unloaded', s, place);
      else if (e.type === 'DEMO_BODY_TURN') appendDemoEvent('BODY_TURNED', 'Body rotated 180°', s, place);
    }
    if (!departedP5 && previous?.station === 'P5' && Math.hypot(s.x - previous.x, s.z - previous.z) > 1e-7) { appendDemoEvent('DEPARTED_P5', 'Departed P5', s, 'P5'); departedP5 = true; }
  } else if (previous) {
    for (let i = previous.index; i < Math.min(index, actions.length); i++) {
      if (actions[i].target) appendDemoEvent('ARRIVED', actions[i].target === source ? 'Arrived CargoBox' : 'Arrived Destination', s);
      if (actions[i].lift !== undefined) appendDemoEvent(actions[i].lift ? 'LIFT_RAISED' : 'LIFT_LOWERED', actions[i].lift ? 'Lift raised' : 'Lift lowered', s);
    }
    if (previous.attachment !== s.attachment) appendDemoEvent(s.attachment === 'DEMO_VISUAL_ATTACHED' ? 'CARGO_ATTACHED' : 'CARGO_DETACHED', s.attachment === 'DEMO_VISUAL_ATTACHED' ? 'Cargo visually attached' : 'Cargo visually detached', s);
  }
  if (previous?.state !== s.state && ['DEMO_PAUSED', 'DEMO_STOPPED', 'DEMO_FINISHED'].includes(s.state)) appendDemoEvent(s.state === 'DEMO_FINISHED' ? 'COMPLETED' : s.state === 'DEMO_PAUSED' ? 'PAUSED' : 'STOPPED', s.state === 'DEMO_FINISHED' ? 'Demo completed' : s.state === 'DEMO_PAUSED' ? 'Demo paused' : 'Demo stopped', s);
  dashboardPrevious = s; dashboardSnapshot.value = s;
}
function disposeTree(root) {
  const geometries = new Set(), materials = new Set(), textures = new Set();
  root.traverse(o => { if (o.geometry) geometries.add(o.geometry);
    for (const m of (Array.isArray(o.material) ? o.material : o.material ? [o.material] : [])) {
      materials.add(m); for (const v of Object.values(m)) if (v?.isTexture) textures.add(v);
    }
  });
  textures.forEach(t => t.dispose()); materials.forEach(m => m.dispose()); geometries.forEach(g => g.dispose());
}
function syncMonitor() {
  if (mode.value === 'ext1') { refreshExt1Dashboard(); return; }
  if (agv) pose.value = `${agv.position.x.toFixed(3)} / ${agv.position.z.toFixed(3)} / ${(THREE.MathUtils.radToDeg(agv.rotation.y)).toFixed(1)}°`;
  if (agv && cargo) {
    const a = agv.getWorldPosition(new THREE.Vector3()), c = cargo.getWorldPosition(new THREE.Vector3());
    pickupDistance.value = Math.hypot(a.x - c.x, a.z - c.z);
  }
  if (mode.value !== 'cargo') { routeDistance.value = rackDistance; rackHeightMm.value = rackLiftHeight * 1000; diagnoseVisualOverlap(); }
  refreshDashboard();
}
function createDemoRack() {
  const root = new THREE.Group(); root.name = 'VD02_RACK_001';
  const c = rackConfig, l = c.length, w = c.width, h = c.height, t = c.frameThickness, leg = c.legSize;
  const geometry = new THREE.BoxGeometry(1, 1, 1), material = new THREE.MeshStandardMaterial({ color: 0x15181b, metalness: .72, roughness: .42 });
  const add = (name, sx, sy, sz, x, y, z) => { const m = new THREE.Mesh(geometry, material); m.name = name; m.scale.set(sx, sy, sz); m.position.set(x, y, z); root.add(m); };
  let index = 0;
  for (const x of [-1, 1]) for (const z of [-1, 1]) add('RACK_LEG_' + index++, leg, h, leg, x * (l - leg) / 2, h / 2, z * (w - leg) / 2);
  for (const sign of [-1, 1]) {
    add('RACK_TOP_X_' + sign, l, t, t, 0, h - t / 2, sign * (w - t) / 2);
    add('RACK_TOP_Z_' + sign, t, t, w - 2 * t, sign * (l - t) / 2, h - t / 2, 0);
    add('RACK_LOW_SUPPORT_X_' + sign, c.liftBarWidth, c.liftPadThickness, w - leg, sign * c.liftBarOffset, c.liftContactY + c.liftPadThickness / 2, 0);
    add('RACK_LOW_SUPPORT_Z_' + sign, l, c.liftPadThickness, leg, 0, c.liftContactY + c.liftPadThickness / 2, sign * (w - leg) / 2);
  }
  add('RACK_CROSS_X', l - 2 * t, t, t, 0, h - t / 2, 0);
  add('RACK_CROSS_Z', t, t, w - 2 * t, 0, h - t / 2, 0);
  rackCargoAnchor = new THREE.Group(); rackCargoAnchor.name = 'VD02_RACK_CARGO_ANCHOR'; rackCargoAnchor.position.y = h; root.add(rackCargoAnchor);
  return root;
}
function label(text, point, parent) {
  const canvas = document.createElement('canvas'); canvas.width = 256; canvas.height = 64;
  const ctx = canvas.getContext('2d'); ctx.clearRect(0, 0, 256, 64); ctx.fillStyle = '#172b4d'; ctx.font = 'bold 32px sans-serif'; ctx.fillText(text, 12, 43);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(canvas), transparent: true, depthTest: true, depthWrite: false })); sprite.position.copy(point).add(new THREE.Vector3(0, .8, 0)); sprite.scale.set(.9, .225, 1); parent.add(sprite);
}
function buildRackHelpers() {
  rackHelpers = new THREE.Group(); rackHelpers.name = 'VD02_STATIONS_AND_ROUTE'; scene.add(rackHelpers);
  customHelpers = new THREE.Group(); customHelpers.name = 'VD03_CUSTOM_FIXED_ROUTE'; scene.add(customHelpers);
  for (const [group, route] of [[rackHelpers, rackRoute], [customHelpers, fixedRoute]]) {
  for (const [id] of Object.entries(demoStations).filter(([id]) => route.includes(id))) {
    const [x, z] = demoPointCoordinates(id), p = new THREE.Vector3(x, .006, z);
    const m = new THREE.Mesh(new THREE.RingGeometry(.16, .19, 32), new THREE.MeshBasicMaterial({ color: ['J29', 'P5'].includes(id) ? 0xeb8c23 : 0x287abf, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.position.copy(p); group.add(m); label(id, p, group);
  }
  const vertices = route.map(id => stationPoint(id).add(new THREE.Vector3(0, .009, 0)));
  group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(vertices), new THREE.LineBasicMaterial({ color: 0x2c8e73 })));
  }
}
function fitView() {
  if (!camera || !controls) return;
  if (mode.value !== 'cargo') { controls.target.set(2.2, 0, -7); camera.position.set(14, 14, 7); }
  else { controls.target.set(1, .2, -1); camera.position.set(5, 4, 5); }
  controls.update();
}
function focusDemo() { if (!agv || !controls) return; const p = agv.getWorldPosition(new THREE.Vector3()); controls.target.copy(p).add(new THREE.Vector3(0, .25, 0)); camera.position.copy(p).add(new THREE.Vector3(3, 2.5, 3)); controls.update(); }
function diagnoseVisualOverlap() {
  if (!rack || !agv || !ready.value) return;
  scene.updateMatrixWorld(true);
  const structures = []; rack.traverse(m => { if (m.isMesh && m.name.startsWith('RACK_')) structures.push(m); });
  // Per-mesh world AABBs are visual warnings only, not a safety gate or CAD proof.
  agv.traverse(body => { if (!body.isMesh) return;
    const a = new THREE.Box3().setFromObject(body, true);
    for (const part of structures) {
      const b = new THREE.Box3().setFromObject(part, true);
      const penetration = Math.min(a.max.x - b.min.x, b.max.x - a.min.x, a.max.y - b.min.y, b.max.y - a.min.y, a.max.z - b.min.z, b.max.z - a.min.z);
      if (penetration <= .0001) continue;
      const key = `${rackPhase}:${body.name}:${part.name}`;
      if (!hitKeys.has(key) && visualHits.value.length < 200) { hitKeys.add(key); visualHits.value.push({ key, phase: rackPhase, body: body.name, part: part.name, penetration, agv: agv.position.toArray() }); }
    }
  });
}
function updateRackPose() {
  const contactTravel = Math.max(0, rackConfig.liftContactY - restLiftTop);
  rackLiftHeight = Math.max(0, liftMm.value / 1000 - contactTravel);
  if (rackAttachment.value === 'DEMO_RACK_VISUAL_ATTACHED') {
    carrier.position.set(agv.position.x, rackLiftHeight, agv.position.z); carrier.quaternion.identity();
  } else if (rackPhase === 3 || rackPhase === 5) rack.position.y = rackLiftHeight;
  if (rackPhase === 3 || rackAttachment.value === 'DEMO_RACK_VISUAL_ATTACHED') {
    // Fixed world Lift orientation, recomputed from its actual parent each time.
    const parentQuaternion = lift.parent.getWorldQuaternion(new THREE.Quaternion());
    lift.quaternion.copy(parentQuaternion.invert().multiply(carriedLiftWorldQuaternion));
  }
}
function tintDemoCargo(kind) {
  cargoType.value = kind; cargo.visible = kind !== 'none';
  if (kind !== 'none') cargo.traverse(mesh => { for (const material of (Array.isArray(mesh.material) ? mesh.material : mesh.material ? [mesh.material] : [])) material.color?.setHex(kind === 'orange' ? 0xef831c : 0x2176d2); });
}
function updateRackDemo(dt) {
  if (playback.value !== 'DEMO_PLAYING') return;
  const plan = mode.value === 'fixed' ? fixedActions : rackActions, action = plan[rackActionIndex];
  if (!action) { playback.value = 'DEMO_FINISHED'; actionName.value = '視覺搬運完成'; message.value = mode.value === 'fixed' ? 'CUSTOM_FIXED_DEMO_ROUTE 視覺搬運完成：AGV 返回 H、Lift 0mm，空架留在 C7。幾何及實體安全未驗證。' : '視覺搬運完成：AGV 在 F，藍箱貨架在 P5。幾何及實體安全未驗證。'; nextStation.value = '—'; syncMonitor(); return; }
  rackPhase = action.phase; actionName.value = `Phase ${action.phase}/${mode.value === 'fixed' ? 10 : 6} — ${action.name}`; rackElapsed += dt;
  let done = false;
  if (action.to) {
    nextStation.value = action.to;
    const target = stationPoint(action.to), delta = target.clone().sub(agv.position); delta.y = 0; const distance = delta.length();
    if (distance > 1e-7) {
      const desired = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(-delta.z, delta.x));
      agv.quaternion.rotateTowards(desired, dt * Math.PI / 2);
      if (agv.quaternion.angleTo(desired) < .01) { const step = Math.min(distance, dt * .8); agv.position.addScaledVector(delta.normalize(), step); rackDistance += step; }
    }
    done = agv.position.distanceTo(target) < 1e-7;
    if (done) { currentStation.value = action.to; rackEvents.push({ type: 'DEMO_WAYPOINT', phase: rackPhase, station: action.to, agv: agv.position.toArray(), liftMm: liftMm.value }); }
  } else if (action.lift !== undefined) {
    nextStation.value = currentStation.value; setLift(liftMm.value + Math.sign(action.lift - liftMm.value) * Math.min(Math.abs(action.lift - liftMm.value), dt * 30));
    updateRackPose(); done = liftMm.value === action.lift;
    if (done && action.lift === 60) {
      carrier.position.set(agv.position.x, rackLiftHeight, agv.position.z); carrier.updateMatrixWorld(true); carrier.attach(rack);
      rackAttachment.value = 'DEMO_RACK_VISUAL_ATTACHED'; attachment.value = 'DEMO_VISUAL_ON_RACK';
      rackEvents.push({ type: 'DEMO_RACK_ATTACH', phase: rackPhase, position: rack.getWorldPosition(new THREE.Vector3()).toArray() });
    } else if (done && action.lift === 0) {
      scene.attach(rack); rackAttachment.value = 'DEMO_RACK_VISUAL_DETACHED';
      rackEvents.push({ type: 'DEMO_RACK_DETACH', phase: rackPhase, position: rack.position.toArray(), quaternion: rack.quaternion.toArray() });
    }
  } else if (action.color && rackElapsed >= .6) {
    // Same visual box: change only material/visibility, never its pose or identity.
    scene.updateMatrixWorld(true);
    const before = { rack: rack.matrixWorld.toArray(), cargo: cargo.matrixWorld.toArray() };
    tintDemoCargo(action.color); attachment.value = action.color === 'none' ? 'DEMO_VISUAL_REMOVED' : 'DEMO_VISUAL_ON_RACK';
    rackEvents.push({ type: action.color === 'none' ? 'DEMO_BOX_REMOVED' : 'DEMO_BOX_EXCHANGE', phase: rackPhase, station: currentStation.value, cargoType: action.color, cargoId: cargo.uuid, before, after: { rack: rack.matrixWorld.toArray(), cargo: cargo.matrixWorld.toArray() } }); done = true;
  } else if (action.turn) {
    if (!turnStartQuaternion) turnStartQuaternion = agv.quaternion.clone();
    turnProgress = Math.min(1, turnProgress + dt / 2);
    agv.quaternion.copy(turnStartQuaternion).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), action.turn * turnProgress));
    done = turnProgress === 1;
    if (done) rackEvents.push({ type: 'DEMO_BODY_TURN', phase: rackPhase, station: currentStation.value, radians: action.turn, liftMm: liftMm.value, rackAttached: rackAttachment.value });
  } else if (action.restore) {
    lift.quaternion.rotateTowards(liftRestQuaternion, dt * Math.PI / 2); done = lift.quaternion.angleTo(liftRestQuaternion) < 1e-6;
  }
  if (!action.restore) updateRackPose();
  if (done) { rackActionIndex++; rackElapsed = 0; turnStartQuaternion = null; turnProgress = 0; syncMonitor(); }
}
// EXT1 is an independent visual payload set; no formal entities or ownership contracts.
const ext1Scenario = ref('random'), ext1Seed = ref('20261104'), ext1AutoSeed = ref(true);
const ext1Plan = ref([]), ext1TotalDistance = ref(0), ext1Snapshot = ref(null);
const ext1Slots = Object.freeze([{ id: 'P5', point: [5, -13] }, { id: 'P5-L1', point: [3.8, -13] }, { id: 'P5-L2', point: [2.6, -13] }]);
const ext1Configurations = Object.freeze(ext1Slots.flatMap((empty, i) => ext1Slots.filter((_, j) => i !== j).map(orange => ({ id: `${'ABC'[i]}-${ext1Slots.indexOf(orange) + 1}`, empty: empty.id, orange: orange.id }))));
let ext1Group, ext1Carrier, ext1Helpers, ext1RouteLine, ext1Records = [], ext1Runtime = null, ext1PreviousPlayback = null;
const ext1SlotView = computed(() => ext1Snapshot.value?.slots || []);
// VD-05-A: logical identity/occupancy authority; existing animation remains the executor.
const demoTaskState = ref(null);
const demoStateView = computed(() => demoTaskState.value); // deep-frozen, demo-only read interface
const demoTaskDashboard = computed(() => demoDashboardView.buildDashboard(demoStateView.value));
let demoRunCounter = 0, demoControlSequence = 0, demoPendingEvents = [];
function readDemoTaskObservation(runId = demoTaskState.value?.runId) {
  scene.updateMatrixWorld(true);
  const p = agv.getWorldPosition(new THREE.Vector3()), forward = new THREE.Vector3(1, 0, 0).applyQuaternion(agv.getWorldQuaternion(new THREE.Quaternion()));
  const action = ext1Plan.value[ext1Runtime.index];
  return { runId, simulationTimeMs: demoElapsed * 1000, playback: playback.value, currentStep: action?.name || actionName.value, currentWaypointId: currentStation.value, nextWaypointId: ext1Plan.value.slice(ext1Runtime.index).find(a => a.to)?.to || '—',
    pose: { positionX: p.x, positionZ: p.z, headingDeg: Math.atan2(-forward.z, forward.x) * 180 / Math.PI, liftHeightMm: (lift.position.y - liftRest.y) * 1000 },
    scene: { runtimeCarryingRackId: ext1Runtime.carrying?.id || null, carrierRackIds: ext1Records.filter(r => r.root.parent === ext1Carrier).map(r => r.id), racks: ext1Records.map(r => {
      const p = r.root.getWorldPosition(new THREE.Vector3()); let boxParentRackId = null;
      for (let parent = r.cargo?.parent; parent; parent = parent.parent) if (parent === r.root) { boxParentRackId = r.id; break; }
      return { rackId: r.id, rootUuid: r.root.uuid, parentType: r.root.parent === ext1Carrier ? 'AGV' : r.root.parent === ext1Group ? 'GROUP' : 'UNKNOWN', positionX: p.x, positionZ: p.z, heightM: p.y, boxId: r.cargo?.name || null, boxUuid: r.cargo?.uuid || null, boxParentRackId, boxVisible: r.cargo ? r.cargo.visible : null, color: r.cargoType };
    }) } };
}
function startDemoTaskRun() {
  const runId = `VISUAL_RUN_${agv.uuid}_${++demoRunCounter}`, plan = ext1Plan.value;
  const exits = {};
  for (const role of ['BLUE', 'ORANGE']) {
    const pickup = plan.findIndex(a => a.role === role && a.lift === 60), drop = plan.findIndex(a => a.role === role && a.lift === 0);
    exits[role] = { pickup: plan.slice(pickup + 1).find(a => a.to).to, destination: plan.slice(drop + 1).find(a => a.to).to };
  }
  const other = ext1Slots.find(s => ![ext1Runtime.configuration.empty, ext1Runtime.configuration.orange].includes(s.id));
  demoControlSequence = 0; demoPendingEvents = [];
  demoTaskState.value = demoStateModel.createRun({ runId, createdAt: new Date().toISOString(), agvId: agv.name, configurationId: ext1Runtime.configuration.id, seed: ext1Runtime.seed,
    slots: [...ext1Slots.map(s => ({ slotId: s.id, positionX: s.point[0], positionZ: s.point[1], slotType: 'ASSEMBLY' })), ...['J29', 'C7'].map(id => { const p = stationPoint(id); return { slotId: id, positionX: p.x, positionZ: p.z, slotType: id === 'J29' ? 'PICKUP' : 'DESTINATION' }; })],
    racks: ext1Records.map(r => ({ rackId: r.id, rootUuid: r.root.uuid, role: r.role, boxId: r.cargo?.name || null, boxUuid: r.cargo?.uuid || null, color: r.cargoType, locationId: r.role === 'BLUE' ? 'J29' : r.role === 'ORANGE' ? ext1Runtime.configuration.orange : other.id })), exitWaypoints: exits }, readDemoTaskObservation(runId));
}
function stopDemoTaskData(error) {
  if (demoTaskState.value) demoTaskState.value = demoStateModel.failRun(demoTaskState.value, error.code || 'DATA_INCONSISTENT');
  playback.value = 'DEMO_STOPPED'; message.value = `展示資料一致性中斷，保留模型姿態：${error.code || error.message}`;
}
function observeDemoTaskState() {
  if (!demoTaskState.value || demoTaskState.value.status === 'FAILED') return;
  try { demoTaskState.value = demoStateModel.observe(demoTaskState.value, readDemoTaskObservation()); } catch (error) { stopDemoTaskData(error); }
}
function queueDemoTaskEvent(event) {
  // Completion callbacks run before syncExt1Pose in this frame. Observe only after that sync.
  if (['STARTED', 'RESUMED', 'PAUSED', 'STOPPED', 'COMPLETED'].includes(event.code)) applyDemoTaskEvent(event);
  else demoPendingEvents.push({ event, actionIndex: ext1Runtime.index });
}
function flushDemoTaskEvents() {
  const pending = demoPendingEvents; demoPendingEvents = [];
  for (const { event, actionIndex } of pending) applyDemoTaskEvent(event, actionIndex);
}
function applyDemoTaskEvent(event, actionIndex = ext1Runtime.index) {
  if (!demoTaskState.value || demoTaskState.value.status === 'FAILED') return;
  const control = ['STARTED', 'RESUMED', 'PAUSED', 'STOPPED', 'COMPLETED'].includes(event.code);
  const sourceEventId = control ? `control/${++demoControlSequence}` : `action/${actionIndex}/${event.code}/${event.rackId || event.slotId || event.station}`;
  const payload = { station: event.station, phase: event.phase };
  for (const key of ['rackId', 'cargoId', 'cargoType', 'slotId', 'selection']) if (event[key] !== undefined) payload[key] = event[key];
  try { demoTaskState.value = demoStateModel.applyAnimationEvent(demoTaskState.value, { runId: demoTaskState.value.runId, sourceEventId, type: event.code, simulationTimeMs: demoElapsed * 1000, payload, observation: readDemoTaskObservation() }); } catch (error) { stopDemoTaskData(error); }
}

function ext1Point(id) {
  const extra = { 'D-EXT1': [6.5, -14], 'OUTER-S': [6.7, -14], 'OUTER-N': [6.7, -12], 'E-EXT1': [6.5, -12.2], 'F-EXT1': [5, -12] };
  const slot = ext1Slots.find(s => s.id === id);
  const p = slot?.point || extra[id] || demoPointCoordinates(id);
  return new THREE.Vector3(p[0], 0, p[1]);
}
function ensureExt1Models() {
  if (ext1Group) return;
  ext1Group = new THREE.Group(); ext1Group.name = 'EXT1_PRIVATE_SCENE'; scene.add(ext1Group);
  ext1Carrier = new THREE.Group(); ext1Carrier.name = 'EXT1_WORLD_YAW_CARRIER'; ext1Group.add(ext1Carrier);
  for (const [role, kind] of [['BLUE', 'blue'], ['ORANGE', 'orange'], ['EMPTY', 'none']]) {
    const root = new THREE.Group(); root.name = `EXT1-RACK-${role}`;
    for (const child of rack.children.filter(c => c.isMesh)) root.add(child.clone());
    const anchor = new THREE.Group(); anchor.position.y = rackConfig.height; root.add(anchor);
    let boxModel = null;
    if (kind !== 'none') {
      boxModel = cargo.clone(true); boxModel.name = `EXT1-BOX-${role}`; boxModel.position.set(0, 0, 0); boxModel.quaternion.identity(); boxModel.visible = true;
      const materials = new Map();
      boxModel.traverse(mesh => { if (!mesh.isMesh) return; const tint = m => { if (!materials.has(m)) { const copy = m.clone(); copy.color?.setHex(kind === 'blue' ? 0x2176d2 : 0xef831c); materials.set(m, copy); } return materials.get(m); }; mesh.material = Array.isArray(mesh.material) ? mesh.material.map(tint) : tint(mesh.material); });
      anchor.add(boxModel);
    }
    ext1Group.add(root); label(`EXT1-${role}`, new THREE.Vector3(), root);
    ext1Records.push({ id: root.name, role, root, cargo: boxModel, cargoType: kind });
  }
  ext1Helpers = new THREE.Group(); ext1Helpers.name = 'EXT1_STATIONS_AND_ROUTE'; ext1Group.add(ext1Helpers);
  for (const id of ['H', 'A', 'J29', 'B', 'C', 'D-EXT1', 'G', 'C7', 'OUTER-S', 'OUTER-N', 'E-EXT1', 'F-EXT1', ...ext1Slots.map(s => s.id)]) {
    const p = ext1Point(id); label(id, p, ext1Helpers);
    const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([[-.55, -.4], [.55, -.4], [.55, .4], [-.55, .4]].map(([x, z]) => new THREE.Vector3(x + p.x, .007, z + p.z))), new THREE.LineBasicMaterial({ color: 0x287abf }));
    line.name = `EXT1_SLOT_${id}`; ext1Helpers.add(line);
  }
}
function ext1Occupancy() {
  const state = demoTaskState.value;
  return ext1Slots.map(slot => {
    const rackId = state?.slots[slot.id]?.occupiedRackId || null, rackState = rackId ? state.racks[rackId] : null;
    return { slotId: slot.id, point: slot.point.slice(), occupied: !!rackId, conflict: !state || !!state.errorCode, rackId, cargoType: rackState?.cargoBoxId ? state.boxes[rackState.cargoBoxId].color : 'none' };
  });
}

function makeExt1Plan(emptyId, orangeId) {
  const empty = ext1Slots.find(s => s.id === emptyId), orange = ext1Slots.find(s => s.id === orangeId);
  const steps = []; let previousPoint = [0, 0];
  const move = (phase, id, point) => {
    const next = point || ext1Point(id).toArray().filter((_, i) => i !== 1);
    if (Math.hypot(next[0] - previousPoint[0], next[1] - previousPoint[1]) < 1e-8) return;
    steps.push({ phase, name: `前往 ${id}`, to: id, point: next }); previousPoint = next;
  };
  const step = (phase, name, action) => steps.push({ phase, name, ...action });
  move(1, 'A'); move(1, 'J29'); step(2, 'J29：Lift 對齊藍架', { align: true }); step(2, 'J29：頂升藍箱 Rack', { lift: 60, role: 'BLUE' });
  for (const id of ['A', 'B', 'C', 'D-EXT1']) move(3, id);
  step(4, '依實際占用選擇空位', { select: 'empty' });
  for (const id of ['OUTER-S', 'OUTER-N', 'F-EXT1']) move(4, id);
  move(4, `T-${emptyId}`, [empty.point[0], -12]); move(4, emptyId);
  step(5, `${emptyId}：放下藍箱 Rack，保留藍箱`, { lift: 0, role: 'BLUE' }); step(5, '空車 Lift 姿態復歸', { restore: true }); step(5, '藍架位空車順時針旋轉180°', { turn: -Math.PI }); move(5, `T-${emptyId}`, [empty.point[0], -12]);
  step(6, '依實際占用選擇橘箱 Rack', { select: 'orange' }); move(6, `T-${orangeId}`, [orange.point[0], -12]); move(6, orangeId); step(6, `${orangeId}：Lift 零高度對齊`, { align: true });
  step(7, `${orangeId}：頂升另一座橘箱 Rack`, { lift: 60, role: 'ORANGE' }); step(7, '橘架載貨順時針旋轉180°', { turn: -Math.PI }); move(7, `T-${orangeId}`, [orange.point[0], -12]);
  for (const id of ['F-EXT1', 'OUTER-N', 'OUTER-S', 'D-EXT1', 'C', 'B', 'G', 'C7']) move(8, id);
  step(9, 'C7：下降放置橘架', { lift: 0, role: 'ORANGE' }); step(9, 'C7：橘箱隨原 Rack 留置', { retainCargo: true }); step(9, 'C7：空車 Lift 姿態復歸', { restore: true }); step(9, 'C7：空車順時針旋轉180°', { turn: -Math.PI }); move(9, 'G');
  for (const id of ['B', 'A', 'H']) move(10, id);
  return steps;
}
function resetExt1() {
  dashboardResetting = true; clearDashboard(); ensureExt1Models();
  rack.visible = false; cargo.visible = false; rackHelpers.visible = customHelpers.visible = cargoHelpers.visible = false; ext1Group.visible = true;
  if (ext1Scenario.value === 'random' && ext1AutoSeed.value) ext1Seed.value = String(Math.floor(Math.random() * 0x100000000));
  const seed = String(ext1Seed.value).slice(0, 64); let hash = 2166136261;
  for (const ch of seed) hash = Math.imul(hash ^ ch.charCodeAt(0), 16777619) >>> 0;
  hash ^= hash << 13; hash ^= hash >>> 17; hash ^= hash << 5;
  const configuration = ext1Configurations.find(c => c.id === ext1Scenario.value) || ext1Configurations[(hash >>> 0) % ext1Configurations.length];
  const other = ext1Slots.find(s => ![configuration.empty, configuration.orange].includes(s.id));
  for (const record of ext1Records) {
    ext1Group.attach(record.root); record.root.quaternion.identity(); record.root.visible = true;
    record.root.position.copy(record.role === 'BLUE' ? stationPoint('J29') : ext1Point(record.role === 'ORANGE' ? configuration.orange : other.id));
    record.cargoType = record.role === 'BLUE' ? 'blue' : record.role === 'ORANGE' ? 'orange' : 'none'; if (record.cargo) record.cargo.visible = true;
  }
  ext1Carrier.position.set(0, 0, 0); ext1Carrier.quaternion.identity();
  agv.position.copy(homePosition); agv.quaternion.copy(homeQuaternion); lift.quaternion.copy(liftRestQuaternion); setLift(0);
  currentStation.value = 'H'; nextStation.value = 'A'; routeDistance.value = 0;
  ext1Runtime = { index: 0, elapsed: 0, distance: 0, carrying: null, lifting: null, platformAligned: false, turnStart: null, configuration: { ...configuration }, seed, targetSlot: null, events: [], completedTrips: 0 };
  ext1Plan.value = makeExt1Plan(configuration.empty, configuration.orange);
  let from = [0, 0]; ext1TotalDistance.value = ext1Plan.value.reduce((sum, a) => { if (!a.point) return sum; const d = Math.hypot(a.point[0] - from[0], a.point[1] - from[1]); from = a.point; return sum + d; }, 0);
  if (ext1RouteLine) { ext1Helpers.remove(ext1RouteLine); ext1RouteLine.geometry.dispose(); ext1RouteLine.material.dispose(); }
  ext1RouteLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints([[0, 0], ...ext1Plan.value.filter(a => a.point).map(a => a.point)].map(p => new THREE.Vector3(p[0], .009, p[1]))), new THREE.LineBasicMaterial({ color: 0x2c8e73 })); ext1Helpers.add(ext1RouteLine);
  startDemoTaskRun();
  ext1PreviousPlayback = playback.value; dashboardResetting = false; refreshExt1Dashboard();
}
function ext1Event(code, labelText, extra = {}) {
  const event = { code, phase: ext1Plan.value[ext1Runtime.index]?.phase || 10, station: currentStation.value, elapsed: demoElapsed, agv: agv.position.toArray(), ...extra };
  ext1Runtime.events.push(event); appendDemoEvent(code, labelText, { x: agv.position.x, z: agv.position.z, elapsed: demoElapsed, station: event.station });
  queueDemoTaskEvent(event);
}
function syncExt1Pose() {
  const rise = Math.max(0, liftMm.value / 1000 - Math.max(0, rackConfig.liftContactY - restLiftTop));
  if (ext1Runtime.carrying) { ext1Carrier.position.set(agv.position.x, rise, agv.position.z); ext1Carrier.quaternion.identity(); }
  else if (ext1Runtime.lifting) ext1Runtime.lifting.root.position.y = rise;
  if (ext1Runtime.carrying || ext1Runtime.platformAligned) lift.quaternion.copy(lift.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(carriedLiftWorldQuaternion));
}
function updateExt1(dt) {
  if (playback.value !== 'DEMO_PLAYING' || !ext1Runtime) return;
  const action = ext1Plan.value[ext1Runtime.index];
  if (!action) { playback.value = 'DEMO_FINISHED'; actionName.value = '視覺搬運完成'; message.value = 'EXT1 視覺完成：藍箱貨架留在選定貨架位，橘箱與原橘架一起留在 C7，AGV 空車返回 H。非實體安全驗證。'; refreshExt1Dashboard(); return; }
  actionName.value = `Phase ${action.phase}/10 — ${action.name}`; ext1Runtime.elapsed += dt; let done = false;
  if (action.point) {
    nextStation.value = action.to; const target = new THREE.Vector3(action.point[0], 0, action.point[1]), delta = target.clone().sub(agv.position); delta.y = 0;
    const distance = delta.length(); if (distance > 1e-7) { const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(-delta.z, delta.x)); agv.quaternion.rotateTowards(q, dt * Math.PI / 2); if (agv.quaternion.angleTo(q) < .01) { const step = Math.min(distance, dt * .8); agv.position.addScaledVector(delta.normalize(), step); ext1Runtime.distance += step; } }
    done = agv.position.distanceTo(target) < 1e-7;
    if (done) { currentStation.value = action.to; ext1Event('EXT1_WAYPOINT', `Arrived ${action.to}`, { target: action.point.slice() }); }
  } else if (action.select) {
    const slots = ext1Occupancy(), matches = action.select === 'empty' ? slots.filter(s => !s.occupied && !s.conflict) : slots.filter(s => s.occupied && s.cargoType === 'orange');
    const expected = ext1Runtime.configuration[action.select];
    if (matches.length !== 1 || matches[0].slotId !== expected || slots.some(s => s.conflict)) { playback.value = 'DEMO_STOPPED'; actionName.value = '占用不一致，保留姿態'; message.value = 'EXT1 找不到唯一且一致的目標；展示停止，未修改任何 Rack。'; refreshExt1Dashboard(); return; }
    ext1Runtime.targetSlot = matches[0].slotId; ext1Event('EXT1_SLOT_SELECTED', `${action.select === 'empty' ? '藍架空位' : '橘架取貨位'}：${matches[0].slotId}`, { selection: action.select, slotId: matches[0].slotId, rackId: matches[0].rackId }); done = true;
  } else if (action.align || action.restore) {
    const desired = action.restore ? liftRestQuaternion : lift.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(carriedLiftWorldQuaternion);
    lift.quaternion.rotateTowards(desired, dt * Math.PI / 2); done = lift.quaternion.angleTo(desired) < 1e-6;
    if (done) { lift.quaternion.copy(desired); ext1Runtime.platformAligned = !action.restore; ext1Event('EXT1_LIFT_ORIENTATION', action.name); }
  } else if (action.lift !== undefined) {
    const record = ext1Records.find(r => r.role === action.role); ext1Runtime.lifting = record;
    setLift(liftMm.value + Math.sign(action.lift - liftMm.value) * Math.min(Math.abs(action.lift - liftMm.value), dt * 30)); syncExt1Pose(); done = liftMm.value === action.lift;
    if (done) {
      scene.updateMatrixWorld(true); const before = record.root.matrixWorld.toArray();
      if (action.lift === 60) { ext1Carrier.position.set(agv.position.x, record.root.getWorldPosition(new THREE.Vector3()).y, agv.position.z); ext1Carrier.quaternion.identity(); ext1Carrier.updateMatrixWorld(true); ext1Carrier.attach(record.root); ext1Runtime.carrying = record; if (record.role === 'ORANGE') ext1Runtime.targetSlot = 'C7'; }
      else { ext1Group.attach(record.root); ext1Runtime.carrying = null; ext1Runtime.completedTrips++; }
      record.root.updateWorldMatrix(true, true); ext1Event(action.lift ? 'EXT1_RACK_ATTACHED' : 'EXT1_RACK_DETACHED', `${action.lift ? '頂升' : '放下'} ${record.id} @ ${currentStation.value}`, { rackId: record.id, cargoId: record.cargo?.uuid || null, cargoType: record.cargoType, before, after: record.root.matrixWorld.toArray() }); ext1Runtime.lifting = null;
    }
  } else if (action.turn) {
    if (!ext1Runtime.turnStart) ext1Runtime.turnStart = agv.quaternion.clone(); const t = Math.min(1, ext1Runtime.elapsed / 2);
    agv.quaternion.copy(ext1Runtime.turnStart).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), action.turn * t)); done = t === 1;
    if (done) ext1Event('EXT1_BODY_TURN', action.name, { radians: action.turn });
  } else if (action.retainCargo && ext1Runtime.elapsed >= .6) {
    const orange = ext1Records.find(r => r.role === 'ORANGE'), parked = orange?.root.getWorldPosition(new THREE.Vector3());
    if (!orange?.cargo || !parked || orange.root.parent !== ext1Group || Math.abs(parked.y) > 1e-6 || parked.distanceTo(stationPoint('C7')) > 1e-6 || liftMm.value !== 0 || ext1Runtime.carrying || orange.cargoType !== 'orange' || !orange.cargo.visible) {
      playback.value = 'DEMO_STOPPED'; message.value = 'C7 留置狀態不一致，保留模型姿態供檢查。'; refreshExt1Dashboard(); return;
    }
    // ROBOT_PICK_CARGOBOX is reserved only: no handler, automatic event or visual removal.
    ext1Event('ORANGE_RACK_DROPPED_AT_C7', 'C7：橘箱與原 Rack 一起留置，AGV 空車退出', { rackId: orange.id, cargoId: orange.cargo.uuid, cargoType: orange.cargoType }); done = true;
  }
  if (!action.align && !action.restore) syncExt1Pose();
  if (done) { ext1Runtime.index++; ext1Runtime.elapsed = 0; ext1Runtime.turnStart = null; refreshExt1Dashboard(); }
}
function refreshExt1Dashboard() {
  if (dashboardResetting || !ready.value || !ext1Runtime) return;
  flushDemoTaskEvents();
  observeDemoTaskState();
  scene.updateMatrixWorld(true); const p = agv.getWorldPosition(new THREE.Vector3()), forward = new THREE.Vector3(1, 0, 0).applyQuaternion(agv.getWorldQuaternion(new THREE.Quaternion()));
  const action = ext1Plan.value[ext1Runtime.index], records = ext1Records.map(r => { const pos = r.root.getWorldPosition(new THREE.Vector3()), slot = ext1Slots.find(s => Math.abs(pos.y) < 1e-6 && Math.hypot(pos.x - s.point[0], pos.z - s.point[1]) < .01); return { id: r.id, uuid: r.root.uuid, role: r.role, cargoId: r.cargo?.uuid || null, cargoType: r.cargoType, cargoVisible: !!r.cargo?.visible, position: pos.toArray(), transport: r.root.parent === ext1Carrier ? 'carried' : pos.y > 1e-6 ? 'transitioning' : 'grounded', location: r.root.parent === ext1Carrier ? '運送中' : slot?.id || (Math.hypot(pos.x + 1.5, pos.z + 11.8) < .01 ? 'C7' : Math.hypot(pos.x - 1.2, pos.z + 1) < .01 ? 'J29' : '站間') }; });
  const slots = ext1Occupancy(), carrying = ext1Runtime.carrying;
  for (const slot of slots) ext1Helpers.getObjectByName(`EXT1_SLOT_${slot.slotId}`)?.material.color.setHex(slot.conflict ? 0xd03535 : !slot.occupied ? 0x24996a : slot.cargoType === 'blue' ? 0x2176d2 : slot.cargoType === 'orange' ? 0xef831c : 0x778399);
  const s = { mode: 'ext1', state: playback.value, index: ext1Runtime.index, x: p.x, z: p.z, yaw: Math.atan2(-forward.z, forward.x) * 180 / Math.PI, station: currentStation.value, next: playback.value === 'DEMO_FINISHED' ? '—' : ext1Plan.value.slice(ext1Runtime.index).find(a => a.to)?.to || '—', elapsed: demoElapsed, liftMm: liftMm.value, rack: carrying ? `${carrying.id} · DEMO_RACK_VISUAL_ATTACHED` : '空車 · DEMO_RACK_VISUAL_DETACHED', attachment: carrying ? 'DEMO_VISUAL_ON_RACK' : 'DEMO_VISUAL_DETACHED', cargoColor: carrying?.cargoType || 'none', cargoVisible: !!carrying?.cargo?.visible, action: playback.value === 'DEMO_IDLE' ? '待命' : playback.value === 'DEMO_STOPPED' || playback.value === 'DEMO_FINISHED' ? actionName.value : action?.name || actionName.value, distance: Math.min(ext1TotalDistance.value, ext1Runtime.distance), total: ext1TotalDistance.value, progress: Math.min(100, ext1Runtime.distance / ext1TotalDistance.value * 100), completedTrips: ext1Runtime.completedTrips, targetSlot: ext1Runtime.targetSlot, configuration: ext1Runtime.configuration.id, seed: ext1Runtime.seed, slots, records, carryingRackId: carrying?.id || null };
  if (ext1PreviousPlayback !== playback.value) { const code = { DEMO_PLAYING: ext1PreviousPlayback === 'DEMO_PAUSED' ? 'RESUMED' : 'STARTED', DEMO_PAUSED: 'PAUSED', DEMO_STOPPED: 'STOPPED', DEMO_FINISHED: 'COMPLETED' }[playback.value]; if (code) ext1Event(code, code === 'STARTED' ? `EXT1 started · ${s.configuration} · seed ${s.seed}` : `EXT1 ${code.toLowerCase()}`); }
  ext1PreviousPlayback = playback.value; dashboardSnapshot.value = s; ext1Snapshot.value = s; routeDistance.value = s.distance;
}

let restLiftTop = .265;
function setLift(value) {
  if (!ready.value || disposed) return;
  liftMm.value = THREE.MathUtils.clamp(value, 0, 60);
  lift.position.copy(liftRest); lift.position.y += liftMm.value / 1000;
}
function move(distance) {
  if (!ready.value || busy.value || mode.value !== 'cargo') return;
  agv.position.add(new THREE.Vector3(1, 0, 0).applyQuaternion(agv.quaternion).multiplyScalar(distance)); syncMonitor();
}
function turn(angle) { if (ready.value && !busy.value && mode.value === 'cargo') { agv.rotateY(angle); syncMonitor(); } }
function home() { if (ready.value && !busy.value && mode.value === 'cargo') { agv.position.copy(homePosition); agv.quaternion.copy(homeQuaternion); syncMonitor(); } }
function pickup() {
  if (!ready.value || mode.value !== 'cargo' || attachment.value === 'DEMO_VISUAL_ATTACHED') return;
  const cp = cargo.getWorldPosition(new THREE.Vector3()), ap = agv.getWorldPosition(new THREE.Vector3());
  if (Math.hypot(cp.x - ap.x, cp.z - ap.z) > .65) { message.value = '請先靠近展示貨箱（0.65m 內）。'; return; }
  // Explicit visual snap; this is not physical support or an ownership event.
  lift.updateWorldMatrix(true, true); box.setFromObject(lift);
  const local = lift.worldToLocal(new THREE.Vector3(ap.x, box.max.y, ap.z));
  lift.add(cargo); cargo.position.copy(local); cargo.quaternion.identity();
  attachment.value = 'DEMO_VISUAL_ATTACHED'; message.value = '藍色貨箱已視覺附著於 Lift；前進／旋轉會同步跟隨。實體交接仍 BLOCKED。'; syncMonitor();
}
function dropoff() {
  if (!ready.value || mode.value !== 'cargo' || attachment.value !== 'DEMO_VISUAL_ATTACHED') return;
  // attach preserves the current world matrix; no staging snap or rotation reset.
  scene.attach(cargo);
  attachment.value = 'DEMO_VISUAL_DETACHED'; message.value = '貨箱已視覺分離並保留世界姿態；AGV 可離開。非實體卸貨確認。'; syncMonitor();
}
function resetVisual() {
  if (mode.value === 'ext1') { resetExt1(); return; }
  if (ext1Group) ext1Group.visible = false;
  demoTaskState.value = null; demoPendingEvents = [];
  dashboardResetting = true; clearDashboard();
  scene.add(cargo); cargo.position.copy(source); cargo.quaternion.identity();
  attachment.value = 'DEMO_VISUAL_DETACHED';
  scene.attach(rack); rack.position.copy(stationPoint('J29')); rack.quaternion.identity(); rack.visible = mode.value !== 'cargo'; tintDemoCargo('blue');
  carrier.position.set(0, 0, 0); carrier.quaternion.identity();
  agv.position.copy(homePosition); agv.quaternion.copy(homeQuaternion); lift.quaternion.copy(liftRestQuaternion); setLift(0);
  rackActionIndex = 0; rackElapsed = 0; rackDistance = 0; rackLiftHeight = 0; rackPhase = 0; rackEvents = []; hitKeys = new Set(); visualHits.value = []; turnStartQuaternion = null; turnProgress = 0;
  routeDistance.value = 0; currentStation.value = 'H'; nextStation.value = 'A'; rackAttachment.value = 'DEMO_RACK_VISUAL_DETACHED';
  if (mode.value !== 'cargo') { rackCargoAnchor.add(cargo); cargo.position.set(0, 0, 0); cargo.quaternion.identity(); attachment.value = 'DEMO_VISUAL_ON_RACK'; }
  rackHelpers.visible = mode.value === 'rack'; customHelpers.visible = mode.value === 'fixed'; cargoHelpers.visible = mode.value === 'cargo'; syncMonitor(); dashboardResetting = false;
}
function resetDemo() { if (!ready.value) return; playback.value = 'DEMO_IDLE'; resetVisual(); actionName.value = '待命'; message.value = '展示已重設；幾何及實體安全未驗證。'; refreshDashboard(); }
function changeMode() { if (!ready.value) return; resetDemo(); fitView(); }
function play() { if (!ready.value || busy.value) return; resetVisual(); actionIndex = 0; actionElapsed = 0; playback.value = 'DEMO_PLAYING'; actionName.value = mode.value !== 'cargo' ? `Phase 1/${mode.value === 'fixed' ? 10 : 6} — H → A` : actions[0].name; refreshDashboard(); }
function pause() { if (playback.value === 'DEMO_PLAYING') { playback.value = 'DEMO_PAUSED'; syncMonitor(); } }
function resume() { if (playback.value === 'DEMO_PAUSED') { playback.value = 'DEMO_PLAYING'; refreshDashboard(); } }
function stop() { if (busy.value) { playback.value = 'DEMO_STOPPED'; actionName.value = '已停止，保留展示姿態'; syncMonitor(); } }
function updateDemo(dt) {
  if (mode.value === 'ext1') { updateExt1(dt); return; }
  if (mode.value !== 'cargo') { updateRackDemo(dt); return; }
  if (playback.value !== 'DEMO_PLAYING') return;
  const action = actions[actionIndex]; if (!action) { playback.value = 'DEMO_FINISHED'; actionName.value = '展示播放結束（非正式任務結算）'; return; }
  actionName.value = action.name; actionElapsed += dt;
  let done = false;
  if (action.target) {
    const delta = action.target.clone().sub(agv.position); delta.y = 0;
    const distance = delta.length();
    if (distance > 1e-6) {
      const desired = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(-delta.z, delta.x));
      agv.quaternion.rotateTowards(desired, dt * Math.PI);
      if (agv.quaternion.angleTo(desired) < .02) agv.position.addScaledVector(delta.normalize(), Math.min(distance, dt * .5));
    }
    done = distance < .001;
  } else if (action.lift !== undefined) { setLift(liftMm.value + Math.sign(action.lift - liftMm.value) * dt * 40); done = liftMm.value === action.lift; }
  else if (actionElapsed >= .5) { if (action.pickup) pickup(); if (action.dropoff) dropoff(); done = true; }
  if (done) { actionIndex++; actionElapsed = 0; }
}
function resize() {
  if (!renderer || disposed) return;
  const width = viewport.value.clientWidth, height = viewport.value.clientHeight;
  renderer.setSize(width, height, false); camera.aspect = width / Math.max(height, 1); camera.updateProjectionMatrix();
}
function load(url) {
  return new Promise((resolve, reject) => new GLTFLoader().load(url, gltf => {
    if (disposed) { disposeTree(gltf.scene); resolve(null); } else resolve(gltf.scene);
  }, undefined, reject));
}
onMounted(async () => {
  try {
    scene = new THREE.Scene(); scene.background = new THREE.Color('#e6edf4');
    camera = new THREE.PerspectiveCamera(45, 1, .01, 100); camera.position.set(5, 4, 5);
    renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); viewport.value.appendChild(renderer.domElement);
    controls = new OrbitControls(camera, renderer.domElement); controls.target.set(1, .2, -1); controls.enableDamping = true;
    scene.add(new THREE.HemisphereLight(0xffffff, 0x718096, 2.5)); const sun = new THREE.DirectionalLight(0xffffff, 3); sun.position.set(3, 6, 4); scene.add(sun);
    const grid = new THREE.GridHelper(32, 64, 0x64748b, 0xb6c2ce); grid.position.z = -7; scene.add(grid);
    cargoHelpers = new THREE.Group(); scene.add(cargoHelpers);
    for (const [point, color] of [[new THREE.Vector3(), 0x22a06b], [source, 0x2383d1], [destination, 0xed8b23]]) {
      const marker = new THREE.Mesh(new THREE.RingGeometry(.36, .40, 48), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
      marker.rotation.x = -Math.PI / 2; marker.position.copy(point); marker.position.y = .003; cargoHelpers.add(marker);
    }
    observer = new ResizeObserver(resize); observer.observe(viewport.value); resize();
    const animate = time => { if (disposed) return; const dt = previousTime ? Math.min((time - previousTime) / 1000, .05) : 0; previousTime = time;
      if (ready.value && playback.value === 'DEMO_PLAYING') demoElapsed += dt;
      updateDemo(dt); monitorElapsed += dt; if (monitorElapsed >= .1) { syncMonitor(); monitorElapsed = 0; }
      controls.update(); renderer.render(scene, camera); raf = requestAnimationFrame(animate);
    }; raf = requestAnimationFrame(animate);
    agvModel = await load('/models/KMP_400i.glb'); if (!agvModel) return; scene.add(agvModel);
    agv = agvModel.getObjectByName('KMP_400i_ROOT'); lift = agvModel.getObjectByName('KMP_LIFT_PLATFORM');
    if (!agv || !lift) throw new Error('GLB 缺少 AGV Root 或 Lift 節點');
    liftRest = lift.position.clone(); liftRestQuaternion = lift.quaternion.clone(); homePosition = agv.position.clone(); homePosition.x = 0; homePosition.z = 0; homeQuaternion = agv.quaternion.clone();
    lift.updateWorldMatrix(true, false); restLiftTop = new THREE.Box3().setFromObject(lift).max.y; carriedLiftWorldQuaternion = lift.getWorldQuaternion(new THREE.Quaternion());
    const cargoModel = await load('/models/CargoBox.glb'); if (!cargoModel) return;
    // Only this privately loaded demo instance is recolored. GLB bytes stay intact.
    const demoMaterials = new Map();
    cargoModel.traverse(o => { if (!o.isMesh) return;
      const tint = material => { if (!demoMaterials.has(material)) { const copy = material.clone(); copy.color?.setHex(0x2176d2); demoMaterials.set(material, copy); } return demoMaterials.get(material); };
      o.material = Array.isArray(o.material) ? o.material.map(tint) : tint(o.material);
    });
    demoMaterials.forEach((copy, original) => original.dispose());
    box.setFromObject(cargoModel); box.getSize(size); box.getCenter(center);
    cargoModel.position.sub(new THREE.Vector3(center.x, box.min.y, center.z));
    cargo = new THREE.Group(); cargo.name = 'VISUAL_DEMO_CARGO'; cargo.add(cargoModel); scene.add(cargo);
    rack = createDemoRack(); scene.add(rack); carrier = new THREE.Group(); carrier.name = 'VD02_VISUAL_CARRIER'; scene.add(carrier); buildRackHelpers();
    ready.value = true; resetVisual(); refreshDashboard(); fitView(); message.value = '兩個 GLB 已載入，展示可操作。Rack 模式幾何未驗證。';
  } catch (error) { if (!disposed) { ready.value = false; message.value = `展示初始化失敗：${error.message}`; } }
});
// Cleanup diagnostics only; not transport task authority or exit approval.
let cleanupReport = null;
const cleanupResourceIds = new WeakMap(), cleanupAttempted = new WeakSet();
let cleanupResourceSequence = 0;
function resourceId(resource, kind) {
  if (!cleanupResourceIds.has(resource)) {
    cleanupResourceIds.set(resource, `${kind}:${++cleanupResourceSequence}`);
  }
  return cleanupResourceIds.get(resource);
}
// Internal plain data only. No arbitrary thrown value is stored in this record.
function diagnosticRead(code, operation) {
  try { return operation(); }
  catch (diagnosticError) {
    cleanupReport.diagnosticFailureCount++;
    cleanupReport.diagnosticFailures.push(code);
    return 'UNAVAILABLE';
  }
}
function recordCleanupError(step, id, error) {
  // Monotonic failure latch before reading any properties of the thrown value.
  cleanupReport.status = 'FAILED';
  cleanupReport.failureCount++;
  const item = { code: 'CLEANUP_STEP_FAILED', step, resourceId: id,
    releaseStatus: 'UNCONFIRMED', name: 'UNAVAILABLE', message: 'UNAVAILABLE', text: 'UNAVAILABLE' };
  cleanupReport.errors.push(item);
  item.name = diagnosticRead('ERROR_NAME_EXTRACTION_FAILED', () => String(error?.name || 'Error'));
  item.message = diagnosticRead('ERROR_MESSAGE_EXTRACTION_FAILED', () => String(error?.message ?? 'NO_MESSAGE'));
  item.text = diagnosticRead('ERROR_STRING_EXTRACTION_FAILED', () => String(error));
  try {
    // Pass a detached copy, never the internal report or a thrown object's reference.
    console.error('[VISUAL_DEMO_CLEANUP_FAILED]', { ...item });
  } catch (loggerError) {
    cleanupReport.externalLogFailureCount++;
    cleanupReport.externalLogFailures.push('EXTERNAL_LOG_OUTPUT_FAILED');
  }
}
function cleanupStep(step, id, operation) {
  try {
    const value = operation();
    if (value && typeof value.then === 'function') {
      // This synchronous patch does not claim asynchronous cleanup completion.
      Promise.resolve(value).catch(error => recordCleanupError(step, id, error));
      throw new Error('ASYNC_CLEANUP_NOT_SUPPORTED_IN_SYNC_PATCH');
    }
    cleanupReport.steps.push({ step, resourceId: id, status: 'RETURNED_NORMALLY' });
  } catch (error) { recordCleanupError(step, id, error); }
}
function disposeResource(resource, kind) {
  if (!resource || cleanupAttempted.has(resource)) return;
  const id = resourceId(resource, kind);
  cleanupAttempted.add(resource); // no implicit retry after failure
  cleanupStep(`${kind}.dispose`, id, () => resource.dispose());
}
function cleanupVisualDemo() {
  if (cleanupReport) return cleanupReport; // includes reentrant IN_PROGRESS / failed result
  cleanupReport = { status: 'CLEANING', scope: 'SYNCHRONOUS_PRIVATE_HANDLES_ONLY',
    fullExitStatus: 'NOT_VERIFIED', failureCount: 0, diagnosticFailureCount: 0,
    externalLogFailureCount: 0, diagnosticFailures: [], externalLogFailures: [], steps: [], errors: [] };
  disposed = true; // before any fallible action; animate already guards this flag
  try {
    cleanupStep('ready.block', 'demo', () => { ready.value = false; });
    cleanupStep('playback.clear', 'demo', () => { playback.value = 'DEMO_IDLE'; });
    cleanupStep('pickup.clear', 'demo', () => { pickupDistance.value = null; });
    cleanupStep('raf.cancel', `raf:${raf}`, () => cancelAnimationFrame(raf));
    cleanupStep('observer.disconnect', 'observer', () => observer?.disconnect());
    disposeResource(controls, 'controls');
    if (scene) {
      // A failure in traversal is recorded; already collected resources are still attempted.
      const geometries = new Set(), materials = new Set(), textures = new Set();
      cleanupStep('scene.inventory', 'scene', () => scene.traverse(object => {
        if (object.geometry) geometries.add(object.geometry);
        for (const material of (Array.isArray(object.material) ? object.material :
          object.material ? [object.material] : [])) {
          materials.add(material);
          for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
        }
      }));
      textures.forEach(value => disposeResource(value, 'texture'));
      materials.forEach(value => disposeResource(value, 'material'));
      geometries.forEach(value => disposeResource(value, 'geometry'));
      cleanupStep('scene.clear', 'scene', () => scene.clear());
    }
    disposeResource(renderer, 'renderer');
  } finally {
    // Do not dereference a potentially throwing domElement until inside cleanupStep.
    cleanupStep('canvas.remove', 'renderer.canvas', () => renderer?.domElement?.remove());
    cleanupStep('references.clear', 'demo', () => {
      scene = camera = renderer = controls = observer = null; raf = 0;
      agv = lift = cargo = agvModel = liftRest = homePosition = homeQuaternion = rack = carrier = rackCargoAnchor = rackHelpers = customHelpers = cargoHelpers = null;
    });
    cleanupStep('rackEvents.clear', 'demo', () => { rackEvents = []; });
    cleanupStep('visualHits.clear', 'demo', () => { visualHits.value = []; });
    cleanupStep('hitKeys.clear', 'demo', () => hitKeys.clear());
    cleanupStep('task.clear', 'demo', () => { demoTaskState.value = null; });
    cleanupStep('taskEvents.clear', 'demo', () => { demoPendingEvents = []; });
    cleanupStep('ext1.refs.clear', 'demo', () => {
      ext1Records = []; ext1Group = ext1Carrier = ext1Helpers = ext1RouteLine = ext1Runtime = null;
    });
    cleanupStep('ext1.snapshot.clear', 'demo', () => { ext1Snapshot.value = null; });
    cleanupStep('ext1.plan.clear', 'demo', () => { ext1Plan.value = []; });
    cleanupStep('dashboard.clear', 'demo', () => clearDashboard());
    if (cleanupReport.failureCount > 0) cleanupReport.status = 'FAILED';
    else if (cleanupReport.status === 'CLEANING') cleanupReport.status = 'LOCAL_STEPS_RETURNED';
  }
  return cleanupReport;
}
onBeforeUnmount(() => { cleanupVisualDemo(); });
</script>

<style scoped>
.visual-demo { padding: 20px; background: #eef2f7; color: #172b4d; min-height: 85vh; font-family: system-ui, sans-serif; }
h1 { font-size: 24px; margin: 0 0 8px; } .title-sub { color: #466283; font-size: 18px; } header strong { color: #a63b16; font-size: 12px; } p { font-size: 13px; }
.demo-layout { display: grid; grid-template-columns: minmax(0, 1fr) 390px; gap: 16px; align-items: start; }
.demo-viewport { min-height: 560px; height: 72vh; overflow: hidden; border-radius: 12px; background: #e6edf4; border: 1px solid #d8e0ec; }
aside { background: white; padding: 16px; border-radius: 12px; max-height: 72vh; overflow-y: auto; box-sizing: border-box; border: 1px solid #d8e0ec; }
select { max-width: 100%; padding: 5px; border: 1px solid #bbc9db; border-radius: 5px; }
.control-dock { position: sticky; top: -16px; z-index: 2; background: #fff; box-shadow: 0 4px 8px #172b4d0a; }
.panel-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 4px 0 10px; }
.panel-heading h2 { font-size: 16px; margin: 0; } .panel-heading > span { font-size: 12px; color: #5c708c; }
.state-pill { border-radius: 20px; padding: 5px 12px; background: #e7edf5; font-weight: 700; }
.state-pill.demo_playing { background: #dcecff; color: #165db4; } .state-pill.demo_paused { background: #fff0c4; color: #805900; }
.state-pill.demo_finished { background: #d9f3e6; color: #126241; } .state-pill.demo_stopped { background: #ffe0df; color: #a12d26; }
.monitor-note { font-size: 11px; color: #63758c; margin: 4px 0 10px; overflow-wrap: anywhere; }
.metric-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.metric, .payload-card, .phase-card { padding: 10px; border: 1px solid #e1e7ef; border-radius: 7px; background: #f8fafc; }
.metric span, .payload-card span, .phase-card span { display: block; color: #62758e; font-size: 11px; margin-bottom: 4px; }
.metric b { font-size: 14px; font-variant-numeric: tabular-nums; } .metric small, .payload-card small { display: block; color: #62758e; font-size: 10px; margin-top: 4px; }
.payload-card, .phase-card { margin-top: 8px; } .payload-card b, .phase-card b { display: block; font-size: 12px; overflow-wrap: anywhere; } .payload-card span:not(:first-child) { margin-top: 8px; }
.route-progress { margin: 12px 0; } .route-progress > div { display: flex; justify-content: space-between; font-size: 12px; }
progress { display: block; width: 100%; height: 8px; margin-top: 6px; accent-color: #2878c9; } .route-progress small { color: #62758e; font-size: 11px; }
.raw-details { border-top: 1px solid #e1e7ef; padding-top: 10px; font-size: 12px; } summary { cursor: pointer; color: #466283; }
.monitor-bottom { margin-top: 16px; display: grid; grid-template-columns: 1.2fr 1fr; gap: 16px; }
.timeline-panel, .events-panel { padding: 16px; border: 1px solid #d8e0ec; border-radius: 12px; background: white; min-width: 0; }
.task-timeline { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 8px; }
.task-timeline li { display: flex; align-items: flex-start; gap: 8px; border-left: 3px solid #cbd5e1; background: #f8fafc; padding: 9px; border-radius: 5px; }
.task-timeline b { display: block; font-size: 11px; } .task-timeline small { display: block; font-size: 10px; color: #62758e; margin-top: 4px; }
.phase-number { font-size: 11px; font-weight: bold; color: #667b96; } .task-timeline .running { border-color: #2878c9; background: #e8f2ff; } .task-timeline .completed { border-color: #2a9770; }
.task-timeline .paused { border-color: #e2a629; background: #fff8df; } .task-timeline .stopped { border-color: #cf554a; background: #fff0ef; }
.demo-events { list-style: none; padding: 0; margin: 0; max-height: 340px; overflow-y: auto; }
.demo-events li { display: flex; gap: 12px; border-bottom: 1px solid #edf1f6; padding: 9px 0; } .demo-events time { flex: 0 0 52px; color: #6a7e97; font-size: 11px; font-variant-numeric: tabular-nums; }
.demo-events b { font-size: 12px; } .demo-events small { display: block; color: #6a7e97; font-size: 10px; margin-top: 4px; } .empty-events { color: #6a7e97; }
fieldset { padding: 8px; margin: 12px 0; border: 1px solid #c7d2df; border-radius: 8px; }
button { background: #e9eff8; border-radius: 6px; padding: 8px 10px; margin: 3px; cursor: pointer; } button:disabled, fieldset:disabled button { opacity: .45; cursor: default; }
.payload-card table { width: 100%; border-collapse: collapse; font-size: 11px; } .payload-card td, .payload-card th { padding: 6px 3px; border-bottom: 1px solid #d8e0ec; text-align: left; overflow-wrap: anywhere; }
input:not([type="checkbox"]) { max-width: 180px; padding: 5px; border: 1px solid #bbc9db; }
dt { font-weight: bold; margin-top: 8px; } dd { margin: 0; font-size: 13px; overflow-wrap: anywhere; }
@media (max-width: 1000px) { .demo-layout { grid-template-columns: 1fr; } .demo-viewport { height: 50vh; min-height: 320px; } aside { max-height: none; } .monitor-bottom { grid-template-columns: 1fr; } .control-dock { position: static; } }
@media (max-width: 480px) { .visual-demo { padding: 10px; } h1 { font-size: 20px; } .title-sub { display: block; font-size: 15px; } .task-timeline { grid-template-columns: 1fr; } }
/* VD-05-B: presentation only; no animation/route changes. */
.state-task-panel, .model-event-panel { margin-top: 14px; padding: 12px; border: 1px solid #d8e0ec; border-radius: 8px; background: white; }
.state-task-panel > summary { font-weight: 700; } .task-card { margin: 10px 0; padding: 10px; background: #f8fafc; border-left: 3px solid #2878c9; border-radius: 5px; overflow-wrap: anywhere; }
.task-card h3 { font-size: 13px; margin: 0; } .task-card p { font-size: 11px; margin: 7px 0; } .task-card small, .run-identity { overflow-wrap: anywhere; } .task-status { font-size: 11px; color: #2878c9; } .task-status.completed { color: #24815c; } .task-status.paused { color: #946700; } .task-status.stopped, .task-status.failed { color: #b74238; }
.state-table-scroll { overflow-x: auto; margin-top: 10px; } .state-table-scroll table { border-collapse: collapse; width: 100%; font-size: 10px; } .state-table-scroll td, .state-table-scroll th { padding: 6px 3px; border-bottom: 1px solid #e1e7ef; text-align: left; overflow-wrap: anywhere; }
.model-event-list { list-style: none; padding: 0; max-height: 360px; overflow-y: auto; } .model-event-list li { display: flex; gap: 12px; padding: 9px 0; border-bottom: 1px solid #edf1f6; font-size: 12px; } .model-event-list small { display: block; color: #62758e; overflow-wrap: anywhere; } .model-event-list time { min-width: 65px; font-variant-numeric: tabular-nums; } .model-event-list div { min-width: 0; } .model-event-list pre { overflow-x: auto; max-width: 100%; } .task-model-summary { margin-top: 8px; }
</style>
