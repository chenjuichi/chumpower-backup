<template><main class="blend-workspace">
 <header class="workspace-header">
  <div class="workspace-heading">
    <div>
      <p class="workspace-eyebrow">數位孿生 · 模擬工作區</p>
      <h1>AGV 3D 工作區</h1>
    </div>
    <div class="current-mode">
      <span>目前模式</span>
      <strong data-testid="current-mode">{{ presentation.currentLabel }}</strong>
    </div>
    <!-- 顯示／隱藏導覽列 -->
    <button
      v-if="blendNavigation"
      type="button"
      class="blend-header-nav-button"
      :aria-pressed="blendNavigation.visible.value"
      @click="blendNavigation.toggle()"
    >
      {{
        blendNavigation.visible.value
          ? '隱藏導覽列'
          : '顯示導覽列'
      }}
    </button>
  </div>
  <nav class="mode-grid" aria-label="工作模式切換">
   <button v-for="item in modes" :key="item" type="button" class="mode-card" :class="{ 'is-selected':mode===item }" :data-mode="item" :aria-pressed="mode===item" :disabled="switching || leaveFailed" @click="selectMode(item)">
    <span class="mode-number" aria-hidden="true">{{ modeText[item].icon }}</span><span class="mode-copy"><strong>{{ modeText[item].label }}</strong><small>{{ modeText[item].description }}</small></span><span class="mode-selected" aria-hidden="true">{{ mode===item ? '使用中' : '選擇' }}</span>
   </button>
  </nav>
  <section class="switch-notice" :class="'tone-'+presentation.tone" aria-labelledby="mode-status-title">
   <div class="notice-content" role="status" aria-live="polite" aria-atomic="true"><h2 id="mode-status-title" data-testid="legacy-switch-status">{{ presentation.title }}</h2><p>{{ presentation.detail }}</p></div>
   <button v-if="mode==='LEGACY'" type="button" class="refresh-status" :disabled="switching || leaveFailed" @click="refreshLegacySnapshot">重新檢查 Legacy 狀態</button>
   <div v-if="mode==='LEGACY' || switching || leaveFailed" class="legacy-summary" data-testid="legacy-lifecycle">
    <p v-if="mode==='LEGACY' && !switching && !leaveFailed" class="lift-summary">Lift 實際高度 <strong>{{ Number.isFinite(legacySnapshot?.liftHeightMm) ? legacySnapshot.liftHeightMm.toFixed(1)+' mm' : '尚未確認' }}</strong></p>
    <ul v-if="presentation.reasonTexts.length" class="blocked-reasons"><li v-for="reason in presentation.reasonTexts" :key="reason">{{ reason }}</li></ul>
   </div>
  </section>
  <div class="safety-notice"><span class="safety-title">展示安全限制</span><p>正式 100 mm 淨空要求尚未通過。P01–P22、BLOCKER-1／2／3 保留；C7 倒車方案未採用。</p><div class="safety-tags"><span>VISUAL_DEMO_ONLY</span><span>CUSTOM_FIXED_DEMO_ROUTE</span><span>PHYSICAL_NOT_VERIFIED</span></div></div>
  <details class="technical-info" data-testid="mode-technical"><summary>技術資訊 <span>狀態代碼與切換診斷</span></summary><dl><dt>目前模式</dt><dd>{{ mode || 'NONE' }}</dd><dt>容器狀態</dt><dd>{{ switchStatus }}</dd><dt>最後一筆 Legacy 快照</dt><dd>{{ legacySnapshot?.status || 'UNKNOWN' }}</dd><dt>背景工作</dt><dd>{{ legacySnapshot?.hasPendingAsyncWork ?? 'UNKNOWN' }}</dd><dt>可申請離場（快照）</dt><dd>{{ legacySnapshot?.canRequestLeave ?? 'UNKNOWN' }}</dd><dt>正在切換／切換失敗</dt><dd>{{ switching }} / {{ leaveFailed }}</dd><dt>阻擋代碼</dt><dd><ul v-if="blockedReasons.length"><li v-for="reason in blockedReasons" :key="reason">{{ reason }}</li></ul><span v-else>NONE</span></dd></dl><p v-if="mode==='SIMULATION'">Source: VD-05-A · LOCAL_ONLY · SIMULATED</p><p>快照僅供診斷；是否切換仍由原 Bridge 與離場握手決定。</p></details>
 </header>
 <details v-if="mode==='LEGACY'" class="support-evidence" data-testid="support-evidence">
  <summary>承托研究證據（唯讀）<span>歷史離線資料 · 未核准</span></summary>
  <div class="support-evidence-body">
   <p class="support-evidence-warning">僅供人工檢視；不是目前 AGV Pose，不會控制 AGV 或 Lift。投影重疊不是實際接觸、合格承托、額定載荷能力、安全頂升、Rack 已離地或正式 Station A 停靠成功。</p>
   <div class="support-evidence-grid">
    <section><h2>研究姿態</h2><p><code>{{ supportEvidence.candidateId }}</code></p><p>X {{ supportEvidence.x }} m ／ Z {{ supportEvidence.z }} m ／ Yaw {{ supportEvidence.yaw }}°</p><p>Vue Three.js World，Y-up；固定姿態、Lift 初始 0 mm。</p><small>G3-A1 · local-support-evidence.json /fixedPose · OFFLINE_STATIC_RESEARCH_ONLY</small></section>
    <section><h2>投影重疊</h2><dl><dt>S0</dt><dd>{{ supportEvidence.overlap }} m²</dd><dt>S2</dt><dd>{{ supportEvidence.overlap }} m²</dd><dt>S1 / S3</dt><dd>無對應投影重疊</dd></dl><p>每個支撐約 245 cm²；僅限 Lift Top / Rack Support Bottom 的 XZ 投影。</p><p><code>PROJECTED_GEOMETRIC_OVERLAP_ONLY</code></p><small>G3-A1 · PROJECTED-OVERLAP-RESULTS.md；local-support-evidence.json /pairs</small></section>
    <section><h2>初始間隙與法向</h2><p>{{ supportEvidence.gap }} mm；未接觸，未驗證 Lift 動作。</p><p>Lift Top Normal：+Y ／ Rack Support Bottom Normal：−Y</p><p>不是所需頂升行程或承載核准。</p><small>G3-A1 · SUPPORT-NORMAL-AND-GAP.md · OPPOSED_CANDIDATE_ONLY</small></section>
    <section><h2>承托設計需求</h2><p>{{ supportEvidence.requirements }} 項；P0 {{ supportEvidence.p0 }} ／ P1 {{ supportEvidence.p1 }} ／ P2 {{ supportEvidence.p2 }}</p><p>S0 / S2 仍為未核准候選；S1 / S3 是否必須參與承托尚未確認。</p><p>P0/P1/P2 僅為蒐證順序。</p><small>G3-A2 · SUPPORT-DESIGN-REQUIREMENTS.md；support-requirements.json · NOT_APPROVED</small></section>
    <section><h2>OEM / Rack 證據</h2><p>{{ supportEvidence.documents }} 份真實設計文件。</p><p>SDR-01～12：MISSING / NOT_APPROVED</p><p>這是 P0-E1 交付時的收件快照，不是即時文件登錄。</p><small>P0-E1 · reports/intake-summary.json；reports/SDR-EVIDENCE-MAPPING.md</small></section>
    <section><h2>安全 Gate</h2><p><code>DESIGN_CONTACT_UNVERIFIED</code><br><code>PHYSICAL_NOT_VERIFIED</code><br><code>VISUAL_DEMO_ONLY</code></p><p>100 mm 正式要求未通過；8 組歷史近接不足、112 組未驗證項保留。</p><p>G3-A3 BLOCKED ／ C2～C5 BLOCKED</p><small>G3-A2 · READINESS-REVIEW.md；P0-E1 · READINESS-REVIEW.md</small></section>
   </div>
   <details class="support-geometry" data-testid="support-geometry" @toggle="supportGeometryOpen = $event.target.open">
    <summary>研究幾何圖（唯讀）<span>離線研究；未核准承托</span></summary>
    <div v-if="supportGeometryOpen" class="support-geometry-body">
     <label for="support-geometry-choice">選擇研究圖</label>
     <select id="support-geometry-choice" v-model="supportGeometryView"><option value="projection">俯視投影圖</option><option value="gap">間隙比較圖</option></select>
     <p>歷史固定姿態 SEARCH_0.5_-1_0，不是目前 AGV Pose。投影重疊不代表實際接觸或正式承托。</p>
     <figure><img :src="supportGeometryView==='projection' ? supportProjectionUrl : supportGapUrl" :alt="supportGeometryView==='projection' ? '歷史 Lift 與 Rack 底面 XZ 投影；S0/S2 有投影重疊，非實際接觸或承托核准' : '歷史初始間隙 25.000007 mm 的高度比較；水平為示意，非實際剖面或安全頂升核准'" loading="lazy" decoding="async"><figcaption>{{ supportGeometryView==='projection' ? 'G3-A1 → V2-2B-P1：保存的實際三角形投影輪廓，PROJECTED_GEOMETRIC_OVERLAP_ONLY。' : 'G3-A1 → V2-2B-P1：僅 Y 向高度比較，水平配置為示意；未驗證 Lift 動作。' }}</figcaption></figure>
     <p class="support-geometry-limit">VISUAL_DEMO_ONLY ／ PHYSICAL_NOT_VERIFIED ／ DESIGN_CONTACT_UNVERIFIED。100 mm 正式要求未通過；112 組未驗證項保留。G3-A3 BLOCKED ／ C2～C5 BLOCKED。</p>
    </div>
   </details>
   <details class="support-evidence-sources"><summary>來源版本與 SHA256</summary><p>歷史資料快照；不代表來源後續自動更新。</p><dl><dt>G3-A1 · local-support-evidence.json</dt><dd>{{ supportEvidence.a1Hash }}</dd><dt>G3-A2 · support-requirements.json</dt><dd>{{ supportEvidence.a2Hash }}</dd><dt>P0-E1 · reports/intake-summary.json</dt><dd>{{ supportEvidence.intakeHash }}</dd></dl></details>
  </div>
 </details>
 <AgvViewer v-if="mode==='LEGACY'" ref="legacy" :lifecycle-owner="legacyOwner" :lifecycle-cleanup-ack="onLegacyUnmounted" @lifecycle-snapshot="onLegacySnapshot" />
 <AgvCargoVisualDemo v-else-if="mode==='SIMULATION'" ref="simulation" />
 <MesAgvMonitor v-else-if="mode==='MES_MONITOR'" />
