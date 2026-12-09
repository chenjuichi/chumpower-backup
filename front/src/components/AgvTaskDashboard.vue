<template>
 <AgvWorkspaceLayout>
  <p data-testid="data-source">{{ sourceMode }} · {{ connection }} · {{ dataStatus }} · {{ source }}</p>
  <template v-if="demoTaskDashboard.available">        <section aria-label="Digital Twin Dashboard" class="twin-dashboard" data-testid="digital-twin-dashboard">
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
    <section v-if="mode === 'ext1'" class="model-event-panel" aria-label="任務事件時間軸" data-testid="task-event-panel">
      <div class="panel-heading"><h2>任務事件時間軸</h2><span>{{ demoTaskDashboard.events.length }} 筆 · 當次 Run</span></div>
      <p class="monitor-note">只讀 VD-05-A 真實事件；模擬時間，不是實機或 MES History。重播／重設建立新 Run。</p>
      <p v-if="!demoTaskDashboard.available">尚未建立。</p>
      <ol v-else class="model-event-list" data-testid="task-events"><li v-for="event in demoTaskDashboard.events" :key="event.eventId" :data-event-type="event.type" :data-event-sequence="event.sequenceNo"><time>{{ (event.timeMs / 1000).toFixed(2) }}s</time><div><b>#{{ event.sequenceNo }} {{ event.type }}</b><small>{{ event.taskId || 'Run' }}</small><details><summary>事件資料</summary><code>{{ event.eventId }}</code><pre>{{ JSON.stringify(event.payload, null, 2) }}</pre></details></div></li></ol>
    </section>
</template>
  <section v-else data-testid="no-data"><h2>Task Summary</h2><p>無真實資料</p>
  <h2>AGV Status</h2><p>Position: 未知 · Heading: 未知 · Lift: 未知</p>
  <h2>Rack/CargoBox Status</h2><p>無真實資料</p><h2>Slot Occupancy</h2><p>無真實資料</p>
  <h2>Event Timeline</h2><p>無真實事件</p></section>
 </AgvWorkspaceLayout>
</template>
<script setup>
import AgvWorkspaceLayout from './AgvWorkspaceLayout.vue';
const props=defineProps({demoTaskDashboard:{type:Object,required:true},sourceMode:{type:String,default:'SIMULATION'},connection:{type:String,default:'LOCAL_ONLY'},dataStatus:{type:String,default:'SIMULATED'},source:{type:String,default:'VD-05-A'}});
const mode='ext1';
const playback={toLowerCase:()=>props.demoTaskDashboard.status?.toLowerCase()||'idle'};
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
