<template>
  <main class="forklift-demo">
    <header>
      <h1>8FBR10 視覺頂升展示</h1>
      <p class="safety" role="note">VISUAL_DEMO_ONLY · SIMULATION_ONLY · PHYSICAL_NOT_VERIFIED · SELF_COLLISION_UNRESOLVED · JOINT_DOMAIN_NOT_VERIFIED · VERTICAL_CONTINUOUS_PATH_NOT_VERIFIED · DESIGN_ASSUMPTION · D1 BLOCKED · A2-V2 BLOCKED</p>
    </header>
    <section class="workspace">
      <div class="viewport" ref="viewport" aria-label="8FBR10 Three.js展示畫面">
        <p v-if="loadState !== 'READY'" class="overlay" :role="loadState === 'ERROR' ? 'alert' : 'status'">{{ errorMessage || '正在載入已驗證的GLB動畫…' }}</p>
      </div>
      <aside class="panel" aria-label="動畫操作與狀態">
        <p class="load-status" role="status">載入狀態：<strong>{{ loadState }}</strong></p>
        <div class="buttons">
          <button @click="act('play')" :disabled="!ready || status.playing || status.complete">{{ status.timeline_seconds > 0 ? '繼續' : '播放' }}</button>
          <button @click="act('pause')" :disabled="!ready || !status.playing">暫停</button>
          <button @click="act('reset')" :disabled="!ready">重設</button>
        </div>
        <p v-if="status.complete" role="status">已結束。按「重設」後可重新播放。</p>
        <label class="field">播放速度
          <select :value="status.speed" @change="act('setSpeed', $event.target.value)" :disabled="!ready">
            <option :value="0.5">0.5×</option><option :value="1">1×</option><option :value="2">2×</option>
          </select>
        </label>
        <label class="field">動畫時間 {{ format(status.timeline_seconds, 2) }} / {{ duration }} 秒
          <input aria-label="動畫時間定位" type="range" min="0" :max="duration" step="any" :value="status.timeline_seconds" @input="seekTime($event.target.value)" :disabled="!ready" />
        </label>
        <fieldset :disabled="!ready">
          <legend>高度定位分支</legend>
          <label><input type="radio" v-model="heightBranch" value="UP" />上升階段</label>
          <label><input type="radio" v-model="heightBranch" value="DOWN" />下降階段</label>
        </fieldset>
        <label class="field">KT理想離軌高度 {{ format(status.kt_clearance_mm, 3) }} mm
          <input aria-label="KT理想離軌高度" type="range" min="0" :max="heightMax" step="any" :value="status.kt_clearance_mm" @input="act('seekHeight', $event.target.value, heightBranch)" :disabled="!ready" />
        </label>
        <p class="help">拖曳會暫停；按「繼續」從定位處播放。高度0依分支定位至接觸或落軌；「重設」回到初始。3～4秒保持最高點。</p>
        <dl aria-label="即時動畫狀態">
          <dt>目前階段</dt><dd>{{ phaseLabel }}</dd>
          <dt>動畫進度</dt><dd>{{ format(status.progress * 100, 1) }}%</dd>
          <dt>Fork底部高度</dt><dd>{{ format(status.fork_bottom_mm, 3) }} mm</dd>
          <dt>KT理想離軌量</dt><dd>{{ format(status.kt_clearance_mm, 3) }} mm</dd>
          <dt>播放速度</dt><dd>{{ status.speed }}×</dd>
          <dt>KC／Rack</dt><dd>三箱同步／Rack靜態</dd>
        </dl>
        <details><summary>展示限制與操作說明</summary><p>這是7秒理想運動學展示。內部21組交集仍未解，沒有機構、碰撞、承載或實機安全放行。速度僅供展示。滑鼠可旋轉、縮放、平移視角。高度為KT離軌量，不是Fork底部離地高度。</p></details>
      </aside>
    </section>
  </main>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue';
import * as T from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import contract from './forkliftVisual/animationContract.json';
import { createAnimationController, createMapping } from './forkliftVisual/animationController.mjs';
import { disposeOwnedObject, runCleanupSteps } from './forkliftVisual/resources.mjs';