</main></template>
<script setup>
import supportProjectionUrl from '../assets/agv-research/support-projection-top.svg';
import supportGapUrl from '../assets/agv-research/support-gap-section.svg';
import { ref, shallowRef, nextTick, onBeforeUnmount, computed, inject } from 'vue';
import { onBeforeRouteLeave, onBeforeRouteUpdate } from 'vue-router';
import AgvViewer from './AgvViewer.vue';
import AgvCargoVisualDemo from './AgvCargoVisualDemo.vue';
import MesAgvMonitor from './MesAgvMonitor.vue';
import workspacePresentation from './workspace-presentation.cjs';
const modes=['LEGACY','SIMULATION','MES_MONITOR'],mode=ref(null),simulation=ref(null),legacy=ref(null);
const legacyOwner=ref(0),legacySnapshot=shallowRef(null),blockedReasons=ref([]),switchStatus=ref('SELECT_MODE');
const switching=ref(false),leaveFailed=ref(false);
const blendNavigation = inject('blendNavigation', null)
let generation=0,disposed=false,pendingAck=null;

function refreshLegacySnapshot() {
  try {
    const snapshot=legacy.value?.getLifecycleSnapshot();
    if (!snapshot || snapshot.owner!==legacyOwner.value) throw Error('UNKNOWN_LEGACY_BRIDGE');
    legacySnapshot.value=snapshot;blockedReasons.value=[...snapshot.blockedReasons];
    switchStatus.value=snapshot.canRequestLeave?'LEGACY_IDLE_LEAVE_ALLOWED'
      :['UNKNOWN','LOADING','ERROR'].includes(snapshot.status)?'LEGACY_UNKNOWN_SWITCH_BLOCKED':'LEGACY_BUSY_SWITCH_BLOCKED';
    return snapshot;
  } catch {
    legacySnapshot.value=null;blockedReasons.value=['UNKNOWN_LEGACY_BRIDGE'];switchStatus.value='LEGACY_UNKNOWN_SWITCH_BLOCKED';return null;
  }
}
function onLegacySnapshot(snapshot) {
  if (disposed||mode.value!=='LEGACY'||switching.value||snapshot.owner!==legacyOwner.value) return;
  legacySnapshot.value=snapshot;blockedReasons.value=[...snapshot.blockedReasons];
  switchStatus.value=snapshot.canRequestLeave?'LEGACY_IDLE_LEAVE_ALLOWED'
    :['UNKNOWN','LOADING','ERROR'].includes(snapshot.status)?'LEGACY_UNKNOWN_SWITCH_BLOCKED':'LEGACY_BUSY_SWITCH_BLOCKED';
}
function onLegacyUnmounted(ack) {
  const pending=pendingAck;
  if (disposed||!pending||pending.generation!==generation||ack.owner!==pending.owner||ack.token!==pending.token) return;
  pendingAck=null;
  const required=['rafCancelled','observerDisconnected','controlsDisposed','rendererDisposed','sceneCleared','canvasDetached','callbacksInvalidated'];
  pending.resolve(ack.status==='UNMOUNTED'&&required.every(key=>ack.resources?.[key]===true));
}
async function releaseLegacy() {
  const bridge=legacy.value,snapshot=refreshLegacySnapshot();
  if (!snapshot?.canRequestLeave||!bridge?.requestLeave||!bridge?.validateLeave) return false;
  const result=bridge.requestLeave();
  if (!result.approved) { refreshLegacySnapshot();return false; }
  if (!bridge.validateLeave(result.token)) {
    const cancelled=bridge.cancelLeave?.(result.token);
    if (!cancelled) leaveFailed.value=true;
    blockedReasons.value=['LEAVE_REVALIDATION_FAILED'];switchStatus.value='LEGACY_LEAVE_FAILED';return false;
  }
  const owner=legacyOwner.value,transaction=++generation;
  const acknowledgement=new Promise(resolve=>{pendingAck={resolve,token:result.token,owner,generation:transaction};});
  switchStatus.value='LEGACY_CLEANUP_PENDING';
  mode.value=null;
  await nextTick();
  const complete=await acknowledgement;
  if (!complete||disposed||transaction!==generation) {
    leaveFailed.value=true;switchStatus.value='LEGACY_LEAVE_FAILED';blockedReasons.value=['CLEANUP_NOT_CONFIRMED'];return false;
  }
  legacySnapshot.value=null;blockedReasons.value=[];return true;
}
async function selectMode(next) {
  if (disposed||switching.value||leaveFailed.value||!modes.includes(next)||next===mode.value)return false;
  switching.value=true;
  try {
    if (mode.value==='LEGACY'&&!await releaseLegacy())return false;
    if (mode.value==='SIMULATION')simulation.value?.stopForModeExit();
    if (disposed)return false;
    legacySnapshot.value=null;blockedReasons.value=[];
    if(next==='LEGACY')legacyOwner.value=++generation;
    mode.value=next;switchStatus.value=next==='LEGACY'?'LEGACY_UNKNOWN_SWITCH_BLOCKED':next;
    return true;
  } catch (error) {
    leaveFailed.value=true;switchStatus.value='LEGACY_LEAVE_FAILED';blockedReasons.value=[error?.message||'LEAVE_EXCEPTION'];return false;
  } finally { switching.value=false; }
}
onBeforeRouteLeave(async()=>{
  if(disposed||switching.value||leaveFailed.value)return false;
  if(mode.value!=='LEGACY')return true;
  switching.value=true;
  try{return await releaseLegacy();}catch{leaveFailed.value=true;switchStatus.value='LEGACY_LEAVE_FAILED';return false;}
  finally{switching.value=false;}
});
// Query updates do not necessarily unmount this component; never consume a leave token for them.
onBeforeRouteUpdate(()=>mode.value!=='LEGACY'&&!switching.value&&!leaveFailed.value);
onBeforeUnmount(()=>{disposed=true;generation++;if(pendingAck){pendingAck.resolve(false);pendingAck=null;}});

// Presentation only: read current fields; never issue a control or leave request.
const modeText = workspacePresentation.modes;
const presentation = computed(() => workspacePresentation.buildPresentation({mode:mode.value,switchStatus:switchStatus.value,snapshot:legacySnapshot.value,blockedReasons:blockedReasons.value,switching:switching.value,leaveFailed:leaveFailed.value}));

// Historical presentation snapshot only; never connected to live control state.
const supportEvidence = Object.freeze({
  "candidateId": "SEARCH_0.5_-1_0",
  "x": "0.5",
  "z": "-1.0",
  "yaw": "0",
  "overlap": "0.024500000477",
  "gap": "25.000007",
  "requirements": 24,
  "p0": 12,
  "p1": 6,
  "p2": 6,
  "documents": 0,
  "a1Hash": "1A0541AA09CDDF734E6FF8090A22A1DEDD4585BF78EFA735A7CCB6158FF70149",
  "a2Hash": "779C57C7326BCABEE7DA317511A57624BC4CF5F622E1550AF7AC750753664BFA",
  "intakeHash": "96A05D8B970F8A040B0DBE838F9B0392E634582EFBED48F0D6B37323F443B053"
});

// Presentation only: native details and image choice; never used by any control.
const supportGeometryOpen = ref(false), supportGeometryView = ref('projection');
</script>
<style scoped>
.blend-header-nav-button {
  flex-shrink: 0;
  padding: 10px 16px;
  border: 1px solid #9fb3c8;
  border-radius: 10px;
  background: #ffffff;
  color: #18344c;
  font-size: 15px;
  cursor: pointer;
}