const mapping = createMapping(contract), duration = mapping.duration, heightMax = mapping.hMax;
const viewport = ref(null), loadState = ref('LOADING'), errorMessage = ref(''), heightBranch = ref('UP');
const status = reactive({ timeline_seconds: 0, fork_bottom_mm: mapping.q0, kt_clearance_mm: 0, motion_phase: 'UP_PRECONTACT', playing: false, complete: false, speed: 1, progress: 0 });
const ready = computed(() => loadState.value === 'READY');
const phases = { UP_PRECONTACT: '貨叉接近', UP_PAYLOAD: '理想頂升', HOLD: '最高點停留', DOWN_PAYLOAD: '理想下降', DOWN_SEPARATION: '落軌後貨叉分離' };
const phaseLabel = computed(() => status.complete ? '結束' : phases[status.motion_phase] || status.motion_phase);
const format = (n, digits) => Number.isFinite(n) ? n.toFixed(digits) : '—';
let scene, camera, renderer, controls, observer, controller, aborter, raf = null, previousTime = null, disposed = false;
const diagnostic = (name, error) => console.warn(`[forklift-demo cleanup] ${name}`, error);
const sync = s => Object.assign(status, s);
function fail(error) {
  errorMessage.value = `展示已停止：${error?.message || String(error)}`;
  loadState.value = 'ERROR'; status.playing = false; destroy();
}
function act(name, ...args) {
  if (!ready.value || !controller) return;
  try { sync(controller[name](...args)); } catch (error) { fail(error); }
}
function seekTime(value) {
  const t = Number(value), phase = mapping.at(t).motion_phase;
  if (phase.startsWith('UP')) heightBranch.value = 'UP';
  else if (phase.startsWith('DOWN')) heightBranch.value = 'DOWN';
  act('seek', t);
}
function resize() {
  if (disposed || !renderer || !viewport.value) return;
  const w = Math.max(1, viewport.value.clientWidth), h = Math.max(1, viewport.value.clientHeight);
  camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false);
}
function contextLost(event) { event.preventDefault(); fail(new Error('WebGL Context已中斷，請重新進入頁面')); }
function destroy() {
  if (disposed) return;
  disposed = true;
  runCleanupSteps([
    ['abort GLB request', () => aborter?.abort()],
    ['cancel RAF', () => { if (raf !== null) cancelAnimationFrame(raf); raf = null; }],
    ['stop Mixer', () => controller?.dispose()],
    ['disconnect ResizeObserver', () => observer?.disconnect()],
    ['remove context listener', () => renderer?.domElement.removeEventListener('webglcontextlost', contextLost)],
    ['dispose OrbitControls', () => controls?.dispose()],
    ['dispose owned scene', () => { if (scene) disposeOwnedObject(scene, diagnostic); }],
    ['dispose Renderer', () => renderer?.dispose()],
    ['remove Canvas', () => renderer?.domElement.remove()]
  ], diagnostic);
  controller = null; observer = null; controls = null; renderer = null; camera = null; scene = null;
}
function animate(timestamp) {
  if (disposed) return;
  const dt = previousTime === null ? 0 : Math.min(0.05, Math.max(0, (timestamp - previousTime) / 1000)); previousTime = timestamp;
  try {
    if (controller) sync(controller.tick(dt));
    controls.update(); renderer.render(scene, camera);
    raf = requestAnimationFrame(animate);
  } catch (error) { fail(error); }
}
onMounted(async () => {
  try {
    scene = new T.Scene(); scene.background = new T.Color(0xeaf0f6);
    camera = new T.PerspectiveCamera(48, 1, 0.01, 100);
    renderer = new T.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.outputColorSpace = T.SRGBColorSpace;
    renderer.domElement.setAttribute('aria-label', '8FBR10 GLB動畫Canvas'); viewport.value.appendChild(renderer.domElement);
    renderer.domElement.addEventListener('webglcontextlost', contextLost);
    controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true;
    camera.position.set(3, 2.5, 4); controls.target.set(0, 0.6, 0);
    scene.add(new T.HemisphereLight(0xffffff, 0x66778b, 2.5));
    const sun = new T.DirectionalLight(0xffffff, 3); sun.position.set(3, 5, 4); scene.add(sun);
    const grid = new T.GridHelper(6, 30, 0x74849a, 0xc2ccd8); grid.position.y = -0.003; grid.name = 'DEMO_GEOMETRY_GRID'; scene.add(grid);
    observer = new ResizeObserver(resize); observer.observe(viewport.value); resize(); raf = requestAnimationFrame(animate);
    aborter = new AbortController();
    const base = process.env.BASE_URL || '/';
    const url = new URL(`${base}models/forklift/${contract.GLB_filename}`, window.location.origin);
    const response = await fetch(url.href, { signal: aborter.signal, credentials: 'same-origin' });
    if (!response.ok) throw new Error(`GLB HTTP ${response.status}`);
    const buffer = await response.arrayBuffer();
    if (disposed) return;
    const gltf = await new GLTFLoader().parseAsync(buffer, new URL('.', url).href);
    if (disposed) { disposeOwnedObject(gltf.scene, diagnostic); return; }
    scene.add(gltf.scene);
    controller = createAnimationController({ THREE: T, scene: gltf.scene, clips: gltf.animations, contract });
    sync(controller.state());
    const box = new T.Box3().setFromObject(gltf.scene, true), center = box.getCenter(new T.Vector3()), size = box.getSize(new T.Vector3());
    const vertical = camera.fov * Math.PI / 180, horizontal = 2 * Math.atan(Math.tan(vertical / 2) * camera.aspect);
    const distance = size.length() / (2 * Math.sin(Math.min(vertical, horizontal) / 2)) * 1.15;
    camera.position.copy(center).add(new T.Vector3(1, 0.7, 1.1).normalize().multiplyScalar(distance)); camera.far = Math.max(100, distance * 10); camera.updateProjectionMatrix(); controls.target.copy(center); controls.update();
    loadState.value = 'READY';
  } catch (error) { if (!disposed) fail(error); }
});
onBeforeUnmount(destroy);
</script>