.blend-header-nav-button:hover {
  background: #eef5fb;
}
.workspace-header{padding:14px clamp(14px,2vw,28px) 10px;background:linear-gradient(120deg,#eef4fa,#f8fafc);border-bottom:1px solid #d8e2ed;color:#183044;font-family:inherit}
.workspace-heading{display:flex;align-items:center;justify-content:space-between;gap:14px;margin-bottom:10px}.workspace-eyebrow{margin:0 0 3px;color:#536e82;font-size:12px;line-height:1.3;letter-spacing:.12em}.workspace-heading h1{font-size:clamp(22px,2vw,26px);font-weight:750;letter-spacing:-.025em;line-height:1.25;margin:0}.current-mode{display:flex;flex-direction:column;gap:2px;padding-left:12px;border-left:3px solid #2876a9}.current-mode span{font-size:12px;color:#587184}.current-mode strong{font-size:15px}
.mode-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:8px}.mode-card{display:flex;align-items:center;gap:10px;padding:9px 12px;text-align:left;background:#fff;border:1px solid #cbd9e5;border-radius:12px;color:#203d52;cursor:pointer;min-width:0;font:inherit;box-shadow:0 2px 5px #18304405;transition:border-color .15s,background .15s}.mode-card:hover:not(:disabled){border-color:#337ba8;background:#f7fbff}.mode-card.is-selected{border:2px solid #216c9d;padding:8px 11px;background:#edf6fc;box-shadow:0 0 0 2px #216c9d10}.mode-number{display:grid;place-items:center;flex:0 0 30px;height:30px;border-radius:9px;background:#edf2f6;color:#486478;font-size:12px;font-weight:700}.is-selected .mode-number{background:#216c9d;color:white}.mode-copy{display:flex;flex-direction:column;gap:2px;min-width:0}.mode-copy strong{font-size:15px;line-height:1.3}.mode-copy small{font-size:12px;line-height:1.4;color:#587184}.mode-selected{margin-left:auto;flex-shrink:0;font-size:11px;color:#536e82}.is-selected .mode-selected{color:#175780;font-weight:700}.mode-card:disabled,.refresh-status:disabled{opacity:.55;cursor:not-allowed}.mode-card:focus-visible,.refresh-status:focus-visible,.technical-info summary:focus-visible{outline:3px solid #2375ab;outline-offset:3px}
.switch-notice{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;padding:9px 12px;border:1px solid #d7e1eb;border-left:4px solid #7e94a5;border-radius:10px;background:#fff;margin-bottom:8px}.notice-content{flex:1;min-width:200px}.notice-content h2{font-size:15px;line-height:1.35;margin:0 0 2px;font-weight:700}.notice-content p{font-size:13px;line-height:1.45;color:#4c6375;margin:0}.tone-ready{border-left-color:#2d7a5a;background:#f3faf6}.tone-warning{border-left-color:#b37513;background:#fffbf2}.tone-danger{border-left-color:#b14746;background:#fff6f5}.tone-busy,.tone-info{border-left-color:#2877a9;background:#f3f8fd}.refresh-status{font:inherit;font-size:12px;font-weight:650;background:#fff;border:1px solid #adc4d5;border-radius:7px;color:#245a7f;padding:7px 11px;cursor:pointer}.legacy-summary{flex:0 0 100%;border-top:1px solid #18304412;padding-top:6px;font-size:13px;color:#40596c}.lift-summary{margin:0}.lift-summary strong{margin-left:12px;font-variant-numeric:tabular-nums}.blocked-reasons{padding-left:19px;margin:2px 0;line-height:1.55}
.safety-notice{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;font-size:12px;line-height:1.5;color:#506779}.safety-title{font-weight:700;color:#7d5b2d}.safety-notice p{margin:0}.safety-tags{grid-column:2;display:flex;flex-wrap:wrap;gap:6px}.safety-tags span{font-size:10px;border:1px solid #d4dfe8;border-radius:4px;padding:1px 6px;letter-spacing:.02em;color:#536e82;background:#ffffff80}.technical-info{margin-top:8px;border-top:1px solid #dbe4ec;padding-top:6px;font-size:12px}.technical-info summary{cursor:pointer;width:fit-content;color:#4e6578;font-weight:600;padding:2px 0}.technical-info summary span{font-size:11px;font-weight:400;color:#6c8090;margin-left:8px}.technical-info dl{display:grid;grid-template-columns:minmax(130px,auto) 1fr;gap:6px 20px;background:#fff;border:1px solid #d8e2eb;border-radius:8px;padding:14px;margin:10px 0;color:#40596c}.technical-info dt{font-weight:600}.technical-info dd{margin:0;overflow-wrap:anywhere;font-family:ui-monospace,monospace}.technical-info dd ul{margin:0;padding-left:16px}.technical-info p{color:#61778a;margin:6px 0}
@media(max-width:850px){.mode-card{gap:8px;padding:10px 12px}.mode-card.is-selected{padding:9px 11px}.mode-number{display:none}.mode-selected{display:none}.mode-copy strong{font-size:14px}}
@media(max-width:600px){.workspace-header{padding:12px 14px 10px}.workspace-heading{align-items:flex-start;gap:12px;margin-bottom:10px}.current-mode{padding-left:10px}.current-mode strong{font-size:13px}.mode-grid{grid-template-columns:1fr;gap:6px}.mode-card{padding:9px 12px}.mode-card.is-selected{padding:8px 11px}.mode-copy{gap:2px}.mode-copy strong{font-size:15px}.mode-number,.mode-selected{display:grid}.mode-number{height:30px;flex-basis:30px}.switch-notice{padding:10px 12px}.refresh-status{width:100%;text-align:center}.safety-notice{display:block}.safety-tags{margin-top:6px}.technical-info dl{grid-template-columns:1fr;gap:4px}.technical-info dd{margin-bottom:6px}}
@media(prefers-reduced-motion:reduce){.mode-card{transition:none}}
.support-evidence{margin:6px clamp(14px,2vw,28px);border:1px solid #c8cdd3;border-radius:6px;background:#fafafa;color:#354454;font-size:13px;line-height:1.5}
.support-evidence>summary{padding:5px 10px;cursor:pointer;font-weight:650}.support-evidence>summary span{margin-left:12px;font-size:12px;font-weight:400;color:#71532b}.support-evidence summary:focus-visible{outline:3px solid #2375ab;outline-offset:2px}
.support-evidence-body{padding:0 12px 12px}.support-evidence-warning{padding:8px 10px;border-left:3px solid #986421;background:#fff7e9}.support-evidence-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:10px}.support-evidence-grid section{min-width:0;padding:10px;border:1px solid #d7dce2;background:white;border-radius:4px}.support-evidence h2{font-size:14px;font-weight:700;margin:0 0 6px}.support-evidence p{margin:5px 0}.support-evidence small{display:block;color:#566579;font-size:11px;overflow-wrap:anywhere}.support-evidence code{color:#67491f;font-size:12px;overflow-wrap:anywhere}.support-evidence dl{margin:6px 0}.support-evidence dt{font-weight:600}.support-evidence dd{margin:0 0 5px;overflow-wrap:anywhere}.support-evidence-sources{margin-top:10px}.support-evidence-sources summary{cursor:pointer}.support-evidence-sources dd{font:11px ui-monospace,monospace;overflow-wrap:anywhere}
@media(max-width:600px){.support-evidence>summary span{display:block;margin-left:16px}.support-evidence-body{padding:0 8px 8px}}
.support-geometry{margin-top:10px;border-top:1px solid #d7dce2;padding-top:6px}.support-geometry>summary{cursor:pointer;font-weight:650}.support-geometry>summary span{margin-left:10px;font-size:12px;font-weight:400;color:#71532b}.support-geometry-body{min-width:0;padding-top:8px}.support-geometry label{margin-right:8px;font-weight:600}.support-geometry select{font:inherit;max-width:100%;padding:4px 8px;border:1px solid #aebbc8;border-radius:4px;background:#fff;color:#354454}.support-geometry figure{margin:8px 0;min-width:0}.support-geometry img{display:block;width:100%;max-width:1200px;height:auto;margin:0 auto}.support-geometry figcaption{font-size:12px;line-height:1.5;color:#566579;overflow-wrap:anywhere}.support-geometry-limit{padding:6px 8px;border-left:3px solid #986421;background:#fff7e9}.support-geometry summary:focus-visible,.support-geometry select:focus-visible{outline:3px solid #2375ab;outline-offset:2px}
@media(max-width:600px){.support-geometry>summary span{display:block;margin-left:16px}.support-geometry select{display:block;margin-top:4px;width:100%}}
</style>