<style scoped>
.forklift-demo { padding: 12px 16px; color: #1b293b; background: #f5f7fa; min-height: 88vh; font-family: system-ui, sans-serif; }
h1 { font-size: 1.35rem; margin: 0 0 8px; }
.safety { margin: 0 0 10px; padding: 7px 10px; border-left: 4px solid #a44100; background: #fff1db; color: #713700; font-size: .76rem; line-height: 1.5; overflow-wrap: anywhere; }
.workspace { display: grid; grid-template-columns: minmax(0, 1fr) 315px; gap: 12px; align-items: start; }
.viewport { position: relative; width: 100%; height: min(74vh, 820px); min-height: 370px; overflow: hidden; border: 1px solid #c4cedb; border-radius: 8px; }
.viewport :deep(canvas) { display: block; width: 100%; height: 100%; touch-action: none; }
.overlay { position: absolute; z-index: 1; left: 12px; right: 12px; top: 12px; padding: 12px; background: #fffef4; border: 1px solid #c0a464; border-radius: 5px; }
.panel { padding: 12px; background: white; border: 1px solid #c4cedb; border-radius: 8px; min-width: 0; }
.load-status { margin-top: 0; }
.buttons { display: flex; flex-wrap: wrap; gap: 7px; }
button { padding: 7px 14px; background: #244a77; color: white; border: 0; border-radius: 4px; cursor: pointer; }
button:disabled { opacity: .45; cursor: default; }
.field { display: grid; gap: 6px; margin: 13px 0; font-size: .9rem; }
input[type=range] { width: 100%; accent-color: #345a88; }
select { padding: 5px; border: 1px solid #a5b1bf; border-radius: 4px; }
fieldset { display: flex; gap: 12px; flex-wrap: wrap; border: 1px solid #d2d9e3; padding: 7px; font-size: .86rem; }
legend { font-size: .85rem; }
.help { color: #536477; font-size: .8rem; line-height: 1.5; }
dl { display: grid; grid-template-columns: 1fr 1.1fr; gap: 6px; font-size: .85rem; }
dt { color: #526477; } dd { margin: 0; font-variant-numeric: tabular-nums; }
details { font-size: .83rem; line-height: 1.5; } summary { cursor: pointer; }
@media(max-width: 850px) { .workspace { grid-template-columns: 1fr; } .viewport { height: 55vh; min-height: 320px; } .forklift-demo { padding: 10px; } }
</style>
