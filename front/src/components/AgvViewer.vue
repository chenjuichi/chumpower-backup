<template>
  <section :inert="legacyLeavePhase !== 'ACTIVE'" class="agv-viewer" aria-label="KUKA KMP 400i 模型檢視器">
    <header class="agv-heading">
      <div><strong>KUKA KMP 400i</strong><span class="agv-load-status" role="status">{{ status }}</span></div>
      <button type="button" class="agv-toggle" @click="openDashboard">搬運效率 看板</button>
      <button type="button" class="agv-toggle" :aria-expanded="sidebarOpen" aria-controls="agv-sidebar" @click="sidebarOpen = !sidebarOpen">
        {{ sidebarOpen ? '收合控制面板 ›' : '‹ 展開控制面板' }}
      </button>
    </header>
    <div class="agv-workspace" :class="{ 'is-collapsed': !sidebarOpen }">
      <div class="agv-stage">
        <div class="agv-camera-tools" aria-label="相機控制">
          <label><input type="checkbox" :checked="followAgv" :disabled="!controlReady" @change="toggleFollow($event.target.checked)"> 跟隨 AGV</label>
          <button type="button" :disabled="!controlReady" @click="showRoute">全路線檢視</button>
          <button type="button" :disabled="!controlReady" @click="focusAgv">聚焦 AGV</button>
          <span>{{ followRackSandboxAgv ? 'Sandbox 跟隨' : followAgv ? '正式 AGV 跟隨' : '自由' }}視角</span>
        </div>
        <div ref="container" class="agv-canvas" aria-label="AGV 3D 畫面"></div>
        <small class="agv-view-hint">左鍵旋轉 · 右鍵平移 · 滾輪縮放｜每格 0.5 m｜東方 +X、北方 +Z</small>
      </div>
      <div class="agv-sidebar-slot" :inert="sidebarOpen ? null : ''" :aria-hidden="!sidebarOpen">
      <aside id="agv-sidebar" class="agv-sidebar" aria-label="AGV 控制面板">
        <div class="agv-sidebar-title">AGV 控制 <span>SIMULATION</span></div>
        <div class="agv-panel" aria-label="正式 Rack 控制保護">
          <small role="status">正式 Rack 控制權：{{ rackControl.ownerTaskId || '未取得' }}；{{ rackControlProtected ? '保護鎖定' : '未鎖定' }}</small>
          <small v-if="rackControl.message" role="status">{{ rackControl.message }}</small>
          <small>Rack 任務仍禁止啟動；F5 無可靠中斷快照，不能視為安全解除或自動恢復。</small>
          <small v-if="rackControl.recoveryRequired || rackControl.interrupted || rackControl.ownerTaskId">需要人工處理，暫不支援安全解除；History 停止不代表 Rack 已安全。</small>
          <button v-if="rackControlProtected" type="button" @click="stopQueue">安全停止／查看解除阻擋原因</button>
        </div>
        <details open>
          <summary>移動控制</summary>
          <div class="agv-panel">
            <div class="agv-button-grid">
              <button type="button" :disabled="!manualReady" @click="moveAgv(0.1)">前進 0.1 m</button>
              <button type="button" :disabled="!manualReady" @click="moveAgv(-0.1)">後退 0.1 m</button>
              <button type="button" :disabled="!manualReady" @click="turnAgv(15)">左轉 15°</button>
              <button type="button" :disabled="!manualReady" @click="turnAgv(-15)">右轉 15°</button>
            </div>
            <button type="button" :disabled="!canResetAgv()" @click="resetAgv">回原點</button>
            <output>X {{ pose.x }} m · Z {{ pose.z }} m<br>方向 {{ pose.heading }}°</output>
            <small>初始車頭為 0°，左正右負，範圍 [-180°, 180°)。回原點不重設頂升。</small>
          </div>
        </details>
        <details>
          <summary>貨架格位驗證</summary>
          <div class="agv-panel">
            <v-switch :model-value="rackHelpersEnabled" label="貨架定位輔助" density="compact" hide-details @update:model-value="setRackHelpers" />
            <output v-if="rackEntity">貨架 ID：{{ rackEntity.id }}<br>目前格位：{{ rackEntity.slotId || '運送中' }}<br>
              貨架狀態：{{ rackEntity.transport }}；料盒：{{ rackEntity.cargo }}<br>承載 AGV：{{ rackEntity.carrierId || '無' }}<br>
              貨架世界位置：{{ [rackEntity.worldPosition.x, rackEntity.worldPosition.y, rackEntity.worldPosition.z].map(n => n.toFixed(3)).join(' / ') }} m<br>
              貨架世界朝向：{{ rackEntity.worldYaw.toFixed(1) }}°；revision {{ rackEntity.revision }}</output>
            <small>單一 RACK_001；格位不是貨架。初始藍箱與 task1 備料箱共用同一 CargoBox 實例；舊流程只移交料盒，貨架保持落地。本頁沒有貨架取放控制。</small>
            <small v-for="check in j29CargoChecks" :key="check.name" :class="{ 'agv-warning': check.status !== 'PASS' }">J29 {{ check.name }}：{{ check.status }} · {{ check.detail }}</small>
            <v-select :model-value="rackPreviewSlot" :items="rackPreviewOptions" item-title="title" item-value="value"
              label="定位預覽（只移動獨立輪廓）" density="compact" variant="outlined" theme="dark" hide-details
              :disabled="!rackPreviewReady" @update:model-value="setRackPreview" />
            <button type="button" :disabled="!rackPreviewSlot" @click="setRackPreview('')">清除定位預覽</button>
            <v-switch :model-value="rackPathPreviewEnabled" label="顯示進出路徑預覽" density="compact" hide-details :disabled="!rackPreviewReady" @update:model-value="setRackPathPreview" />
            <button type="button" :disabled="!rackPreviewReady" @click="refreshRackDiagnostics">重新計算診斷</button>
            <v-select :model-value="rackRotationAngle" :items="[0, 45, 90, 135, 180]" label="車體順時針旋轉預覽（度）"
              density="compact" variant="outlined" theme="dark" hide-details :disabled="!rackPreviewReady || !rackPreviewSlot" @update:model-value="setRackRotationPreview" />
            <template v-if="rackRotationReport">
              <output>車體相對轉角：順時針 {{ rackRotationAngle }}°<br>
                車體世界朝向 {{ rackRotationReport.bodyYaw.toFixed(1) }}°；頂升盤世界朝向 {{ rackRotationReport.liftYaw.toFixed(1) }}°<br>
                貨架世界朝向 {{ rackRotationReport.rackYaw.toFixed(1) }}°；車體／貨架相對角 {{ rackRotationReport.relativeYaw.toFixed(1) }}°<br>
                旋轉碰撞結果：{{ rackRotationReport.status }}</output>
              <small>貨架不隨車體旋轉。紫色：車體；青色：固定頂升盤；橘色：固定貨架。俯視以 +X 向右、−Z 向上，負 Y 軸旋轉為順時針。</small>
              <small>{{ rackRotationReport.hierarchy }}</small>
              <small v-for="item in rackRotationReport.checks" :key="item.name" :class="{ 'agv-warning': item.status !== 'PASS' }">{{ item.status }} · {{ item.name }}：{{ item.detail }}</small>
              <small>精度：逐 Mesh 局部 Box3 的水平 OBB＋世界 Y 區間；0～180° 每 1° 取樣，非精確三角面／連續碰撞證明。僅預覽，不修改真實 Lift。非均勻縮放／剪切階層須改用獨立世界 rackCarrierGroup。</small>
            </template>
            <output v-if="rackGroundReport">貨架落地檢查：{{ rackGroundReport.status }}<br>
              J29 貨架最低點：{{ rackGroundReport.minY.toFixed(6) }} m<br>
              四腳最低點：{{ rackGroundReport.legMinY.map(y => y.toFixed(6)).join(' / ') }} m<br>
              地面高度：{{ rackGroundReport.groundY.toFixed(6) }} m（GridHelper；場景無實體地板）<br>
              四腳間隙：{{ rackGroundReport.gapsMm.map(y => y.toFixed(3)).join(' / ') }} mm<br>
              最大離地間隙：{{ rackGroundReport.maxGapMm.toFixed(3) }} mm；容許 ±1 mm</output>
            <small>僅 idle 可預覽。長度沿貨架局部 +X（進入方向），寬度沿局部 Z，高度沿 Y。輪廓為預定停靠姿態，不移動真實 Root。</small>
            <small>暫定架體 1.10 × 0.80 × 0.45 m；J29 一座實體架與藍色箱體示意，P5／C8 僅空格位。未讀取參考附件，非實測 CAD。</small>
            <div class="agv-rack-table"><table><thead><tr><th>格位／站點</th><th>X / Z</th><th>進入／角度</th><th>距離</th><th>狀態</th></tr></thead><tbody>
              <tr v-for="row in rackChecks" :key="row.id"><td>{{ row.id }}／{{ row.station }}</td><td>{{ row.x.toFixed(3) }} / {{ row.z.toFixed(3) }}</td><td>{{ row.direction }}／{{ row.heading.toFixed(0) }}°</td><td>{{ row.distance.toFixed(3) }} m</td><td>{{ row.mappingValid ? '座標吻合' : '座標不符' }}；{{ row.status }}</td></tr>
            </tbody></table></div>
            <template v-if="rackGeometryReport">
              <output>GLB 車體 {{ rackGeometryReport.length.toFixed(3) }} × {{ rackGeometryReport.width.toFixed(3) }} × {{ rackGeometryReport.height.toFixed(3) }} m<br>
                對齊停靠側向／縱向單邊餘量 {{ rackGeometryReport.sideMargin.toFixed(3) }}／{{ rackGeometryReport.endMargin.toFixed(3) }} m<br>
                上框底 {{ rackGeometryReport.frameBottom.toFixed(3) }} m；低位承載下表面 {{ rackGeometryReport.rackContactBottomY.toFixed(3) }} m<br>
                Lift 原位／最大頂面 {{ rackGeometryReport.liftRestTopY.toFixed(3) }}／{{ rackGeometryReport.liftMaxTopY.toFixed(3) }} m<br>
                接觸行程 {{ (rackGeometryReport.contactTravel * 1000).toFixed(1) }} mm；理論最大離地 {{ (rackGeometryReport.maxRackLift * 1000).toFixed(1) }} mm<br>
                空車半徑 {{ rackGeometryReport.sweepRadius.toFixed(3) }} m；貨架固定外框半對角線 {{ rackGeometryReport.rackRotationRadius.toFixed(3) }} m<br>
                安全餘裕 {{ rackGeometryReport.rotationMargin.toFixed(3) }} m；外框保守周界 {{ rackGeometryReport.loadedSweepRadius.toFixed(3) }} m</output>
              <small>貨架不隨車體旋轉。紅圈：空車旋轉；藍圈：固定貨架外框半對角線；橘圈：保守周界（非貨架旋轉）。舊有周界侵入警告保留。</small>
              <small>低位結構為兩條接觸橫樑與側樑，下表面 0.290 m、厚 0.012 m，非完整封閉板。以下僅計算，不移動實際 Lift 或架腳。</small>
              <small v-for="state in rackGeometryReport.states" :key="state.name">{{ state.name }}：Lift 頂面 {{ state.liftTopY.toFixed(3) }} m／架腳底 {{ state.rackBottomY.toFixed(3) }} m／間隙 {{ state.contactGap.toFixed(3) }} m</small>
              <div v-for="row in rackChecks" :key="row.id + '-warnings'">
                <strong>{{ row.id }} {{ RACK_SLOTS[row.id].name }}</strong>
                <small>以下為舊版定位／保守周界粗檢；實體三維碰撞與銜接判定請看「貨架路徑安全診斷」，不能以這裡的 WARNING 取代其 FAIL。</small>
                <small class="agv-warning">{{ row.warnings.join('；') || '僅暫定模擬幾何，尚未完成實際定位驗收。' }}</small>
                <small>對齊停靠腳柱：{{ row.dockCollision ? '碰撞' : '未相交' }}；中心旋轉腳柱：{{ row.dockSweepCollision ? '碰撞' : '未相交' }}；站點旋轉腳柱：{{ row.stationSweepCollision ? '碰撞' : '未相交' }}。路線侵入：{{ row.routeConflicts.join('、') || '未檢出' }}（P5/C8 為假設停放後檢查）。</small>
                <small>進入 {{ row.direction }} → 中心 → 順時針 180° → 正向退出 {{ row.direction === '+X' ? '−X' : '+Z' }}。</small>
                <output>waiting ({{ row.path.waitingPoint.x.toFixed(3) }}, {{ row.path.waitingPoint.z.toFixed(3) }})<br>
                  entry ({{ row.path.entryPoint.x.toFixed(3) }}, {{ row.path.entryPoint.z.toFixed(3) }})<br>
                  exit ({{ row.path.exitPoint.x.toFixed(3) }}, {{ row.path.exitPoint.z.toFixed(3) }})</output>
                <small v-for="item in row.diagnostics" :key="item.name" :class="{ 'agv-warning': item.status !== 'PASS' }">{{ item.status }} · {{ item.category }} · {{ item.name }}：{{ item.detail }}</small>
              </div>
            </template>
            <small v-if="rackWarning" class="agv-warning">{{ rackWarning }}</small>
            <small>{{ rackDiagnosticNote }}</small>
            <small class="agv-warning">僅完成已建模物件的幾何檢查，不能代表實際工廠無碰撞。既有 0.5 m 站點不是完整架外等待點；預覽路徑不是正式任務 waypoint。</small>
            <small>輔助開關隱藏箭頭、文字與輪廓；基本格位標記和 J29 架體保留。本階段不進入、頂升或搬運貨架，也不限制原本任務。</small>
          </div>
        </details>
        <details>
          <summary>貨架路徑安全診斷</summary>
          <div class="agv-panel">
            <button type="button" :disabled="!controlReady || !cargoInitialized" @click="refreshExecutionSafety">重新檢查安全狀態</button>
            <strong>真實貨架占用（虛擬格位不計入）</strong>
            <output v-for="rack in rackOccupancySnapshot" :key="rack.rackId">{{ rack.rackId }}／{{ rack.slotId || '運送中' }}／{{ rack.transport }}／{{ rack.cargo }}<br>
              ({{ rack.worldPosition.x.toFixed(3) }}, {{ rack.worldPosition.y.toFixed(3) }}, {{ rack.worldPosition.z.toFixed(3) }}) m；yaw {{ rack.worldYaw.toFixed(1) }}°；revision {{ rack.revision }}</output>
            <small v-if="cargoSafetyMessage" class="agv-warning" role="alert">{{ cargoSafetyMessage }}</small>
            <output v-if="cargoExecutionSafety">最近執行入口檢查：{{ cargoExecutionSafety.taskId }}／{{ cargoExecutionSafety.checkScope === 'remaining' ? '僅剩餘路段及作業' : '任務開始全路線' }}<br>
              {{ cargoExecutionSafety.checkedAtStateRevision === cargoSafetyStateRevision ? cargoExecutionSafety.status : 'NOT_VERIFIED（狀態已變更）' }}；state revision {{ cargoExecutionSafety.checkedAtStateRevision ?? '—' }}</output>
            <strong>Cargo 任務安全表（開始／繼續時另依實際姿態重驗）</strong>
            <small v-if="!cargoRouteSafetyReports.length">NOT_VERIFIED／狀態已變更，請重新檢查；實際啟動入口一定會重驗。</small>
            <div class="agv-rack-table"><table><thead><tr><th>任務／路線</th><th>狀態／路線允許</th><th>淨空／受影響路段</th></tr></thead><tbody>
              <tr v-for="row in cargoRouteSafetyRows" :key="row.taskId"><td>{{ row.taskId }} {{ row.routeName }}</td><td>{{ row.status }}／{{ row.allowed ? '是（幾何近似）' : '否' }}<br>{{ row.allowed && taskStartStation === tasks[row.taskId].stops[0] && !simulationBusy ? '目前在起點' : '目前不可開始' }}</td><td>{{ Number.isFinite(row.minimumClearanceM) ? (row.minimumClearanceM * 1000).toFixed(1) + ' mm' : row.clearanceVerified && row.allowed ? '已列舉場景無物理障礙（不適用）' : 'NOT_VERIFIED（無有效淨空）' }}<br>{{ row.affectedSegments.join('、') }}<br>{{ row.blockingReasons.join('；') }}</td></tr>
            </tbody></table></div>
            <strong>Rack 安全閘門（只診斷，無正式執行）</strong>
            <small v-for="row in rackExecutionSafetyRows" :key="row.slotId">{{ row.slotId }}：進入 {{ row.enterStatus }}／退出 {{ row.exitStatus }}／旋轉 {{ row.rotateStatus }}／載架 {{ row.carriedRackSweepVerified ? 'PASS（幾何近似）' : 'NOT_VERIFIED' }}／100 mm {{ row.clearanceSatisfied ? 'PASS' : row.occupancyVerified ? 'FAIL' : 'NOT_VERIFIED' }}／allowed={{ row.allowed }}<br>{{ row.blockingReasons.join('；') }}</small>
            <v-select :model-value="rackSafetySlot" :items="['J29', 'P5', 'C8']" label="診斷格位" density="compact" variant="outlined" theme="dark" hide-details :disabled="!rackPreviewReady" @update:model-value="setRackSafetySlot" />
            <v-select v-model="rackSafetyScenario" :items="rackSafetyScenarios" label="檢查情境" density="compact" variant="outlined" theme="dark" hide-details :disabled="!rackPreviewReady" />
            <button type="button" :disabled="!rackPreviewReady" @click="runRackSafetyDiagnostics">計算三維掃掠診斷</button>
            <v-switch v-for="layer in rackSafetyLayerOptions" :key="layer.value" :model-value="rackSafetyLayers[layer.value]" :label="layer.title" density="compact" hide-details :disabled="!rackPreviewReady || !rackSafetyReport?.path" @update:model-value="setRackSafetyLayer(layer.value, $event)" />
            <v-select :model-value="rackRouteType" :items="rackRouteTypes" label="獨立 Rack 路徑比較" density="compact" variant="outlined" theme="dark" hide-details :disabled="!rackPreviewReady" @update:model-value="setRackRouteType" />
            <small>預覽圖例：紅＝原線碰撞；綠＝離散取樣近似 PASS；黃＝未通過或未驗證；藍＝進入；青＝退出。未修改九條正式路線。</small>
            <template v-if="rackRoutePlan">
              <output>車輛狀態計畫：{{ rackRoutePlan.stateValidation.inboundLoad }} → {{ rackRoutePlan.stateValidation.outboundLoad }}<br>退出貨架狀態：{{ rackRoutePlan.stateValidation.outboundRackState }}<br>固定貨架世界 yaw；{{ rackRoutePlan.validationStatus }}</output>
              <small>{{ rackRoutePlan.note }}</small>
              <small v-for="reason in rackRoutePlan.validationReasons" :key="reason" class="agv-warning">{{ reason }}</small>
              <div v-for="row in rackRouteComparisons" :key="row.id">
                <strong>{{ row.id }}：{{ row.status }}{{ row.selected ? '（離散取樣近似）' : '' }}</strong>
                <small>原距離／銜接直線比較基準 {{ row.original.toFixed(3) }} m；檢查 {{ row.attempts.length }} 條候選（↔ 路段含雙向）</small>
                <template v-if="row.selected">
                  <small>{{ rackRoutePointText(row.selected.points) }}</small>
                  <small v-for="message in row.selected.warnings" :key="message" class="agv-warning">WARNING：{{ message }}</small>
                  <output>新距離 {{ row.selected.metrics.totalDistanceM.toFixed(3) }} m；增加 {{ row.selected.metrics.addedDistanceM.toFixed(3) }} m<br>
                    轉向 {{ row.selected.metrics.turnCount }} 次／{{ row.selected.metrics.totalTurnDegrees.toFixed(0) }}°；碰撞 {{ row.selected.metrics.collisionCount }}<br>
                    最小外部淨空 {{ row.selected.metrics.minimumClearanceM === null ? '無有限已建模障礙' : (row.selected.metrics.minimumClearanceM * 1000).toFixed(1) + ' mm' }}<br>
                    預估 {{ row.selected.metrics.estimatedTravelTimeSec?.toFixed(1) ?? '—' }} s（{{ row.selected.metrics.selectedSpeedMps }} m/s、90°/s、轉彎前後限速；非執行紀錄）</output>
                </template>
                <small v-else class="agv-warning">沒有安全候選；不自動執行。{{ row.attempts[0]?.reasons.join('；') || '缺少完整路徑資訊' }}</small>
                <details><summary>候選幾何／方向檢查詳情</summary><small v-for="candidate in row.attempts" :key="candidate.id">{{ candidate.label }}：{{ candidate.status }}；{{ rackRoutePointText(candidate.points) }}；{{ candidate.reasons.join('；') || '含起終點方向與全部轉向掃掠近似 PASS' }}</small></details>
              </div>
            </template>
            <template v-if="rackSafetyReport">
              <output>revision {{ rackSafetyReport.revision }}{{ rackSafetyReport.stale ? '（快照已過期，請重算）' : '' }}<br>
                整體幾何（含主路線）：{{ rackSafetyReport.geometry }}；區域：{{ rackSafetyReport.zones }}<br>
                路徑銜接：{{ rackSafetyReport.connection }}<br>未來 Rack 模式：{{ rackSafetyGate.allowed ? '允許' : '禁止' }}</output>
              <small>{{ rackSafetyReport.scopeNote }}</small>
              <small>平移 ≤0.02 m／旋轉 ≤1°；逐 Mesh Box3 轉換成水平凸投影／OBB＋Y 區間。PASS 僅代表離散取樣近似，不是連續碰撞證明。允許 Lift 相切接觸，不允許車體穿透。貨架與 Lift 朝向固定。</small>
              <small>紅點標示碰撞姿態的車體中心，非精確接觸點；最多顯示 80 個標記，完整結果仍列出。</small>
              <small class="agv-warning" v-for="reason in rackSafetyGate.blockingReasons" :key="reason">{{ reason }}</small>
              <div v-for="(item, index) in rackSafetyVisibleResults" :key="index">
                <strong>{{ item.status }} · {{ item.category }}</strong>
                <small>{{ item.slotId }}／{{ item.routeId }}／{{ item.scope }} · {{ item.obstacleId || '—' }}</small>
                <small>{{ item.location }}<template v-if="item.penetrationM !== null">；估計穿透 {{ (item.penetrationM * 1000).toFixed(2) }} mm</template><template v-else-if="item.minClearanceM !== null">；取樣最小淨空 {{ (item.minClearanceM * 1000).toFixed(2) }} mm</template></small>
                <small>{{ item.detail }}；{{ item.method }}</small>
              </div>
            </template>
            <small v-else>NOT_VERIFIED：尚未建立診斷快照，不能執行 Rack 作業。</small>
            <small>只計算及預覽，不控制 AGV，也不限制既有九條 Cargo 任務。P5／C8 為虛擬假設停放，並未新增實體貨架；請在障礙或 Cargo 改變後重新計算。</small>
          </div>
        </details>
        <details>
          <summary>貨架布局最佳化</summary>
          <div class="agv-panel">
            <small>只分析候選，不套用。所有 PASS：離散包圍體近似，非精確連續碰撞證明。貨架世界 yaw 全程 0°；工廠環境未驗證。</small>
            <v-select v-model="rackLayoutScope" :items="[{title:'三格位整體',value:'all'},...['J29','P5','C8'].map(value=>({title:value,value}))]" label="搜尋格位" density="compact" variant="outlined" hide-details :disabled="rackLayoutSearching" />
            <v-text-field v-for="setting in [{key:'radius',title:'搜尋半徑 m（最大 2）'},{key:'coarse',title:'粗網格 m'},{key:'fine',title:'細網格 m（前二名周圍 ±1 格）'},{key:'margin',title:'外部分析餘裕 m（最低 0.100）'},{key:'maxCandidates',title:'每格完整掃掠數量（含 baseline，最多 6）'}]" :key="setting.key" v-model.number="rackLayoutSettings[setting.key]" :label="setting.title" type="number" density="compact" variant="outlined" hide-details :disabled="rackLayoutSearching" />
            <button type="button" :disabled="!rackPreviewReady || !cargoInitialized || rackLayoutSearching" @click="startRackLayoutSearch">開始／重新搜尋</button>
            <button type="button" :disabled="!rackLayoutSearching" @click="cancelRackLayoutSearch()">取消搜尋</button>
            <button type="button" @click="clearRackLayoutPreview">清除候選預覽</button>
            <output role="status">{{ rackLayoutProgress }}</output>
            <small>分批借用原 RAF；每次最多一個取樣工作單元。快速結果不視為 PASS；未入完整掃掠者不宣稱安全。整體組合最多 4 組。環境缺失時一律不可執行。</small>
            <small>評分權重：Cargo PASS ×100、偏移 m ×−12、運輸距離 m ×−1、轉彎次數 ×−2、轉角 ° ×−0.01、有限外部淨空（上限 0.5 m）×5、周界交錯 ×−3。局部排名尚不計未驗證的運輸數值；整體結果另列。</small>
            <output v-for="(stat,id) in rackLayoutStats" :key="id">{{ id }}：總數 {{ stat.total }}；快速通過 {{ stat.quickPassed }}；完整 {{ stat.fullChecked }}／通過 {{ stat.fullPassed }}；未完整檢查 {{ stat.notFullyChecked }}；{{ stat.seconds.toFixed(1) }} s<br>{{ stat.rejectedAtQuick }}</output>
            <details v-for="id in ['J29','P5','C8']" :key="id">
              <summary>{{ id }} 最佳前三名／baseline 比較</summary>
              <div v-for="(row,index) in rackLayoutRows.filter(c=>c.slotId===id).slice(0,3)" :key="row.candidateId">
                <strong>#{{ index+1 }} {{ row.baseline ? 'baseline' : '候選' }} {{ row.candidateId }}</strong>
                <output>中心 ({{ row.candidateCenterX.toFixed(3) }}, {{ row.candidateCenterZ.toFixed(3) }})；貨架 yaw {{ (row.candidateWorldYaw*180/Math.PI).toFixed(0) }}°<br>進入 {{ (row.entryHeading*180/Math.PI).toFixed(0) }}°；偏移 {{ row.offsetM.toFixed(3) }} m；距工作站 {{ row.stationDistanceM.toFixed(3) }} m<br>Cargo {{ row.cargoPassCount }}/9 PASS；FAIL {{ row.cargoFailCount }}；未驗證 {{ row.cargoNotVerifiedCount }}<br>Rack 局部幾何 {{ row.geometryPassed ? 'PASS（離散近似）' : 'FAIL' }}；最終 {{ row.status }}／不可執行<br>內部（含允許接觸）{{ row.internalFitResult.status }}／{{ row.internalFitResult.minimumGapM === null ? '—' : (row.internalFitResult.minimumGapM*1000).toFixed(1)+' mm' }}；非接觸旋轉間隙 {{ row.internalFitResult.minimumNonContactGapM === null ? '—' : (row.internalFitResult.minimumNonContactGapM*1000).toFixed(1)+' mm' }}；進入間隙 {{ row.internalFitResult.entryGapM === null ? '—' : (row.internalFitResult.entryGapM*1000).toFixed(1)+' mm' }}；外部 {{ row.externalClearanceResult.status }}／{{ row.minimumExternalClearanceM === null ? '已列舉無外部障礙；不適用' : (row.minimumExternalClearanceM*1000).toFixed(1)+' mm' }}<br>銜接距離 {{ row.routeDistanceM?.toFixed(3) ?? '未驗證' }} m；轉彎 {{ row.routeTurnCount ?? '未驗證' }}<br>分數 {{ row.score.toFixed(2) }}；項目 {{ row.scoreDetails }}</output>
                <small>{{ row.reasons.join('；') }}；內部間隙不等於實際機械公差。ZONE_OVERLAP：{{ row.zoneOverlaps.map(z=>z.routeId).join('、') || '無' }}<br>阻擋任務 {{ row.blockedTaskIds.join('、') }}；路段 {{ row.collisionSegments.join('、') }}</small>
                <small v-for="hit in row.collisionDetails.slice(0,8)" :key="hit.phase+hit.obstacleId+hit.segment">GEOMETRY_COLLISION：{{ hit.phase }}／{{ hit.obstacleId }}／{{ (hit.penetrationM*1000).toFixed(2) }} mm</small>
                <button type="button" :disabled="!rackPreviewReady || rackLayoutSearching" @click="previewRackLayoutCandidate(row)">預覽候選</button>
              </div>
            </details>
            <strong>整體流程 H → J29 → P5 → C8 → H</strong>
            <small v-if="!rackLayoutCombinations.length">NOT_VERIFIED：尚無通過局部檢查的完整組合；不可將個別幾何 PASS 視為流程通過。</small>
            <div v-for="(combo,index) in rackLayoutCombinations" :key="index">
              <output>組合 {{ index+1 }}：{{ combo.status }}／不可執行<br>{{ combo.candidates.join(' → ') }}<br>綜合分數 {{ combo.score?.toFixed(2) ?? '—' }}；項目 {{ combo.scoreDetails }}<br>總距離 {{ combo.totalDistanceM?.toFixed(3) ?? '—' }} m；轉彎 {{ combo.turnCount ?? '—' }}／{{ combo.totalTurnDegrees ?? '—' }}°</output>
              <small v-for="leg in combo.legs" :key="leg.routeId">{{ leg.routeId }}／{{ leg.loadState }}／{{ leg.cargo }}：{{ leg.selected ? rackRoutePointText(leg.selected.points) : 'NOT_VERIFIED／無安全銜接' }}<br>外部 {{ leg.selected?.metrics.minimumClearanceM === null ? '已列舉無外部障礙' : leg.selected?.metrics.minimumClearanceM ?? '—' }}</small>
              <small>{{ combo.reasons.join('；') }}</small>
            </div>
            <small>圖例：灰＝原格位；紫＝候選貨架固定朝向；藍＝進入；青＝退出；綠＝組合運輸；橙＝主線保守區域交錯；紅＝碰撞取樣中心。</small>
          </div>
        </details>
        <details>
          <summary>候選布局沙盒模擬</summary>
          <div class="agv-panel">
            <strong>SANDBOX — 半透明青色 AGV／紫色貨架</strong>
            <small class="agv-warning">僅已建模幾何近似驗證，未通過實場安全驗證。正式物件保持原色；沙盒不寫入任務歷史、Dashboard 或 localStorage。</small>
            <small v-if="!rackSandboxOptions.length">尚未產生候選布局；不使用硬編碼路線。</small>
            <button type="button" :disabled="!rackPreviewReady || rackLayoutSearching || rackSandboxBusy" @click="optimizeForRackSandbox">執行三格位最佳化</button>
            <v-select v-model="rackSandboxSelection" :items="rackSandboxOptions" label="候選組合（預設排名最高）" density="compact" variant="outlined" hide-details :disabled="rackSandboxBusy" />
            <small>更換候選組合後，請先按「建立沙盒／重新診斷」。</small><v-switch v-model="rackSandboxDemoOnly" label="僅進行沙盒示範（明確接受實場尚未驗證）" density="compact" hide-details :disabled="rackSandboxBusy" base-color="white" color="blue" />
            <v-select v-model="rackSandboxSpeed" :items="[{title:'0.1 m/s',value:0.1},{title:'0.2 m/s',value:0.2},{title:'0.3 m/s',value:0.3}]" label="沙盒行駛速度" density="compact" variant="outlined" hide-details />
            <small>車體旋轉 90°/s；Lift {{ RACK_SANDBOX_LIFT_SPEED*1000 }} mm/s。沙盒車體旋轉，Lift 與貨架世界朝向固定。</small>
            <div class="agv-button-grid">
              <button type="button" :disabled="!rackPreviewReady || rackSandboxBusy || rackLayoutSearching || !rackSandboxOptions.length" @click="createRackSandbox">建立沙盒／重新診斷</button>
              <button type="button" :disabled="!rackSandboxCanStart" @click="beginRackSandbox">開始</button>
              <button type="button" :disabled="rackSandboxState.status!=='RUNNING'" @click="pauseRackSandbox">暫停</button>
              <button type="button" :disabled="rackSandboxState.status!=='PAUSED' || !rackPreviewReady" @click="resumeRackSandbox">繼續</button>
              <button type="button" :disabled="!['RUNNING','PAUSED'].includes(rackSandboxState.status) && !rackSandboxChecking" @click="stopRackSandbox">停止（保留畫面）</button>
              <button type="button" :disabled="!rackSandboxState.enabled || rackSandboxBusy || !rackPreviewReady" @click="resetRackSandbox">重設（僅沙盒）</button>
              <button type="button" :disabled="!rackSandboxState.enabled || rackSandboxBusy" @click="clearRackSandbox">清除沙盒</button>
              <button type="button" :disabled="!rackSandboxEvents.length" @click="exportRackSandboxCsv">匯出沙盒驗收 CSV</button>
            </div>
            <fieldset class="agv-sandbox-camera" aria-label="Rack Sandbox 鏡頭控制">
              <legend>Sandbox 鏡頭</legend>
              <label class="agv-sandbox-follow"><input type="checkbox" :checked="followRackSandboxAgv" :disabled="!rackSandboxCameraReady" @change="toggleRackSandboxFollow($event.target.checked)"> 跟隨 Sandbox AGV</label>
              <div class="agv-button-grid">
                <button type="button" :disabled="!rackSandboxCameraReady || rackSandboxState.totalDistanceM <= 0" @click="showRackSandboxRoute">Sandbox 全路線</button>
                <button type="button" :disabled="!rackSandboxCameraReady" @click="freeRackSandboxCamera">自由視角</button>
                <button v-for="slotId in ['J29','P5','C8']" :key="slotId" type="button" :disabled="!rackSandboxCameraReady" @click="focusRackSandboxSlot(slotId)">聚焦 {{ slotId }}</button>
              </div>
              <small>{{ !rackSandboxCameraReady ? '請先建立 Sandbox。' : followRackSandboxAgv ? '跟隨半透明 Sandbox AGV；拖曳、平移或滾輪操作會退出跟隨。' : '自由視角；站點視角只在附近納入實際 Sandbox AGV／貨架／料箱，不將遠處模型移至站點。' }}</small>
            </fieldset>

            <v-switch v-for="layer in [{key:'routes',title:'顯示候選路線'},{key:'slots',title:'顯示候選貨架位置'},{key:'hits',title:'顯示碰撞標記'}]" :key="layer.key" v-model="rackSandboxLayers[layer.key]" :label="layer.title" density="compact" hide-details :disabled="!rackSandboxState.enabled" />
            <output role="status">{{ rackSandboxMessage }}</output>
            <section class="agv-sandbox-monitor" aria-label="Rack Sandbox 即時監控">
              <strong>Rack Sandbox 即時監控</strong>
              <small v-if="!rackSandboxMonitor">狀態：未建立</small>
              <template v-else>
                <dl class="agv-metrics">
                  <dt>狀態</dt><dd>{{ rackSandboxMonitor.status }}{{ rackSandboxChecking ? '（診斷中）' : '' }}</dd>
                  <dt>當前階段</dt><dd>{{ rackSandboxMonitor.phase }}/8 · {{ rackSandboxMonitor.phaseName }}</dd>
                  <dt>子動作</dt><dd>{{ rackSandboxMonitor.subAction }}</dd>
                  <dt>目前／下一站</dt><dd>{{ rackSandboxMonitor.currentStation }}／{{ rackSandboxMonitor.nextStation }}</dd>
                  <dt>移動路程</dt><dd>{{ rackSandboxMonitor.distance }}/{{ rackSandboxMonitor.total }} m</dd>
                  <dt>移動進度</dt><dd>{{ rackSandboxMonitor.percent.toFixed(1) }}%</dd>
                  <dt>設定／實際速度</dt><dd>{{ Number(rackSandboxSpeed).toFixed(1) }}／{{ rackSandboxMonitor.speed }} m/s</dd>
                </dl>
                <progress :value="rackSandboxMonitor.percent" max="100" aria-label="Sandbox 移動進度"></progress>
                <strong>AGV</strong>
                <dl class="agv-metrics">
                  <dt>世界 X／Z</dt><dd>{{ rackSandboxMonitor.x }}／{{ rackSandboxMonitor.z }} m</dd>
                  <dt>車體世界 Yaw</dt><dd>{{ rackSandboxMonitor.yaw }}°</dd>
                  <dt>Lift</dt><dd>{{ rackSandboxMonitor.lift }} mm</dd>
                  <dt>貨架離地</dt><dd>{{ rackSandboxMonitor.rackRise }} mm</dd>
                  <dt>搬運貨架</dt><dd>{{ rackSandboxMonitor.rackState === 'carried' ? '是' : '否' }}</dd>
                </dl>
                <strong>Rack</strong>
                <dl class="agv-metrics">
                  <dt>ID／位置</dt><dd>{{ rackSandboxMonitor.rackId }}／{{ rackSandboxMonitor.rackSlot }}</dd>
                  <dt>狀態／世界 Yaw</dt><dd>{{ rackSandboxMonitor.rackState }}／{{ rackSandboxMonitor.rackYaw }}°</dd>
                  <dt>料箱</dt><dd>{{ rackSandboxMonitor.cargo }}</dd>
                </dl>
              </template>
              <small>路線：青色＝空車、綠色＝載架；淡色＝已完成、亮色＝未完成；目前階段加亮，黃色圓環＝Sandbox AGV。總長依候選路線計算（候選組合 1 預期 39.450 m）。進度只計移動距離，不計頂升、旋轉或換箱。</small>
            </section>
            <details open class="agv-sandbox-flow" aria-label="八階段搬運流程">
              <summary>八階段搬運流程（已完成 {{ rackSandboxFlow.completedCount }}/{{ rackSandboxFlow.totalPhases }}）</summary>
              <div class="agv-panel">
                <dl class="agv-metrics">
                  <dt>整體狀態</dt><dd>{{ rackSandboxMonitor?.status || '未建立' }}{{ rackSandboxChecking ? '（診斷中）' : '' }}</dd>
                  <dt>目前階段</dt><dd>{{ rackSandboxFlow.phase }}/{{ rackSandboxFlow.totalPhases }}</dd>
                  <dt>階段名稱</dt><dd>{{ rackSandboxFlow.currentTitle }}</dd>
                  <dt>目前子動作</dt><dd>{{ rackSandboxMonitor?.subAction || '等待建立／開始' }}</dd>
                  <dt>下一階段</dt><dd>{{ rackSandboxFlow.nextTitle }}</dd>
                  <dt>累計移動距離</dt><dd>{{ rackSandboxMonitor?.distance || '0.000' }}/{{ rackSandboxMonitor?.total || '待診斷' }} m</dd>
                  <dt>移動進度</dt><dd>{{ (rackSandboxMonitor?.percent || 0).toFixed(1) }}%</dd>
                </dl>
                <progress :value="rackSandboxMonitor?.percent || 0" max="100" aria-label="八階段整體移動進度"></progress>
                <ol class="agv-sandbox-flow-list">
                  <li v-for="phase in rackSandboxFlow.rows" :key="phase.phase" :class="'flow-' + phase.key" :aria-current="phase.current ? 'step' : null">
                    <span class="agv-sandbox-flow-icon" aria-hidden="true">{{ phase.icon }}</span>
                    <div><strong>{{ phase.phase }}. {{ phase.title }}</strong><span>{{ phase.text }}</span></div>
                  </li>
                </ol>
                <small>綠勾依階段完成事件判定；移動百分比只依實際路程計算，不以完成階段數替代。階段交界若停止或阻擋，已完成階段保留綠勾，未開始的階段維持待執行。</small>
              </div>
            </details>
            <details open class="agv-sandbox-payload" aria-label="搬運任務／貨架狀態監控">
              <summary>搬運任務／貨架狀態監控</summary>
              <div class="agv-panel">
                <small role="status">Sandbox 執行狀態：{{ rackSandboxTaskView.statusText }}</small>
                <small v-if="!rackSandboxTaskView.created">尚未建立 Sandbox</small>
                <small v-else-if="!rackSandboxPayloadMonitor">等待 Sandbox 模型世界姿態就緒。</small>
                <template v-else>
                  <dl class="agv-metrics">
                    <dt>Rack ID</dt><dd>{{ rackSandboxPayloadMonitor.rackId }}</dd>
                    <dt>所在位置</dt><dd>{{ rackSandboxPayloadMonitor.location }}</dd>
                    <dt>Rack 世界 X／Z</dt><dd>{{ rackSandboxPayloadMonitor.rackX }}／{{ rackSandboxPayloadMonitor.rackZ }} m</dd>
                    <dt>transport</dt><dd>{{ rackSandboxPayloadMonitor.transport }} · {{ rackSandboxPayloadMonitor.transportName }}</dd>
                    <dt>作業補充</dt><dd>{{ rackSandboxPayloadMonitor.operation }}</dd>
                    <dt>Rack 內料箱</dt><dd>{{ rackSandboxTaskView.rackCargoCode }} · {{ rackSandboxTaskView.rackCargoText }}</dd>
                    <dt>AGV 載運內容</dt><dd>{{ rackSandboxTaskView.agvLoadText }}</dd>
                    <dt>Lift 高度</dt><dd>{{ rackSandboxPayloadMonitor.liftMm }}/{{ rackSandboxPayloadMonitor.liftMaxMm }} mm</dd>
                    <dt>Lift 行程進度</dt><dd>{{ rackSandboxPayloadMonitor.liftPercent.toFixed(1) }}%</dd>
                    <dt>Rack 離地</dt><dd>{{ rackSandboxPayloadMonitor.riseMm }} mm</dd>
                    <dt>AGV 車體世界 Yaw</dt><dd>{{ rackSandboxPayloadMonitor.agvYaw }}°</dd>
                    <dt>Rack 世界 Yaw</dt><dd>{{ rackSandboxPayloadMonitor.rackYaw }}°</dd>
                    <dt>Sandbox AGV 搬運</dt><dd>{{ rackSandboxPayloadMonitor.carrying ? '是' : '否' }}</dd>
                  </dl>
                  <progress :value="rackSandboxPayloadMonitor.liftPercent" max="100" aria-label="Sandbox Lift 行程進度"></progress>
                  <small>位置由 Sandbox Rack 實際世界座標比對候選格位（容許誤差 0.01 m），離地高度扣除地面基準。Yaw 讀取 Sandbox 模型世界 quaternion，統一顯示 [-180°, 180°)。transport 與料箱保留原始模擬狀態。</small>
                </template>
              </div>
            </details>

            <template v-if="rackSandboxState.enabled"><small v-for="slot in rackSandboxState.layout" :key="slot.slotId">{{ slot.slotId }} ({{ slot.x.toFixed(3) }}, {{ slot.z.toFixed(3) }}) m；進入 {{ (slot.entryHeading*180/Math.PI).toFixed(0) }}°；貨架世界 yaw 0°</small>
              <details @toggle="sandboxRawDetailsOpen = $event.target.open"><summary>原始沙盒數值與安全診斷</summary>
              <output v-if="sandboxRawDetailsOpen">組合 {{ rackSandboxState.selectedCandidateId }}<br>狀態 {{ rackSandboxState.status }}{{ rackSandboxChecking ? '（重新診斷中）' : '' }}；Phase {{ rackSandboxState.activePhase }}/8<br>{{ rackSandboxState.activeAction }}；步驟 {{ rackSandboxState.activeSegmentIndex+1 }}；waypoint {{ rackSandboxState.currentWaypointIndex }}<br>AGV X/Z ({{ rackSandboxState.agvPosition.x.toFixed(3) }}, {{ rackSandboxState.agvPosition.z.toFixed(3) }}) m；方向 {{ (sandboxAngles(rackSandboxState.agvHeading)*180/Math.PI).toFixed(1) }}°<br>Lift {{ (rackSandboxState.liftOffsetM*1000).toFixed(1) }} mm；貨架離地 {{ (rackSandboxState.rackWorldPosition.y*1000).toFixed(1) }} mm<br>貨架 {{ rackSandboxState.rackSlotId || '運送中' }}／{{ rackSandboxState.rackTransport }}；yaw {{ rackSandboxState.rackWorldYaw.toFixed(1) }}°；料盒 {{ rackSandboxState.cargoType }}<br>貨架 X/Z ({{ rackSandboxState.rackWorldPosition.x.toFixed(3) }}, {{ rackSandboxState.rackWorldPosition.z.toFixed(3) }}) m<br>距離 {{ rackSandboxState.distanceTraveledM.toFixed(3) }}/{{ rackSandboxState.totalDistanceM.toFixed(3) }} m；經過 {{ rackSandboxState.elapsedSec.toFixed(1) }} s；目前 {{ rackSandboxState.currentSpeedMps.toFixed(2) }} m/s<br>安全：{{ rackSandboxState.diagnosis }}</output>
              </details>
              <small v-for="(warning,index) in rackSandboxState.warnings" :key="index" class="agv-warning">{{ warning }}</small>
              <small v-for="(reason,index) in rackSandboxState.blockingReasons" :key="index" class="agv-warning">{{ reason }}</small>
              <details><summary>沙盒暫存歷程（{{ rackSandboxEvents.length }}）</summary><small v-for="(event,index) in rackSandboxEvents" :key="index">{{ event.elapsedSec.toFixed(1) }} s／Phase {{ event.phase }}／{{ event.event }}／Lift {{ (event.liftOffsetM*1000).toFixed(1) }} mm／Rack yaw {{ event.rackWorldYaw.toFixed(1) }}°／{{ event.cargoType }}</small></details>
            </template>
          </div>
        </details>
        <details>
          <summary>頂升控制</summary>
          <div class="agv-panel">
            <div class="agv-button-grid">
              <button type="button" :disabled="rackControlProtected || !liftReady || queueOwnsTask || (operationMode === 'auto' && simulationBusy) || cargoBusy || liftHeightMm >= 60" @click="changeLift(10)">上升 10 mm</button>
              <button type="button" :disabled="rackControlProtected || !liftReady || queueOwnsTask || (operationMode === 'auto' && simulationBusy) || cargoBusy || liftHeightMm <= 0" @click="changeLift(-10)">下降 10 mm</button>
            </div>
            <button type="button" :disabled="rackControlProtected || !liftReady || queueOwnsTask || (operationMode === 'auto' && simulationBusy) || cargoBusy || liftHeightMm <= 0" @click="resetLift">下降至原位</button>
            <output>頂升高度 {{ liftHeightMm }} / 60 mm</output>
            <small v-if="liftWarning" class="agv-warning">{{ liftWarning }}</small>
          </div>
        </details>
        <details open>
          <summary>搬運任務</summary>
          <div class="agv-panel">
            <v-select :model-value="executionMode" :items="executionModes" item-title="title" item-value="value"
              label="任務執行模式" density="compact" variant="outlined" theme="dark" hide-details
              :disabled="rackControlProtected || simulationBusy || cargoBusy || queueOwnsTask" @update:model-value="changeExecutionMode" />
            <template v-if="executionMode === 'single'">
            <!-- This Vuetify version disables the entire Combobox menu with readonly.
                 VSelect keeps a fixed list and never accepts a custom task. -->
            <v-select
              :model-value="selectedTaskOption"
              :items="taskOptions"
              item-title="title"
              item-value="id"
              :item-props="taskItemProps"
              return-object
              :disabled="!controlReady || simulationBusy || cargoBusy"
              label="選擇任務"
              placeholder="請選擇可用任務"
              density="compact"
              variant="outlined"
              theme="dark"
              hide-details
              :menu-props="{ maxHeight: 400, contentClass: 'agv-task-menu' }"
              @update:model-value="selectTaskOption"
            />
            <small v-if="displayedTask">{{ displayedTask.stops.join(' → ') }}</small>
            <small v-if="!simulationBusy && !availableTasks.length" class="agv-warning">目前不在有效任務起點（H/A/F/G），沒有可開始的任務。</small>
            <div class="agv-button-grid">
              <button type="button" class="agv-primary" :disabled="rackControlProtected || !controlReady || simulationBusy || cargoBusy || !selectedTask || (operationMode === 'auto' && !cargoInitialized)" @click="startSimulation">開始</button>
              <button type="button" :disabled="!canPauseSimulation" @click="pauseSimulation">暫停</button>
              <button type="button" :disabled="rackControlProtected || simulationState !== 'paused' && !autoRecoveryRequired" @click="resumeSimulation">{{ autoRecoveryRequired ? '恢復中斷作業' : '繼續' }}</button>
              <button type="button" :disabled="!simulationBusy && !(simulationState === 'error' && activeOperationPlan)" @click="stopSimulation">停止</button>
            </div>
            </template>
            <template v-else>
              <v-select v-model="queueTaskToAdd" :items="queueTaskOptions" item-title="title" item-value="id"
                label="加入任務" density="compact" variant="outlined" theme="dark" hide-details
                :disabled="!canEditQueue" :menu-props="{ maxHeight: 400, contentClass: 'agv-task-menu' }" />
              <div class="agv-button-grid">
                <button type="button" :disabled="!canEditQueue || !getQueueTask(queueTaskToAdd)" @click="addQueueItem">加入佇列</button>
                <button type="button" :disabled="!canEditQueue" @click="restoreDefaultQueue">還原預設佇列</button>
              </div>
              <small>佇列任務數量：{{ queueItems.length }}。加入時保存該任務的起點／終點作業設定。</small>
              <button type="button" :disabled="!canEditQueue" @click="saveQueue">儲存佇列</button>
              <small v-if="queueStorageMessage" role="status">{{ queueStorageMessage }}</small>
              <small v-if="!queueOwnsTask" :class="{ 'agv-warning': !queueRouteValidation.valid }" role="status">{{ queueRouteValidation.message }}</small>
              <small v-else>執行中使用啟動時已驗證的佇列，編輯已鎖定。</small>
              <small>拖曳左側把手排序；鍵盤聚焦把手後按 Alt + ↑／↓ 排序。</small>
              <small v-if="queueOrderMessage" role="status" aria-live="polite">{{ queueOrderMessage }}</small>
              <ol class="agv-queue-list" aria-label="可編輯搬運任務佇列" @dragover.prevent @drop.prevent>
                <li v-for="(item, index) in queueItems" :key="item.uid"
                  :class="{ 'queue-current': queueOwnsTask && index === queueIndex, 'queue-done': index < queueCompletedCount,
                    'queue-dragging': queueDragUid === item.uid, 'queue-drop-before': queueDropUid === item.uid && !queueDropAfter,
                    'queue-drop-after': queueDropUid === item.uid && queueDropAfter }"
                  :aria-current="queueOwnsTask && index === queueIndex ? 'step' : null"
                  @dragover="overQueueItem($event, item.uid)" @drop="dropQueueItem($event, item.uid)">
                  <button type="button" class="agv-queue-icon agv-drag-handle" :disabled="!canEditQueue" :draggable="canEditQueue"
                    :aria-label="'拖曳排序第 ' + (index + 1) + ' 項；Alt 加上下方向鍵排序'" title="拖曳排序；Alt + ↑／↓"
                    @dragstart="startQueueDrag($event, item.uid)" @dragend="cancelQueueDrag" @keydown="keyQueueOrder($event, item.uid)">
                    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M7 3h3v3H7zm7 0h3v3h-3zM7 10h3v3H7zm7 0h3v3h-3zM7 17h3v3H7zm7 0h3v3h-3z" /></svg>
                  </button>
                  <div class="agv-queue-content">
                  <strong>{{ index < queueCompletedCount ? '✓ ' : '' }}{{ getQueueTask(item.taskId).name }}</strong>
                  <span>{{ getQueueTask(item.taskId).stops.join(' → ') }}</span><small>{{ item.description }}</small>
                  </div>
                  <button type="button" class="agv-queue-icon" :disabled="!canEditQueue" draggable="false"
                    :aria-label="'刪除第 ' + (index + 1) + ' 項 ' + getQueueTask(item.taskId).name" title="刪除此佇列項目"
                    @dragstart.prevent @click.stop="removeQueueItem(item.uid)">
                    <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M9 3h6l1 2h4v2H4V5h4zm-3 6h2v10h8V9h2v10a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2zm4 0h2v8h-2zm4 0h2v8h-2z" /></svg>
                  </button>
                </li>
              </ol>
              <dl class="agv-metrics">
                <dt>佇列狀態</dt><dd>{{ queueState }}</dd>
                <dt>目前任務</dt><dd>{{ queueCurrentTask ? queueCurrentTask.name : '—' }}</dd>
                <dt>佇列索引</dt><dd>{{ queueItems.length ? queueIndex + 1 : 0 }} / {{ queueItems.length }}</dd>
                <dt>已完成</dt><dd>{{ queueCompletedCount }} / {{ queueItems.length }}</dd>
              </dl>
              <div class="agv-button-grid">
                <button type="button" class="agv-primary" :disabled="rackControlProtected || queueOwnsTask || simulationBusy || cargoBusy" @click="startQueue">開始佇列</button>
                <button type="button" :disabled="!['running', 'waiting_product'].includes(queueState)" @click="pauseQueue">暫停</button>
                <button type="button" :disabled="rackControlProtected || queueState !== 'paused' && !(queueState === 'stopped' && autoRecoveryRequired)" @click="resumeQueue">{{ autoRecoveryRequired ? '恢復中斷作業' : '繼續' }}</button>
                <button type="button" :disabled="!queueOwnsTask && !simulationBusy && !cargoBusy" @click="stopQueue">停止</button>
              </div>
              <small v-if="operationMode !== 'auto'" class="agv-warning">任務佇列僅在自動貨物模式下可執行。</small>
              <small v-if="queueState === 'waiting_product'" role="status">等待成品準備完成，請在「貨物操作」按「成品準備完成」。</small>
              <small v-if="queueMessage" :class="{ 'agv-warning': queueState === 'error' || queueState === 'stopped' }" role="status">{{ queueMessage }}</small>
            </template>
            <progress :value="routeDistance" :max="displayedTask ? displayedTask.distance : 1" :aria-label="'任務進度 ' + routeProgress + '%'" />
            <output>{{ routeProgress }}% · 總距離 {{ displayedTask ? displayedTask.distance : '—' }} m</output>
            <small v-if="taskWarning" class="agv-warning" role="status">{{ taskWarning }}</small>
            <small>須位於任務起點；轉向 90°/秒，頂升保持不變。</small>
          </div>
        </details>
        <details open>
          <summary>貨物操作</summary>
          <div class="agv-panel">
            <v-select :model-value="operationMode" :items="operationModes" item-title="title" item-value="value"
              label="操作模式" density="compact" variant="outlined" theme="dark" hide-details
              :disabled="rackControlProtected || simulationBusy || cargoBusy || queueOwnsTask" @update:model-value="changeOperationMode" />
            <template v-if="operationMode === 'auto'">
              <v-select :model-value="startCargoOperation" :items="startOperationOptions" item-title="title" item-value="value"
                label="任務起點作業" density="compact" variant="outlined" theme="dark" hide-details
                :disabled="rackControlProtected || simulationBusy || cargoBusy || executionMode === 'queue'" @update:model-value="setCargoOperation('start', $event)" />
              <v-select :model-value="endCargoOperation" :items="endOperationOptions" item-title="title" item-value="value"
                label="任務終點作業" density="compact" variant="outlined" theme="dark" hide-details
                :disabled="rackControlProtected || simulationBusy || cargoBusy || executionMode === 'queue'" @update:model-value="setCargoOperation('end', $event)" />
              <small>設定依任務獨立保存；任務 1 預設終點取備料、任務 4 終點卸備料、任務 6 起點取成品並於終點卸貨。路過站點不觸發作業。未準備成品會停止並提示，不會自動生產。</small>
              <button v-if="simulationState === 'error' && activeOperationPlan && !autoRecoveryRequired" type="button"
                :disabled="rackControlProtected || cargoBusy || queueOwnsTask" @click="retryAutomaticOperation">重試目前到站作業</button>
            </template>
            <div class="agv-button-grid">
              <button type="button" :disabled="!canPickMaterial" @click="pickupCargo('material')">取備料</button>
              <button type="button" :disabled="!canDropMaterial" @click="unloadCargo('material')">卸備料</button>
              <button type="button" :disabled="!canPrepareProduct" @click="prepareProduct">成品準備完成</button>
              <button type="button" :disabled="!canPickProduct" @click="pickupCargo('product')">取成品</button>
              <button type="button" :disabled="!canDropProduct" @click="unloadCargo('product')">卸成品</button>
            </div>
            <dl class="agv-metrics">
              <dt>操作模式</dt><dd>{{ operationMode === 'auto' ? '自動' : '手動' }}</dd>
              <dt>自動作業階段</dt><dd>{{ automaticStage }}</dd>
              <dt>目前任務</dt><dd>{{ displayedTask ? displayedTask.name : '—' }}</dd>
              <dt>AGV 載貨</dt><dd>{{ pendingCargo ? '取貨中（未完成）' : carriedCargo ? '載貨中' : '空車' }}</dd>
              <dt>貨物種類</dt><dd>{{ (carriedCargo || pendingCargo) === 'material' ? '備料（藍色）' : (carriedCargo || pendingCargo) === 'product' ? '成品（橘色）' : '—' }}</dd>
              <dt>備料貨物</dt><dd>{{ materialCargoState }}</dd>
              <dt>成品貨物</dt><dd>{{ productCargoState }}{{ productReady ? '（已準備）' : '（尚未準備）' }}</dd>
              <dt>取卸貨動作</dt><dd>{{ cargoActionLabel }}</dd>
              <dt>頂升高度</dt><dd>{{ liftHeightMm.toFixed(0) }} mm</dd>
            </dl>
            <small role="status">{{ cargoAssetStatus }}</small>
            <small v-if="cargoAssetError" class="agv-warning" role="alert">{{ cargoAssetError }}</small>
            <small v-if="cargoWarning" class="agv-warning" role="status">{{ cargoWarning }}</small>
            <small v-if="operationMessage" role="status">{{ operationMessage }}</small>
            <small>取貨升至 60 mm，卸貨降至 0 mm。卸下後移至站點旁接駁位，避免與 AGV 交疊；成品須手動確認準備完成。僅為視覺模擬。</small>
          </div>
        </details>
        <details>
          <summary>速度設定 · {{ simulationSpeed.toFixed(1) }} m/s</summary>
          <div class="agv-panel">
            <v-select
              v-model="simulationSpeed"
              :items="speedItems"
              item-title="title"
              item-value="value"
              label="行走速度"
              density="compact"
              variant="outlined"
              theme="dark"
              hide-details
              :menu-props="{ maxHeight: 320, maxWidth: 'calc(100vw - 24px)' }"
            />
            <small>可在執行中調整，轉向速度維持 90°/秒。</small>
            <output>設定速度：{{ simulationSpeed.toFixed(1) }} m/s<br>目前實際速度：{{ actualSpeed.toFixed(1) }} m/s<br>行走狀態：{{ travelState }}</output>
            <small>真正轉彎前後各 1 m 限速 0.5 m/s。僅為 Three.js 視覺模擬，非實際 KUKA AGV 安全控制參數。</small>
          </div>
        </details>
        <details open>
          <summary>任務執行紀錄</summary>
          <div class="agv-panel">
            <v-select v-model="historyFilter" :items="historyFilterItems" item-title="title" item-value="value"
              label="歷史狀態篩選" density="compact" variant="outlined" theme="dark" hide-details />
            <small>保留任務 {{ historyTotals.count }} 筆 · 完成 {{ historyTotals.completed }} 筆 · 總距離 {{ historyTotals.distance.toFixed(3) }} m</small>
            <small>最多保留最新 200 筆任務／50 筆佇列；執行中為 running 快照。</small>
            <div class="agv-history-list">
              <button v-for="record in filteredTaskHistory" :key="record.recordId" type="button" @click="historySelection = record">
                {{ record.taskName }} · {{ record.status }}<br>{{ record.route.join(' → ') }}<br>
                {{ formatHistoryTime(record.startedAt) }} → {{ formatHistoryTime(record.endedAt) }}<br>
                經過 {{ record.durationSec.toFixed(1) }} s／有效 {{ record.activeSec.toFixed(1) }} s／{{ record.distanceM.toFixed(3) }} m
              </button>
            </div>
            <strong>佇列紀錄</strong>
            <div class="agv-history-list">
              <button v-for="record in filteredQueueHistory" :key="record.queueRunId" type="button" @click="historySelection = record">
                {{ record.queueRunId }} · {{ record.status }}<br>{{ record.taskIds.join(' → ') }}<br>
                {{ formatHistoryTime(record.startedAt) }} → {{ formatHistoryTime(record.endedAt) }}<br>
                {{ record.completedCount }} / {{ record.totalCount }} · {{ record.durationSec.toFixed(1) }} s
              </button>
            </div>
            <div v-if="historySelection" class="agv-history-detail">
              <button type="button" @click="historySelection = null">關閉詳情</button>
              <pre>{{ historyDetail(historySelection) }}</pre>
              <template v-if="historySelection.queueRunId && !historySelection.recordId">
                <strong>仍保留的子任務紀錄</strong>
                <button v-for="child in taskHistory.filter(record => record.queueRunId === historySelection.queueRunId)"
                  :key="child.recordId" type="button" @click="historySelection = child">{{ child.taskName }} · {{ child.status }}</button>
              </template>
            </div>
            <button type="button" :disabled="!historyCanClear" @click="clearHistory">清除歷史紀錄</button>
            <small v-if="historyMessage" role="status">{{ historyMessage }}</small>
          </div>
        </details>
        <details>
          <summary>聲光警報設定</summary>
          <div class="agv-panel">
            <v-switch :model-value="audioEnabled" label="行走提示音" color="primary" density="compact" hide-details
              @update:model-value="setAudioEnabled" />
            <v-slider :model-value="audioVolume" label="音量" :min="0" :max="100" :step="1" thumb-label hide-details
              @update:model-value="setAudioVolume" />
            <output>{{ audioStatus }} · 音量 {{ audioVolume }} / 100</output>
            <button v-if="audioEnabled && audioStatus !== '已開啟'" type="button" @click="unlockAudio">啟用瀏覽器音訊</button>
            <small v-if="audioStorageMessage" role="status">{{ audioStorageMessage }}</small>
            <v-switch :model-value="turnVoiceEnabled" label="轉彎語音提醒" color="primary" density="compact" hide-details
              @update:model-value="setTurnVoiceEnabled" />
            <v-slider :model-value="turnVoiceVolume" label="語音音量" :min="0" :max="100" :step="1" thumb-label hide-details
              @update:model-value="setTurnVoiceVolume" />
            <output>{{ turnVoiceStatus }} · 音量 {{ turnVoiceVolume }} / 100</output>
            <button v-if="turnVoiceEnabled" type="button" @click="unlockTurnVoice">啟用／重試轉彎語音</button>
            <small v-if="turnVoiceStorageMessage" role="status">{{ turnVoiceStorageMessage }}</small>
          </div>
        </details>
        <details open>
          <summary>狀態資訊</summary>
          <div class="agv-panel">
            <dl class="agv-metrics">
              <dt>狀態</dt><dd>{{ simulationState }}</dd>
              <dt>當前站點</dt><dd>{{ currentStation }}</dd>
              <dt>下一站</dt><dd>{{ nextStation }}</dd>
              <dt>路程</dt><dd>{{ routeDistance.toFixed(2) }} / {{ displayedTask ? displayedTask.distance : '—' }} m</dd>
              <dt>完成</dt><dd>{{ routeProgress }}%</dd>
              <dt>相機模式</dt><dd>{{ followRackSandboxAgv ? 'Sandbox 跟隨' : followAgv ? '正式 AGV 跟隨' : '自由' }}</dd>
              <dt>設定／實際速度</dt><dd>{{ simulationSpeed.toFixed(1) }} / {{ actualSpeed.toFixed(1) }} m/s</dd>
              <dt>行走狀態</dt><dd>{{ travelState }}</dd>
              <dt>行走警示燈</dt><dd>{{ warningLightsOn ? '亮起' : '熄滅' }}</dd>
              <dt>Root / Lift</dt><dd>{{ rootFound ? '已找到' : '未找到' }} / {{ liftFound ? '已找到' : '未找到' }}</dd>
            </dl>
            <small v-if="dimensions">長 X {{ dimensions.x }} × 寬 Z {{ dimensions.z }} × 高 Y {{ dimensions.y }} m</small>
            <small v-if="warning" class="agv-warning">{{ warning }}</small>
          </div>
        </details>
      </aside>
      </div>
    </div>
    <v-dialog v-model="dashboardOpen" max-width="1200" scrollable>
      <section class="agv-dashboard" aria-label="AGV 搬運效率 Dashboard">
        <header class="agv-dashboard-heading"><strong>AGV 搬運效率 Dashboard</strong><button type="button" @click="dashboardOpen = false">關閉</button></header>
        <p>唯讀歷史分析 · Asia/Taipei · 最多保留 200 筆任務／50 筆佇列。執行中數值依既有快照更新。</p>
        <div class="agv-dashboard-filters">
          <v-select v-model="dashboardPeriod" :items="dashboardPeriods" item-title="title" item-value="value" label="日期範圍"
            density="compact" variant="outlined" hide-details @update:model-value="refreshDashboardClock" />
          <template v-if="dashboardPeriod === 'custom'">
            <label>開始日期<input v-model="dashboardCustomStart" type="date"></label>
            <label>結束日期<input v-model="dashboardCustomEnd" type="date"></label>
          </template>
        </div>
        <p v-if="dashboardRange.error" role="alert" class="agv-dashboard-error">{{ dashboardRange.error }}</p>
        <template v-else>
          <p>{{ dashboardRange.startKey }} ～ {{ dashboardRange.endKey }}</p>
          <div class="agv-dashboard-kpis">
            <div v-for="kpi in dashboardStats.kpis" :key="kpi.label"><small>{{ kpi.label }}</small><strong>{{ kpi.value }}</strong></div>
          </div>
          <h3>每日任務趨勢</h3>
          <p>綠：completed · 橘：stopped · 紅：error／interrupted。長區間最多合併為 31 組，柱高採共同尺度。</p>
          <p v-if="!dashboardStats.settledCount">此日期範圍尚無已結算任務。</p>
          <div v-else class="agv-dashboard-trend">
            <div v-for="bucket in dashboardStats.trend" :key="bucket.start" :title="bucket.label">
              <div class="agv-dashboard-bars" role="img" :aria-label="bucket.label">
                <i v-for="(count, index) in bucket.counts" :key="index" :class="'bar-' + index"
                  :style="{ height: (count / dashboardStats.trendMax * 100) + '%' }" :title="String(count)"></i>
              </div><small>{{ bucket.start.slice(5) }}{{ bucket.end !== bucket.start ? '～' + bucket.end.slice(5) : '' }}</small>
            </div>
          </div>
          <h3>任務類型分析</h3>
          <div class="agv-dashboard-table"><table><thead><tr><th>任務</th><th>次數</th><th>完成</th><th>完成率</th><th>實際距離 m</th><th>平均有效 s</th><th>平均經過 s</th></tr></thead>
            <tbody><tr v-for="row in dashboardStats.types" :key="row.taskId"><td>{{ row.name }}</td><td>{{ row.count }}</td><td>{{ row.completed }}</td><td>{{ row.rate.toFixed(1) }}%</td><td>{{ row.distance.toFixed(3) }}</td><td>{{ row.activeAverage.toFixed(1) }}</td><td>{{ row.durationAverage.toFixed(1) }}</td></tr></tbody>
          </table></div>
          <h3>佇列效率分析</h3>
          <p>執行 {{ dashboardStats.queueSummary.count }} 次 · 完成 {{ dashboardStats.queueSummary.completed }} · 停止 {{ dashboardStats.queueSummary.stopped }} · 中斷／錯誤 {{ dashboardStats.queueSummary.failed }} · 執行中 {{ dashboardStats.queueSummary.running }} · 完成佇列平均 {{ dashboardStats.queueSummary.durationAverage.toFixed(1) }} s</p>
          <p>子任務距離只加總仍保留且由 taskRecordIds 關聯的紀錄，不加入上方任務距離 KPI。</p>
          <div class="agv-dashboard-table"><table><thead><tr><th>佇列 ID</th><th>開始時間</th><th>結果</th><th>完成／總數</th><th>子紀錄 保留／全部</th><th>已保留子任務距離 m</th></tr></thead>
            <tbody><tr v-for="row in dashboardStats.queues" :key="row.queueRunId"><td>{{ row.queueRunId }}</td><td>{{ formatHistoryTime(row.startedAt) }}</td><td>{{ row.status }}</td><td>{{ row.completedCount }} / {{ row.totalCount }}</td><td>{{ row.retainedCount }} / {{ row.taskRecordIds.length }}</td><td>{{ row.childDistance.toFixed(3) }}</td></tr>
              <tr v-if="!dashboardStats.queues.length"><td colspan="6">無佇列歷史</td></tr></tbody>
          </table></div>
          <h3>任務歷史明細</h3>
          <div class="agv-dashboard-filters">
            <v-select v-model="dashboardStatus" :items="dashboardStatusItems" item-title="title" item-value="value" label="明細狀態（不影響上方統計）" density="compact" variant="outlined" hide-details />
            <button type="button" :disabled="!dashboardDetails.length" @click="exportDashboardCsv">匯出 CSV</button>
          </div>
          <div class="agv-dashboard-table"><table><thead><tr><th>開始時間</th><th>任務 ID／名稱</th><th>模式</th><th>結果</th><th>實際距離 m</th><th>有效 s</th><th>經過 s</th><th>queueRunId</th></tr></thead>
            <tbody><tr v-for="row in dashboardDetails" :key="row.recordId"><td>{{ formatHistoryTime(row.startedAt) }}</td><td>{{ row.taskId }}／{{ row.taskName }}</td><td>{{ row.mode }}</td><td>{{ row.status }}</td><td>{{ row.distanceM.toFixed(3) }}</td><td>{{ row.activeSec.toFixed(1) }}</td><td>{{ row.durationSec.toFixed(1) }}</td><td>{{ row.queueRunId || '—' }}</td></tr>
              <tr v-if="!dashboardDetails.length"><td colspan="8">目前篩選無任務歷史</td></tr></tbody>
          </table></div>
        </template>
        <p v-if="dashboardMessage" role="status">{{ dashboardMessage }}</p>
      </section>
    </v-dialog>
  </section>
</template>


<script setup>
import { computed, onMounted, onBeforeUnmount, ref, watch, toRaw, onUnmounted } from 'vue';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { VSelect } from 'vuetify/components/VSelect';
import { VSwitch } from 'vuetify/components/VSwitch';
import { VSlider } from 'vuetify/components/VSlider';
import { VDialog } from 'vuetify/components/VDialog';

const container = ref(null);
const sidebarOpen = ref(true);
const speedOptions = [0.1, 0.2, 0.5, 0.8, 1.0, 1.5];
const speedItems = speedOptions.map(value => ({ value, title: `${value.toFixed(1)} m/s` }));
const status = ref('正在載入模型…');
const rootFound = ref(false);
const liftFound = ref(false);
const dimensions = ref(null);
const warning = ref('');
const controlReady = ref(false);
const followAgv = ref(false);
const warningLightsOn = ref(false);
const warningLightGroups = [];
let warningFaceMaterial = null;
let warningPoseReady = false;
let warningManualMotion = false;
const warningLastPosition = new THREE.Vector3();
const warningLastQuaternion = new THREE.Quaternion();
const warningCurrentPosition = new THREE.Vector3();
const warningCurrentQuaternion = new THREE.Quaternion();
const warningHaloCamera = new THREE.Vector3();
const warningHaloPosition = new THREE.Vector3();
const warningHaloNormal = new THREE.Vector3();
const warningHaloDirection = new THREE.Vector3();
const warningHaloRaycaster = new THREE.Raycaster();
let previousAgvWorldPosition = null;
let cameraFraming = null;
const simulationState = ref('idle');
const executionMode = ref('single');
const executionModes = [{ title: '單一任務', value: 'single' }, { title: '任務佇列', value: 'queue' }];
const queueState = ref('idle');
const queueIndex = ref(0);
const queueCompletedCount = ref(0);
const queueMessage = ref('');
const queueStorageKey = 'chumpower.agv.queue.v1';
const audioStorageKey = 'chumpower.agv.audio.v1';
const queueStorageMessage = ref('');
const audioStorageMessage = ref('');
const audioEnabled = ref(false);
const audioVolume = ref(35);
const audioStatus = ref('已關閉');
let audioContext = null;
let audioUnlockPromise = null;
let audioMaster = null;
let audioElapsed = 1;
let audioGeneration = 0;
const audioVoices = new Set();
const turnVoiceStorageKey = 'chumpower.agv.turnVoice.v1';
const turnVoiceEnabled = ref(true);
const turnVoiceVolume = ref(70);
const turnVoiceStatus = ref('等待行走');
const turnVoiceStorageMessage = ref('');
let turnVoiceAudio = null;
let turnVoiceReady = false;
let turnVoiceFailed = false;
let turnVoiceUnlocked = false;
let turnVoiceBlocked = false;
let turnVoiceWanted = false;
let turnVoicePlaying = false;
let turnVoicePriority = false;
let turnVoiceAttempted = false;
let turnVoiceGeneration = 0;
let turnVoicePending = null;
let turnVoiceIntervals = [];
const taskHistoryKey = 'chumpower.agv.history.tasks.v1';
const queueHistoryKey = 'chumpower.agv.history.queues.v1';
const taskHistory = ref([]);
const queueHistory = ref([]);
const historyMessage = ref('');
const historyFilter = ref('all');
const historySelection = ref(null);
const dashboardOpen = ref(false);
const dashboardPeriod = ref('today');
const dashboardNow = ref(Date.now());
const dashboardCustomStart = ref('');
const dashboardCustomEnd = ref('');
const dashboardStatus = ref('all');
const dashboardMessage = ref('');
const RACK_CONFIG = Object.freeze({ length: 1.10, width: 0.80, height: 0.45, legSize: 0.04, frameThickness: 0.035,
  liftClearance: 0.06, liftContactY: 0.290, liftPadThickness: 0.012, liftBarWidth: 0.05, liftBarOffset: 0.24,
  rotationMargin: 0.10, approachMargin: 0.10 });
const RACK_SLOTS = Object.freeze({
  J29: Object.freeze({ name: '備料區貨架', station: 'A', x: 0.5, z: -1.0, approachX: 1, approachZ: 0 }),
  P5: Object.freeze({ name: '組裝區貨架', station: 'F', x: 5.0, z: -13.0, approachX: 0, approachZ: -1 }),
  C8: Object.freeze({ name: '成品區貨架', station: 'G', x: -1.5, z: -11.5, approachX: 0, approachZ: -1 }),
});
const rackHelpersEnabled = ref(true);
const rackPreviewSlot = ref('');
const rackPathPreviewEnabled = ref(false);
const rackGroundReport = ref(null);
const rackEntities = ref([]);
const rackEntity = computed(() => rackEntities.value.find(rack => rack.id === 'RACK_001') || null);
const rackOccupancySnapshot = computed(() => deriveRackOccupancy(rackEntities.value));
const rackOccupancySignature = computed(() => JSON.stringify(rackOccupancySnapshot.value));
// Memory-only safety boundary. No acquisition API: F1-B1 still refuses every Rack task.
const rackControl = ref({ ownerTaskId: null, recoveryRequired: false, interrupted: false, conflictHandled: false, message: '' });
const rackControlProtected = computed(() => !!rackControl.value.ownerTaskId || rackControl.value.recoveryRequired || rackControl.value.interrupted
  || !controlReady.value || !liftReady.value || !cargoInitialized.value
  || !Array.isArray(rackEntities.value) || rackEntities.value.length !== 1
  || !validPendingRackControlCargo() || rackControlPhysicalRisk().confirmed || rackControlPhysicalRisk().unknown);

const cargoSafetyStateRevision = ref(0);
const cargoRouteSafetyReports = ref([]);
const cargoExecutionSafety = ref(null);
const cargoSafetyMessage = ref('');
const cargoRouteSafetyRows = computed(() => Object.values(tasks).map(task => {
  const cached = cargoRouteSafetyReports.value.find(row => row.taskId === task.id && row.checkedAtStateRevision === cargoSafetyStateRevision.value);
  const current = cargoExecutionSafety.value?.taskId === task.id && cargoExecutionSafety.value.checkedAtStateRevision === cargoSafetyStateRevision.value ? cargoExecutionSafety.value : null;
  return cached || (current ? { ...current, routeName: task.stops.join('→') } : { taskId: task.id, routeName: task.stops.join('→'), status: 'NOT_VERIFIED',
    allowed: false, minimumClearanceM: null, affectedSegments: [], blockingReasons: ['等待有效快照；開始／繼續入口會重新檢查。'] });
}));
const rackExecutionSafetyRows = computed(() => Object.keys(RACK_SLOTS).map(slotId => {
  const report = rackSafetyReports.value[slotId], gate = canExecuteRackOperation(slotId, 'all', report);
  const phase = name => !report || report.stale ? 'NOT_VERIFIED' : report.results.some(r => r.scenario === name && r.status === 'FAIL') ? 'FAIL'
    : report.results.some(r => r.scenario === name && r.status === 'PASS') ? 'PASS（幾何近似）' : 'NOT_VERIFIED';
  return { slotId, ...gate, enterStatus: phase('enter'), exitStatus: phase('exit'), rotateStatus: phase('rotate') };
}));
let activeCargoSafetyApproval = null;
let cargoSafetyObservedObjects = [];
let cargoSafetyQueueBoundary = false;
let cargoSafetyPendingCheckpoint = null;
const legacyCargoBeforeRack = ref(null);
const j29CargoChecks = computed(() => rackChecks.value.find(row => row.id === 'J29')?.diagnostics
  .filter(check => ['等待點／已建模障礙', '進出走廊／已建模障礙'].includes(check.name)) || []);
const rackRotationAngle = ref(0);
const rackRotationReport = ref(null);
let rackRotationHelpers = null;
let rackPoseBaseline = null;
let rackBodyBoxes = [];
const rackRotationDiagnostics = new Map();
const rackSafetySlot = ref('J29');
const rackSafetyScenario = ref('all');
const rackSafetyScenarios = [{ title: '全部', value: 'all' }, { title: '空車進入', value: 'enter' }, { title: '中心旋轉', value: 'rotate' }, { title: '退出（C8 空車）', value: 'exit' }, { title: '既有主路線', value: 'main' }];
const rackSafetyLayerOptions = [{ title: '顯示進入路徑', value: 'entry' }, { title: '顯示退出路徑', value: 'exit' }, { title: '顯示碰撞位置', value: 'hits' }, { title: '顯示主路線交錯區域', value: 'zones' }, { title: '顯示候選與銜接路線', value: 'plans' }];
const rackSafetyLayers = ref({ entry: false, exit: false, hits: false, zones: false, plans: false });
const rackSafetyReports = ref({});
const rackRoutePlans = ref({});
const rackRouteType = ref('full');
const rackRouteTypes = [{ title: '原有主路線', value: 'original' }, { title: '候選繞行路徑', value: 'bypass' }, { title: '貨架進入路線', value: 'entry' }, { title: '貨架退出路線', value: 'exit' }, { title: '完整銜接路線', value: 'full' }];
const rackRoutePlan = computed(() => rackSafetyReport.value?.routePlan || null);
const rackRouteComparisons = computed(() => {
  const p = rackRoutePlan.value; if (!p) return [];
  return [...p.bypassCandidates.map(r => ({ id: r.routeId, original: r.originalDistanceM, selected: r.selected, status: r.selected ? 'PASS' : 'FAIL', attempts: r.candidates })),
    ...[p.inboundConnector, p.outboundConnector].map(r => ({ ...r, original: Math.hypot(r.to.x - r.from.x, r.to.z - r.from.z), attempts: r.candidates }))];
});
const rackSafetyReport = computed(() => rackSafetyReports.value[rackSafetySlot.value] || null);
const rackSafetyVisibleResults = computed(() => rackSafetyReport.value?.results.filter(r => rackSafetyScenario.value === 'all' || r.scenario === rackSafetyScenario.value || r.scenario === 'all') || []);
const rackSafetyGate = computed(() => canExecuteRackOperation(rackSafetySlot.value, 'all', rackSafetyReport.value));
let rackSafetyHelpers = null;
let rackSafetyRevision = 0;
const rackDiagnosticNote = ref('');
const rackChecks = ref([]);
const rackGeometryReport = ref(null);
const rackWarning = ref('');
const rackPreviewOptions = [{ title: '不顯示預覽', value: '' }, ...Object.entries(RACK_SLOTS).map(([value, slot]) => ({ title: `${value} ${slot.name}`, value }))];
let rackRoot = null;
const rackControlModels = new Set();
let rackControlModelEstablished = false;
let firstRootPlacementAttempted = false;
let firstRootPlacementPermit = null;
let rackId = 'RACK_001';
let rackSlotId = 'J29';
let rackDimensions = null;
let rackLiftAnchor = null;
let rackCargoAnchor = null;
let rackSlotMarkers = null;
let rackHelpers = null;
let rackPreviewRoot = null;
let rackPathHelpers = null;
let rackMeasuredBounds = null;
let rackMeasuredLiftBounds = null;
let rackMeasuredBodyBounds = null;
const dashboardPeriods = [{ title: '今日', value: 'today' }, { title: '最近 7 天', value: '7' }, { title: '最近 30 天', value: '30' }, { title: '自訂日期', value: 'custom' }];
let dashboardCsvUrl = null;
const historyStatuses = ['completed', 'stopped', 'error', 'interrupted'];
const historyFilterItems = [{ title: '全部狀態', value: 'all' }, ...historyStatuses.map(value => ({ title: value, value }))];
const filteredTaskHistory = computed(() => taskHistory.value.filter(record => historyFilter.value === 'all' || record.status === historyFilter.value));
const filteredQueueHistory = computed(() => queueHistory.value.filter(record => historyFilter.value === 'all' || record.status === historyFilter.value));
const historyTotals = computed(() => ({ count: taskHistory.value.length,
  completed: taskHistory.value.filter(record => record.status === 'completed').length,
  distance: taskHistory.value.reduce((sum, record) => sum + record.distanceM, 0) }));
const historyCanClear = computed(() => !taskHistory.value.some(record => record.status === 'running')
  && !queueHistory.value.some(record => record.status === 'running')
  && !simulationBusy.value && !cargoBusy.value && !queueOwnsTask.value);
let activeTaskHistoryId = null;
let activeQueueHistoryId = null;
let historySerial = 0;
let historySnapshotAt = 0;
let historyFrame = null;
const queueItems = ref([]);
const queueTaskToAdd = ref('task1');
const queueDragUid = ref(null);
const queueDropUid = ref(null);
const queueDropAfter = ref(false);
const queueOrderMessage = ref('');
let queueDragSnapshot = null;
let queueItemSerial = 0;
let queueRunPlan = [];
let queueActiveUid = null;
let queueWaitPhase = null;
const canEditQueue = computed(() => ['idle', 'completed', 'stopped'].includes(queueState.value)
  && ['idle', 'completed'].includes(simulationState.value) && !simulationBusy.value
  && !cargoBusy.value && !pendingCargo.value && !autoRecoveryRequired.value && !rackControlProtected.value);
const queueRouteValidation = computed(() => validateQueueRoute(queueItems.value, rootWorldXZ.value));
const queueCurrentTask = computed(() => getQueueTask(queueItems.value[queueIndex.value]?.taskId));
const queueOwnsTask = computed(() => ['running', 'waiting_product', 'paused', 'error'].includes(queueState.value));
let queueCommand = false;
let queueAwaitingTask = false;
let queuePausedFrom = null;

const operationMode = ref('manual');
const operationModes = [{ title: '手動模式', value: 'manual' }, { title: '自動模式', value: 'auto' }];
const startCargoOperation = ref('none');
const endCargoOperation = ref('none');
const startOperationOptions = [{ title: '不執行貨物操作', value: 'none' }, { title: '在起點取貨（A 備料／F 成品）', value: 'pickup' }];
const endOperationOptions = [{ title: '不執行貨物操作', value: 'none' }, { title: '在終點卸貨（F 備料／G 成品）', value: 'unload' }, { title: '在終點取貨（A 備料／F 成品）', value: 'pickup' }];
const activeOperationPlan = ref(null);
const operationMessage = ref('');
const autoRecoveryRequired = ref(false);
const pendingCargo = ref(null);
let operationCheckpoint = 'start';
let pausedSimulationState = null;
let automaticCargoOwned = false;
let stopAfterCargo = false;
const simulationBusy = computed(() => ['running', 'paused', 'preparing', 'lifting', 'lowering'].includes(simulationState.value)
  || autoRecoveryRequired.value);
const canPauseSimulation = computed(() => ['running', 'preparing', 'lifting', 'lowering'].includes(simulationState.value));
const automaticStage = computed(() => operationMode.value === 'auto'
  ? (simulationState.value === 'running' ? 'moving' : simulationState.value) : '手動操作');
const cargoAction = ref('idle');
const cargoBusy = computed(() => cargoAction.value !== 'idle');
const materialCargoState = ref('waiting');
const productCargoState = ref('waiting');
const productReady = ref(false);
const carriedCargo = ref(null);
const cargoInitialized = ref(false);
const cargoWarning = ref('');
const cargoAssetStatus = ref('等待 AGV 平台就緒');
const cargoAssetError = ref('');
let cargoLoadStarted = false;
let cargoTemplate = null;
const cargoModelCenter = new THREE.Vector3();
const cargoActionLabel = computed(() => ({ idle: '無', pickupMaterial: '取備料／頂升中',
  unloadMaterial: '卸備料／下降中', pickupProduct: '取成品／頂升中', unloadProduct: '卸成品／下降中' })[cargoAction.value]);
let cargoMeshes = {};
let cargoHeight = 0.22;
let cargoBoxGeometry = null;
let cargoBoxTexture = null;
let cargoLiftY = 0;
const cargoControlsReady = computed(() => !rackControlProtected.value && controlReady.value && liftReady.value && cargoInitialized.value
  && !simulationBusy.value && !cargoBusy.value);
const canPickMaterial = computed(() => operationMode.value === 'manual' && cargoControlsReady.value && taskStartStation.value === 'A'
  && !carriedCargo.value && materialCargoState.value === 'waiting');
const canDropMaterial = computed(() => operationMode.value === 'manual' && cargoControlsReady.value && taskStartStation.value === 'F' && carriedCargo.value === 'material');
const canPrepareProduct = computed(() => cargoControlsReady.value && (!queueOwnsTask.value || queueState.value === 'waiting_product')
  && taskStartStation.value === 'F'
  && !carriedCargo.value && !productReady.value && productCargoState.value === 'waiting');
const canPickProduct = computed(() => operationMode.value === 'manual' && cargoControlsReady.value && taskStartStation.value === 'F'
  && !carriedCargo.value && productReady.value && productCargoState.value === 'waiting');
const canDropProduct = computed(() => operationMode.value === 'manual' && cargoControlsReady.value && taskStartStation.value === 'G' && carriedCargo.value === 'product');
const manualReady = computed(() => !rackControlProtected.value && controlReady.value && !simulationBusy.value && !cargoBusy.value && !queueOwnsTask.value);
const rackPreviewReady = computed(() => controlReady.value && simulationState.value === 'idle'
  && !simulationBusy.value && !cargoBusy.value && !queueOwnsTask.value && !!rackGeometryReport.value);
const simulationSpeed = ref(0.2);
const actualSpeed = ref(0);
const travelState = ref('停止');
const turnSpeedLimit = 0.5;
const turnSlowDistance = 1;
let routeTurns = [];
const stations = {
  H: { x: 0, z: 0, name: '充電站' },
  A: { x: 0, z: -1, name: '備料區' },
  B: { x: 0, z: -11, name: '路線交會點' },
  C: { x: 0, z: -14, name: '轉彎點' },
  D: { x: 6, z: -14, name: '轉彎點' },
  E: { x: 6, z: -12.5, name: '轉彎點' },
  F: { x: 5, z: -12.5, name: '組裝區' },
  G: { x: -1.5, z: -11, name: '成品區' },
};
const layoutEdges = [['H', 'A'], ['A', 'B'], ['B', 'C'], ['C', 'D'], ['D', 'E'], ['E', 'F'], ['B', 'G']];
const taskStops = [
  ['H', 'A'], ['H', 'A', 'B', 'C', 'D', 'E', 'F'], ['H', 'A', 'B', 'G'],
  ['A', 'B', 'C', 'D', 'E', 'F'], ['A', 'B', 'G'], ['F', 'E', 'D', 'C', 'B', 'G'],
  ['F', 'E', 'D', 'C', 'B', 'A', 'H'], ['G', 'B', 'A', 'H'], ['A', 'H'],
];
const tasks = Object.fromEntries(taskStops.map((stops, index) => {
  const id = 'task' + (index + 1);
  const distance = stops.slice(1).reduce((total, station, i) => total
    + Math.hypot(stations[station].x - stations[stops[i]].x, stations[station].z - stations[stops[i]].z), 0);
  // Each task owns its operation settings; never inherit another task's endpoint pickup.
  const cargoOperations = ({ task1: { start: 'none', end: 'pickup' },
    task4: { start: 'none', end: 'unload' }, task6: { start: 'pickup', end: 'unload' } })[id]
    || { start: 'none', end: 'none' };
  return [id, { id, name: '任務 ' + (index + 1), stops, distance, cargoOperations }];
}));
// Queue-only registration: never add Rack routes to the nine Cargo tasks.
const rackCycleTask = Object.freeze({
  id: 'RACK_CYCLE_001', kind: 'rack', name: 'Rack 循環搬運（尚未開放執行）', rackId: 'RACK_001',
  sourceSlotId: 'J29', exchangeSlotId: 'P5', destinationSlotId: 'C8', returnStationId: 'H',
  stops: Object.freeze(['H', 'J29', 'P5', 'C8', 'H']),
});
if (Object.hasOwn(tasks, rackCycleTask.id)) throw new Error('Rack 任務 ID 與 Cargo 任務衝突');
const queueTaskDefinitions = Object.freeze({ ...tasks, [rackCycleTask.id]: rackCycleTask });
const queueTaskOptions = computed(() => [
  ...taskOptions.value,
  { id: rackCycleTask.id, title: `${rackCycleTask.id}：H → J29 → P5 → C8 → H（僅註冊，禁止執行）` },
]);
queueItems.value = ['task1', 'task4', 'task6', 'task8'].map(createQueueItem);
const stationTolerance = 0.01;
const rootWorldXZ = ref(null);
const taskStartStation = computed(() => {
  const position = rootWorldXZ.value;
  return position ? ['H', 'A', 'F', 'G'].find(id => Math.hypot(position.x - stations[id].x,
    position.z - stations[id].z) <= stationTolerance) || null : null;
});
const availableTasks = computed(() => Object.values(tasks).filter(task => task.stops[0] === taskStartStation.value));
const selectedTaskId = ref('task1');
const activeTaskId = ref('');
const selectedTask = computed(() => tasks[selectedTaskId.value] || null);
const taskOptions = computed(() => Object.values(tasks).map(task => ({
  ...task,
  title: `${task.name}：${task.stops.join(' → ')}（${task.distance.toFixed(1)} m）`,
})));
const selectedTaskOption = computed(() => taskOptions.value.find(task => task.id === selectedTaskId.value) || null);
const displayedTask = computed(() => tasks[activeTaskId.value] || selectedTask.value);
const stationNames = computed(() => displayedTask.value?.stops || []);
const taskWarning = ref('');
const currentStation = computed(() => {
  if (!controlReady.value) return '—';
  const entry = Object.entries(stations).find(([, point]) => Math.hypot(Number(pose.value.x) - point.x, Number(pose.value.z) - point.z) < 0.005);
  return entry ? entry[0] + ' ' + entry[1].name : '途中';
});
const nextStation = computed(() => {
  if (simulationState.value === 'completed') return '—';
  if (simulationState.value === 'idle' && routeDistance.value === 0) {
    return stationNames.value[currentStation.value.startsWith(stationNames.value[0] + ' ') ? 1 : 0] || '—';
  }
  return stationNames.value[stationIndex.value + 1] || '—';
});
const stationIndex = ref(0);
const routeDistance = ref(0);
const routeProgress = computed(() => displayedTask.value ? (routeDistance.value / displayedTask.value.distance * 100).toFixed(1) : '0.0');
let routePoints = [];
let routeLine = null;
const stationLabels = [];
let previousFrameTime = null;
const turnRate = Math.PI / 2;
const liftReady = ref(false);
const liftHeightMm = ref(0);
const liftWarning = ref('');
let liftNode = null;
let initialLiftPosition = null;
const pose = ref({ x: '0.000', z: '0.000', heading: '0.0' });
let agvRoot = null;
let initialPosition = null;
let initialQuaternion = null;
let initialForward = null;
// Blender Z-up -> glTF Y-up maps (x,y,z) to (x,z,-y): local +X stays +X.
const localForward = new THREE.Vector3(1, 0, 0);
const worldUp = new THREE.Vector3(0, 1, 0);
let scene, camera, renderer, controls, observer, model, grid;
let animationId = null;
let disposed = false;
let fitted = false;
let viewerWidth = 0;
let viewerHeight = 0;
const size = new THREE.Vector3();
const center = new THREE.Vector3();

watch(canEditQueue, allowed => { if (!allowed) cancelQueueDrag(); }, { flush: 'sync' });
watch(rackPreviewReady, ready => { if (!ready) { setRackPreview(''); clearRackSafetyPreview(); rackSafetyReports.value = Object.fromEntries(Object.entries(rackSafetyReports.value).map(([id, r]) => [id, { ...r, stale: true }])); } }, { flush: 'sync' });
watch(simulationSpeed, () => {
  clearRackSafetyPreview();
  rackSafetyReports.value = Object.fromEntries(Object.entries(rackSafetyReports.value).map(([id, r]) => [id, { ...r, stale: true }]));
});
watch([() => rootWorldXZ.value?.x, () => rootWorldXZ.value?.z, () => pose.value.heading, liftHeightMm,
  () => rackEntity.value?.revision, materialCargoState, productCargoState], () => {
  if (!Object.values(rackSafetyReports.value).some(report => !report.stale)) return;
  clearRackSafetyPreview();
  rackSafetyReports.value = Object.fromEntries(Object.entries(rackSafetyReports.value).map(([id, r]) => [id, { ...r, stale: true }]));
}, { flush: 'sync' });
watch([rackOccupancySignature, materialCargoState, productCargoState, productReady, carriedCargo, pendingCargo], () => {
  cargoSafetyStateRevision.value++; cargoRouteSafetyReports.value = [];
  rackSafetyReports.value = Object.fromEntries(Object.entries(rackSafetyReports.value).map(([id, report]) => [id, { ...report, stale: true }]));
  clearRackSafetyPreview();
}, { flush: 'sync' });
watch(cargoInitialized, ready => { if (ready && rackRoot) { refreshRackDiagnostics();
  cargoRouteSafetyReports.value = diagnoseActiveCargoRoutes();
} });
watch([rackOccupancySignature, materialCargoState, productCargoState, productReady, carriedCargo, pendingCargo], () => {
  if (!disposed && cargoInitialized.value) cargoRouteSafetyReports.value = diagnoseActiveCargoRoutes();
}, { flush: 'post' });

function createInitialRackEntity(groundY, contactTravelM, cargo = 'blue') {
  const slot = RACK_SLOTS.J29, q = new THREE.Quaternion().setFromAxisAngle(worldUp, rackHeading(slot));
  return { id: 'RACK_001', slotId: 'J29', transport: 'grounded', cargo, carrierId: null,
    worldPosition: { x: slot.x, y: groundY, z: slot.z }, worldQuaternion: { x: q.x, y: q.y, z: q.z, w: q.w },
    worldYaw: THREE.MathUtils.radToDeg(rackHeading(slot)), liftOffsetM: 0, revision: 0, groundY, contactTravelM };
}

function rackStateValid(rack) {
  return !!rack && rack.id === 'RACK_001' && ['grounded', 'carried'].includes(rack.transport)
    && ['none', 'blue', 'orange'].includes(rack.cargo)
    && [rack.worldPosition?.x, rack.worldPosition?.y, rack.worldPosition?.z, rack.groundY, rack.contactTravelM,
      rack.worldYaw, rack.liftOffsetM, rack.worldQuaternion?.x, rack.worldQuaternion?.y, rack.worldQuaternion?.z, rack.worldQuaternion?.w].every(Number.isFinite)
    && Number.isInteger(rack.revision) && rack.revision >= 0 && rack.liftOffsetM >= 0 && rack.liftOffsetM <= 0.06
    && Math.abs(rack.worldPosition.y - rack.groundY - rack.liftOffsetM) <= 1e-6
    && Math.abs(Math.hypot(rack.worldQuaternion.x, rack.worldQuaternion.y, rack.worldQuaternion.z, rack.worldQuaternion.w) - 1) < 1e-5
    && rack.contactTravelM > 0 && rack.contactTravelM < 0.06
    && (rack.transport === 'grounded' ? !!RACK_SLOTS[rack.slotId] && rack.carrierId === null && rack.liftOffsetM === 0 : rack.slotId === null && rack.carrierId === 'AGV_001');
}

function rackAligned(position, target) {
  return !!position && [position.x, position.z].every(Number.isFinite)
    && Math.hypot(position.x - target.x, position.z - target.z) <= 0.01 + 1e-9;
}

// Pure guards and reducers. These are not wired to UI, RAF or the task executor.
function canPickupRack(rack, agvState, entities = []) {
  let reason = '';
  if (!rackStateValid(rack) || rack.transport !== 'grounded') reason = '只有合法 grounded 貨架可頂升';
  else if (agvState?.id !== 'AGV_001' || agvState.busy !== false || agvState.carriedCargo !== null) reason = 'AGV 必須就緒且沒有獨立料盒作業';
  else if (agvState.carriedRackId !== null || entities.some(r => r.transport === 'carried' && r.carrierId === agvState.id)) reason = '同一 AGV 同時只能承載一座貨架';
  else if (!rackAligned(rack.worldPosition, RACK_SLOTS[rack.slotId]) || !rackAligned(agvState.position, rack.worldPosition)) reason = 'AGV／貨架未在同一格位對齊（0.01 m）';
  else if (Math.abs(rack.worldPosition.y - rack.groundY) > 0.001) reason = '貨架尚未落地';
  return { allowed: !reason, reason };
}

function canDropRack(rack, slotId, agvState) {
  let reason = '';
  if (!rackStateValid(rack) || rack.transport !== 'carried') reason = '只有 carried 貨架可以放下';
  else if (!RACK_SLOTS[slotId]) reason = '未知貨架格位';
  else if (agvState?.id !== rack.carrierId || agvState.busy !== false || agvState.carriedCargo !== null || agvState.carriedRackId !== rack.id) reason = 'AGV 與貨架承載關係不符';
  else if (!rackAligned(rack.worldPosition, RACK_SLOTS[slotId]) || !rackAligned(agvState.position, rack.worldPosition)) reason = '尚未實際運送並對齊目的格位，不得直接改 slotId';
  else if (!Number.isFinite(agvState.liftTravelM) || agvState.liftTravelM < 0 || agvState.liftTravelM > rack.contactTravelM + 0.001) reason = '放下前須降至接觸高度以下';
  else if (rack.liftOffsetM > 0.001 || Math.abs(rack.worldPosition.y - rack.groundY) > 0.001) reason = '貨架姿態仍離地，須先計算並完成下降';
  return { allowed: !reason, reason };
}

function canChangeRackCargo(rack, nextCargo, stationId) {
  const slotId = RACK_SLOTS[stationId] ? stationId : Object.keys(RACK_SLOTS).find(id => RACK_SLOTS[id].station === stationId);
  let reason = '';
  if (!rackStateValid(rack) || rack.transport !== 'grounded' || rack.slotId !== slotId || !rackAligned(rack.worldPosition, RACK_SLOTS[slotId])) reason = '貨架必須落地且位於正確格位';
  else if (!(slotId === 'J29' && rack.cargo === 'none' && nextCargo === 'blue')
    && !(slotId === 'P5' && ((rack.cargo === 'blue' && nextCargo === 'none') || (rack.cargo === 'none' && nextCargo === 'orange')))
    && !(slotId === 'C8' && rack.cargo === 'orange' && nextCargo === 'none')) reason = '此格位不允許這個料盒轉換（需先取下再放入）';
  return { allowed: !reason, reason };
}

function computeCarriedRackPose(rack, agvPose, liftTravelM) {
  if (!rackStateValid(rack) || rack.transport !== 'carried' || agvPose?.id !== rack.carrierId
    || !rackAligned(agvPose.position, agvPose.position) || !Number.isFinite(liftTravelM) || liftTravelM < 0 || liftTravelM > 0.06
    || ![rack.pickupAgvPosition?.x, rack.pickupAgvPosition?.z, rack.pickupRackPosition?.x, rack.pickupRackPosition?.z].every(Number.isFinite)) return { allowed: false, reason: '承載姿態或 Lift 行程無效', rack: null };
  const offset = Math.max(0, liftTravelM - rack.contactTravelM);
  return { allowed: true, reason: '', rack: { ...rack, worldPosition: {
    x: rack.pickupRackPosition.x + agvPose.position.x - rack.pickupAgvPosition.x,
    y: rack.groundY + offset, z: rack.pickupRackPosition.z + agvPose.position.z - rack.pickupAgvPosition.z },
    worldQuaternion: { ...rack.worldQuaternion }, liftOffsetM: offset, revision: rack.revision + 1 } };
}

function transitionRackState(rack, event, agvState, entities = []) {
  let check;
  if (event?.type === 'pickup') {
    check = canPickupRack(rack, agvState, entities);
    if (!check.allowed) return { ...check, rack: null };
    if (!Number.isFinite(agvState.liftTravelM) || agvState.liftTravelM <= rack.contactTravelM || agvState.liftTravelM > 0.06) return { allowed: false, reason: '尚未頂升越過接觸高度', rack: null };
    const next = { ...rack, slotId: null, transport: 'carried', carrierId: agvState.id,
      pickupAgvPosition: { ...agvState.position }, pickupRackPosition: { ...rack.worldPosition } };
    return computeCarriedRackPose(next, agvState, agvState.liftTravelM);
  }
  if (event?.type === 'drop') {
    check = canDropRack(rack, event.slotId, agvState);
    return check.allowed ? { ...check, rack: { ...rack, slotId: event.slotId, transport: 'grounded', carrierId: null,
      worldPosition: { ...rack.worldPosition, y: rack.groundY }, worldQuaternion: { ...rack.worldQuaternion }, liftOffsetM: 0,
      pickupAgvPosition: null, pickupRackPosition: null, revision: rack.revision + 1 } } : { ...check, rack: null };
  }
  if (event?.type === 'cargo') {
    check = canChangeRackCargo(rack, event.cargo, event.stationId);
    return check.allowed ? { ...check, rack: { ...rack, cargo: event.cargo, revision: rack.revision + 1 } } : { ...check, rack: null };
  }
  return { allowed: false, reason: '未知貨架事件', rack: null };
}

function mountLegacyMaterialOnRack() {
  const entity = rackEntity.value, mesh = cargoMeshes.material;
  if (!entity || !rackRoot || !rackCargoAnchor || !mesh || materialCargoState.value !== 'waiting' || pendingCargo.value || carriedCargo.value || entity.cargo !== 'blue') return;
  if (blockRackControlCommand(true)) return;
  if (!legacyCargoBeforeRack.value) {
    mesh.updateWorldMatrix(true, true);
    const bounds = new THREE.Box3().setFromObject(mesh);
    legacyCargoBeforeRack.value = { worldPosition: mesh.getWorldPosition(new THREE.Vector3()).toArray(),
      worldQuaternion: mesh.getWorldQuaternion(new THREE.Quaternion()).toArray(), min: bounds.min.toArray(), max: bounds.max.toArray(),
      parent: mesh.parent?.name || mesh.parent?.type, visible: mesh.visible, cargoState: materialCargoState.value,
      duplicatePreview: !!rackRoot.getObjectByName('RACK_BLUE_BOX_PREVIEW') };
  }
  const placeholder = rackRoot.getObjectByName('RACK_BLUE_BOX_PREVIEW');
  if (placeholder) { placeholder.removeFromParent(); disposeObjects(placeholder); }
  rackCargoAnchor.add(mesh); mesh.position.set(0, cargoHeight / 2, 0); mesh.quaternion.identity();
  mesh.visible = entity.cargo === 'blue';
  mesh.updateWorldMatrix(true, true);
}

function releaseLegacyRackCargo(kind) {
  if (blockRackControlCommand()) return;
  if (kind !== 'material' || !rackEntity.value || cargoMeshes.material?.parent !== rackCargoAnchor) return;
  // Compatibility handoff to the existing box-only executor, not a rack transport transition.
  rackEntities.value = rackEntities.value.map(r => r.id === rackId ? { ...r, cargo: 'none', revision: r.revision + 1 } : r);
}

function createAgvRack(options = {}) {
  const config = { ...RACK_CONFIG, ...options.dimensions };
  const root = new THREE.Group();
  root.name = 'AGV_RACK_ROOT';
  const frame = new THREE.Group(); frame.name = 'RACK_METAL_FRAME'; root.add(frame);
  const geometry = new THREE.BoxGeometry(1, 1, 1);
  const metal = new THREE.MeshStandardMaterial({ color: 0x15181b, metalness: 0.72, roughness: 0.42 });
  const add = (name, x, y, z, px, py, pz, parent = frame) => {
    const mesh = new THREE.Mesh(geometry, metal); mesh.name = name;
    mesh.scale.set(x, y, z); mesh.position.set(px, py, pz); parent.add(mesh);
  };
  const { length: l, width: w, height: h, legSize: leg, frameThickness: t } = config;
  let index = 0;
  for (const x of [-1, 1]) for (const z of [-1, 1]) add('RACK_LEG_' + index++, leg, h, leg, x * (l - leg) / 2, h / 2, z * (w - leg) / 2);
  for (const sign of [-1, 1]) {
    add('RACK_TOP_X_' + sign, l, t, t, 0, h - t / 2, sign * (w - t) / 2);
    add('RACK_TOP_Z_' + sign, t, t, w - 2 * t, sign * (l - t) / 2, h - t / 2, 0);
  }
  add('RACK_CROSS_X', l - 2 * t, t, t, 0, h - t / 2, 0);
  add('RACK_CROSS_Z', t, t, w - 2 * t, 0, h - t / 2, 0);
  const support = new THREE.Group(); support.name = 'RACK_LOW_LIFT_SUPPORT'; frame.add(support);
  rackSupportPieces(config).forEach((piece, i) => add('RACK_LOW_SUPPORT_' + i,
    piece.maxX - piece.minX, piece.maxY - piece.minY, piece.maxZ - piece.minZ,
    (piece.minX + piece.maxX) / 2, (piece.minY + piece.maxY) / 2, (piece.minZ + piece.maxZ) / 2, support));
  const liftAnchor = new THREE.Object3D(); liftAnchor.name = 'RACK_LIFT_ANCHOR'; liftAnchor.position.y = config.liftContactY;
  const cargoAnchor = new THREE.Object3D(); cargoAnchor.name = 'RACK_CARGO_ANCHOR'; cargoAnchor.position.y = h;
  root.add(liftAnchor, cargoAnchor);
  if (options.cargoPreview !== false) {
    const cargo = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0x2176d2, metalness: 0, roughness: 0.55 }));
    cargo.name = 'RACK_BLUE_BOX_PREVIEW'; cargo.scale.set(0.45, 0.16, 0.30); cargo.position.y = 0.08;
    cargoAnchor.add(cargo);
  }
  // Small, soft rectangular contact cues; visual only, never grounding geometry.
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 64;
  const context = canvas.getContext('2d');
  if (context) {
    const gradient = context.createRadialGradient(32, 32, 4, 32, 32, 31);
    gradient.addColorStop(0, 'rgba(20,24,28,0.22)'); gradient.addColorStop(1, 'rgba(20,24,28,0)');
    context.fillStyle = gradient; context.fillRect(0, 0, 64, 64);
    const texture = new THREE.CanvasTexture(canvas);
    const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false, depthTest: true,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
    const geometry = new THREE.PlaneGeometry(leg * 2.4, leg * 2.4);
    const contacts = new THREE.Group(); contacts.name = 'RACK_CONTACT_CUES';
    for (const x of [-1, 1]) for (const z of [-1, 1]) {
      const cue = new THREE.Mesh(geometry, material); cue.rotation.x = -Math.PI / 2;
      cue.position.set(x * (l - leg) / 2, 0.0002, z * (w - leg) / 2); contacts.add(cue);
    }
    root.add(contacts);
  }
  return { rackRoot: root, rackId: options.rackId || 'RACK_001', rackSlotId: options.rackSlotId || 'J29',
    rackDimensions: { length: l, width: w, height: h, lengthAxis: '+X', widthAxis: 'Z', heightAxis: '+Y' },
    rackLiftAnchor: liftAnchor, rackCargoAnchor: cargoAnchor };
}

function rootLocalMeshBounds(object, exclude = null) {
  agvRoot.updateWorldMatrix(true, true);
  const inverse = agvRoot.matrixWorld.clone().invert();
  const bounds = new THREE.Box3();
  object.traverse(child => {
    if (!child.isMesh) return;
    for (let parent = child; parent; parent = parent.parent) if (parent === exclude) return;
    child.geometry.computeBoundingBox();
    bounds.union(child.geometry.boundingBox.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inverse, child.matrixWorld)));
  });
  return bounds;
}

function rackHeading(slot) { return Math.atan2(-slot.approachZ, slot.approachX); }

function rackPolygon(bounds, position, heading) {
  const c = Math.cos(heading), s = Math.sin(heading);
  return [[bounds.minX, bounds.minZ], [bounds.maxX, bounds.minZ], [bounds.maxX, bounds.maxZ], [bounds.minX, bounds.maxZ]]
    .map(([x, z]) => ({ x: position.x + x * c + z * s, z: position.z - x * s + z * c }));
}

function rackPolygonsOverlap(a, b) {
  for (const polygon of [a, b]) for (let i = 0; i < polygon.length; i++) {
    const p = polygon[i], q = polygon[(i + 1) % polygon.length];
    const axis = { x: -(q.z - p.z), z: q.x - p.x };
    const aa = a.map(point => point.x * axis.x + point.z * axis.z);
    const bb = b.map(point => point.x * axis.x + point.z * axis.z);
    if (Math.max(...aa) < Math.min(...bb) - 1e-9 || Math.max(...bb) < Math.min(...aa) - 1e-9) return false;
  }
  return true;
}

function rackLegRects() {
  const { length, width, legSize } = RACK_CONFIG;
  return [-1, 1].flatMap(x => [-1, 1].map(z => {
    const px = x * (length - legSize) / 2, pz = z * (width - legSize) / 2;
    return { minX: px - legSize / 2, maxX: px + legSize / 2, minZ: pz - legSize / 2, maxZ: pz + legSize / 2 };
  }));
}

function rackPointRectDistance(point, rect) {
  return Math.hypot(Math.max(rect.minX - point.x, 0, point.x - rect.maxX), Math.max(rect.minZ - point.z, 0, point.z - rect.maxZ));
}

function rackSupportPieces(config = RACK_CONFIG) {
  const box = (x, z, sx, sz) => ({ minX: x - sx / 2, maxX: x + sx / 2, minZ: z - sz / 2, maxZ: z + sz / 2,
    minY: config.liftContactY, maxY: config.liftContactY + config.liftPadThickness });
  return [-1, 1].flatMap(sign => [box(sign * config.liftBarOffset, 0, config.liftBarWidth, config.width - config.legSize),
    box(0, sign * (config.width - config.legSize) / 2, config.length, config.legSize)]);
}

function rackProjectedExtent(polygon, center, direction) {
  const values = polygon.map(point => (point.x - center.x) * direction.x + (point.z - center.z) * direction.z);
  return { min: Math.min(...values), max: Math.max(...values) };
}

function rackPathPoints(slot, footprint) {
  const heading = rackHeading(slot), direction = { x: slot.approachX, z: slot.approachZ };
  const size = Math.hypot(direction.x, direction.z); direction.x /= size; direction.z /= size;
  const rackBounds = { minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 };
  const rackProjection = rackProjectedExtent(rackPolygon(rackBounds, slot, heading), slot, direction);
  const agvProjection = rackProjectedExtent(rackPolygon(footprint, slot, heading), slot, direction);
  const waitingDistance = -rackProjection.min + agvProjection.max + RACK_CONFIG.approachMargin;
  // After clockwise 180 degrees, forward is -entry. Include the whole carried rack.
  const exitDistance = -rackProjection.min + Math.max(agvProjection.max, rackProjection.max) + RACK_CONFIG.approachMargin;
  const point = offset => ({ x: slot.x + direction.x * offset, z: slot.z + direction.z * offset });
  return { waitingPoint: point(-waitingDistance), entryPoint: point(rackProjection.min), rackCenter: point(0), exitPoint: point(-exitDistance),
    waitingDistance, exitDistance, direction, exitDirection: { x: -direction.x, z: -direction.z }, heading, exitHeading: heading - Math.PI };
}

function rackTravelPolygon(from, to, footprint) {
  const length = Math.hypot(to.x - from.x, to.z - from.z);
  return rackPolygon({ ...footprint, maxX: length + footprint.maxX }, from, Math.atan2(-(to.z - from.z), to.x - from.x));
}

function rackPointSegmentDistance(point, from, to) {
  const dx = to.x - from.x, dz = to.z - from.z;
  const denominator = dx * dx + dz * dz;
  const t = denominator ? THREE.MathUtils.clamp(((point.x - from.x) * dx + (point.z - from.z) * dz) / denominator, 0, 1) : 0;
  return Math.hypot(point.x - from.x - dx * t, point.z - from.z - dz * t);
}

function rackCircleHitsPolygon(center, radius, polygon) {
  // Convex polygon: interior point or distance to an edge within the sweep disk.
  const signs = polygon.map((p, i) => { const q = polygon[(i + 1) % polygon.length]; return (q.x - p.x) * (center.z - p.z) - (q.z - p.z) * (center.x - p.x); });
  if (signs.every(value => value >= -1e-9) || signs.every(value => value <= 1e-9)) return true;
  return polygon.some((p, i) => rackPointSegmentDistance(center, p, polygon[(i + 1) % polygon.length]) <= radius);
}

function rackModeledObstacles() {
  const objects = Object.values(cargoMeshes).filter(object => {
    if (!object.visible) return false;
    for (let parent = object; parent; parent = parent.parent) if (parent === agvRoot) return false;
    return true;
  });
  // The single rack is the hypothetical payload at each slot, not its own obstacle.
  scene?.children.filter(object => object.userData.rackId && object.userData.rackId !== rackId).forEach(object => objects.push(object));
  return objects.map(object => {
    object.updateWorldMatrix(true, true); // Reparenting must update ancestor matrices before immediate diagnostics.
    const box = new THREE.Box3().setFromObject(object);
    let ownerRackId = null;
    for (let parent = object.parent; parent; parent = parent.parent) if (parent.userData.rackId) { ownerRackId = parent.userData.rackId; break; }
    return { name: object.name || object.userData.rackId, ownerRackId, minY: box.min.y, maxY: box.max.y,
      polygon: rackPolygon({ minX: box.min.x, maxX: box.max.x, minZ: box.min.z, maxZ: box.max.z }, { x: 0, z: 0 }, 0) };
  }).filter(object => Number.isFinite(object.minY));
}

function validateRackSlots(bounds, liftBounds, bodyBounds = bounds) {
  const length = bounds.max.x - bounds.min.x, width = bounds.max.z - bounds.min.z;
  const footprint = { minX: bounds.min.x, maxX: bounds.max.x, minZ: bounds.min.z, maxZ: bounds.max.z };
  const frameBottom = RACK_CONFIG.height - RACK_CONFIG.frameThickness;
  const sweepRadius = Math.max(...rackPolygon(footprint, { x: 0, z: 0 }, 0).map(point => Math.hypot(point.x, point.z)));
  const rackRotationRadius = Math.hypot(RACK_CONFIG.length / 2, RACK_CONFIG.width / 2);
  const report = { length, width, height: bounds.max.y - bounds.min.y, sweepRadius, frameBottom, rackRotationRadius,
    rotationMargin: RACK_CONFIG.rotationMargin, loadedSweepRadius: rackRotationRadius + RACK_CONFIG.rotationMargin,
    liftTop: liftBounds.max.y - bounds.min.y, liftMax: liftBounds.max.y - bounds.min.y + RACK_CONFIG.liftClearance,
    sideMargin: Math.min(bounds.min.z + RACK_CONFIG.width / 2 - RACK_CONFIG.legSize, RACK_CONFIG.width / 2 - RACK_CONFIG.legSize - bounds.max.z),
    endMargin: Math.min(bounds.min.x + RACK_CONFIG.length / 2 - RACK_CONFIG.legSize, RACK_CONFIG.length / 2 - RACK_CONFIG.legSize - bounds.max.x) };
  report.liftRestTopY = report.liftTop;
  report.liftMaxTopY = report.liftMax;
  report.rackContactBottomY = RACK_CONFIG.liftContactY;
  report.contactTravel = report.rackContactBottomY - report.liftRestTopY;
  report.maxRackLift = report.liftMaxTopY - report.rackContactBottomY;
  const bodyFootprint = { minX: bodyBounds.min.x, maxX: bodyBounds.max.x, minZ: bodyBounds.min.z, maxZ: bodyBounds.max.z };
  const bodyPolygon = rackPolygon(bodyFootprint, { x: 0, z: 0 }, 0);
  report.supportBodyCollision = rackSupportPieces().some(piece => piece.minY < bodyBounds.max.y - bounds.min.y - 1e-8
    && piece.maxY > bodyBounds.min.y - bounds.min.y + 1e-8 && rackPolygonsOverlap(bodyPolygon, rackPolygon(piece, { x: 0, z: 0 }, 0)));
  report.contactArea = rackSupportPieces().reduce((sum, piece) => sum + Math.max(0, Math.min(piece.maxX, liftBounds.max.x) - Math.max(piece.minX, liftBounds.min.x))
    * Math.max(0, Math.min(piece.maxZ, liftBounds.max.z) - Math.max(piece.minZ, liftBounds.min.z)), 0);
  report.mechanismValid = report.contactTravel > 0 && report.contactTravel < RACK_CONFIG.liftClearance
    && report.maxRackLift > 0 && !report.supportBodyCollision && report.contactArea > 0;
  report.states = [{ name: '落地', rackBottomY: 0, liftTopY: report.liftRestTopY, contactGap: report.contactTravel },
    { name: '接觸', rackBottomY: 0, liftTopY: report.rackContactBottomY, contactGap: 0 },
    { name: '最大頂升（理論）', rackBottomY: Math.max(0, report.maxRackLift), liftTopY: report.liftMaxTopY, contactGap: Math.max(0, -report.maxRackLift) }];
  const obstacles = rackModeledObstacles();
  const checks = Object.entries(RACK_SLOTS).map(([id, slot]) => {
    const station = stations[slot.station];
    const dx = slot.x - station.x, dz = slot.z - station.z, distance = Math.hypot(dx, dz);
    const heading = rackHeading(slot);
    const mappingValid = Math.abs(dx - slot.approachX * 0.5) < 1e-8 && Math.abs(dz - slot.approachZ * 0.5) < 1e-8;
    const legs = rackLegRects();
    const legPolygons = legs.map(rect => rackPolygon(rect, slot, heading));
    const dock = rackPolygon(footprint, slot, heading);
    const dockCollision = legPolygons.some(leg => rackPolygonsOverlap(dock, leg));
    const localStation = { x: -dx * Math.cos(heading) + dz * Math.sin(heading), z: -dx * Math.sin(heading) - dz * Math.cos(heading) };
    const dockSweepCollision = legs.some(leg => rackPointRectDistance({ x: 0, z: 0 }, leg) <= sweepRadius);
    const stationSweepCollision = legs.some(leg => rackPointRectDistance(localStation, leg) <= sweepRadius);
    const routeConflicts = layoutEdges.filter(([a, b]) => {
      const from = stations[a], to = stations[b];
      const segmentLength = Math.hypot(to.x - from.x, to.z - from.z);
      const corridor = rackPolygon({ ...footprint, maxX: segmentLength + footprint.maxX }, from, Math.atan2(-(to.z - from.z), to.x - from.x));
      return legPolygons.some(leg => rackPolygonsOverlap(corridor, leg));
    }).map(edge => edge.join('↔'));
    const path = rackPathPoints(slot, footprint);
    const waitingPolygon = rackPolygon(footprint, path.waitingPoint, heading);
    const rackPolygonWorld = rackPolygon({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, slot, heading);
    const waitingOverlap = rackPolygonsOverlap(waitingPolygon, rackPolygonWorld);
    const entryCorridor = rackTravelPolygon(path.waitingPoint, slot, footprint);
    const exitCorridor = rackTravelPolygon(slot, path.exitPoint, footprint);
    const entryLegCollision = legPolygons.some(leg => rackPolygonsOverlap(entryCorridor, leg));
    const exitLegCollision = legPolygons.some(leg => rackPolygonsOverlap(exitCorridor, leg));
    const exitPolygon = rackPolygon(footprint, path.exitPoint, path.exitHeading);
    const carriedExitPolygon = rackPolygon({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, path.exitPoint, path.exitHeading);
    const exitClear = !rackPolygonsOverlap(exitPolygon, rackPolygonWorld) && !rackPolygonsOverlap(carriedExitPolygon, rackPolygonWorld);
    const emptySweepCollision = dockSweepCollision || report.rackContactBottomY < report.height - 1e-8;
    const loadedObstacleHits = obstacles.filter(obstacle => obstacle.ownerRackId !== rackId && obstacle.minY < RACK_CONFIG.height + 0.16 + Math.max(0, report.maxRackLift)
      && obstacle.maxY > Math.max(0, report.maxRackLift)
      && rackCircleHitsPolygon(slot, report.loadedSweepRadius, obstacle.polygon)).map(obstacle => obstacle.name);
    const pathObstacleHits = obstacles.filter(obstacle => obstacle.minY < report.height && obstacle.maxY > 0
      && (rackPolygonsOverlap(entryCorridor, obstacle.polygon) || rackPolygonsOverlap(exitCorridor, obstacle.polygon))).map(obstacle => obstacle.name);
    const waitingObstacleHits = obstacles.filter(obstacle => obstacle.minY < report.height && obstacle.maxY > 0
      && rackPolygonsOverlap(waitingPolygon, obstacle.polygon)).map(obstacle => obstacle.name);
    const loadedSlotHits = Object.entries(RACK_SLOTS).filter(([otherId, other]) => otherId !== id
      && rackCircleHitsPolygon(slot, report.loadedSweepRadius, rackPolygon({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, other, rackHeading(other)))).map(([otherId]) => otherId);
    const loadedRouteHits = layoutEdges.filter(([a, b]) => rackCircleHitsPolygon(slot, report.loadedSweepRadius,
      rackTravelPolygon(stations[a], stations[b], footprint))).map(edge => edge.join('↔'));
    const pathRouteHits = layoutEdges.filter(([a, b]) => {
      const corridor = rackTravelPolygon(stations[a], stations[b], footprint);
      return rackPolygonsOverlap(entryCorridor, corridor) || rackPolygonsOverlap(exitCorridor, corridor);
    }).map(edge => edge.join('↔'));
    const diagnostics = [];
    const check = (name, status, detail) => {
      const zone = /保守周界|進出走廊／主路線|落地架下空車 180°/.test(name);
      diagnostics.push({ name, status: zone && status === 'FAIL' ? 'WARNING' : status, detail,
        slotId: id, routeId: 'legacy:' + name, category: zone ? 'ZONE_OVERLAP' : /工廠障礙完整性|目前 Lift/.test(name) ? 'NOT_VERIFIED' : 'GEOMETRY_COLLISION',
        obstacleId: null, location: `(${slot.x}, ${slot.z})`, minClearanceM: null, penetrationM: null,
        method: zone ? '保守投影粗檢，不是實體碰撞證明' : '舊版包圍盒／尺寸粗檢；請另執行逐 Mesh 三維掃掠' });
    };
    check('格位／站點映射', mappingValid ? 'PASS' : 'FAIL', '既有中心不移動；A/F/G 與貨架相距 0.5 m');
    check('低位承載／Lift 接觸', report.mechanismValid ? 'PASS' : 'FAIL', `接觸 ${(report.contactTravel * 1000).toFixed(1)} mm；理論離地 ${(report.maxRackLift * 1000).toFixed(1)} mm；接觸投影 ${report.contactArea.toFixed(4)} m²`);
    check('等待點與架外框', waitingOverlap ? 'FAIL' : 'PASS', `中心距 ${path.waitingDistance.toFixed(3)} m（不使用既有站點代替）`);
    check('進出路徑／腳柱', entryLegCollision || exitLegCollision ? 'FAIL' : 'PASS', '對齊方向的全路徑矩形掃掠');
    check('中心定位／腳柱', dockCollision ? 'FAIL' : 'PASS', '只檢查 AGV 與腳柱，不將同架結構交集視為碰撞');
    check('承載結構／車體', report.supportBodyCollision ? 'FAIL' : 'PASS', '車體排除可動 Lift；落地時承載下表面高於原位 Lift');
    check('落地架下空車 180°', emptySweepCollision ? 'FAIL' : 'PASS', '全角度掃掠圓；假設 Lift 0 mm，不旋轉貨架');
    check('固定貨架保守周界／已建模障礙', loadedObstacleHits.length ? 'WARNING' : 'PASS', loadedObstacleHits.join('、') || '外框半對角線加餘裕的保守投影，非貨架旋轉，未檢出交集');
    check('固定貨架保守周界／其他格位', loadedSlotHits.length ? 'WARNING' : 'PASS', loadedSlotHits.join('、') || '空格位不是實體障礙，未檢出投影交集');
    check('固定貨架保守周界／主路線', loadedRouteHits.length ? 'WARNING' : 'PASS', loadedRouteHits.join('、') || '未檢出');
    check('進出走廊／主路線', pathRouteHits.length ? 'WARNING' : 'PASS', pathRouteHits.join('、') || '未檢出');
    check('等待點／已建模障礙', waitingObstacleHits.length ? 'FAIL' : 'PASS', waitingObstacleHits.join('、') || '可見站邊 CargoBox／其他已建模貨架，未檢出');
    check('進出走廊／已建模障礙', pathObstacleHits.length ? 'FAIL' : 'PASS', pathObstacleHits.join('、') || '未檢出');
    const ownCargo = obstacles.filter(obstacle => obstacle.ownerRackId === rackId);
    const cargoClearanceHits = ownCargo.filter(obstacle => obstacle.minY < report.height && obstacle.maxY > 0
      && (rackPolygonsOverlap(entryCorridor, obstacle.polygon) || rackPolygonsOverlap(exitCorridor, obstacle.polygon)));
    check('架上料盒／車體三維淨空', cargoClearanceHits.length ? 'FAIL' : 'PASS', cargoClearanceHits.length ? cargoClearanceHits.map(o => o.name).join('、')
      : ownCargo.length ? `料盒最低 Y ${Math.min(...ownCargo.map(o => o.minY)).toFixed(3)} m；車體最高 Y ${report.height.toFixed(3)} m，已檢查進出走廊高度` : '目前架上無料盒，沒有略過地面障礙檢查');
    const cargoRouteHits = layoutEdges.filter(([a, b]) => ownCargo.some(obstacle => obstacle.minY < report.height && obstacle.maxY > 0
      && rackPolygonsOverlap(rackTravelPolygon(stations[a], stations[b], footprint), obstacle.polygon))).map(edge => edge.join('↔'));
    check('架上料盒／既有主路線三維', cargoRouteHits.length ? 'FAIL' : 'PASS', cargoRouteHits.join('、') || '含 H↔A、A↔B；按車體高度與路線走廊檢查，未檢出穿透（不代表架腳路線警告消除）');
    check('出口完整離架', exitClear ? 'PASS' : 'FAIL', `退出中心距 ${path.exitDistance.toFixed(3)} m，包含整架投影`);
    if (liftHeightMm.value > report.contactTravel * 1000 + 1e-6) check('目前 Lift 高度', 'WARNING', '目前 Lift 已高於落地承載面；不可直接空車駛入，本預覽不改 Lift');
    check('工廠障礙完整性', 'WARNING', '僅完成已建模物件的幾何檢查，不能代表實際工廠無碰撞。');
    const warnings = [];
    if (!mappingValid) warnings.push('格位與既有站點／方向不符');
    if (dockCollision) warnings.push('對齊停靠 footprint 與腳柱碰撞');
    if (report.sideMargin < 0 || report.endMargin < 0) warnings.push('對齊停靠淨空不足');
    if (report.height > frameBottom) warnings.push('車身高於上框底，存在碰撞');
    if (!report.mechanismValid) warnings.push('低位接觸行程、車體淨空或 Lift 接觸面不符');
    if (!(liftBounds.min.x <= 0 && liftBounds.max.x >= 0 && liftBounds.min.z <= 0 && liftBounds.max.z >= 0)) warnings.push('中心頂升錨點未落在 Lift 投影內');
    if (distance < (RACK_CONFIG.length + length) / 2) warnings.push(`0.5 m 站距不足以讓整車完全在架外待命，投影重疊 ${((RACK_CONFIG.length + length) / 2 - distance).toFixed(3)} m`);
    if (2 * sweepRadius > 0.5) warnings.push(`180° 掃掠直徑 ${(2 * sweepRadius).toFixed(3)} m 超過單格 0.5 m`);
    if (2 * sweepRadius > RACK_CONFIG.width) warnings.push('中心旋轉掃掠超出貨架寬度，周邊空間尚未驗證');
    if (stationSweepCollision) warnings.push('站點中心旋轉掃掠碰到假設架腳，不能視為安全轉向位置');
    if (routeConflicts.length) warnings.push('架腳侵入既有路線的 AGV 掃掠走廊；本階段只警告，不修改路線');
    return { id, station: slot.station, x: slot.x, z: slot.z, heading: THREE.MathUtils.radToDeg(heading), path, diagnostics,
      status: diagnostics.some(item => item.status === 'FAIL') ? 'FAIL' : 'WARNING',
      direction: slot.approachX ? '+X' : '−Z', distance, mappingValid, dockCollision, dockSweepCollision, stationSweepCollision, routeConflicts, warnings };
  });
  return { report, checks, footprint };
}

function rackOutline(bounds, color, y = 0.012) {
  const points = [[bounds.minX, bounds.minZ], [bounds.maxX, bounds.minZ], [bounds.maxX, bounds.maxZ], [bounds.minX, bounds.maxZ]];
  return new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(points.map(([x, z]) => new THREE.Vector3(x, y, z))), new THREE.LineBasicMaterial({ color }));
}

function rackLabel(text) {
  const canvas = document.createElement('canvas'), context = canvas.getContext('2d');
  context.font = 'bold 28px "Microsoft JhengHei", sans-serif';
  canvas.width = Math.ceil(context.measureText(text).width) + 24; canvas.height = 56;
  context.clearRect(0, 0, canvas.width, canvas.height); context.font = 'bold 28px "Microsoft JhengHei", sans-serif';
  context.fillStyle = '#194b72'; context.textAlign = 'center'; context.textBaseline = 'middle';
  context.fillText(text, canvas.width / 2, canvas.height / 2);
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, depthTest: false, toneMapped: false, sizeAttenuation: false }));
  // Three.js Sprite starts with a shared quad; own a clone so rack cleanup cannot
  // release the existing station-label or warning-halo geometry.
  sprite.geometry = sprite.geometry.clone();
  sprite.scale.set(canvas.width / canvas.height * 0.025, 0.025, 1);
  return sprite;
}

function rackPathArrow(from, to, color) {
  const arrow = new THREE.Group();
  const direction = new THREE.Vector3(to.x - from.x, 0, to.z - from.z).normalize();
  arrow.userData.direction = [direction.x, direction.z];
  arrow.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(from.x, 0.035, from.z), new THREE.Vector3(to.x, 0.035, to.z)]), new THREE.LineBasicMaterial({ color })));
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.025, 0.10, 8), new THREE.MeshBasicMaterial({ color }));
  tip.position.set(to.x - direction.x * 0.05, 0.035, to.z - direction.z * 0.05);
  tip.quaternion.setFromUnitVectors(worldUp, direction); arrow.add(tip);
  return arrow;
}

function buildRackPathHelpers(footprint) {
  if (rackPathHelpers) { rackPathHelpers.removeFromParent(); disposeObjects(rackPathHelpers); }
  rackPathHelpers = new THREE.Group(); rackPathHelpers.name = 'RACK_ENTRY_EXIT_PREVIEW';
  for (const row of rackChecks.value) {
    const { path } = row;
    const group = new THREE.Group(); group.name = 'RACK_PATH_' + row.id;
    const entry = rackPathArrow(path.waitingPoint, path.rackCenter, 0x26845b); entry.name = 'RACK_PATH_ENTRY'; group.add(entry);
    const exit = rackPathArrow(path.rackCenter, path.exitPoint, 0x267ab8); exit.name = 'RACK_PATH_EXIT'; exit.position.y = 0.025; group.add(exit);
    for (const [name, point, yaw, color] of [['WAIT', path.waitingPoint, path.heading, 0x26845b], ['ENTRY', path.entryPoint, path.heading, 0xd19125],
      ['CENTER', path.rackCenter, path.heading, 0x9565b8], ['EXIT', path.exitPoint, path.exitHeading, 0x267ab8]]) {
      const pose = new THREE.Group(); pose.name = 'RACK_PREVIEW_' + name; pose.position.set(point.x, 0, point.z); pose.rotation.y = yaw;
      pose.add(rackOutline(footprint, color, 0.028)); group.add(pose);
      const label = rackLabel(row.id + ' ' + name); label.position.set(point.x, name === 'ENTRY' ? 0.25 : name === 'CENTER' ? 0.6 : 0.12, point.z); group.add(label);
    }
    const sweep = new THREE.Group(); sweep.position.set(row.x, 0, row.z); sweep.rotation.y = path.heading;
    const radius = rackGeometryReport.value.loadedSweepRadius;
    const arc = Array.from({ length: 65 }, (_, index) => {
      const angle = -Math.PI * index / 64;
      return new THREE.Vector3(Math.cos(angle) * radius, 0.055, -Math.sin(angle) * radius);
    });
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(arc), new THREE.LineBasicMaterial({ color: 0xd18627 }));
    line.name = 'RACK_CLOCKWISE_180'; line.userData.radians = -Math.PI; sweep.add(line);
    const head = rackPathArrow({ x: -radius, z: 0.11 }, { x: -radius, z: 0 }, 0xd18627); head.position.y = 0.02; sweep.add(head);
    group.add(sweep); group.visible = false; rackPathHelpers.add(group);
  }
  scene.add(rackPathHelpers);
  updateRackPathVisibility();
}

function updateRackPathVisibility() {
  if (!rackPathHelpers) return;
  rackPathHelpers.visible = rackPathPreviewEnabled.value && rackHelpersEnabled.value && rackPreviewReady.value;
  rackPathHelpers.children.forEach(group => { group.visible = group.name === 'RACK_PATH_' + rackPreviewSlot.value; });
}

// Derived occupancy is the only safety view of rackEntities; never a second writable entity store.
function deriveRackOccupancy(entities) {
  return entities.map(rack => ({ rackId: rack.id, slotId: rack.slotId, transport: rack.transport, cargo: rack.cargo,
    carrierId: rack.carrierId, worldPosition: { ...rack.worldPosition }, worldQuaternion: { ...rack.worldQuaternion },
    worldYaw: rack.worldYaw, liftOffsetM: rack.liftOffsetM, revision: rack.revision,
    occupied: rack.transport === 'grounded', grounded: rack.transport === 'grounded', carried: rack.transport === 'carried',
    valid: rackStateValid(rack) && Math.abs(rack.worldQuaternion.x) + Math.abs(rack.worldQuaternion.z) < 1e-6
      && Math.abs(Math.atan2(Math.sin(2 * Math.atan2(rack.worldQuaternion.y, rack.worldQuaternion.w) - rack.worldYaw * Math.PI / 180),
        Math.cos(2 * Math.atan2(rack.worldQuaternion.y, rack.worldQuaternion.w) - rack.worldYaw * Math.PI / 180))) < 1e-6 }));
}

function safetyObjectStamp(objects) {
  return objects.map(object => {
    object.updateWorldMatrix(true, false);
    let visible = true; for (let node = object; node; node = node.parent) visible = visible && node.visible;
    return object.uuid + ':' + (object.parent?.uuid || 'detached') + ':' + visible + ':' + object.matrixWorld.elements.join(',');
  }).join('|');
}

function captureCargoSafetyGeometry() {
  const base = captureRackSafetyScene();
  if (!base?.geometryValid || !agvRoot || !initialLiftPosition || !liftAxisIsWorldUp()) return null;
  const rootInverse = agvRoot.matrixWorld.clone().invert(), liftRest = rootInverse.clone().multiply(liftNode.matrixWorld);
  const parentToRoot = rootInverse.clone().multiply(liftNode.parent.matrixWorld);
  const delta = liftNode.position.clone().sub(initialLiftPosition);
  delta.applyMatrix4(parentToRoot).sub(new THREE.Vector3().applyMatrix4(parentToRoot));
  liftRest.elements[12] -= delta.x; liftRest.elements[13] -= delta.y; liftRest.elements[14] -= delta.z;
  const cargoPlacement = liftRest.clone().multiply(new THREE.Matrix4().makeTranslation(0, cargoLiftY, 0));
  const cargoTemplates = {};
  for (const kind of ['material', 'product']) {
    const group = cargoMeshes[kind]; if (!group) continue;
    const inverse = group.matrixWorld.clone().invert(), parts = [];
    group.traverse(mesh => {
      if (!mesh.isMesh) return;
      const points = rackSafetyMeshPoints(mesh, inverse).map(p => p.applyMatrix4(cargoPlacement));
      parts.push({ id: `CARGO:${kind}/${mesh.name || mesh.uuid}`, role: 'cargo', points, hull: rackSafetyHull(points),
        bottomY: Math.min(...points.map(p => p.y)), topY: Math.max(...points.map(p => p.y)) });
    });
    cargoTemplates[kind] = parts;
  }
  return { ...base, valid: base.geometryValid, cargoTemplates };
}

function captureCargoExecutionContext(taskId, options = {}) {
  const snapshot = options.snapshot || captureCargoSafetyGeometry();
  const position = agvRoot?.getWorldPosition(new THREE.Vector3());
  const direction = agvRoot && new THREE.Vector3(1, 0, 0).applyQuaternion(agvRoot.getWorldQuaternion(new THREE.Quaternion()));
  const task = tasks[taskId];
  const remaining = !!options.remaining;
  return { snapshot, occupancy: rackOccupancySnapshot.value, stateRevision: cargoSafetyStateRevision.value,
    position: position && { x: position.x, y: position.y, z: position.z }, heading: direction && Math.atan2(-direction.z, direction.x),
    remaining, segmentIndex: remaining ? stationIndex.value : 0,
    routePoints: remaining ? routePoints.map(p => ({ x: p.x, y: p.y, z: p.z })) : null,
    cargo: carriedCargo.value || pendingCargo.value, heightM: liftHeightMm.value / 1000,
    automatic: operationMode.value === 'auto', operations: options.operations || (remaining ? activeOperationPlan.value : task?.cargoOperations) || { start: 'none', end: 'none' },
    phase: remaining ? (simulationState.value === 'paused' ? pausedSimulationState : simulationState.value) : 'start',
    actualRackMatrixPosition: snapshot?.actualRack,
    warning: '僅目前已建模場景的離散包圍體近似，非完整工廠安全認證。' };
}

// Pure calculation: all scene state and geometry enter through executionContext.
function canExecuteCargoTask(taskId, executionContext) {
  const c = executionContext || {}, s = c.snapshot, task = tasks[taskId];
  const result = { allowed: false, status: 'NOT_VERIFIED', taskId, checkScope: c.remaining ? 'remaining' : 'start', blockingReasons: [], warnings: [c.warning || '離散包圍體近似，非完整工廠安全認證。'],
    obstacleIds: [], blockingRackIds: [], affectedSegments: [], minimumClearanceM: null, clearanceVerified: false,
    rackRevision: (c.occupancy || []).map(r => ({ rackId: r.rackId, revision: r.revision })), checkedAtStateRevision: c.stateRevision ?? null };
  const reject = message => { result.blockingReasons.push(message); return result; };
  if (!task || !s?.valid || !Array.isArray(c.occupancy) || !c.position || !Number.isFinite(c.position.y) || !Number.isFinite(c.heading)
    || !Number.isFinite(c.heightM) || c.heightM < 0 || c.heightM > 0.060001) return reject('模型、占用、Lift 或起始姿態資料未驗證');
  if (c.occupancy.some(r => !r.valid)) return reject('貨架狀態或世界姿態無效，需要人工處理');
  if (c.occupancy.some(r => r.carried && r.carrierId === 'AGV_001')) return reject('AGV 正承載整座貨架，不能使用 Cargo 空車／料盒執行器；貨架並未消失');
  if (!c.hypothetical && c.occupancy.some(r => r.rackId === s.rackId &&
    (!rackAligned(r.worldPosition, s.actualRack) || Math.abs(r.worldPosition.y - s.actualRack.y) > 0.001
      || Math.abs(Math.atan2(Math.sin(r.worldYaw * Math.PI / 180 - s.rackYaw), Math.cos(r.worldYaw * Math.PI / 180 - s.rackYaw))) > 1e-6)))
    return reject('貨架實體世界矩陣與占用狀態不一致，禁止移動並需人工檢查');
  const original = c.remaining ? c.routePoints : task.stops.map(id => ({ ...stations[id], y: c.position.y }));
  if (!Array.isArray(original) || original.length !== task.stops.length || original.some(p => !rackAligned(p, p))) return reject('缺少實際任務路徑，不能直接連接或瞬移');
  const index = c.remaining ? c.segmentIndex : 0;
  if (!Number.isInteger(index) || index < 0 || index >= original.length) return reject('剩餘路段索引無效');
  // Only point zero may be the accepted actual start, exactly as in the existing executor.
  if (original.some((p, i) => i > 0 && Math.hypot(p.x - stations[task.stops[i]].x, p.z - stations[task.stops[i]].z) > 1e-7)) return reject('路線不是既有任務的 waypoint，拒絕隱藏改道');
  if (!c.remaining && !rackAligned(c.position, stations[task.stops[0]])) return reject('AGV 不在任務實際起點（0.01 m），未建立瞬移連接');
  if (c.remaining && index < original.length - 1) {
    const from = original[index], to = original[index + 1], dx = to.x - from.x, dz = to.z - from.z, length2 = dx * dx + dz * dz;
    const t = length2 > 0 ? ((c.position.x - from.x) * dx + (c.position.z - from.z) * dz) / length2 : 0;
    if (rackPointSegmentDistance(c.position, from, to) > 0.01 || t < -1e-6 || t > 1 + 1e-6) return reject('AGV 不在剩餘路段，需要人工處理，不能自動接回路線');
  } else if (c.remaining && !rackAligned(c.position, original[index])) return reject('AGV 不在已完成路段的終點，需要人工處理');
  const ops = c.automatic ? c.operations : { start: 'none', end: 'none' };
  if (!ops || !['none', 'pickup'].includes(ops.start) || !['none', 'pickup', 'unload'].includes(ops.end)) return reject('貨物作業設定未驗證');
  const starts = !c.remaining || index === 0 && Math.hypot(c.position.x - original[0].x, c.position.z - original[0].z) < 1e-7;
  let travelCargo = c.cargo, travelHeight = c.heightM;
  if (starts && ops.start === 'pickup') { travelCargo = cargoKindForOperation('pickup', task.stops[0]); travelHeight = 0.06; }
  if (travelCargo && !s.cargoTemplates?.[travelCargo]?.length) return reject('缺少實際載貨料盒幾何，不能只檢查車體');
  const obstacles = [...s.external.filter(o => !travelCargo || !o.id.startsWith(travelCargo === 'material' ? 'AGV_MATERIAL_CARGO/' : 'AGV_PRODUCT_CARGO/'))];
  for (const rack of c.occupancy) {
    if (!rack.grounded && !rack.carried) return reject('未知貨架占用狀態');
    if (rack.rackId !== s.rackId) return reject('缺少其他正式貨架的 Mesh 幾何，未略過未知障礙');
    for (const part of s.payload.filter(p => p.role !== 'rackCargo' || rack.cargo !== 'none')) {
      const obstacle = rackSafetyCollider(part, rack.worldPosition, rack.worldYaw * Math.PI / 180);
      obstacle.rackId = rack.rackId; obstacles.push(obstacle);
    }
  }
  const points = [{ ...c.position }, ...original.slice(index + 1)], segments = points.slice(1).map((to, i) => ({ from: points[i], to }));
  const state = { snapshot: { ...s, payload: [] }, scenario: 'main', loadState: 'EMPTY', cargoTask: true, cargoKind: travelCargo,
    cargoHeightM: travelHeight, vehicleY: c.position.y, rackPosition: s.actualRack, entryHeading: c.heading };
  let samples = segments.length ? sampleAgvSweptPath({ segments, initialHeading: c.heading }, state)
    : { valid: true, poses: [{ ...c.position, heading: c.heading, angle: null, segment: 'stationary', distanceM: 0 }], vehicleState: state };
  if (!samples.valid) return reject(samples.reason);
  const total = samples.poses[samples.poses.length - 1];
  const liftPoses = [];
  const addLift = (point, heading, from, to, kind, label) => {
    const n = Math.max(1, Math.ceil(Math.abs(to - from) / 0.002));
    for (let i = 0; i <= n; i++) liftPoses.push({ ...point, heading, angle: null, segment: label, distanceM: 0,
      liftOffsetM: from + (to - from) * i / n, cargoKind: kind });
  };
  // Check the current pose before any operation, even if a later Lift height would clear it.
  liftPoses.push({ ...c.position, heading: c.heading, angle: null, segment: 'current-pose', distanceM: 0, liftOffsetM: c.heightM, cargoKind: c.cargo });
  if (starts && ops.start === 'pickup') addLift(c.position, c.heading, c.heightM, 0.06, travelCargo, 'start-lift');
  if (ops.end !== 'none') {
    const endKind = cargoKindForOperation(ops.end, task.stops[task.stops.length - 1]);
    if (!endKind || !s.cargoTemplates?.[endKind]?.length) return reject('終點貨物／Lift 幾何未驗證');
    addLift(points[points.length - 1], total.heading, travelHeight, ops.end === 'pickup' ? 0.06 : 0, endKind, 'end-lift');
  }
  samples = { ...samples, poses: [...liftPoses, ...samples.poses] };
  const checked = checkSweptMeshCollision(samples, obstacles);
  if (!checked.valid) return reject(checked.reason || '三維掃掠未完成');
  result.minimumClearanceM = checked.minObstacleClearanceM;
  result.clearanceVerified = Number.isFinite(result.minimumClearanceM) || obstacles.length === 0;
  result.obstacleIds = [...new Set(checked.collisions.map(hit => hit.obstacleId))];
  result.blockingRackIds = [...new Set(result.obstacleIds.map(id => obstacles.find(o => o.id === id)?.rackId).filter(Boolean))];
  result.affectedSegments = [...new Set(checked.collisions.map(hit => typeof hit.segment === 'number'
    ? `${task.stops[index + hit.segment]}→${task.stops[index + hit.segment + 1]}` : String(hit.segment)))];
  for (const hit of checked.collisions) result.blockingReasons.push(`${hit.obstacleId} 與 ${typeof hit.segment === 'number' ? task.stops[index + hit.segment] + '→' + task.stops[index + hit.segment + 1] : hit.segment} 發生三維干涉，估計穿透 ${(hit.penetrationM * 1000).toFixed(1)} mm`);
  if (checked.collisions.some(hit => hit.segment === 'current-pose')) result.blockingReasons.push('目前 AGV 已處於不安全位置，禁止自動前進；需要人工處理後重新檢查。');
  if (!result.clearanceVerified) result.blockingReasons.push('最小幾何淨空未知，不能視為無限安全');
  else if (result.minimumClearanceM !== null && result.minimumClearanceM < 0.1 - 1e-9) {
    result.blockingReasons.push(`最小淨空 ${(result.minimumClearanceM * 1000).toFixed(1)} mm，低於要求 100 mm（${checked.nearestObstacle || '障礙物'}）`);
    if (checked.nearestPose?.segment === 'current-pose') result.blockingReasons.push('目前位置淨空不足，需要人工處理；不會自動移出危險位置。');
    if (!result.obstacleIds.includes(checked.nearestObstacle)) result.obstacleIds.push(checked.nearestObstacle);
    const rackId = obstacles.find(o => o.id === checked.nearestObstacle)?.rackId;
    if (rackId && !result.blockingRackIds.includes(rackId)) result.blockingRackIds.push(rackId);
    if (checked.nearestPose && !checked.collisions.length) result.affectedSegments.push(typeof checked.nearestPose.segment === 'number'
      ? `${task.stops[index + checked.nearestPose.segment]}→${task.stops[index + checked.nearestPose.segment + 1]}` : String(checked.nearestPose.segment));
  }
  if (!obstacles.length) result.warnings.push('已列舉場景內沒有外部物理障礙；淨空不適用，不是未知淨空的替代值。');
  result.allowed = result.blockingReasons.length === 0;
  result.status = result.allowed ? 'PASS' : result.clearanceVerified ? 'FAIL' : 'NOT_VERIFIED';
  result.blockingReasons = [...new Set(result.blockingReasons)]; result.sampleCount = samples.poses.length;
  return result;
}

function diagnoseActiveCargoRoutes(context = null) {
  const base = context || captureCargoExecutionContext('task1');
  return Object.values(tasks).map(task => {
    const from = stations[task.stops[0]], to = stations[task.stops[1]];
    const here = base.position && rackAligned(base.position, from);
    const report = canExecuteCargoTask(task.id, { ...base, remaining: false, segmentIndex: 0, routePoints: null,
      position: { ...from, y: base.position?.y ?? 0 }, heading: here ? base.heading : Math.atan2(-(to.z - from.z), to.x - from.x), operations: task.cargoOperations });
    return { ...report, routeName: task.stops.join('→'), canStartHere: !!here && report.allowed,
      warnings: [...report.warnings, ...(here ? [] : ['表格採起點及首段朝向作幾何檢查；真正開始前會依實際位置／朝向重驗。'])] };
  });
}

function cargoSafetyStamp() {
  const topology = [], ignored = new Set([rackSandboxGroup, agvRoot, rackHelpers, rackSlotMarkers, rackPreviewRoot, rackPathHelpers, rackRotationHelpers, rackSafetyHelpers]);
  for (const id of Object.keys(stations)) { const marker = scene?.getObjectByName('STATION_' + id); if (marker?.geometry?.type === 'CircleGeometry') ignored.add(marker); }
  const physical = new Map();
  const hasPhysicalMesh = object => {
    if (ignored.has(object) || object.name === 'RACK_CONTACT_CUES') return false;
    if (!physical.has(object)) physical.set(object, object.isMesh || object.children.some(hasPhysicalMesh));
    return physical.get(object);
  };
  const visit = object => {
    if (!hasPhysicalMesh(object)) return;
    topology.push(object.uuid, object.parent?.uuid, object.visible, object.position.x, object.position.y, object.position.z,
      object.quaternion.x, object.quaternion.y, object.quaternion.z, object.quaternion.w, object.scale.x, object.scale.y, object.scale.z,
      object.geometry?.uuid, object.geometry?.attributes?.position?.version);
    object.children.forEach(visit);
  };
  scene?.children.forEach(visit);
  // This is a small scalar/matrix/topology stamp, never a per-frame route sweep or reactive UI write.
  return rackOccupancySignature.value + '/' + cargoSafetyStateRevision.value + '/' + safetyObjectStamp(cargoSafetyObservedObjects) + '/' + topology.join(',');
}

function approveCargoTask(taskId, options = {}) {
  let report;
  try {
    const context = captureCargoExecutionContext(taskId, options);
    report = canExecuteCargoTask(taskId, context);
    // Cache only observable external owners. Never watch the moving AGV or its attached cargo.
    cargoSafetyObservedObjects = [rackRoot, ...Object.values(cargoMeshes).filter(group => {
      for (let p = group; p; p = p.parent) if (p === agvRoot || p === rackRoot) return false;
      return true;
    })].filter(Boolean);
    scene?.traverse(mesh => {
      if (!mesh.isMesh || !context.snapshot?.external.some(o => o.sourceUuid === mesh.uuid)) return;
      if (!cargoSafetyObservedObjects.includes(mesh)) cargoSafetyObservedObjects.push(mesh);
    });
  } catch (error) { report = { allowed: false, status: 'NOT_VERIFIED', taskId, blockingReasons: ['安全檢查失敗：' + (error?.message || '資料無效')] }; }
  cargoExecutionSafety.value = report;
  if (report.allowed) { activeCargoSafetyApproval = { taskId, stamp: cargoSafetyStamp(), stateRevision: cargoSafetyStateRevision.value }; cargoSafetyMessage.value = ''; }
  else { activeCargoSafetyApproval = null; cargoSafetyMessage.value = `${taskId} 無法${options.remaining ? '繼續' : '開始'}：${report.blockingReasons.join('；')}`; }
  return report.allowed;
}

function suspendCargoForSafety(boundary = false) {
  stopTurnVoice(); silenceAudio();
  taskWarning.value = cargoSafetyMessage.value;
  if (boundary) {
    cargoSafetyQueueBoundary = true;
    queuePausedFrom = 'running'; queueState.value = 'paused'; queueAwaitingTask = false;
  } else if (canPauseSimulation.value) {
    withQueueExecutor(pauseSimulation);
    if (queueOwnsTask.value) { queuePausedFrom = 'running'; queueState.value = 'paused'; }
  } else if (simulationState.value === 'waiting_product') {
    pausedSimulationState = 'waiting_product'; simulationState.value = 'paused';
    if (queueOwnsTask.value) { queuePausedFrom = 'waiting_product'; queueState.value = 'paused'; }
  }
  if (queueOwnsTask.value) queueMessage.value = cargoSafetyMessage.value + '；佇列保留，未跳過或完成此任務。';
  setWarningLights(false);
}

function ensureCargoSafetyBeforeFrame() {
  if (!['running', 'preparing', 'lifting', 'lowering'].includes(simulationState.value) || !activeTaskId.value) return true;
  if (activeCargoSafetyApproval?.taskId === activeTaskId.value && activeCargoSafetyApproval.stamp === cargoSafetyStamp()) return true;
  if (!activeCargoSafetyApproval || activeCargoSafetyApproval.stateRevision === cargoSafetyStateRevision.value) {
    cargoSafetyStateRevision.value++; cargoRouteSafetyReports.value = [];
  }
  // Recheck this one remaining route only on a revision/obstacle transition, before any displacement.
  if (approveCargoTask(activeTaskId.value, { remaining: true })) return true;
  suspendCargoForSafety(); return false;
}

function refreshExecutionSafety() {
  if (disposed) return;
  try {
    cargoSafetyStateRevision.value++;
    const context = captureCargoExecutionContext('task1');
    cargoRouteSafetyReports.value = diagnoseActiveCargoRoutes(context);
    if (rackPreviewReady.value) for (const id of Object.keys(RACK_SLOTS)) {
      const report = { ...summarizeRackRouteSafety(id, diagnoseRackRouteConflicts(id, context.snapshot)), revision: ++rackSafetyRevision,
        occupancySignature: rackOccupancySignature.value, stale: false };
      rackSafetyReports.value = { ...rackSafetyReports.value, [id]: report };
      rackRoutePlans.value = { ...rackRoutePlans.value, [id]: report.routePlan || null };
    }
    if (rackSafetyReport.value?.path && rackPreviewReady.value) buildRackSafetyPreview(rackSafetyReport.value);
    if (['running', 'lifting', 'lowering'].includes(simulationState.value)) ensureCargoSafetyBeforeFrame();
  } catch (error) { cargoSafetyMessage.value = '安全診斷尚未完成：' + (error?.message || '資料無效'); }
}

function rackSafetyHull(points) {
  const sorted = points.map(p => ({ x: p.x, z: p.z })).sort((a, b) => a.x - b.x || a.z - b.z);
  const cross = (a, b, c) => (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x);
  const chain = list => { const hull = []; for (const p of list) { while (hull.length > 1 && cross(hull[hull.length - 2], hull[hull.length - 1], p) <= 1e-12) hull.pop(); hull.push(p); } return hull; };
  const lo = chain(sorted), hi = chain([...sorted].reverse());
  return lo.slice(0, -1).concat(hi.slice(0, -1));
}

function rackSafetyMeshPoints(mesh, inverse = null) {
  mesh.updateWorldMatrix(true, false); mesh.geometry.computeBoundingBox();
  const box = mesh.geometry.boundingBox;
  if (!box || box.isEmpty()) return [];
  const matrix = mesh.matrixWorld.clone(); if (inverse) matrix.premultiply(inverse);
  return [box.min.x, box.max.x].flatMap(x => [box.min.y, box.max.y].flatMap(y => [box.min.z, box.max.z].map(z => new THREE.Vector3(x, y, z).applyMatrix4(matrix))));
}

function rackSafetyCollider(part, position = { x: 0, y: 0, z: 0 }, yaw = 0) {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  const polygon = (part.hull || rackSafetyHull(part.points)).map(p => ({ x: position.x + p.x * c + p.z * s, z: position.z - p.x * s + p.z * c }));
  return { id: part.id, role: part.role, polygon, minY: position.y + (part.bottomY ?? Math.min(...part.points.map(p => p.y))), maxY: position.y + (part.topY ?? Math.max(...part.points.map(p => p.y))),
    minX: Math.min(...polygon.map(p => p.x)), maxX: Math.max(...polygon.map(p => p.x)), minZ: Math.min(...polygon.map(p => p.z)), maxZ: Math.max(...polygon.map(p => p.z)) };
}

// Capture real world matrices once on explicit request; the calculation functions below only read this snapshot.
// Candidate-only analysis. All transforms below are numeric; production gates remain unchanged.
const RACK_LAYOUT_SEARCH = Object.freeze({ radius: 2, coarse: 0.25, fine: 0.05, margin: 0.1, maxCandidates: 3, maxCombinations: 4, maxGrid: 12000 });
const RACK_LAYOUT_WEIGHTS = Object.freeze({ cargo: 100, offset: -12, distance: -1, turns: -2, degrees: -0.01, clearance: 5, zones: -3 });
const rackLayoutSettings = ref({ ...RACK_LAYOUT_SEARCH });
const rackLayoutScope = ref('all');
const rackLayoutCandidates = ref([]);
const rackLayoutCombinations = ref([]);
const rackLayoutStats = ref({});
const rackLayoutProgress = ref('尚未搜尋；不會套用候選');
const rackLayoutSearching = ref(false);
let rackLayoutWork = null, rackLayoutPreview = null, rackLayoutStamp = null;
const rackLayoutRows = computed(() => rankRackLayoutCandidates(rackLayoutCandidates.value));
watch(rackPreviewReady, ready => { if (!ready) cancelRackLayoutSearch('AGV 狀態變更，分析已取消'); }, { flush: 'sync' });

function rackLayoutCurrentStamp() {
  return cargoSafetyStamp() + '/' + safetyObjectStamp([agvRoot,liftNode].filter(Boolean));
}

function rackLayoutAccess(slotId, center, heading, snapshot) {
  const direction = { x: Math.cos(heading), z: -Math.sin(heading) };
  // Rack yaw and vehicle entry yaw are deliberately independent.
  const rectangle = { minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 };
  const rp = rackProjectedExtent(rackPolygon(rectangle, center, snapshot.rackYaw), center, direction);
  const vp = rackProjectedExtent(rackPolygon(snapshot.footprint, center, heading), center, direction);
  const point = n => ({ x: center.x + direction.x * n, z: center.z + direction.z * n });
  return { slotId, rackCenter: { ...center }, entryHeading: heading, exitHeading: heading - Math.PI,
    waitingPoint: point(rp.min - vp.max - RACK_CONFIG.approachMargin), entryPoint: point(rp.min),
    exitPoint: point(rp.min - Math.max(vp.max, -rp.min) - RACK_CONFIG.approachMargin) };
}

function generateRackLayoutCandidates(slotId, settings, snapshot, centers = null) {
  const slot = RACK_SLOTS[slotId]; if (!slot) return [];
  const points = centers || [];
  if (!centers) {
    points.push({ x: slot.x, z: slot.z });
    const n = Math.floor(settings.radius / settings.coarse + 1e-8);
    for (let ix = -n; ix <= n; ix++) for (let iz = -n; iz <= n; iz++) points.push({ x: slot.x + ix * settings.coarse, z: slot.z + iz * settings.coarse });
  }
  const candidates = [], seen = new Set();
  for (const center of points) for (const heading of [rackHeading(slot), 0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
    if (Math.abs(center.x - slot.x) > settings.radius + 1e-7 || Math.abs(center.z - slot.z) > settings.radius + 1e-7) continue;
    const key = [center.x.toFixed(5), center.z.toFixed(5), Math.atan2(Math.sin(heading), Math.cos(heading)).toFixed(5)].join(':');
    if (seen.has(key)) continue; seen.add(key);
    candidates.push({ candidateId: slotId + ':' + key, slotId, rackId: snapshot.rackId, candidateCenterX: center.x, candidateCenterZ: center.z,
      candidateWorldYaw: snapshot.rackYaw, ...rackLayoutAccess(slotId, center, heading, snapshot),
      baseline: Math.hypot(center.x - slot.x, center.z - slot.z) < 1e-7 && Math.abs(heading - rackHeading(slot)) < 1e-7,
      offsetM: Math.hypot(center.x - slot.x, center.z - slot.z), stationDistanceM: Math.hypot(center.x - stations[slot.station].x, center.z - stations[slot.station].z),
      status: 'NOT_VERIFIED', reasons: ['尚未完整掃掠'], environment: 'ENVIRONMENT_NOT_VERIFIED' });
  }
  return candidates;
}

function rackLayoutQuickScreen(candidate, snapshot, cache = null) {
  const grounded = snapshot.payload.map(p => rackSafetyCollider(p, { ...candidate.rackCenter, y: snapshot.groundY }, snapshot.rackYaw));
  // Reject demonstrable endpoint penetrations only. A clear quick screen is never a PASS.
  let blocked = 0;
  const centerKey = candidate.candidateCenterX+':'+candidate.candidateCenterZ;
  const cachedBlocked = cache?.get('starts:'+centerKey);
  for (const task of cachedBlocked === undefined ? Object.values(tasks) : []) {
    const p = stations[task.stops[0]], next = stations[task.stops[1]], yaw = Math.atan2(-(next.z - p.z), next.x - p.x);
    const radius = Math.hypot(RACK_CONFIG.length, RACK_CONFIG.width) / 2 + Math.max(...Object.values(snapshot.footprint).map(Math.abs)) * Math.SQRT2;
    if (Math.hypot(p.x-candidate.rackCenter.x,p.z-candidate.rackCenter.z)>radius+1e-6) continue;
    if (snapshot.body.some(part => grounded.some(o => rackSafetyClearance(rackSafetyCollider(part, { ...p, y: snapshot.groundY }, yaw), o).penetrationM > 1e-6))) blocked++;
  }
  if(cachedBlocked !== undefined) blocked=cachedBlocked; else cache?.set('starts:'+centerKey,blocked);
  const center = { ...candidate.rackCenter, y: snapshot.groundY };
  const fitKey='fit:'+candidate.entryHeading;
  let fitCollision=cache?.get(fitKey);
  if(fitCollision===undefined){fitCollision=snapshot.body.some(p => { const mover=rackSafetyCollider(p,center,candidate.entryHeading);return grounded.some(o=>rackOverlap3D(mover,o)>1e-6); });cache?.set(fitKey,fitCollision);}
  const externalCollision = grounded.some(p => snapshot.external.some(o => rackSafetyClearance(p, o).clearanceM < 0.1 - 1e-9));
  const conservativeRadius=Math.hypot(RACK_CONFIG.length,RACK_CONFIG.width)/2+Math.max(...Object.values(snapshot.footprint).map(Math.abs))*Math.SQRT2+0.1;
  const potentiallyBlockedRoutes=Object.values(tasks).filter(t=>t.stops.slice(1).some((stop,i)=>rackPointSegmentDistance(candidate.rackCenter,stations[t.stops[i]],stations[stop])<conservativeRadius)).length;
  return { eligible: !fitCollision && !externalCollision, score: (9-potentiallyBlockedRoutes)*100+(9-blocked)*5-candidate.offsetM*12-candidate.stationDistanceM,
    blockedAtStart: blocked, potentiallyBlockedRoutes, reason: fitCollision ? 'INTERNAL_FIT：中心姿態已穿透' : externalCollision ? 'EXTERNAL_CLEARANCE：候選貨架外部不足 100 mm' : '僅快速篩選，未完整驗證' };
}

function rackLayoutCheck(path, snapshot, loadState, rackPosition, scenario = 'main', liftHeading = snapshot.rackYaw) {
  const state = { snapshot, scenario, loadState, rackPosition, rackYaw: snapshot.rackYaw, entryHeading: liftHeading, holdLiftYaw: true };
  const samples = sampleAgvSweptPath(path, state);
  const internal = checkSweptMeshCollision(samples, []);
  // Internal gaps never enter the external 100 mm criterion. Retain the carried payload as a mover.
  const externalState = loadState === 'CARRYING_RACK' ? state : { ...state, snapshot: { ...snapshot, payload: [] } };
  const external = checkSweptMeshCollision({ ...samples, vehicleState: externalState }, snapshot.external);
  // The carried rack is still checked internally; do not label its own contact as an external obstacle.
  external.collisions = external.collisions.filter(hit => !hit.obstacleId.startsWith(snapshot.rackId + '/'));
  const internalGap = internal.minObstacleClearanceM ?? internal.minClearanceM;
  return { valid: internal.valid && external.valid, internal, external, sampleCount: samples.poses.length,
    internalGapM: internalGap, externalGapM: external.minObstacleClearanceM,
    externalEnumeratedEmpty: snapshot.external.length === 0,
    collisions: [...internal.collisions, ...external.collisions] };
}

function* rackLayoutNonContactGap(candidate, snapshot) {
  let minimum = Infinity;
  // Separate the intended Lift/support interface from the clearance to legs/body.
  for (let degree = 0; degree <= 180; degree++) {
    const center = { ...candidate.rackCenter, y: snapshot.groundY }, yaw = candidate.entryHeading - degree * Math.PI / 180;
    const parts = snapshot.payload.filter(p => p.role !== 'rackCargo').map(p => rackSafetyCollider(p,
      { ...center, y: center.y + (candidate.slotId === 'C8' ? 0 : snapshot.rackLift) }, snapshot.rackYaw));
    const body = snapshot.body.map(p => rackSafetyCollider(p, center, yaw));
    const lift = rackSafetyCollider(snapshot.lift, { ...center, y: center.y + (candidate.slotId === 'C8' ? 0 : snapshot.liftTravel) }, snapshot.rackYaw);
    for (const obstacle of parts) {
      for (const mover of body) minimum = Math.min(minimum, rackSafetyClearance(mover, obstacle).clearanceM);
      if (obstacle.role !== 'support') minimum = Math.min(minimum, rackSafetyClearance(lift, obstacle).clearanceM);
    }
    if(degree%10===0)yield;
  }
  return Number.isFinite(minimum) ? minimum : null;
}

function rackLayoutClearanceAllowed(gap, enumeratedEmpty, required = 0.1) {
  return Number.isFinite(gap) ? gap >= Math.max(0.1, required) - 1e-9 : enumeratedEmpty;
}

function* evaluateRackLayoutCandidate(candidate, context, settings) {
  const s = context.snapshot, c = { ...candidate, collisionDetails: [], cargoTaskResults: [], rackRouteResults: [], reasons: [],
    rackTransportConnectors: [], inboundConnector: null, outboundConnector: null };
  const fits = [], external = [], center = c.rackCenter;
  const check = (label, path, snapshot, load, scenario = 'main') => {
    const result = rackLayoutCheck(path, snapshot, load, center, scenario);
    fits.push(result); external.push(result);
    c.rackRouteResults.push({ phase: label, loadState: load, valid: result.valid, collisions: result.collisions.length, samples: result.sampleCount });
    c.collisionDetails.push(...result.collisions.map(hit => ({ ...hit, phase: label })));
  };
  // J29 picks up a grounded rack. P5/C8 arrive with that same rack already lifted.
  check('進入', { segments: [{ from: c.waitingPoint, to: c.entryPoint }, { from: c.entryPoint, to: center }], initialHeading: c.entryHeading, finalHeading: c.entryHeading }, s, c.slotId === 'J29' ? 'EMPTY' : 'CARRYING_RACK'); yield;
  // Check the entire contact/rise/lower stroke at <=2 mm; payload rises only after contact.
  for (let i = 0; i <= 30; i++) {
    const height = s.liftTravel * i / 30;
    const phase = { ...s, liftTravel: height, rackLift: Math.max(0, height - s.contactTravel) };
    const poses = [{ ...center, heading: c.entryHeading, angle: null, segment: 'lift-' + i, distanceM: 0 }];
    const state = { snapshot: phase, scenario: 'rotate', loadState: 'CARRYING_RACK', rackPosition: center, rackYaw: s.rackYaw, entryHeading: s.rackYaw, holdLiftYaw: true };
    const samples = { valid: true, poses, vehicleState: state };
    const a = checkSweptMeshCollision(samples, []), b = checkSweptMeshCollision(samples, s.external);
    fits.push({ valid: a.valid, internal: a, internalGapM: a.minObstacleClearanceM ?? a.minClearanceM });
    external.push({ external: b, externalGapM: b.minObstacleClearanceM, externalEnumeratedEmpty: !s.external.length });
    c.collisionDetails.push(...a.collisions.map(hit => ({ ...hit, phase: '頂升／下降 ' + (height * 1000).toFixed(0) + ' mm' })), ...b.collisions.filter(hit => !hit.obstacleId.startsWith(s.rackId + '/')));
    if (i % 6 === 0) yield;
  }
  const exitSnapshot = c.slotId === 'C8' ? { ...s, payload: s.payload.filter(p => p.role !== 'rackCargo') } : s;
  check('順時針 180°，貨架與 Lift 固定世界 yaw', { rackCenter: center, entryHeading: c.entryHeading }, exitSnapshot, c.slotId === 'C8' ? 'RACK_GROUNDED' : 'CARRYING_RACK', 'rotate'); yield;
  check('正向退出', { segments: [{ from: center, to: c.exitPoint }], useSegments: true, initialHeading: c.exitHeading, finalHeading: c.exitHeading }, exitSnapshot, c.slotId === 'C8' ? 'RACK_GROUNDED' : 'CARRYING_RACK'); yield;
  const occupancy = context.occupancy.map(r => ({ ...r, slotId: c.slotId, worldPosition: { ...center, y: s.groundY }, worldYaw: s.rackYaw * 180 / Math.PI,
    worldQuaternion: { x: 0, y: Math.sin(s.rackYaw / 2), z: 0, w: Math.cos(s.rackYaw / 2) }, grounded: true, carried: false, transport: 'grounded', occupied: true }));
  for (const task of Object.values(tasks)) {
    const from = stations[task.stops[0]], to = stations[task.stops[1]];
    c.cargoTaskResults.push(canExecuteCargoTask(task.id, { ...context, hypothetical: true, occupancy, remaining: false,
      position: { ...from, y: context.position.y }, heading: Math.atan2(-(to.z - from.z), to.x - from.x), operations: task.cargoOperations })); yield;
  }
  const gaps = fits.map(f => f.internalGapM).filter(Number.isFinite), egaps = external.map(f => f.externalGapM).filter(Number.isFinite);
  c.internalFitResult = { category: 'INTERNAL_FIT', status: fits.every(f => f.valid && !f.internal.collisions.length) && s.mechanismValid ? 'PASS' : 'FAIL', minimumGapM: gaps.length ? Math.min(...gaps) : null,
    minimumNonContactGapM: yield* rackLayoutNonContactGap(c, s), entryGapM: fits[0].internalGapM,
    note: '允許定義的 Lift 相切接觸；間隙不代表製造公差或實場安全認證' };
  c.externalClearanceResult = { category: 'EXTERNAL_CLEARANCE', requiredM: Math.max(0.1, settings.margin), minimumGapM: egaps.length ? Math.min(...egaps) : null,
    status: external.every(f => f.external.valid && !f.external.collisions.length && rackLayoutClearanceAllowed(f.externalGapM, f.externalEnumeratedEmpty, settings.margin)) ? 'PASS' : 'FAIL',
    note: s.external.length ? '僅列舉的已建模外部障礙' : '已列舉無其他外部障礙，淨空不適用；不以無限大加分' };
  c.cargoPassCount = c.cargoTaskResults.filter(r => r.allowed).length;
  c.cargoFailCount = c.cargoTaskResults.filter(r => r.status === 'FAIL').length;
  c.cargoNotVerifiedCount = 9 - c.cargoPassCount - c.cargoFailCount;
  c.blockedTaskIds = c.cargoTaskResults.filter(r => !r.allowed).map(r => r.taskId);
  c.collisionSegments = [...new Set(c.cargoTaskResults.flatMap(r => r.affectedSegments))];
  c.minimumExternalClearanceM = c.externalClearanceResult.minimumGapM;
  c.zoneOverlaps = layoutEdges.filter(([a,b]) => { const corridor=rackTravelPolygon(stations[a],stations[b],s.footprint);
    return rackCircleHitsPolygon(center,Math.hypot(RACK_CONFIG.length,RACK_CONFIG.width)/2+settings.margin,corridor)
      || rackPolygonsOverlap(rackTravelPolygon(c.waitingPoint,center,s.footprint),corridor)
      || rackPolygonsOverlap(rackTravelPolygon(center,c.exitPoint,s.footprint),corridor);
  }).map(([a,b]) => ({ category: 'ZONE_OVERLAP', status: 'WARNING', routeId: a + '↔' + b }));
  c.geometryPassed = c.internalFitResult.status === 'PASS' && c.externalClearanceResult.status === 'PASS' && Math.abs(s.rackYaw) < 1e-7;
  c.status = c.geometryPassed ? 'NOT_VERIFIED' : 'FAIL'; c.allowed = false;
  c.reasons = [!c.geometryPassed ? '內部配合／外部淨空／貨架朝向未通過' : '局部幾何通過；運輸需整體組合驗證', 'ENVIRONMENT_NOT_VERIFIED：缺少工廠邊界、牆柱及設備，候選不可直接安裝'];
  c.scoreDetails = { cargo: c.cargoPassCount, offset: c.offsetM, distance: 0, turns: 0, degrees: 0,
    clearance: Math.min(c.minimumExternalClearanceM ?? 0, 0.5), zones: c.zoneOverlaps.length };
  c.score = Object.entries(RACK_LAYOUT_WEIGHTS).reduce((sum,[key,w]) => sum + w * c.scoreDetails[key],0);
  return c;
}

function rankRackLayoutCandidates(candidates) {
  return [...candidates].sort((a,b) => Number(b.geometryPassed) - Number(a.geometryPassed) || Number(!!b.transportGeometryVerified)-Number(!!a.transportGeometryVerified) || (b.score ?? -Infinity) - (a.score ?? -Infinity) || a.candidateId.localeCompare(b.candidateId));
}

function* rackLayoutConnector(from, to, initialHeading, finalHeading, snapshot, loadState, rackPosition, settings) {
  const map = { valid: true, snapshot, loadState, rackPosition, obstacles: snapshot.external,
    generationObstacles: [...snapshot.external, ...(loadState === 'CARRYING_RACK' ? [] : snapshot.payload.map(p => rackSafetyCollider(p, { ...rackPosition, y: snapshot.groundY }, snapshot.rackYaw)))], entryHeading: snapshot.rackYaw, holdLiftYaw: true };
  const attempts = [];
  for (const candidate of generateRackBypassCandidates(from, to, map, { initialHeading, finalHeading })) {
    const path = { segments: candidate.points.slice(1).map((p,i) => ({ from: candidate.points[i], to:p })), initialHeading, finalHeading };
    const result = rackLayoutCheck(path, snapshot, loadState, rackPosition);
    const status = !result.valid ? 'NOT_VERIFIED' : result.collisions.length || !rackLayoutClearanceAllowed(result.externalGapM, result.externalEnumeratedEmpty, settings.margin) ? 'FAIL' : 'PASS';
    const collision = { ...result.external, collisions: result.collisions, minObstacleClearanceM: result.externalGapM };
    attempts.push({ ...candidate, status, metrics: rackRouteMetrics(candidate, { poses: Array(result.sampleCount) }, collision, snapshot.selectedSpeed), collisions: result.collisions,
      minimumExternalClearanceM: result.externalGapM }); yield;
  }
  // Finite, capped clearance scoring: empty modeled space is not an infinite safety score.
  return attempts.filter(r => r.status === 'PASS').sort((a,b) => a.metrics.totalDistanceM - b.metrics.totalDistanceM || a.metrics.turnCount - b.metrics.turnCount)[0] || null;
}

function* evaluateRackLayoutCombination(layout, context, settings) {
  const s = context.snapshot, legs = [], reasons = [], [j,p,c] = layout;
  if (!layout.every(v => v?.geometryPassed) || layout.some(v => Math.abs(v.candidateWorldYaw) > 1e-7)) return { status: 'FAIL', allowed:false, reasons:['局部幾何／固定世界 yaw 未通過'], candidates: layout };
  // Only one rack exists in this numeric schedule: at J, carried, then grounded at C.
  const definitions = [
    { id:'H→J29', from:stations.H, to:j.waitingPoint, yaw:context.heading, end:j.entryHeading, load:'EMPTY', rack:j.rackCenter, cargo:'blue' },
    { id:'J29→P5', from:j.exitPoint, to:p.waitingPoint, yaw:j.exitHeading, end:p.entryHeading, load:'CARRYING_RACK', rack:j.rackCenter, cargo:'blue' },
    { id:'P5→C8', from:p.exitPoint, to:c.waitingPoint, yaw:p.exitHeading, end:c.entryHeading, load:'CARRYING_RACK', rack:p.rackCenter, cargo:'orange' },
    { id:'C8→H', from:c.exitPoint, to:stations.H, yaw:c.exitHeading, end:0, load:'EMPTY', rackState:'RACK_GROUNDED', rack:c.rackCenter, cargo:'none' }
  ];
  for (const d of definitions) {
    const payload = s.payload.filter(part => part.role !== 'rackCargo' || d.cargo !== 'none');
    const result = yield* rackLayoutConnector(d.from,d.to,d.yaw,d.end,{...s,payload},d.load,d.rack,settings);
    legs.push({ routeId:d.id, loadState:d.load, rackState:d.rackState || (d.load==='EMPTY'?'RACK_GROUNDED':'CARRIED'), cargo:d.cargo, selected:result });
    if (!result) reasons.push(d.id + ' 無通過完整取樣與 100 mm 的連續銜接');
  }
  const geometryPassed = legs.every(l => l.selected);
  const distance = legs.reduce((n,l)=>n+(l.selected?.metrics.totalDistanceM || 0),0) + layout.reduce((n,v)=>n + Math.hypot(v.waitingPoint.x-v.rackCenter.x,v.waitingPoint.z-v.rackCenter.z) + Math.hypot(v.exitPoint.x-v.rackCenter.x,v.exitPoint.z-v.rackCenter.z),0);
  const turns = legs.reduce((n,l)=>n+(l.selected?.metrics.turnCount || 0),0)+3;
  const candidateDetails=layout.map(item=>({...item,scoreDetails:{...item.scoreDetails}}));
  for (let i=0;i<candidateDetails.length;i++) {
    const item=candidateDetails[i]; item.inboundConnector=legs[i]; item.outboundConnector=legs[i+1]; item.rackTransportConnectors=legs;item.transportGeometryVerified=geometryPassed;
    item.routeDistanceM=(legs[i]?.selected?.metrics.totalDistanceM||0)+Math.hypot(item.waitingPoint.x-item.rackCenter.x,item.waitingPoint.z-item.rackCenter.z)+Math.hypot(item.exitPoint.x-item.rackCenter.x,item.exitPoint.z-item.rackCenter.z);
    item.routeTurnCount=(legs[i]?.selected?.metrics.turnCount||0)+1;
    item.scoreDetails={...item.scoreDetails,distance:item.routeDistanceM,turns:item.routeTurnCount,degrees:(legs[i]?.selected?.metrics.totalTurnDegrees||0)+180};
    item.score=Object.entries(RACK_LAYOUT_WEIGHTS).reduce((sum,[key,w])=>sum+w*item.scoreDetails[key],0);
  }
  const totalDegrees=legs.reduce((n,l)=>n+(l.selected?.metrics.totalTurnDegrees||0),0)+540;
  const finiteGaps=legs.map(l=>l.selected?.metrics.minimumClearanceM).filter(Number.isFinite);
  const scoreDetails={cargo:layout.reduce((n,v)=>n+v.cargoPassCount,0)/3,offset:layout.reduce((n,v)=>n+v.offsetM,0),distance,turns,degrees:totalDegrees,
    clearance:finiteGaps.length?Math.min(...finiteGaps,0.5):0,zones:layout.reduce((n,v)=>n+v.zoneOverlaps.length,0)};
  return { candidates:layout.map(v=>v.candidateId), candidateDetails, legs, geometryPassed, status:geometryPassed ? 'NOT_VERIFIED' : 'FAIL', allowed:false,
    totalDistanceM:distance, turnCount:turns, totalTurnDegrees:totalDegrees,scoreDetails,score:Object.entries(RACK_LAYOUT_WEIGHTS).reduce((n,[key,w])=>n+w*scoreDetails[key],0),
    reasons:[...reasons,'ENVIRONMENT_NOT_VERIFIED：無完整工廠邊界／設備；不得接入正式執行'], method:'離散包圍體近似，非精確連續碰撞證明' };
}

function summarizeRackLayoutOptimization(candidates, combinations) {
  return { executableCount: candidates.filter(c=>c.allowed).length, geometryCount:candidates.filter(c=>c.geometryPassed).length,
    combinationGeometryCount:combinations.filter(c=>c.geometryPassed).length,
    message:'目前搜尋範圍無可執行候選；已建模幾何結果與實際安裝／執行資格分開，需補齊環境資料。' };
}

function* rackLayoutSearch(context, settings, scope) {
  const ids = scope === 'all' ? Object.keys(RACK_SLOTS) : [scope], results=[], stats={};
  for (const id of ids) {
    const started=performance.now(), coarse=generateRackLayoutCandidates(id,settings,context.snapshot), screened=[], quickCache=new Map();
    for (const candidate of coarse) { candidate.quick=rackLayoutQuickScreen(candidate,context.snapshot,quickCache); screened.push(candidate); if (screened.length % 8 === 0) yield; }
    const best=screened.filter(c=>c.quick.eligible).sort((a,b)=>b.quick.score-a.quick.score).slice(0,2), fineCenters=[];
    for(const b of best) for(let x=-1;x<=1;x++) for(let z=-1;z<=1;z++) fineCenters.push({x:b.candidateCenterX+x*settings.fine,z:b.candidateCenterZ+z*settings.fine});
    const fine=generateRackLayoutCandidates(id,settings,context.snapshot,fineCenters);
    const seen=new Set(screened.map(c=>c.candidateId));
    for(const candidate of fine) if(!seen.has(candidate.candidateId)){candidate.quick=rackLayoutQuickScreen(candidate,context.snapshot,quickCache);screened.push(candidate);seen.add(candidate.candidateId);yield;}
    const baseline=screened.find(c=>c.baseline), eligible=screened.filter(c=>c.quick.eligible&&!c.baseline).sort((a,b)=>b.quick.score-a.quick.score);
    const distinct=[], selectedCenters=new Set();
    for(const item of eligible){const key=item.candidateCenterX.toFixed(5)+':'+item.candidateCenterZ.toFixed(5);if(!selectedCenters.has(key)){distinct.push(item);selectedCenters.add(key);}if(distinct.length>=settings.maxCandidates-1)break;}
    const selected=[baseline,...distinct.slice(0,settings.maxCandidates-1)].filter(Boolean);
    let passed=0;
    for(const candidate of selected){rackLayoutProgress.value=id+' 完整掃掠 '+(results.filter(r=>r.slotId===id).length+1)+'/'+selected.length;const result=yield* evaluateRackLayoutCandidate(candidate,context,settings);results.push(result);if(result.geometryPassed)passed++;yield;}
    stats[id]={total:screened.length,quickPassed:screened.filter(c=>c.quick.eligible).length,fullChecked:selected.length,fullPassed:passed,
      rejectedAtQuick:screened.filter(c=>!c.quick.eligible).map(c=>c.quick.reason).reduce((m,r)=>({...m,[r]:(m[r]||0)+1}),{}),
      notFullyChecked:screened.length-selected.length,seconds:(performance.now()-started)/1000};
    rackLayoutStats.value={...stats};
  }
  const combinations=[];
  if(scope==='all'){
    const top=id=>rankRackLayoutCandidates(results.filter(c=>c.slotId===id&&c.geometryPassed)).slice(0,2);
    const lists=['J29','P5','C8'].map(top);
    outer:for(const j of lists[0])for(const p of lists[1])for(const c of lists[2]){
      const combination=yield* evaluateRackLayoutCombination([j,p,c],context,settings);combinations.push(combination);
      for(const detail of combination.candidateDetails||[]){const index=results.findIndex(item=>item.candidateId===detail.candidateId);if(index>=0&&(!results[index].transportGeometryVerified||detail.score>results[index].score))results[index]=detail;}
      yield;if(combinations.length>=settings.maxCombinations)break outer;
    }
  }
  combinations.sort((a,b)=>Number(b.geometryPassed)-Number(a.geometryPassed)||b.score-a.score||a.totalDistanceM-b.totalDistanceM);
  return {results,stats,combinations};
}

function startRackLayoutSearch() {
  if(disposed||rackLayoutSearching.value||!rackPreviewReady.value||!cargoInitialized.value)return;
  const p=rackLayoutSettings.value, settings={...p,margin:Math.max(0.1,Number(p.margin)),maxCombinations:4};
  if(![p.radius,p.coarse,p.fine,p.margin,p.maxCandidates].every(v=>Number.isFinite(Number(v)))||p.radius<0||p.radius>2||p.coarse<0.1||p.fine<0.01||p.fine>p.coarse||p.coarse>2||p.maxCandidates<1||p.maxCandidates>6||!Number.isInteger(Number(p.maxCandidates))||(2*Math.floor(p.radius/p.coarse)+1)**2*4>RACK_LAYOUT_SEARCH.maxGrid){rackLayoutProgress.value='參數超出限制：半徑 0～2 m、粗格 ≥0.1、細格 ≥0.01 且不大於粗格、完整候選 1～6';return;}
  const context=captureCargoExecutionContext('task1');
  if(!context?.snapshot?.valid||!context.snapshot.mechanismValid||context.snapshot.actualTransport!=='grounded'||context.snapshot.actualRackCargo!=='blue'||context.cargo||Math.abs(context.snapshot.rackYaw)>1e-7){rackLayoutProgress.value='需要有效 GLB、落地藍盒貨架、空車與世界 yaw 0°；不會重設實體狀態';return;}
  clearRackLayoutPreview();rackLayoutCandidates.value=[];rackLayoutCombinations.value=[];rackLayoutStats.value={};
  rackLayoutStamp=rackLayoutCurrentStamp();rackLayoutSearching.value=true;rackLayoutProgress.value='快速篩選中；搜尋範圍不代表可用廠區';
  rackLayoutWork=rackLayoutSearch(context,settings,rackLayoutScope.value);
}

function updateRackLayoutSearch() {
  if(!rackLayoutWork)return;
  if(disposed||!rackPreviewReady.value||rackLayoutCurrentStamp()!==rackLayoutStamp){cancelRackLayoutSearch('快照／AGV 狀態變更，結果已作廢');return;}
  try {const step=rackLayoutWork.next();if(step.done){rackLayoutCandidates.value=step.value.results;rackLayoutStats.value=step.value.stats;rackLayoutCombinations.value=step.value.combinations;rackLayoutProgress.value=summarizeRackLayoutOptimization(step.value.results,step.value.combinations).message;rackLayoutSearching.value=false;rackLayoutWork=null;}}
  catch(error){cancelRackLayoutSearch('搜尋失敗：'+error.message);}
}

function cancelRackLayoutSearch(message='已取消搜尋；未套用任何候選') {
  if(rackLayoutWork){rackLayoutWork.return();rackLayoutWork=null;rackLayoutCandidates.value=[];rackLayoutCombinations.value=[];rackLayoutStats.value={};rackLayoutProgress.value=message;}
  rackLayoutSearching.value=false;clearRackLayoutPreview();
}

function clearRackLayoutPreview() {
  if(rackLayoutPreview){rackLayoutPreview.removeFromParent();disposeObjects(rackLayoutPreview);rackLayoutPreview=null;}
}

function previewRackLayoutCandidate(candidate) {
  if(disposed||!rackPreviewReady.value||rackLayoutSearching.value||rackLayoutCurrentStamp()!==rackLayoutStamp){clearRackLayoutPreview();rackLayoutProgress.value='快照已改變，請重新搜尋後預覽';return;}
  clearRackLayoutPreview();const group=new THREE.Group();group.name='RACK_LAYOUT_CANDIDATE_PREVIEW';
  const line=(points,color,closed=false,y=0.06)=>{const geometry=new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(p.x,p.y??y,p.z)));group.add(closed?new THREE.LineLoop(geometry,new THREE.LineBasicMaterial({color,transparent:true,opacity:0.8})):new THREE.Line(geometry,new THREE.LineBasicMaterial({color})));};
  const bounds={minX:-RACK_CONFIG.length/2,maxX:RACK_CONFIG.length/2,minZ:-RACK_CONFIG.width/2,maxZ:RACK_CONFIG.width/2};
  line(rackPolygon(bounds,RACK_SLOTS[candidate.slotId],0),0x999999,true);
  line(rackPolygon(bounds,candidate.rackCenter,candidate.candidateWorldYaw),0xb385ff,true);
  const corners=rackPolygon(bounds,candidate.rackCenter,candidate.candidateWorldYaw);
  line(corners.map(p=>({...p,y:RACK_CONFIG.height})),0xb385ff,true);
  for(const p of corners)line([{...p,y:0},{...p,y:RACK_CONFIG.height}],0xb385ff);
  line(corners.map(p=>({...p,y:RACK_CONFIG.liftContactY})),0xb385ff,true);
  line([candidate.waitingPoint,candidate.entryPoint,candidate.rackCenter],0x318aff);line([candidate.rackCenter,candidate.exitPoint],0x15d8e5);
  for(const hit of candidate.collisionDetails.slice(0,60))if(hit.position){const {x,z}=hit.position;line([{x:x-.04,z},{x:x+.04,z}],0xff5544);}
  for(const zone of candidate.zoneOverlaps){const [a,b]=zone.routeId.split('↔');line([stations[a],stations[b]],0xe29931);}
  for(const combo of rackLayoutCombinations.value.filter(c=>c.candidates.includes(candidate.candidateId)).slice(0,1))for(const leg of combo.legs||[])if(leg.selected)line(leg.selected.points,0x28c06d);
  scene.add(group);rackLayoutPreview=group;
}


// Isolated, disposable sandbox. No production actor, task, history or storage writes.
const RACK_SANDBOX_LIFT_SPEED = 0.02; // metres/second, 60 mm takes 3 seconds
const rackSandboxDemoOnly = ref(false);
const rackSandboxSpeed = ref(0.2);
const rackSandboxSelection = ref('');
const rackSandboxLayers = ref({ routes: true, slots: true, hits: true });
const rackSandboxEvents = ref([]);
const sandboxRawDetailsOpen = ref(false);
const emptyRackSandbox = () => ({ enabled:false,status:'IDLE',selectedCandidateId:'',activePhase:0,activeAction:'',activeSegmentIndex:0,currentWaypointIndex:0,
  elapsedSec:0,distanceTraveledM:0,totalDistanceM:0,currentSpeedMps:0,agvPosition:{x:0,y:0,z:0},agvHeading:0,liftOffsetM:0,
  rackTransport:'grounded',rackSlotId:'J29',rackWorldPosition:{x:0,y:0,z:0},rackWorldQuaternion:{x:0,y:0,z:0,w:1},rackWorldYaw:0,cargoType:'blue',layout:[],warnings:[],blockingReasons:[],diagnosis:'NOT_VERIFIED' });
const rackSandboxState = ref(emptyRackSandbox());
const rackSandboxChecking = ref(false);
const rackSandboxMessage = ref('尚未產生候選布局；請先執行三格位最佳化。');
const rackSandboxBusy = computed(() => rackSandboxChecking.value || ['RUNNING','PAUSED'].includes(rackSandboxState.value.status));
const rackSandboxOptions = computed(() => rackLayoutCombinations.value.map((combo,index)=>({title:`候選組合 ${index+1}／${combo.totalDistanceM?.toFixed(3) ?? '—'} m`,value:combo.candidates.join('|')})));
let rackSandboxGroup=null, sandboxAgvRoot=null, sandboxLiftPlatform=null, sandboxRack=null, sandboxCargo=null;
let sandboxResources=null, sandboxLiftRest=null, sandboxLayout=null, sandboxMechanism=null, sandboxPlan=[], sandboxActionIndex=0, sandboxActionStarted=false;
let sandboxTurnStart=0,sandboxTurnProgress=0,sandboxValidationWork=null,sandboxApprovedStamp=null,sandboxSourceSignature=null,sandboxValidated=false,sandboxCsvUrl=null;
const sandboxAngles = angle => Math.atan2(Math.sin(angle),Math.cos(angle));
const rackSandboxCanStart = computed(() => rackPreviewReady.value && !rackSandboxChecking.value && rackSandboxState.value.enabled && sandboxValidated
  && (!rackSandboxSelection.value || rackSandboxSelection.value===rackSandboxState.value.selectedCandidateId)
  && ['READY','BLOCKED'].includes(rackSandboxState.value.status) && rackSandboxState.value.elapsedSec===0);
watch(rackSandboxLayers, () => updateRackSandboxLayers(), { deep:true });
watch(rackPreviewReady, ready => { if(!ready && rackSandboxState.value.enabled && rackSandboxBusy.value) blockRackSandbox('正式 AGV 狀態已改變；沙盒停止，需重設並重新驗證。'); }, {flush:'sync'});

// Read-only UI projection of the existing sandbox; never drives simulation transitions.
const RACK_SANDBOX_PHASE_NAMES = ['', 'H → J29', 'J29 頂升', 'J29 旋轉與退出', 'J29 → P5', 'P5 落架、換箱、頂升與退出', 'P5 → C8', 'C8 落架、卸箱與退出', 'C8 → H'];
const rackSandboxMonitor = ref(null);
let sandboxMonitorLastSec = -Infinity;
let sandboxRouteVisuals = null, sandboxRouteVisualResources = null, sandboxRouteRows = [], sandboxPositionMarker = null;

// Sandbox camera state is independent of both production motion and sandbox execution.
const followRackSandboxAgv = ref(false);
const rackSandboxCameraReady = computed(() => rackSandboxState.value.enabled && controlReady.value);
const sandboxCameraWorld = new THREE.Vector3();
const sandboxCameraPreviousWorld = new THREE.Vector3();
const sandboxCameraPending = new THREE.Vector3();
const sandboxCameraStep = new THREE.Vector3();
let sandboxCameraAnchorReady = false;

function resetRackSandboxCamera() {
  followRackSandboxAgv.value = false;
  sandboxCameraAnchorReady = false;
  sandboxCameraPending.set(0, 0, 0);
  sandboxCameraPreviousWorld.set(0, 0, 0);
  sandboxCameraWorld.set(0, 0, 0);
  sandboxCameraStep.set(0, 0, 0);
  if (cameraFraming?.startsWith('sandbox-')) cameraFraming = null;
}

function toggleRackSandboxFollow(enabled) {
  if (!enabled) { resetRackSandboxCamera(); return; }
  if (!rackSandboxCameraReady.value || !sandboxAgvRoot || !camera || !controls || disposed) return;
  // Stop production following before acquiring the shared camera. No actor Transform is changed.
  toggleFollow(false);
  sandboxAgvRoot.getWorldPosition(sandboxCameraPreviousWorld);
  sandboxCameraPending.set(0, 0, 0);
  sandboxCameraAnchorReady = true;
  followRackSandboxAgv.value = true;
}

function updateRackSandboxCamera(deltaTime) {
  if (!followRackSandboxAgv.value) return;
  const s = rackSandboxState.value;
  if (disposed || !s.enabled || !sandboxAgvRoot || !camera || !controls
      || ['STOPPED', 'BLOCKED', 'COMPLETED'].includes(s.status)) {
    resetRackSandboxCamera(); return;
  }
  sandboxAgvRoot.getWorldPosition(sandboxCameraWorld);
  if (!sandboxCameraAnchorReady) {
    sandboxCameraPreviousWorld.copy(sandboxCameraWorld); sandboxCameraAnchorReady = true;
  }
  // Freeze automatic camera motion while paused/ready, including any remaining smoothing lag.
  if (s.status !== 'RUNNING') { sandboxCameraPreviousWorld.copy(sandboxCameraWorld); return; }
  sandboxCameraPending.add(sandboxCameraWorld).sub(sandboxCameraPreviousWorld);
  sandboxCameraPreviousWorld.copy(sandboxCameraWorld);
  const dt = THREE.MathUtils.clamp(Number(deltaTime) || 0, 0, 0.1);
  const alpha = -Math.expm1(-8 * dt); // Exponential damping, independent of frame rate.
  sandboxCameraStep.copy(sandboxCameraPending).multiplyScalar(alpha);
  camera.position.add(sandboxCameraStep);
  controls.target.add(sandboxCameraStep);
  sandboxCameraPending.sub(sandboxCameraStep);
}

function rackSandboxCameraBounds(slotId = null) {
  const bounds = new THREE.Box3();
  if (!rackSandboxState.value.enabled || !sandboxAgvRoot || !sandboxRack || !sandboxLayout) return bounds;
  const ground = sandboxMechanism.groundY;
  const includeSlot = slot => {
    // Candidate footprint plus room above the rack for its cargo and labels.
    const halfX = RACK_CONFIG.length / 2, halfZ = RACK_CONFIG.width / 2;
    bounds.expandByPoint(new THREE.Vector3(slot.rackCenter.x - halfX, ground, slot.rackCenter.z - halfZ));
    bounds.expandByPoint(new THREE.Vector3(slot.rackCenter.x + halfX, ground + RACK_CONFIG.height + 0.35, slot.rackCenter.z + halfZ));
    for (const point of [slot.waitingPoint, slot.entryPoint, slot.exitPoint]) bounds.expandByPoint(new THREE.Vector3(point.x, ground, point.z));
  };
  if (slotId) {
    const slot = sandboxLayout.find(candidate => candidate.slotId === slotId);
    if (!slot) return bounds;
    includeSlot(slot);
    const agvBounds = new THREE.Box3().setFromObject(sandboxAgvRoot);
    const rackBounds = new THREE.Box3().setFromObject(sandboxRack);
    const agvSize = agvBounds.getSize(new THREE.Vector3());
    const vicinity = bounds.clone().expandByScalar(Math.max(agvSize.x, agvSize.z, 0.01));
    // Keep station shots close. Include actual AGV/rack/cargo when they are at or near this station.
    if (vicinity.intersectsBox(agvBounds)) bounds.union(agvBounds);
    if (vicinity.intersectsBox(rackBounds)) bounds.union(rackBounds);
  } else {
    for (const action of sandboxPlan) if (action.type === 'move') {
      for (const point of action.points) bounds.expandByPoint(new THREE.Vector3(point.x, point.y ?? ground, point.z));
    }
    sandboxLayout.forEach(includeSlot);
    bounds.expandByPoint(new THREE.Vector3(stations.H.x, ground, stations.H.z));
    bounds.expandByObject(sandboxAgvRoot);
    bounds.expandByObject(sandboxRack);
  }
  return bounds;
}

function showRackSandboxRoute() {
  if (!rackSandboxCameraReady.value || !camera || !controls || disposed || !sandboxPlan.some(action => action.type === 'move')) return;
  const bounds = rackSandboxCameraBounds();
  if (bounds.isEmpty()) return;
  toggleFollow(false);
  cameraFraming = 'sandbox-route';
  frameBounds(bounds);
}

function focusRackSandboxSlot(slotId) {
  if (!rackSandboxCameraReady.value || !camera || !controls || disposed) return;
  const bounds = rackSandboxCameraBounds(slotId);
  if (bounds.isEmpty()) return;
  toggleFollow(false);
  cameraFraming = 'sandbox-slot:' + slotId;
  frameBounds(bounds);
}

function freeRackSandboxCamera() {
  // Release camera ownership without reframing or moving either model.
  toggleFollow(false);
}

// Display labels only: execution order and completion still come from the approved plan/events.
const RACK_SANDBOX_FLOW_TITLES = [
  'H → J29：空車進站',
  'J29：頂升藍箱貨架',
  'J29：車體旋轉 180° 並出站',
  'J29 → P5：搬運藍箱貨架',
  'P5：卸下藍箱、換橘箱、頂升、旋轉並出站',
  'P5 → C8：搬運橘箱貨架',
  'C8：卸下橘箱、空車旋轉並出站',
  'C8 → H：空車返回充電站',
];
const rackSandboxFlow = computed(() => rackSandboxMonitor.value?.flow || buildRackSandboxFlowView(null, [], []));

function buildRackSandboxFlowView(state, events, plan) {
  const phaseOrder = [...new Set(plan.map(action => action.phase))];
  // Before a plan is validated, show eight pending labels without inventing executable actions.
  const order = phaseOrder.length ? phaseOrder : RACK_SANDBOX_FLOW_TITLES.map((_, index) => index + 1);
  const enabled = !!state?.enabled;
  const activePhase = enabled ? state.activePhase : 0;
  const status = enabled ? state.status : 'UNCREATED';
  const completed = new Set(enabled ? events.filter(event => event.event === 'phaseComplete').map(event => event.phase) : []);
  const currentStatuses = {
    RUNNING: { key: 'running', text: '執行中', icon: '▶' },
    PAUSED: { key: 'paused', text: '暫停中', icon: 'Ⅱ' },
    STOPPED: { key: 'stopped', text: '已停止', icon: '■' },
    BLOCKED: { key: 'blocked', text: '錯誤／中斷（安全阻擋）', icon: '!' },
  };
  const rows = order.map(phase => {
    // A phaseComplete event is authoritative even in the one-frame gap before the next phase.
    const done = status === 'COMPLETED' || completed.has(phase);
    const current = phase === activePhase && !done;
    const appearance = done ? { key: 'completed', text: '已完成', icon: '✓' }
      : current && currentStatuses[status] ? currentStatuses[status]
      : { key: 'pending', text: '待執行', icon: '○' };
    return { phase, title: RACK_SANDBOX_FLOW_TITLES[phase - 1] || `階段 ${phase}`, current, ...appearance };
  });
  const activeIndex = order.indexOf(activePhase);
  const nextPhase = status === 'COMPLETED' ? null : order[activeIndex < 0 ? 0 : activeIndex + 1];
  return {
    rows, phase: activePhase, totalPhases: rows.length,
    currentTitle: activePhase ? RACK_SANDBOX_FLOW_TITLES[activePhase - 1] || `階段 ${activePhase}` : '尚未開始',
    nextTitle: nextPhase ? RACK_SANDBOX_FLOW_TITLES[nextPhase - 1] || `階段 ${nextPhase}` : '—',
    completedCount: rows.filter(row => row.key === 'completed').length,
  };
}

// Scalar display snapshots only; never retain production entities or model references in Vue state.
const rackSandboxPayloadMonitor = computed(() => rackSandboxMonitor.value?.payload || null);
// Read-only display projection; execution and model transforms remain owned by the sandbox.
const rackSandboxTaskView = computed(() => {
  const state = rackSandboxState.value;
  const created = !!state.enabled;
  const payload = created ? rackSandboxPayloadMonitor.value : null;
  const statusText = !created ? '尚未建立' : rackSandboxChecking.value ? '診斷中'
    : ({ IDLE: '待命／尚未就緒', READY: '已就緒', RUNNING: '執行中', PAUSED: '已暫停',
      STOPPED: '已停止（保留快照）', COMPLETED: '已完成', BLOCKED: '安全阻擋' }[state.status] || '未知狀態');
  const cargo = payload ? state.cargoType : null;
  const rackCargoText = { blue: '藍色料箱', orange: '橘色料箱', none: '無料箱' }[cargo] || '—';
  const agvLoadText = !payload ? '—' : payload.carrying === false ? '空車'
    : payload.carrying === true ? ({ blue: '載架＋藍色料箱', orange: '載架＋橘色料箱', none: '載空架' }[cargo] || '載架（料箱狀態未知）') : '—';
  return { created, statusText, rackCargoCode: cargo === 'none' ? 'empty' : cargo || '—', rackCargoText, agvLoadText };
});
const sandboxPayloadQuaternion = new THREE.Quaternion();
const sandboxPayloadForward = new THREE.Vector3();
const sandboxPayloadRackPosition = new THREE.Vector3();
let sandboxPayloadRefreshPending = false;

function rackSandboxWorldYaw(object) {
  object.getWorldQuaternion(sandboxPayloadQuaternion);
  sandboxPayloadForward.set(1, 0, 0).applyQuaternion(sandboxPayloadQuaternion);
  if (Math.hypot(sandboxPayloadForward.x, sandboxPayloadForward.z) < 1e-10) return null;
  const degrees = Math.atan2(-sandboxPayloadForward.z, sandboxPayloadForward.x) * 180 / Math.PI;
  const normalized = ((degrees + 180) % 360 + 360) % 360 - 180;
  return Math.abs(normalized) < 1e-8 ? 0 : normalized;
}

function buildRackSandboxPayloadView(state, action, pose, mechanism) {
  if (!state?.enabled || !pose || !mechanism || !Number.isFinite(mechanism.groundY)
      || !Number.isFinite(mechanism.liftTravel) || mechanism.liftTravel <= 0) return null;
  const riseM = pose.rackPosition.y - mechanism.groundY;
  const onGround = state.rackTransport === 'grounded' && Math.abs(riseM) <= 0.001;
  const station = state.layout.find(slot => Math.hypot(slot.x - pose.rackPosition.x, slot.z - pose.rackPosition.z) <= 0.01)?.slotId;
  const carrying = state.rackTransport === 'carried';
  const location = carrying ? `運送中${station ? `（${station} 上方）` : ''}`
    : station ? `${station}${onGround ? '（落地）' : '（尚未落地）'}`
    : onGround ? '非候選格位（落地）' : '非候選格位／離地';
  let operation = carrying ? '承載中' : onGround ? '貨架落地' : '貨架離地';
  if (action?.type === 'lift' && state.activePhase > 0 && Math.abs(action.target - state.liftOffsetM) > 1e-8) {
    if (action.target > state.liftOffsetM) operation = state.liftOffsetM < mechanism.contactTravel - 0.0005
      ? 'Lift 上升（尚未接觸貨架）' : state.liftOffsetM <= mechanism.contactTravel + 0.0005 ? '接觸中／開始離地' : '頂升中';
    else operation = onGround ? '貨架已落地；Lift 下降至原位' : '下降中';
    const prefix = { PAUSED: '已暫停：', STOPPED: '已停止：', BLOCKED: '安全阻擋：' }[state.status];
    if (prefix) operation = prefix + operation;
  }
  const cargoName = { blue: '藍色料箱', orange: '橘色料箱', none: '無料箱' }[state.cargoType] || '未知料箱狀態';
  return {
    rackId: pose.rackId, location, station: station || '—', transport: state.rackTransport,
    transportName: { grounded: '貨架落地', carried: '由 Sandbox AGV 搬運' }[state.rackTransport] || '未知狀態',
    cargo: state.cargoType, cargoName, carrying, operation,
    rackX: pose.rackPosition.x.toFixed(3), rackZ: pose.rackPosition.z.toFixed(3),
    liftMm: (state.liftOffsetM * 1000).toFixed(1), liftMaxMm: (mechanism.liftTravel * 1000).toFixed(0),
    liftPercent: Math.min(100, Math.max(0, state.liftOffsetM / mechanism.liftTravel * 100)),
    riseMm: (Math.abs(riseM) < 1e-8 ? 0 : riseM * 1000).toFixed(1),
    agvYaw: pose.agvYaw === null ? '—' : pose.agvYaw.toFixed(1),
    rackYaw: pose.rackYaw === null ? '—' : pose.rackYaw.toFixed(1),
  };
}

function readRackSandboxPayloadMonitor() {
  if (disposed || !rackSandboxState.value.enabled || !sandboxRack || !sandboxAgvRoot || !sandboxMechanism) return null;
  sandboxRack.getWorldPosition(sandboxPayloadRackPosition);
  const pose = {
    rackId: sandboxRack.name.replace(/^SANDBOX_/, ''),
    rackPosition: { x: sandboxPayloadRackPosition.x, y: sandboxPayloadRackPosition.y, z: sandboxPayloadRackPosition.z },
    agvYaw: rackSandboxWorldYaw(sandboxAgvRoot), rackYaw: rackSandboxWorldYaw(sandboxRack),
  };
  return buildRackSandboxPayloadView(rackSandboxState.value, sandboxPlan[rackSandboxState.value.activeSegmentIndex], pose, sandboxMechanism);
}

function refreshRackSandboxMonitor(force = false) {
  const s = rackSandboxState.value;
  if (!s.enabled) { rackSandboxMonitor.value = null; sandboxMonitorLastSec = -Infinity; sandboxPayloadRefreshPending = false; return; }
  if (!force && s.elapsedSec - sandboxMonitorLastSec < 0.1) {
    // Events may precede model sync. This existing post-sync call refreshes only the new pose display.
    if (sandboxPayloadRefreshPending && rackSandboxMonitor.value) {
      rackSandboxMonitor.value.payload = readRackSandboxPayloadMonitor();
      sandboxPayloadRefreshPending = false;
    }
    return;
  }
  sandboxMonitorLastSec = s.elapsedSec;
  const action = sandboxPlan[s.activeSegmentIndex];
  const stationPoints = [{ slotId: 'H', x: stations.H.x, z: stations.H.z }, ...s.layout];
  const currentStation = stationPoints.find(p => Math.hypot(p.x - s.agvPosition.x, p.z - s.agvPosition.z) <= 0.01)?.slotId || '站間／進出路徑';
  const destination = ['', 'J29', 'J29', 'J29 出口', 'P5 等待點', 'P5／出口', 'C8 等待點', 'C8／出口', 'H'][s.activePhase] || '—';
  let subAction = s.activeAction || (rackSandboxChecking.value ? '重新診斷中' : '等待開始');
  if (s.status !== 'COMPLETED' && action && s.activePhase) {
    if (action.type === 'cargo') subAction = action.cargo === 'orange' ? '藍箱換橘箱（原子動作）' : '移除橘箱（原子動作）';
    else if (action.type === 'lift') subAction = action.target > 0 ? 'Lift 上升' : (s.rackTransport === 'grounded' ? '貨架已落地；Lift 下降至原位' : 'Lift 下降');
    else if (action.type === 'turn') subAction = s.activePhase === 7 ? '車體空載順時針旋轉 180°' : '車體順時針旋轉 180°';
  }
  const total = s.totalDistanceM;
  rackSandboxMonitor.value = {
    phase: s.activePhase, phaseName: RACK_SANDBOX_PHASE_NAMES[s.activePhase] || '尚未開始', subAction,
    status: { IDLE: '待命', READY: '待命', RUNNING: '執行中', PAUSED: '暫停', COMPLETED: '完成', STOPPED: '停止', BLOCKED: '阻擋' }[s.status] || s.status,
    currentStation, nextStation: s.status === 'COMPLETED' ? '—' : destination,
    distance: s.distanceTraveledM.toFixed(3), total: total > 0 ? total.toFixed(3) : '待診斷',
    percent: total > 0 ? Math.min(100, Math.max(0, s.distanceTraveledM / total * 100)) : 0,
    x: s.agvPosition.x.toFixed(3), z: s.agvPosition.z.toFixed(3), yaw: (sandboxAngles(s.agvHeading) * 180 / Math.PI).toFixed(1),
    lift: (s.liftOffsetM * 1000).toFixed(1), rackRise: ((s.rackWorldPosition.y - (sandboxMechanism?.groundY ?? s.rackWorldPosition.y)) * 1000).toFixed(1),
    rackId: sandboxRack?.name === 'SANDBOX_RACK_001' ? 'RACK_001' : '—', rackSlot: s.rackSlotId || '運送中',
    rackState: s.rackTransport, rackYaw: s.rackWorldYaw.toFixed(1), cargo: s.cargoType,
    speed: s.currentSpeedMps.toFixed(2),
    flow: buildRackSandboxFlowView(s, rackSandboxEvents.value, sandboxPlan),
    payload: readRackSandboxPayloadMonitor(),
  };
  sandboxPayloadRefreshPending = force;
}

function cleanupRackSandboxRouteVisuals() {
  sandboxRouteVisuals?.removeFromParent();
  if (sandboxRouteVisualResources) for (const kind of ['geometries', 'materials', 'textures']) {
    for (const resource of sandboxRouteVisualResources[kind]) {
      sandboxResources?.[kind].delete(resource);
      resource.dispose();
    }
  }
  sandboxRouteVisuals = null; sandboxRouteVisualResources = null; sandboxRouteRows = []; sandboxPositionMarker = null;
}

function buildRackSandboxRouteVisuals() {
  cleanupRackSandboxRouteVisuals();
  if (!rackSandboxGroup || !sandboxResources || !sandboxPlan.length) return;
  sandboxRouteVisualResources = { geometries: new Set(), materials: new Set(), textures: new Set() };
  const own = (kind, resource) => { sandboxRouteVisualResources[kind].add(resource); sandboxResources[kind].add(resource); return resource; };
  sandboxRouteVisuals = new THREE.Group(); sandboxRouteVisuals.name = 'SANDBOX_ROUTE_MONITOR';
  rackSandboxGroup.getObjectByName('sandboxRouteLines').add(sandboxRouteVisuals);
  const y = sandboxMechanism.groundY + 0.025;
  // Derive load state by walking the already-approved plan, including the grounded C8 exit.
  let carried = false;
  sandboxPlan.forEach((action, index) => {
    if (action.type === 'lift') carried = action.target > sandboxMechanism.contactTravel;
    if (action.type !== 'move') return;
    const color = carried ? 0x9fe85c : 0x24cced;
    const makeLine = completed => {
      const geometry = own('geometries', new THREE.BufferGeometry());
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((action.points.length + 1) * 3), 3));
      geometry.setDrawRange(0, 0);
      const material = own('materials', new THREE.LineBasicMaterial({ color, transparent: true, opacity: completed ? 0.28 : 0.55, depthWrite: false, depthTest: true }));
      const line = new THREE.Line(geometry, material); line.frustumCulled = false; sandboxRouteVisuals.add(line); return line;
    };
    sandboxRouteRows.push({ index, phase: action.phase, points: action.points, completed: makeLine(true), pending: makeLine(false), y });
  });
  const agvSize = new THREE.Box3().setFromObject(sandboxAgvRoot).getSize(new THREE.Vector3());
  const markerRadius = Math.hypot(agvSize.x, agvSize.z) / 2 + 0.04;
  const markerGeometry = own('geometries', new THREE.RingGeometry(markerRadius, markerRadius + 0.025, 40));
  const markerMaterial = own('materials', new THREE.MeshBasicMaterial({ color: 0xffcb57, side: THREE.DoubleSide, depthWrite: false }));
  sandboxPositionMarker = new THREE.Mesh(markerGeometry, markerMaterial); sandboxPositionMarker.rotation.x = -Math.PI / 2; sandboxRouteVisuals.add(sandboxPositionMarker);
  const stationPoints = [{ slotId: 'H', x: stations.H.x, z: stations.H.z }, ...rackSandboxState.value.layout];
  const stationGeometry = own('geometries', new THREE.RingGeometry(0.045, 0.065, 20));
  const stationMaterial = own('materials', new THREE.MeshBasicMaterial({ color: 0xbf9aff, side: THREE.DoubleSide, depthWrite: false }));
  for (const point of stationPoints) {
    const marker = new THREE.Mesh(stationGeometry, stationMaterial); marker.rotation.x = -Math.PI / 2; marker.position.set(point.x, y, point.z); sandboxRouteVisuals.add(marker);
    const canvas = document.createElement('canvas'); canvas.width = 384; canvas.height = 80;
    const ctx = canvas.getContext('2d'); if (!ctx) continue;
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.font = 'bold 36px sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = '#7247b5'; ctx.fillText('SANDBOX ' + point.slotId, 192, 54);
    const texture = own('textures', new THREE.CanvasTexture(canvas));
    const material = own('materials', new THREE.SpriteMaterial({ map: texture, transparent: true, depthTest: true, depthWrite: false }));
    const label = new THREE.Sprite(material); label.position.set(point.x, y + 0.4, point.z + 0.18); label.scale.set(0.9, 0.1875, 1); sandboxRouteVisuals.add(label);
  }
  updateRackSandboxRouteVisuals();
}

function updateRackSandboxRouteVisuals() {
  if (!sandboxRouteVisuals) return;
  const s = rackSandboxState.value;
  const write = (line, points, y) => {
    const positions = line.geometry.getAttribute('position');
    points.forEach((p, i) => positions.setXYZ(i, p.x, y, p.z));
    positions.needsUpdate = true; line.geometry.setDrawRange(0, points.length); line.visible = points.length > 1;
  };
  for (const row of sandboxRouteRows) {
    const done = s.status === 'COMPLETED' || (s.activePhase > 0 && row.index < s.activeSegmentIndex);
    const current = s.activePhase > 0 && row.index === s.activeSegmentIndex;
    if (done) { write(row.completed, row.points, row.y); row.pending.visible = false; }
    else if (current) {
      const target = Math.min(Math.max(s.currentWaypointIndex, 1), row.points.length);
      write(row.completed, [...row.points.slice(0, target), s.agvPosition], row.y);
      write(row.pending, [s.agvPosition, ...row.points.slice(target)], row.y);
    } else { row.completed.visible = false; write(row.pending, row.points, row.y); }
    row.pending.material.opacity = row.phase === s.activePhase ? 1 : 0.4;
  }
  sandboxPositionMarker.position.set(s.agvPosition.x, sandboxMechanism.groundY + 0.03, s.agvPosition.z);
}

function rackSandboxSource() {
  const id=rackSandboxState.value.enabled ? rackSandboxState.value.selectedCandidateId : rackSandboxSelection.value;
  return rackLayoutCombinations.value.find(combo=>combo.candidates.join('|')===id) || (!id ? rackLayoutCombinations.value[0] : null);
}

function rackSandboxSignature() {
  const combo=rackSandboxSource(); if(!combo)return null;
  return JSON.stringify({ids:combo.candidates,geometry:combo.geometryPassed,
    candidates:combo.candidates.map(id=>{const c=rackLayoutCandidates.value.find(row=>row.candidateId===id);return c && {id,x:c.candidateCenterX,z:c.candidateCenterZ,yaw:c.candidateWorldYaw,entry:c.entryHeading,geometry:c.geometryPassed};}),
    legs:combo.legs?.map(leg=>({id:leg.routeId,load:leg.loadState,points:leg.selected?.points,initial:leg.selected?.initialHeading,final:leg.selected?.finalHeading,status:leg.selected?.status}))});
}

function rackSandboxStamp() {
  return rackSandboxSignature()+'/'+rackLayoutCurrentStamp();
}

function rackSandboxEvent(event, extra={}) {
  const s=rackSandboxState.value;
  rackSandboxEvents.value.push({elapsedSec:s.elapsedSec,phase:s.activePhase,event,agvPosition:{...s.agvPosition},agvHeading:s.agvHeading,
    rackPosition:{...s.rackWorldPosition},rackWorldYaw:s.rackWorldYaw,liftWorldYaw:sandboxLiftPlatform ? Math.atan2(-new THREE.Vector3(1,0,0).applyQuaternion(sandboxLiftPlatform.getWorldQuaternion(new THREE.Quaternion())).z,new THREE.Vector3(1,0,0).applyQuaternion(sandboxLiftPlatform.getWorldQuaternion(new THREE.Quaternion())).x)*180/Math.PI : 0,
    liftOffsetM:s.liftOffsetM,cargoType:s.cargoType,safety:s.diagnosis,...extra});
  if(rackSandboxEvents.value.length>1000)rackSandboxEvents.value.shift();
  refreshRackSandboxMonitor(true);
}

function sandboxOwnedMaterial(material, color) {
  const copy=material.clone();copy.color?.set(color);copy.transparent=true;copy.opacity=0.48;copy.depthWrite=false;
  copy.emissive?.set(0x000000);if('emissiveIntensity' in copy)copy.emissiveIntensity=0;
  sandboxResources.materials.add(copy);return copy;
}

function cloneSandboxVisual(source, color) {
  const copy=source.clone(true), materials=new Map();
  copy.traverse(object=>{
    if(object.isSkinnedMesh)throw new Error('沙盒尚未支援骨架模型；未共用可變骨架狀態');
    if(!object.material)return;
    const convert=material=>{if(!materials.has(material))materials.set(material,sandboxOwnedMaterial(material,color));return materials.get(material);};
    object.material=Array.isArray(object.material)?object.material.map(convert):convert(object.material);
  });
  return copy;
}

function sandboxLine(parent, points, color, closed=false) {
  const geometry=new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(p.x,p.y??0.075,p.z)));
  const material=new THREE.LineBasicMaterial({color,transparent:true,opacity:0.85,depthTest:true});
  sandboxResources.geometries.add(geometry);sandboxResources.materials.add(material);
  const line=closed?new THREE.LineLoop(geometry,material):new THREE.Line(geometry,material);parent.add(line);return line;
}

function buildRackSandboxModels(context, candidates) {
  sandboxResources={geometries:new Set(),materials:new Set(),textures:new Set()};
  rackSandboxGroup=new THREE.Group();rackSandboxGroup.name='RACK_SANDBOX_GROUP';rackSandboxGroup.userData.sandbox=true;
  sandboxAgvRoot=new THREE.Group();sandboxAgvRoot.name='SANDBOX_AGV_ROOT';rackSandboxGroup.add(sandboxAgvRoot);
  agvRoot.updateWorldMatrix(true,true);const inverse=agvRoot.matrixWorld.clone().invert();
  for(const part of context.snapshot.body){const source=agvRoot.getObjectByName(part.id);if(!source?.isMesh)throw new Error('缺少車體 Mesh '+part.id);
    const copy=cloneSandboxVisual(source,0x24cced);copy.children.slice().forEach(child=>copy.remove(child));
    inverse.clone().multiply(source.matrixWorld).decompose(copy.position,copy.quaternion,copy.scale);sandboxAgvRoot.add(copy);
  }
  const outline=rackPolygon(context.snapshot.footprint,{x:0,z:0},0);
  const top=Math.max(...context.snapshot.body.flatMap(p=>p.points.map(v=>v.y)));
  sandboxLine(sandboxAgvRoot,outline.map(p=>({...p,y:0.003})),0x00d7ef,true);
  sandboxLine(sandboxAgvRoot,outline.map(p=>({...p,y:top})),0x00d7ef,true);
  for(const p of outline)sandboxLine(sandboxAgvRoot,[{...p,y:0.003},{...p,y:top}],0x00d7ef);
  sandboxLiftPlatform=cloneSandboxVisual(liftNode,0xf4dc7b);sandboxLiftPlatform.name='SANDBOX_LIFT_PLATFORM';sandboxLiftPlatform.children.slice().forEach(child=>sandboxLiftPlatform.remove(child));
  const rest=inverse.clone().multiply(liftNode.matrixWorld);
  // Rest position comes from the actual parent-to-Root transform, including any original local rotation.
  const parentToRoot=inverse.clone().multiply(liftNode.parent.matrixWorld), actualDelta=liftNode.position.clone().sub(initialLiftPosition);
  actualDelta.applyMatrix4(parentToRoot).sub(new THREE.Vector3().applyMatrix4(parentToRoot));
  rest.elements[12]-=actualDelta.x;rest.elements[13]-=actualDelta.y;rest.elements[14]-=actualDelta.z;
  rest.decompose(sandboxLiftPlatform.position,sandboxLiftPlatform.quaternion,sandboxLiftPlatform.scale);
  sandboxLiftRest={position:sandboxLiftPlatform.position.clone(),quaternion:sandboxLiftPlatform.quaternion.clone(),scale:sandboxLiftPlatform.scale.clone()};
  sandboxAgvRoot.add(sandboxLiftPlatform);
  sandboxRack=cloneSandboxVisual(rackRoot,0x9c73f2);sandboxRack.name='SANDBOX_RACK_001';
  sandboxRack.getObjectByName('RACK_CONTACT_CUES')?.removeFromParent();
  sandboxCargo=sandboxRack.getObjectByName('AGV_MATERIAL_CARGO');
  if(!sandboxCargo)throw new Error('缺少 Rack 藍盒幾何，未以未驗證的箱體取代');
  sandboxCargo.name='SANDBOX_CARGO';sandboxCargo.traverse(mesh=>{const mats=Array.isArray(mesh.material)?mesh.material:[mesh.material];mats.filter(Boolean).forEach(mat=>mat.color?.set(0x2176d2));});
  rackSandboxGroup.add(sandboxRack);
  for(const name of ['sandboxRouteLines','sandboxWaypoints','sandboxDiagnosticMarkers']){const group=new THREE.Group();group.name=name;rackSandboxGroup.add(group);}
  const canvas=document.createElement('canvas');canvas.width=512;canvas.height=80;const ctx=canvas.getContext('2d');
  if(ctx){ctx.clearRect(0,0,512,80);ctx.font='bold 48px sans-serif';ctx.fillStyle='#bf9aff';ctx.textAlign='center';ctx.fillText('SANDBOX',256,58);
    const texture=new THREE.CanvasTexture(canvas),material=new THREE.SpriteMaterial({map:texture,transparent:true,depthTest:true,depthWrite:false});
    sandboxResources.textures.add(texture);sandboxResources.materials.add(material);const label=new THREE.Sprite(material);label.name='SANDBOX_LABEL';label.position.set(0,0.75,0);label.scale.set(.85,.133,1);sandboxRack.add(label);
    const agvLabel=label.clone();agvLabel.position.set(0,0.5,0);sandboxAgvRoot.add(agvLabel);
  }
  const slots=rackSandboxGroup.getObjectByName('sandboxWaypoints');
  for(const c of candidates){const bounds={minX:-RACK_CONFIG.length/2,maxX:RACK_CONFIG.length/2,minZ:-RACK_CONFIG.width/2,maxZ:RACK_CONFIG.width/2};
    sandboxLine(slots,rackPolygon(bounds,c.rackCenter,c.candidateWorldYaw),0xb98bff,true);sandboxLine(slots,[c.waitingPoint,c.entryPoint,c.rackCenter,c.exitPoint],0x868aff);
  }
  scene.add(rackSandboxGroup);updateRackSandboxLayers();
}

function buildRackSandboxPlan(candidates, combination) {
  if(candidates.length!==3||combination.legs?.length!==4||!combination.legs.every(leg=>leg.selected?.status==='PASS'))throw new Error('必要銜接路徑未驗證');
  const [j,p,c]=candidates,plan=[];
  const add=(phase,type,label,options={})=>plan.push({phase,type,label,...options});
  const route=(phase,index)=>{const leg=combination.legs[index],r=leg.selected;add(phase,'move',leg.routeId,{points:r.points.map(p=>({...p})),finalHeading:r.finalHeading});};
  const enter=(phase,s)=>add(phase,'move',s.slotId+' 正向進入',{points:[s.waitingPoint,s.entryPoint,s.rackCenter].map(p=>({...p})),finalHeading:s.entryHeading});
  const exit=(phase,s)=>add(phase,'move',s.slotId+' 正向退出',{points:[s.rackCenter,s.exitPoint].map(p=>({...p})),finalHeading:s.exitHeading});
  const lift=(phase,slot,target)=>add(phase,'lift',slot+' '+(target?'頂升':'落架'),{slotId:slot,target});
  const turn=(phase,slot)=>add(phase,'turn',slot+' 車體順時針 180°',{radians:-Math.PI});
  route(1,0);enter(1,j);lift(2,'J29',0.06);turn(3,'J29');exit(3,j);route(4,1);
  enter(5,p);lift(5,'P5',0);add(5,'cargo','P5 藍盒換橘盒',{cargo:'orange'});lift(5,'P5',0.06);turn(5,'P5');exit(5,p);
  route(6,2);enter(7,c);lift(7,'C8',0);add(7,'cargo','C8 移除橘盒',{cargo:'none'});turn(7,'C8');exit(7,c);route(8,3);
  for(let i=1;i<plan.length;i++){const previous=plan.slice(0,i).filter(a=>a.type==='move').at(-1),current=plan[i];
    if(current.type==='move'&&previous&&Math.hypot(previous.points.at(-1).x-current.points[0].x,previous.points.at(-1).z-current.points[0].z)>1e-7)throw new Error('沙盒路線不連續，拒絕瞬移');}
  return plan;
}

function* validateRackSandbox(candidates, context) {
  if(!candidates.every((c,i)=>c.slotId===['J29','P5','C8'][i]))return {allowed:false,reasons:['候選必須依 J29、P5、C8 順序提供三個不同格位；未建立替代路線']};
  const fresh=[];const settings={...RACK_LAYOUT_SEARCH,margin:0.1};
  for(const candidate of candidates){rackSandboxMessage.value='重新檢查 '+candidate.slotId+' 進出／旋轉／Lift／100 mm';fresh.push(yield* evaluateRackLayoutCandidate(candidate,context,settings));yield;}
  if(!fresh.every(c=>c.geometryPassed))return {allowed:false,collisions:fresh.flatMap(c=>c.collisionDetails),reasons:fresh.filter(c=>!c.geometryPassed).flatMap(c=>[c.slotId+'：'+c.reasons.join('；'),...c.collisionDetails.slice(0,6).map(h=>h.obstacleId+' 穿透 '+(h.penetrationM*1000).toFixed(2)+' mm')])};
  rackSandboxMessage.value='重新檢查 H→J29→P5→C8→H 完整載運掃掠';
  const combination=yield* evaluateRackLayoutCombination(fresh,context,settings);
  const expected=[0,Math.PI/2,Math.PI/2];
  if(!fresh.every((c,i)=>Math.abs(sandboxAngles(c.entryHeading-expected[i]))<1e-6&&Math.abs(c.candidateWorldYaw)<1e-6))return {allowed:false,reasons:['此沙盒八階段只支援 J29 +X、P5/C8 −Z 與貨架固定世界 yaw 0°；未使用其他朝向結果。']};
  return {allowed:combination.geometryPassed,candidates:fresh,combination,context,reasons:combination.geometryPassed?[]:combination.reasons};
}

function createRackSandbox() {
  if(disposed||rackSandboxBusy.value||!rackPreviewReady.value||rackLayoutSearching.value)return;
  const requested=rackSandboxSelection.value||rackSandboxOptions.value[0]?.value;
  const combo=rackLayoutCombinations.value.find(c=>c.candidates.join('|')===requested);
  if(!combo){rackSandboxMessage.value='尚未產生候選布局；請先執行三格位最佳化。';return;}
  const candidates=combo.candidates.map(id=>rackLayoutCandidates.value.find(c=>c.candidateId===id));
  const context=captureCargoExecutionContext('task1');
  if(!context?.snapshot?.valid||!context.snapshot.mechanismValid||context.snapshot.actualRackCargo!=='blue'||context.snapshot.actualTransport!=='grounded'||candidates.length!==3||candidates.some(c=>!c)||Math.abs(context.snapshot.rackYaw)>1e-6){rackSandboxMessage.value='缺少有效候選、落地藍盒貨架、Lift 或幾何資料，不能建立沙盒';return;}
  cleanupRackSandbox();rackSandboxSelection.value=requested;
  try{
    sandboxLayout=candidates.map(c=>({...c,...rackLayoutAccess(c.slotId,{x:c.candidateCenterX,z:c.candidateCenterZ},c.entryHeading,context.snapshot)}));
    sandboxMechanism={groundY:context.snapshot.groundY,contactTravel:context.snapshot.contactTravel,liftTravel:context.snapshot.liftTravel,maxRackLift:context.snapshot.rackLift};
    rackSandboxState.value={...emptyRackSandbox(),enabled:true,selectedCandidateId:requested,agvPosition:{x:stations.H.x,y:context.snapshot.groundY,z:stations.H.z},
      layout:candidates.map(c=>({slotId:c.slotId,x:c.candidateCenterX,z:c.candidateCenterZ,entryHeading:c.entryHeading})),
      rackWorldPosition:{...sandboxLayout[0].rackCenter,y:context.snapshot.groundY},warnings:['僅已建模幾何近似驗證，未通過實場安全驗證。']};
    buildRackSandboxModels(context,sandboxLayout);syncRackSandboxModels();
    sandboxApprovedStamp=rackSandboxStamp();sandboxSourceSignature=rackSandboxSignature();sandboxValidated=false;
    sandboxValidationWork=validateRackSandbox(sandboxLayout,{...context,heading:0});rackSandboxChecking.value=true;rackSandboxMessage.value='正在重新診斷；尚未允許開始';rackSandboxEvent('created');
  }catch(error){cleanupRackSandbox();rackSandboxMessage.value='建立沙盒失敗：'+error.message;}
}

function optimizeForRackSandbox() {
  if(rackSandboxBusy.value)return;rackLayoutScope.value='all';startRackLayoutSearch();
}

// Sandbox visual-only rotary plate. The GLB supplies no rotary joint or actuator specification.
function sandboxLiftTouchesRack() {
  const s=rackSandboxState.value;
  if(!sandboxMechanism)return false;
  const gap=sandboxMechanism.contactTravel+s.rackWorldPosition.y-s.agvPosition.y-s.liftOffsetM;
  return Math.hypot(s.agvPosition.x-s.rackWorldPosition.x,s.agvPosition.z-s.rackWorldPosition.z)<=0.01
    && Number.isFinite(gap) && Math.abs(gap)<=1e-7;
}

function sandboxRackAlignedLiftQuaternion() {
  const desired=new THREE.Quaternion().setFromAxisAngle(worldUp,rackSandboxState.value.rackWorldYaw*Math.PI/180)
    .multiply(sandboxLiftRest.quaternion);
  return sandboxAgvRoot.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(desired);
}

function sandboxLiftPoseSweepClear(from, to) {
  if(!sandboxLiftPlatform?.geometry || !sandboxRack || !sandboxMechanism)return false;
  const s=rackSandboxState.value;
  sandboxAgvRoot.updateWorldMatrix(true,false);sandboxRack.updateWorldMatrix(true,true);
  const inverseRack=sandboxRack.matrixWorld.clone().invert();
  const rackMatrix=new THREE.Matrix4().compose(new THREE.Vector3(s.rackWorldPosition.x,s.rackWorldPosition.y,s.rackWorldPosition.z),
    new THREE.Quaternion(s.rackWorldQuaternion.x,s.rackWorldQuaternion.y,s.rackWorldQuaternion.z,s.rackWorldQuaternion.w),sandboxRack.scale);
  const obstacles=[];
  const visit=object=>{if(!object.visible)return;if(object.isMesh){const points=rackSafetyMeshPoints(object,inverseRack).map(p=>p.applyMatrix4(rackMatrix));
    obstacles.push(rackSafetyCollider({id:object.name,points}));}object.children.forEach(visit);};
  visit(sandboxRack);if(!obstacles.length)return false;
  sandboxLiftPlatform.geometry.computeBoundingBox();
  const box=sandboxLiftPlatform.geometry.boundingBox;if(!box || box.isEmpty())return false;
  const corners=[];for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z])corners.push(new THREE.Vector3(x,y,z));
  const worldPosition=sandboxAgvRoot.localToWorld(sandboxLiftRest.position.clone()).addScaledVector(worldUp,s.liftOffsetM);
  const localPosition=sandboxAgvRoot.worldToLocal(worldPosition);
  const samples=Math.max(1,Math.ceil(from.angleTo(to)/THREE.MathUtils.degToRad(1)));
  for(let i=0;i<=samples;i++){
    const q=new THREE.Quaternion().slerpQuaternions(from,to,i/samples);
    const matrix=sandboxAgvRoot.matrixWorld.clone().multiply(new THREE.Matrix4().compose(localPosition,q,sandboxLiftRest.scale));
    const lift=rackSafetyCollider({id:'SANDBOX_LIFT_PLATFORM',points:corners.map(p=>p.clone().applyMatrix4(matrix))});
    if(obstacles.some(obstacle=>rackOverlap3D(lift,obstacle)>1e-6))return false;
  }
  return true; // Discrete <=1 degree mesh-bound approximation, not a continuous proof.
}

function stepRackSandboxLiftPose(target, deltaTime, restore = false) {
  const s=rackSandboxState.value;
  const current=sandboxLiftPlatform.userData.sandboxFreeLiftPose || sandboxLiftPlatform.quaternion.clone();
  // Preserve the last safe pose even if the new sweep is blocked.
  sandboxLiftPlatform.userData.sandboxFreeLiftPose=current;
  if(s.status!=='RUNNING' || s.currentSpeedMps!==0 || sandboxLiftTouchesRack()){
    blockRackSandbox('Lift 姿態切換僅允許車體停止且已脫離 Rack 接觸');return false;
  }
  const next=current.clone().rotateTowards(target,Math.PI/2*Math.min(Math.max(deltaTime,0),0.1));
  if(!sandboxLiftPoseSweepClear(current,next)){
    blockRackSandbox('Lift 對齊／復歸的三維取樣未通過；保持當前姿態',{status:'FAIL',reasons:['GEOMETRY_COLLISION 或缺少必要幾何；未跳過姿態檢查']});return false;
  }
  const ready=next.angleTo(target)<=1e-7;
  if(ready)next.copy(target);
  sandboxLiftPlatform.userData.sandboxFreeLiftPose=next;
  if(ready && restore)delete sandboxLiftPlatform.userData.sandboxFreeLiftPose;
  return ready;
}

function syncRackSandboxModels() {
  if(!rackSandboxGroup||!sandboxAgvRoot||!sandboxLiftPlatform||!sandboxLiftRest)return;
  const s=rackSandboxState.value;
  sandboxAgvRoot.position.set(s.agvPosition.x,s.agvPosition.y,s.agvPosition.z);sandboxAgvRoot.quaternion.setFromAxisAngle(worldUp,s.agvHeading);
  sandboxAgvRoot.updateWorldMatrix(true,false);
  if(!sandboxLiftTouchesRack()){
    const position=sandboxAgvRoot.localToWorld(sandboxLiftRest.position.clone()).addScaledVector(worldUp,s.liftOffsetM);
    sandboxLiftPlatform.position.copy(sandboxAgvRoot.worldToLocal(position));
    sandboxLiftPlatform.quaternion.copy(sandboxLiftPlatform.userData.sandboxFreeLiftPose || sandboxLiftRest.quaternion);
  }else{
    delete sandboxLiftPlatform.userData.sandboxFreeLiftPose;
    const desiredFrame=new THREE.Quaternion().setFromAxisAngle(worldUp,s.rackWorldYaw*Math.PI/180);
    const position=sandboxLiftRest.position.clone().applyQuaternion(desiredFrame).add(new THREE.Vector3(s.agvPosition.x,s.agvPosition.y+s.liftOffsetM,s.agvPosition.z));
    sandboxLiftPlatform.position.copy(sandboxAgvRoot.worldToLocal(position));
    sandboxLiftPlatform.quaternion.copy(sandboxRackAlignedLiftQuaternion());
  }
  sandboxLiftPlatform.scale.copy(sandboxLiftRest.scale);
  sandboxRack.position.set(s.rackWorldPosition.x,s.rackWorldPosition.y,s.rackWorldPosition.z);
  sandboxRack.quaternion.set(s.rackWorldQuaternion.x,s.rackWorldQuaternion.y,s.rackWorldQuaternion.z,s.rackWorldQuaternion.w);
  if(sandboxCargo){sandboxCargo.visible=s.cargoType!=='none';if(sandboxCargo.userData.sandboxCargoColor!==s.cargoType){
    sandboxCargo.traverse(mesh=>{(Array.isArray(mesh.material)?mesh.material:[mesh.material]).filter(Boolean).forEach(mat=>mat.color?.set(s.cargoType==='orange'?0xf59b27:0x2176d2));});sandboxCargo.userData.sandboxCargoColor=s.cargoType;}}
  rackSandboxGroup.updateMatrixWorld(true);
  updateRackSandboxRouteVisuals();
  refreshRackSandboxMonitor();
}

function updateRackSandboxLayers() {
  if(!rackSandboxGroup)return;
  for(const [key,name] of Object.entries({routes:'sandboxRouteLines',slots:'sandboxWaypoints',hits:'sandboxDiagnosticMarkers'}))rackSandboxGroup.getObjectByName(name).visible=!!rackSandboxLayers.value[key];
}

function beginRackSandbox() {
  const s=rackSandboxState.value;
  if(disposed||rackSandboxChecking.value||!s.enabled||!sandboxValidated||!['READY','BLOCKED'].includes(s.status)||s.elapsedSec>0||!rackPreviewReady.value)return;
  if(rackSandboxSelection.value!==s.selectedCandidateId){rackSandboxMessage.value='已選擇其他候選組合，請先按建立沙盒重新驗證。';return;}
  if(rackSandboxStamp()!==sandboxApprovedStamp){blockRackSandbox('候選或障礙快照已改變，需重設並重新驗證');return;}
  if(!rackSandboxDemoOnly.value){s.status='BLOCKED';s.diagnosis='ENVIRONMENT_NOT_VERIFIED';s.blockingReasons=['缺少實場設備／牆柱模型；請明確勾選「僅進行沙盒示範」或補齊資料。'];rackSandboxEvent('blocked');return;}
  s.status='RUNNING';s.blockingReasons=[];s.diagnosis='PASS（離散包圍體近似；僅沙盒示範）';rackSandboxMessage.value=s.warnings[0];
}

function pauseRackSandbox() {
  if(rackSandboxState.value.status!=='RUNNING')return;rackSandboxState.value.status='PAUSED';rackSandboxState.value.currentSpeedMps=0;rackSandboxEvent('paused');
}

function resumeRackSandbox() {
  if(disposed||rackSandboxState.value.status!=='PAUSED'||!rackPreviewReady.value)return;
  if(rackSandboxStamp()!==sandboxApprovedStamp){let diagnostic=null;try{if(sandboxPlan[sandboxActionIndex])diagnostic=checkRackSandboxAction(sandboxPlan[sandboxActionIndex]);}catch(error){diagnostic={status:'NOT_VERIFIED',reasons:[error.message]};}blockRackSandbox('快照變更，禁止沿用暫停前 PASS；已重檢目前階段，需重設驗證',diagnostic);return;}
  rackSandboxState.value.status='RUNNING';rackSandboxEvent('resumed');
}

function stopRackSandbox() {
  if(!rackSandboxState.value.enabled||!['RUNNING','PAUSED','IDLE'].includes(rackSandboxState.value.status))return;
  sandboxValidationWork?.return();sandboxValidationWork=null;rackSandboxChecking.value=false;rackSandboxState.value.status='STOPPED';rackSandboxState.value.currentSpeedMps=0;rackSandboxEvent('stopped');cleanupRackSandboxRouteVisuals();resetRackSandboxCamera();
}

function resetRackSandbox() {
  if(rackSandboxBusy.value)return;rackSandboxSelection.value=rackSandboxState.value.selectedCandidateId||rackSandboxSelection.value;createRackSandbox();
}

function blockRackSandbox(reason, details=null) {
  if(!rackSandboxState.value.enabled)return;
  sandboxValidationWork?.return();sandboxValidationWork=null;rackSandboxChecking.value=false;
  const s=rackSandboxState.value;s.status='BLOCKED';s.currentSpeedMps=0;s.blockingReasons=[reason,...(details?.reasons||[])];s.diagnosis=details?.status||'NOT_VERIFIED';rackSandboxMessage.value=reason;
  rackSandboxEvent('blocked');
  const group=rackSandboxGroup?.getObjectByName('sandboxDiagnosticMarkers');
  for(const hit of (details?.collisions||[]).slice(0,40)){if(!hit.position||!group)continue;const {x,z}=hit.position;sandboxLine(group,[{x:x-.05,z},{x:x+.05,z}],0xff553e);sandboxLine(group,[{x,z:z-.05},{x,z:z+.05}],0xff553e);}
}

function checkRackSandboxAction(action) {
  const c=captureCargoExecutionContext('task1'),s=rackSandboxState.value;
  if(!c?.snapshot?.valid)return {status:'NOT_VERIFIED',allowed:false,reasons:['目前幾何快照無效'],collisions:[]};
  const base=c.snapshot, snapshot={...base,payload:base.payload.filter(p=>p.role!=='rackCargo'||s.cargoType!=='none')};
  let samples;
  const state={snapshot,scenario:'main',loadState:s.rackTransport==='carried'?'CARRYING_RACK':'EMPTY',rackPosition:{...s.rackWorldPosition},rackYaw:0,entryHeading:0,holdLiftYaw:true};
  if(action.type==='move'){
    if(!sandboxActionStarted&&Math.hypot(action.points[0].x-s.agvPosition.x,action.points[0].z-s.agvPosition.z)>1e-7)return {status:'NOT_VERIFIED',allowed:false,reasons:['當前沙盒位置與必要路段不連續；不會瞬移'],collisions:[]};
    const points=sandboxActionStarted?[{...s.agvPosition},...action.points.slice(s.currentWaypointIndex)]:action.points;
    samples=sampleAgvSweptPath({segments:points.slice(1).map((to,i)=>({from:points[i],to})),initialHeading:s.agvHeading,finalHeading:action.finalHeading},state);
    if(points.length===1)samples={valid:true,poses:[{...s.agvPosition,heading:s.agvHeading,angle:null,segment:'stationary',distanceM:0}],vehicleState:state};
  }
  else if(action.type==='turn')samples=sampleAgvSweptPath({rackCenter:s.agvPosition,entryHeading:s.agvHeading},{...state,scenario:'rotate'});
  else samples={valid:true,poses:[{...s.agvPosition,heading:s.agvHeading,angle:null,segment:action.type,distanceM:0}],vehicleState:state};
  const collisions=[],reasons=[];let externalMinimum=Infinity,valid=true;
  const check=sample=>{
    const own=checkSweptMeshCollision(sample,[]);
    const externalState=sample.vehicleState.loadState==='CARRYING_RACK'?sample.vehicleState:{...sample.vehicleState,snapshot:{...sample.vehicleState.snapshot,payload:[]}};
    const outside=checkSweptMeshCollision({...sample,vehicleState:externalState},snapshot.external);
    valid=valid&&own.valid&&outside.valid;collisions.push(...own.collisions,...outside.collisions.filter(h=>!h.obstacleId.startsWith(snapshot.rackId+'/')));
    if(Number.isFinite(outside.minObstacleClearanceM))externalMinimum=Math.min(externalMinimum,outside.minObstacleClearanceM);
  };
  if(action.type==='lift'){
    const count=Math.max(1,Math.ceil(Math.abs(action.target-s.liftOffsetM)/0.002));
    for(let i=0;i<=count;i++){const height=s.liftOffsetM+(action.target-s.liftOffsetM)*i/count;
      const phase={...snapshot,liftTravel:height,rackLift:Math.max(0,height-base.contactTravel)};
      check({...samples,vehicleState:{...state,snapshot:phase,scenario:'rotate',loadState:'CARRYING_RACK'}});
    }
  }else check(samples);
  if(!valid)reasons.push('必要三維取樣未完成');
  collisions.slice(0,8).forEach(h=>reasons.push(`GEOMETRY_COLLISION／INTERNAL_FIT：${h.obstacleId}，穿透 ${(h.penetrationM*1000).toFixed(2)} mm`));
  const minimum=Number.isFinite(externalMinimum)?externalMinimum:null;
  if(!rackLayoutClearanceAllowed(minimum,snapshot.external.length===0,0.1))reasons.push('EXTERNAL_CLEARANCE：'+(minimum===null?'未知淨空':(minimum*1000).toFixed(2)+' mm，低於 100 mm'));
  return {allowed:valid&&!reasons.length,status:!valid?'NOT_VERIFIED':reasons.length?'FAIL':'PASS',reasons,collisions,minimumExternalClearanceM:minimum};
}

function completeRackSandboxAction(action) {
  const s=rackSandboxState.value;
  if(action.type==='lift')rackSandboxEvent('liftComplete');
  if(action.type==='turn')rackSandboxEvent('rotationComplete');
  const next=sandboxPlan[sandboxActionIndex+1];
  if(!next||next.phase!==action.phase)rackSandboxEvent('phaseComplete');
  sandboxActionIndex++;sandboxActionStarted=false;s.currentSpeedMps=0;
  if(!next){s.status='COMPLETED';s.activeAction='完成；貨架留在 C8';rackSandboxEvent('completed');}
}

function updateRackSandbox(deltaTime) {
  if(!rackSandboxState.value.enabled||disposed)return;
  if(rackSandboxChecking.value){
    if(rackSandboxStamp()!==sandboxApprovedStamp||!rackPreviewReady.value){blockRackSandbox('診斷期間候選或障礙改變，停止使用舊快照');return;}
    try{const step=sandboxValidationWork.next();if(step.done){sandboxValidationWork=null;rackSandboxChecking.value=false;const result=step.value;
      if(!result.allowed){blockRackSandbox('沙盒完整安全檢查未通過',{status:'FAIL',reasons:result.reasons,collisions:result.collisions});return;}
      sandboxPlan=buildRackSandboxPlan(result.candidates,result.combination);sandboxLayout=result.candidates;
      rackSandboxState.value.totalDistanceM=sandboxPlan.filter(a=>a.type==='move').reduce((sum,a)=>sum+a.points.slice(1).reduce((n,p,i)=>n+Math.hypot(p.x-a.points[i].x,p.z-a.points[i].z),0),0);
      buildRackSandboxRouteVisuals();
      sandboxValidated=true;rackSandboxState.value.status='READY';rackSandboxState.value.diagnosis='已建模幾何離散近似 PASS；ENVIRONMENT_NOT_VERIFIED';rackSandboxMessage.value='完整路徑重新檢查完成；開始前需明確選擇僅進行沙盒示範';rackSandboxEvent('ready');
    }}catch(error){blockRackSandbox('沙盒診斷失敗：'+error.message);}return;
  }
  const s=rackSandboxState.value;if(s.status!=='RUNNING')return;
  if(!rackPreviewReady.value||rackSandboxStamp()!==sandboxApprovedStamp){
    let diagnostic=null;
    if(rackSandboxSignature()===sandboxSourceSignature&&sandboxPlan[sandboxActionIndex]){try{diagnostic=checkRackSandboxAction(sandboxPlan[sandboxActionIndex]);}catch(error){diagnostic={status:'NOT_VERIFIED',reasons:[error.message]};}}
    blockRackSandbox('候選或障礙狀態改變；已停止沙盒位移並重新檢查當前階段，需重設驗證。',diagnostic);return;
  }
  const action=sandboxPlan[sandboxActionIndex];if(!action){blockRackSandbox('缺少已驗證階段');return;}
  if(!sandboxActionStarted){
    const diagnostic=checkRackSandboxAction(action);if(!diagnostic.allowed){blockRackSandbox('階段 '+action.phase+' 安全檢查未通過',diagnostic);return;}
    const previous=s.activePhase;s.activePhase=action.phase;s.activeAction=action.label;s.activeSegmentIndex=sandboxActionIndex;s.currentWaypointIndex=action.type==='move'?1:0;
    if(previous!==action.phase)rackSandboxEvent('phaseStart');
    if(action.type==='lift')rackSandboxEvent('liftStart');
    if(action.type==='turn'){sandboxTurnStart=s.agvHeading;sandboxTurnProgress=0;rackSandboxEvent('rotationStart');}
    sandboxActionStarted=true;
  }
  const dt=Math.min(Math.max(Number(deltaTime)||0,0),0.1);if(!dt)return;s.elapsedSec+=dt;s.currentSpeedMps=0;
  if(action.type==='move'){
    const target=action.points[s.currentWaypointIndex];
    if(!target){const delta=sandboxAngles(action.finalHeading-s.agvHeading);if(Math.abs(delta)>1e-8)s.agvHeading+=Math.sign(delta)*Math.min(Math.abs(delta),Math.PI/2*dt);else completeRackSandboxAction(action);}
    else{const dx=target.x-s.agvPosition.x,dz=target.z-s.agvPosition.z,length=Math.hypot(dx,dz),desired=Math.atan2(-dz,dx),angle=sandboxAngles(desired-s.agvHeading);
      if(length<1e-8){s.currentWaypointIndex++;}
      else if(Math.abs(angle)>1e-8){s.agvHeading+=Math.sign(angle)*Math.min(Math.abs(angle),Math.PI/2*dt);}
      else{const speed=[0.1,0.2,0.3].includes(Number(rackSandboxSpeed.value))?Number(rackSandboxSpeed.value):0.2,step=Math.min(length,speed*dt);
        s.agvPosition={...s.agvPosition,x:s.agvPosition.x+dx/length*step,z:s.agvPosition.z+dz/length*step};s.distanceTraveledM+=step;s.currentSpeedMps=step/dt;
        if(length-step<1e-8){s.agvPosition={...s.agvPosition,x:target.x,z:target.z};s.currentWaypointIndex++;}
      }
    }
  }else if(action.type==='turn'){
    sandboxTurnProgress=Math.min(Math.PI,sandboxTurnProgress+Math.PI/2*dt);s.agvHeading=sandboxTurnStart-sandboxTurnProgress;
    if(Math.PI-sandboxTurnProgress<1e-8)completeRackSandboxAction(action);
  }else if(action.type==='lift'){
    // Stay inside this existing lift action until pre-contact alignment is complete.
    if(action.target>s.liftOffsetM && !sandboxLiftTouchesRack()){
      const gap=sandboxMechanism.contactTravel+s.rackWorldPosition.y-s.agvPosition.y-s.liftOffsetM;
      if(s.rackTransport!=='grounded' || gap<=1e-7
          || Math.hypot(s.agvPosition.x-s.rackWorldPosition.x,s.agvPosition.z-s.rackWorldPosition.z)>0.01){
        blockRackSandbox('Lift 頂升前缺少已停靠、落地且尚未接觸的 Rack');return;
      }
      if(!stepRackSandboxLiftPose(sandboxRackAlignedLiftQuaternion(),dt)){syncRackSandboxModels();return;}
    }
    const delta=action.target-s.liftOffsetM;s.liftOffsetM+=Math.sign(delta)*Math.min(Math.abs(delta),RACK_SANDBOX_LIFT_SPEED*dt);
    const rise=Math.min(sandboxMechanism.maxRackLift,Math.max(0,s.liftOffsetM-sandboxMechanism.contactTravel));
    s.rackWorldPosition={...s.rackWorldPosition,y:sandboxMechanism.groundY+rise};
    if(rise>1e-8&&s.rackTransport!=='carried'){s.rackTransport='carried';s.rackSlotId=null;rackSandboxEvent('rackPicked');}
    else if(rise<=1e-8&&s.rackTransport==='carried'){s.rackTransport='grounded';s.rackSlotId=action.slotId;rackSandboxEvent('rackDropped');}
    let poseRestored=true;
    if(action.target===0 && s.rackTransport==='grounded' && !sandboxLiftTouchesRack()){
      poseRestored=stepRackSandboxLiftPose(sandboxLiftRest.quaternion,dt,true);
      if(s.status!=='RUNNING'){syncRackSandboxModels();return;}
    }
    if(Math.abs(action.target-s.liftOffsetM)<1e-8 && poseRestored){s.liftOffsetM=action.target;completeRackSandboxAction(action);}
  }else if(action.type==='cargo'){
    if(s.rackTransport!=='grounded'||s.liftOffsetM>1e-8){blockRackSandbox('換盒要求貨架落地且 Lift 原位');return;}
    s.cargoType=action.cargo;rackSandboxEvent('cargoChanged');completeRackSandboxAction(action);
  }
  if(s.rackTransport==='carried')s.rackWorldPosition={x:s.agvPosition.x,y:s.rackWorldPosition.y,z:s.agvPosition.z};
  syncRackSandboxModels();
}

function buildRackSandboxCsv() {
  const cell=value=>{let text=String(value??'');if(typeof value==='string'&&/^[\s]*[=+\-@]/.test(text))text="'"+text;return '"'+text.replace(/"/g,'""')+'"';};
  const rows=[['時間 s','Phase','Event','AGV X','AGV Z','AGV yaw °','Rack X','Rack Z','Rack yaw °','Lift mm','Cargo','安全狀態']];
  rackSandboxEvents.value.forEach(e=>rows.push([e.elapsedSec,e.phase,e.event,e.agvPosition.x,e.agvPosition.z,sandboxAngles(e.agvHeading)*180/Math.PI,e.rackPosition.x,e.rackPosition.z,e.rackWorldYaw,e.liftOffsetM*1000,e.cargoType,e.safety]));
  return '\ufeff'+rows.map(row=>row.map(cell).join(',')).join('\r\n');
}

function exportRackSandboxCsv() {
  if(!rackSandboxEvents.value.length)return;
  if(sandboxCsvUrl)URL.revokeObjectURL(sandboxCsvUrl);sandboxCsvUrl=URL.createObjectURL(new Blob([buildRackSandboxCsv()],{type:'text/csv;charset=utf-8;'}));
  const link=document.createElement('a');link.href=sandboxCsvUrl;link.download='AGV_SANDBOX_ACCEPTANCE.csv';link.click();URL.revokeObjectURL(sandboxCsvUrl);sandboxCsvUrl=null;
}

function clearRackSandbox() {
  if(rackSandboxBusy.value)return;cleanupRackSandbox();
}

function cleanupRackSandbox() {
  resetRackSandboxCamera();
  cleanupRackSandboxRouteVisuals();
  sandboxValidationWork?.return();sandboxValidationWork=null;rackSandboxChecking.value=false;
  rackSandboxGroup?.removeFromParent();
  // All cloned model Geometry and source Textures are borrowed. Dispose only explicitly owned resources.
  sandboxResources?.geometries.forEach(g=>g.dispose());sandboxResources?.materials.forEach(m=>m.dispose());sandboxResources?.textures.forEach(t=>t.dispose());
  if(sandboxCsvUrl)URL.revokeObjectURL(sandboxCsvUrl);sandboxCsvUrl=null;
  rackSandboxGroup=null;sandboxAgvRoot=null;sandboxLiftPlatform=null;sandboxRack=null;sandboxCargo=null;sandboxResources=null;sandboxLiftRest=null;sandboxLayout=null;sandboxMechanism=null;
  sandboxPlan=[];sandboxActionIndex=0;sandboxActionStarted=false;sandboxValidated=false;sandboxApprovedStamp=null;sandboxSourceSignature=null;
  rackSandboxState.value=emptyRackSandbox();rackSandboxEvents.value=[];sandboxRawDetailsOpen.value=false;refreshRackSandboxMonitor(true);
}


function captureRackSafetyScene() {
  if (!rackRoot || !agvRoot || !liftNode || !rackEntity.value || !rackGeometryReport.value) return null;
  scene.updateMatrixWorld(true);
  const rootInverse = agvRoot.matrixWorld.clone().invert(), rackInverse = rackRoot.matrixWorld.clone().invert();
  const body = rackBodyBoxes.map(part => { const mesh = agvRoot.getObjectByName(part.name); return mesh ? { id: part.name, role: 'body', points: rackSafetyMeshPoints(mesh, rootInverse) } : null; }).filter(Boolean);
  const liftPoints = rackSafetyMeshPoints(liftNode, rootInverse);
  const parentToRoot = rootInverse.clone().multiply(liftNode.parent.matrixWorld);
  const actualDelta = liftNode.position.clone().sub(initialLiftPosition || rackPoseBaseline.localPosition);
  const delta = actualDelta.clone().applyMatrix4(parentToRoot).sub(new THREE.Vector3().applyMatrix4(parentToRoot));
  liftPoints.forEach(p => p.sub(delta));
  const payload = [];
  rackRoot.traverse(mesh => {
    if (!mesh.isMesh) return;
    let cargo = false, cargoName = '';
    for (let parent = mesh; parent && parent !== rackRoot; parent = parent.parent) {
      if (parent.name === 'RACK_CONTACT_CUES') return; // Nonphysical soft contact decals only.
      if (parent === rackCargoAnchor) cargo = true;
      if (parent.name === 'AGV_MATERIAL_CARGO' || parent.name === 'AGV_PRODUCT_CARGO') cargoName = parent.name + '/';
    }
    payload.push({ id: `${rackId}/${cargoName}${mesh.name || mesh.uuid}`, role: mesh.name.startsWith('RACK_LOW_SUPPORT_') ? 'support' : cargo ? 'rackCargo' : 'rack', points: rackSafetyMeshPoints(mesh, rackInverse) });
  });
  const external = [], ignored = new Set([rackSandboxGroup, agvRoot, rackRoot, rackHelpers, rackSlotMarkers, rackPreviewRoot, rackPathHelpers, rackRotationHelpers, rackSafetyHelpers]);
  // Existing station circles are floor annotations, not physical factory obstacles.
  for (const id of Object.keys(stations)) { const marker = scene.getObjectByName('STATION_' + id); if (marker?.geometry?.type === 'CircleGeometry') ignored.add(marker); }
  const visit = object => {
    if (!object.visible || ignored.has(object)) return;
    if (object.isMesh) {
      let owner = '';
      for (let parent = object.parent; parent && parent !== scene; parent = parent.parent) if (parent.name === 'AGV_MATERIAL_CARGO' || parent.name === 'AGV_PRODUCT_CARGO' || parent.userData.rackId) { owner = (parent.userData.rackId || parent.name) + '/'; break; }
      external.push({ ...rackSafetyCollider({ id: owner + (object.name || object.uuid), role: 'external', points: rackSafetyMeshPoints(object) }), sourceUuid: object.uuid });
    }
    object.children.forEach(visit);
  };
  scene.children.forEach(visit);
  const lift = { id: 'KMP_LIFT_PLATFORM', role: 'lift', points: liftPoints };
  for (const part of [...body, ...payload, lift]) { part.hull = rackSafetyHull(part.points); part.bottomY = Math.min(...part.points.map(p => p.y)); part.topY = Math.max(...part.points.map(p => p.y)); }
  const report = rackGeometryReport.value, entity = rackEntity.value, direction = new THREE.Vector3(1, 0, 0).applyQuaternion(rackRoot.getWorldQuaternion(new THREE.Quaternion()));
  const geometryValid = body.length === rackBodyBoxes.length && body.length > 0 && [...body, ...payload, lift].every(p => p.points.length === 8 && p.points.every(v => [v.x, v.y, v.z].every(Number.isFinite))) && payload.length > 0
      && external.every(p => p.polygon.length >= 3 && [p.minY, p.maxY, p.minX, p.maxX, p.minZ, p.maxZ].every(Number.isFinite))
      && [agvRoot.getWorldScale(new THREE.Vector3()), rackRoot.getWorldScale(new THREE.Vector3())].every(scale => [scale.x, scale.y, scale.z].every(n => Math.abs(n - 1) < 1e-6))
      && cargoInitialized.value && !rackPoseBaseline.scaled
    && [agvRoot, rackRoot].every(root => new THREE.Vector3(0, 1, 0).applyQuaternion(root.getWorldQuaternion(new THREE.Quaternion())).y > 1 - 1e-6);
  return { body, lift, payload, external,
    footprint: { minX: rackMeasuredBounds.min.x, maxX: rackMeasuredBounds.max.x, minZ: rackMeasuredBounds.min.z, maxZ: rackMeasuredBounds.max.z },
    actualRack: { x: rackRoot.getWorldPosition(new THREE.Vector3()).x, y: rackRoot.getWorldPosition(new THREE.Vector3()).y, z: rackRoot.getWorldPosition(new THREE.Vector3()).z },
    rackYaw: Math.atan2(-direction.z, direction.x), rackId: entity.id, actualSlotId: entity.slotId, entityRevision: entity.revision, groundY: entity.groundY,
    actualRackCargo: entity.cargo, actualTransport: entity.transport, standaloneCargo: carriedCargo.value,
    rootYaw: Math.atan2(-new THREE.Vector3(1, 0, 0).applyQuaternion(agvRoot.getWorldQuaternion(new THREE.Quaternion())).z, new THREE.Vector3(1, 0, 0).applyQuaternion(agvRoot.getWorldQuaternion(new THREE.Quaternion())).x),
    selectedSpeed: simulationSpeed.value, liftTravel: RACK_CONFIG.liftClearance, rackLift: report.maxRackLift, contactTravel: report.contactTravel,
    geometryValid, valid: geometryValid && rackStateValid(entity) && report.mechanismValid,
    mechanismValid: report.mechanismValid, cargoReady: cargoInitialized.value, scaled: rackPoseBaseline.scaled };
}

function buildRackAccessPath(slotId, snapshot) {
  if (!RACK_SLOTS[slotId] || !snapshot?.valid) return null;
  const slot = RACK_SLOTS[slotId], points = rackPathPoints(slot, snapshot.footprint);
  return { ...points, slotId, rackCenter: { x: slot.x, z: slot.z }, entryHeading: rackHeading(slot), exitHeading: rackHeading(slot) - Math.PI,
    scope: slotId === snapshot.actualSlotId && snapshot.actualTransport === 'grounded' ? 'actual' : 'hypothetical', rackYaw: snapshot.rackYaw,
    segments: [{ from: points.waitingPoint, to: points.entryPoint }, { from: points.entryPoint, to: { x: slot.x, z: slot.z } }] };
}

function sampleAgvSweptPath(path, vehicleState) {
  const poses = [], maxSamples = 20000;
  const fail = reason => ({ valid: false, poses, vehicleState, reason, stepM: 0.02, stepDegrees: 1 });
  if (!path || !vehicleState?.snapshot?.valid) return fail('缺少路徑或 Mesh 快照');
  if (!['enter', 'rotate', 'exit', 'main'].includes(vehicleState.scenario) || !rackAligned(vehicleState.rackPosition, vehicleState.rackPosition)
    || (vehicleState.loadState && !['EMPTY', 'CARRYING_RACK', 'RACK_GROUNDED'].includes(vehicleState.loadState))) return fail('缺少合法車體／貨架姿態');
  if ((vehicleState.holdLiftYaw || ['CARRYING_RACK', 'RACK_GROUNDED'].includes(vehicleState.loadState) || (!vehicleState.loadState && ['rotate', 'exit'].includes(vehicleState.scenario)))
    && !Number.isFinite(vehicleState.entryHeading)) return fail('缺少固定 Lift 世界姿態，不能假設為零');
  const push = pose => { if (poses.length < maxSamples) poses.push(pose); };
  let distance = 0;
  const turn = (point, from, to, segment, clockwise = false) => {
    const delta = clockwise ? -Math.PI : Math.atan2(Math.sin(to - from), Math.cos(to - from));
    if (Math.abs(delta) < 1e-9) return;
    const n = Math.max(1, Math.ceil(Math.abs(delta) / (Math.PI / 180)));
    for (let i = 0; i <= n && poses.length < maxSamples; i++) push({ ...point, heading: from + delta * i / n, angle: Math.abs(delta * i / n * 180 / Math.PI), segment, distanceM: distance });
  };
  if (vehicleState.scenario === 'rotate') {
    if (!Number.isFinite(path.entryHeading)) return fail('缺少旋轉基準方向');
    turn(path.rackCenter, path.entryHeading, path.entryHeading - Math.PI, 'center', true);
  } else {
    const segments = vehicleState.scenario === 'exit' && !path.useSegments ? [{ from: path.rackCenter, to: path.exitPoint }] : path.segments;
    if (!Array.isArray(segments)) return fail('缺少路段');
    let previousHeading = Number.isFinite(path.initialHeading) ? path.initialHeading : null, previousPoint = null;
    for (const [index, segment] of segments.entries()) {
      if (!rackAligned(segment.from, segment.from) || !rackAligned(segment.to, segment.to)) return fail('路段座標無效');
      if (previousPoint && Math.hypot(segment.from.x - previousPoint.x, segment.from.z - previousPoint.z) > 1e-7) return fail('路段不連續，不可瞬移');
      previousPoint = segment.to;
      const length = Math.hypot(segment.to.x - segment.from.x, segment.to.z - segment.from.z);
      if (length < 1e-9) continue;
      const heading = Math.atan2(-(segment.to.z - segment.from.z), segment.to.x - segment.from.x);
      if (previousHeading !== null) turn(segment.from, previousHeading, heading, `turn-${index}`);
      const n = Math.max(1, Math.ceil(length / 0.02));
      for (let i = 0; i <= n && poses.length < maxSamples; i++) push({ x: segment.from.x + (segment.to.x - segment.from.x) * i / n,
        z: segment.from.z + (segment.to.z - segment.from.z) * i / n, heading, angle: null, segment: index, distanceM: distance + length * i / n });
      distance += length; previousHeading = heading;
    }
    if (previousPoint && previousHeading !== null && Number.isFinite(path.finalHeading)) turn(previousPoint, previousHeading, path.finalHeading, 'turn-final');
  }
  return { valid: poses.length > 0 && poses.length < maxSamples, poses, vehicleState,
    reason: poses.length >= maxSamples ? '超過 20000 取樣上限，未粗化取樣' : !poses.length ? '沒有非零長度路段' : '', stepM: 0.02, stepDegrees: 1 };
}

function rackSafetyClearance(a, b) {
  const penetration = rackOverlap3D(a, b);
  if (penetration > 0) return { penetrationM: penetration, clearanceM: 0 };
  const gapY = Math.max(0, a.minY - b.maxY, b.minY - a.maxY);
  let planar = 0;
  if (!rackPolygonsOverlap(a.polygon, b.polygon)) {
    planar = Infinity;
    for (const [first, second] of [[a.polygon, b.polygon], [b.polygon, a.polygon]]) for (const p of first) for (let i = 0; i < second.length; i++) planar = Math.min(planar, rackPointSegmentDistance(p, second[i], second[(i + 1) % second.length]));
  }
  return { penetrationM: 0, clearanceM: Math.hypot(gapY, planar) };
}

function checkSweptMeshCollision(samples, obstacles = []) {
  if (!samples?.valid) return { valid: false, collisions: [], minClearanceM: null, reason: samples?.reason || '取樣無效' };
  const { snapshot: s, scenario, rackPosition, rackYaw = s.rackYaw } = samples.vehicleState;
  const collisions = new Map(), allowedContacts = new Set(), clearRelativeYaws = new Set(), vehicleBounds = new Map();
  let nearest = Infinity, nearestObstacle = null, nearestObstacleGap = Infinity, posePenetration = false, nearestPose = null;
  const testPair = (mover, obstacle, pose) => {
    const lowerBound = Math.hypot(Math.max(0, mover.minX - obstacle.maxX, obstacle.minX - mover.maxX), Math.max(0, mover.minY - obstacle.maxY, obstacle.minY - mover.maxY), Math.max(0, mover.minZ - obstacle.maxZ, obstacle.minZ - mover.maxZ));
    const ownPayload = obstacle.id.startsWith(s.rackId + '/');
    if (lowerBound > (lifted && ownPayload ? nearest : Math.max(nearest, nearestObstacleGap)) + 1e-9) return;
    const gap = rackSafetyClearance(mover, obstacle);
    if (mover.role === 'lift' && obstacle.role === 'support' && Math.abs(mover.maxY - obstacle.minY) <= 1e-6
      && rackPolygonsOverlap(mover.polygon, obstacle.polygon)) allowedContacts.add(obstacle.id);
    if (gap.clearanceM < nearest) { nearest = gap.clearanceM; nearestObstacle = obstacle.id; nearestPose = { segment: pose.segment, x: pose.x, z: pose.z }; }
    const designedLiftApproach = !samples.vehicleState.cargoTask && ['enter', 'rotate', 'exit'].includes(scenario)
      && ownPayload && mover.role === 'lift' && obstacle.role === 'support';
    if (!(lifted && ownPayload) && !designedLiftApproach && gap.clearanceM < nearestObstacleGap) nearestObstacleGap = gap.clearanceM;
    if (gap.penetrationM <= 1e-6) return; // Design contact (including Lift/support tangency) is not penetration.
    posePenetration = true;
    const key = obstacle.id + '/' + pose.segment;
    if (!collisions.has(key)) collisions.set(key, { moverId: mover.id, moverIds: [], obstacleId: obstacle.id, penetrationM: 0, minClearanceM: 0,
      position: { x: pose.x, y: samples.vehicleState.vehicleY ?? s.groundY, z: pose.z }, segment: pose.segment, distanceFromM: pose.distanceM, distanceToM: pose.distanceM,
      angleFrom: pose.angle, angleTo: pose.angle, samples: 0 });
    const hit = collisions.get(key); if (!hit.moverIds.includes(mover.id)) hit.moverIds.push(mover.id);
    hit.penetrationM = Math.max(hit.penetrationM, gap.penetrationM); hit.distanceToM = pose.distanceM;
    if (pose.angle !== null) { hit.angleFrom = Math.min(hit.angleFrom, pose.angle); hit.angleTo = Math.max(hit.angleTo, pose.angle); } hit.samples++;
  };
  const explicit = samples.vehicleState.loadState;
  const lifted = explicit ? explicit === 'CARRYING_RACK' : scenario === 'rotate' || scenario === 'exit';
  const fixedLift = lifted || explicit === 'RACK_GROUNDED' || samples.vehicleState.holdLiftYaw;
  const translatingRack = lifted && (explicit ? scenario !== 'rotate' : scenario === 'exit');
  const fixedPosition = { ...rackPosition, y: s.groundY + (lifted ? s.rackLift : 0) };
  const staticRack = s.payload.map(part => rackSafetyCollider(part, fixedPosition, rackYaw));
  for (const pose of samples.poses) {
    // Rigid translation preserves every body/Lift/payload relative pair. Reuse only proven-clear
    // relative orientations, and only when there are no external obstacles to skip.
    const cargoTask = samples.vehicleState.cargoTask;
    const liftOffset = cargoTask ? (pose.liftOffsetM ?? samples.vehicleState.cargoHeightM) : lifted ? s.liftTravel : 0;
    const cargoKind = cargoTask ? (Object.hasOwn(pose, 'cargoKind') ? pose.cargoKind : samples.vehicleState.cargoKind) : null;
    const relativeYawKey = pose.heading.toFixed(12) + '/' + liftOffset + '/' + cargoKind;
    if (translatingRack && !obstacles.length && clearRelativeYaws.has(relativeYawKey)) continue;
    posePenetration = false;
    const center = { x: pose.x, y: samples.vehicleState.vehicleY ?? s.groundY, z: pose.z };
    if (!lifted) {
      // AABB is used only to prove pairs too far away to affect collision/minimum clearance.
      // Any overlapping/near envelope still goes through the individual Mesh SAT + Y test.
      if (!vehicleBounds.has(relativeYawKey)) {
        const parts = s.body.map(part => rackSafetyCollider(part, { x: 0, y: 0, z: 0 }, pose.heading));
        parts.push(rackSafetyCollider(s.lift, { x: 0, y: liftOffset, z: 0 }, fixedLift ? samples.vehicleState.entryHeading : pose.heading));
        if (cargoKind) for (const part of s.cargoTemplates[cargoKind]) parts.push(rackSafetyCollider(part, { x: 0, y: liftOffset, z: 0 }, pose.heading));
        vehicleBounds.set(relativeYawKey, Object.fromEntries(['minX', 'minY', 'minZ', 'maxX', 'maxY', 'maxZ'].map(key => [key, (key.startsWith('min') ? Math.min : Math.max)(...parts.map(p => p[key]))])));
      }
      const b = vehicleBounds.get(relativeYawKey), limit = Math.max(nearest, nearestObstacleGap);
      const near = [...staticRack, ...obstacles].some(o => Math.hypot(
        Math.max(0, b.minX + center.x - o.maxX, o.minX - b.maxX - center.x),
        Math.max(0, b.minY + center.y - o.maxY, o.minY - b.maxY - center.y),
        Math.max(0, b.minZ + center.z - o.maxZ, o.minZ - b.maxZ - center.z)) <= limit + 1e-9);
      if (!near) continue;
    }
    const movers = s.body.map(part => rackSafetyCollider(part, center, pose.heading));
    movers.push(rackSafetyCollider(s.lift, { ...center, y: center.y + liftOffset }, fixedLift ? samples.vehicleState.entryHeading : pose.heading));
    if (cargoKind) for (const part of s.cargoTemplates[cargoKind]) movers.push(rackSafetyCollider(part, { ...center, y: center.y + liftOffset }, pose.heading));
    const rackParts = translatingRack ? s.payload.map(part => rackSafetyCollider(part, { ...center, y: s.groundY + s.rackLift }, rackYaw)) : staticRack;
    const stationary = [...rackParts, ...obstacles];
    for (const mover of movers) for (const obstacle of stationary) testPair(mover, obstacle, pose);
    if (lifted) for (const part of rackParts) for (const obstacle of obstacles) testPair(part, obstacle, pose);
    if (translatingRack && !posePenetration) clearRelativeYaws.add(relativeYawKey);
  }
  return { valid: true, collisions: Array.from(collisions.values()), minClearanceM: Number.isFinite(nearest) ? nearest : null, nearestObstacle, nearestPose, minObstacleClearanceM: Number.isFinite(nearestObstacleGap) ? nearestObstacleGap : null, allowedContacts: [...allowedContacts] };
}

// Independent, bounded Rack route planner. Never writes live actor transforms or task waypoints.
function buildRackObstacleMap(slotId, snapshot, loadState = 'EMPTY', options = {}) {
  const slot = RACK_SLOTS[slotId];
  if (!slot || !snapshot?.valid || !['EMPTY', 'CARRYING_RACK', 'RACK_GROUNDED'].includes(loadState)) return { valid: false, obstacles: [], reason: '缺少有效實體快照或載運狀態' };
  const rackPosition = options.rackPosition || { x: slot.x, z: slot.z };
  const payload = options.removeCargo ? snapshot.payload.filter(p => p.role !== 'rackCargo') : snapshot.payload;
  const grounded = loadState !== 'CARRYING_RACK';
  const rackParts = grounded ? payload.map(part => rackSafetyCollider(part, { ...rackPosition, y: snapshot.groundY }, snapshot.rackYaw)) : [];
  return { valid: true, slotId, loadState, snapshot: { ...snapshot, payload }, rackPosition,
    // The same RACK_001 is either moving payload or grounded, never duplicated as both.
    obstacles: snapshot.external, generationObstacles: [...rackParts, ...snapshot.external],
    entryHeading: options.liftHeading ?? rackHeading(RACK_SLOTS.J29), removeCargo: !!options.removeCargo, holdLiftYaw: !!options.holdLiftYaw };
}

function generateRackBypassCandidates(from, to, map, headings = {}) {
  if (!map?.valid || !rackAligned(from, from) || !rackAligned(to, to)) return [];
  const bodyRadius = Math.max(...map.snapshot.body.flatMap(p => p.points.map(v => Math.hypot(v.x, v.z))));
  const payloadRadius = map.loadState === 'CARRYING_RACK' ? Math.max(...map.snapshot.payload.flatMap(p => p.points.map(v => Math.hypot(v.x, v.z)))) : 0;
  const clearance = Math.max(bodyRadius, payloadRadius) + RACK_CONFIG.rotationMargin;
  const bounds = map.generationObstacles;
  const xs = [from.x, to.x, ...bounds.flatMap(b => [b.minX, b.maxX])], zs = [from.z, to.z, ...bounds.flatMap(b => [b.minZ, b.maxZ])];
  // Full turn envelope + 100 mm reserve determines rails. These are candidates, not safety claims.
  const left = Math.min(...xs) - clearance, right = Math.max(...xs) + clearance;
  const top = Math.min(...zs) - clearance, bottom = Math.max(...zs) + clearance;
  const candidates = [], seen = new Set();
  const add = (label, points) => {
    const cleaned = points.filter((p, i) => !i || Math.hypot(p.x - points[i - 1].x, p.z - points[i - 1].z) > 1e-8).map(p => ({ x: p.x, z: p.z }));
    if (cleaned.length < 2) return;
    const key = cleaned.map(p => `${p.x.toFixed(8)},${p.z.toFixed(8)}`).join(';');
    if (seen.has(key)) return; seen.add(key);
    candidates.push({ id: `candidate-${candidates.length + 1}`, label, points: cleaned, initialHeading: headings.initialHeading,
      finalHeading: headings.finalHeading, originalDistanceM: Math.hypot(to.x - from.x, to.z - from.z), generationMarginM: clearance });
  };
  if (Math.abs(from.x - to.x) < 1e-8 || Math.abs(from.z - to.z) < 1e-8) add('直接連線', [from, to]);
  add('先 X 後 Z', [from, { x: to.x, z: from.z }, to]);
  add('先 Z 後 X', [from, { x: from.x, z: to.z }, to]);
  for (const x of [left, right]) add(x === left ? '西側外繞' : '東側外繞', [from, { x, z: from.z }, { x, z: to.z }, to]);
  for (const z of [top, bottom]) add(z === top ? '北側外繞' : '南側外繞', [from, { x: from.x, z }, { x: to.x, z }, to]);
  for (const x of [left, right]) for (const z of [top, bottom]) {
    add('外圍 X/Z 接入', [from, { x, z: from.z }, { x, z }, { x: to.x, z }, to]);
    add('外圍 Z/X 接入', [from, { x: from.x, z }, { x, z }, { x, z: to.z }, to]);
  }
  return candidates; // At most 15 explainable orthogonal alternatives, never a search loop in RAF.
}

function rackRouteMetrics(candidate, samples, collision, selectedSpeed) {
  let totalDistanceM = 0, totalTurnDegrees = 0, turnCount = 0;
  const segments = candidate.points.slice(1).map((to, i) => ({ from: candidate.points[i], to }));
  const directions = segments.map(s => Math.atan2(-(s.to.z - s.from.z), s.to.x - s.from.x));
  const angle = (a, b) => Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a))) * 180 / Math.PI;
  const limited = []; let distance = 0;
  directions.forEach((heading, i) => {
    const before = i ? directions[i - 1] : candidate.initialHeading;
    if (Number.isFinite(before) && angle(before, heading) > 1e-5) { turnCount++; totalTurnDegrees += angle(before, heading); if (i) limited.push([Math.max(0, distance - 1), distance + 1]); }
    distance += Math.hypot(segments[i].to.x - segments[i].from.x, segments[i].to.z - segments[i].from.z);
  });
  totalDistanceM = distance;
  if (Number.isFinite(candidate.finalHeading) && directions.length && angle(directions[directions.length - 1], candidate.finalHeading) > 1e-5) {
    turnCount++; totalTurnDegrees += angle(directions[directions.length - 1], candidate.finalHeading);
  }
  const merged = []; limited.forEach(([lo, hi]) => { hi = Math.min(hi, totalDistanceM); const last = merged[merged.length - 1]; if (last && lo <= last[1]) last[1] = Math.max(last[1], hi); else merged.push([lo, hi]); });
  const limitedDistance = merged.reduce((sum, [lo, hi]) => sum + hi - lo, 0), speed = Number(selectedSpeed);
  return { totalDistanceM, addedDistanceM: totalDistanceM - candidate.originalDistanceM, turnCount, totalTurnDegrees,
    minimumClearanceM: collision.minObstacleClearanceM ?? null, collisionCount: collision.collisions.length,
    estimatedTravelTimeSec: speed > 0 ? (totalDistanceM - limitedDistance) / speed + limitedDistance / Math.min(speed, 0.5) + totalTurnDegrees / 90 : null,
    selectedSpeedMps: speed, sampleCount: samples.poses.length, estimateOnly: true };
}

function validateRackBypassCandidate(candidate, map, selectedSpeed) {
  if (!candidate || !Array.isArray(candidate.points) || candidate.points.length < 2 || !map?.valid) return {
    ...candidate, status: 'NOT_VERIFIED', statusText: '缺少有效路徑／障礙物快照', reasons: ['缺少有效路徑／障礙物快照'], warnings: [], collisions: [],
    metrics: { totalDistanceM: 0, addedDistanceM: 0, turnCount: 0, totalTurnDegrees: 0, minimumClearanceM: null, collisionCount: 0, estimatedTravelTimeSec: null } };
  const points = candidate.points, segments = points.slice(1).map((to, i) => ({ from: points[i], to }));
  const path = { segments, useSegments: true, initialHeading: candidate.initialHeading, finalHeading: candidate.finalHeading };
  const samples = sampleAgvSweptPath(path, { snapshot: map.snapshot, scenario: 'main', loadState: map.loadState,
    rackPosition: map.rackPosition, rackYaw: map.snapshot.rackYaw, entryHeading: map.entryHeading, holdLiftYaw: map.holdLiftYaw });
  // A colliding required endpoint already proves this candidate invalid. Only PASS candidates
  // require the entire sweep; rejecting early does not hide a collision or accept an unsampled path.
  const endpoints = samples.valid ? checkSweptMeshCollision({ ...samples, poses: [samples.poses[0], samples.poses[samples.poses.length - 1]] }, map.obstacles) : null;
  const collision = endpoints?.collisions.length ? endpoints : checkSweptMeshCollision(samples, map.obstacles);
  const reasons = !collision.valid ? [collision.reason] : collision.collisions.map(hit => `${hit.obstacleId}／${hit.segment}，估計穿透 ${(hit.penetrationM * 1000).toFixed(2)} mm`);
  const complete = Number.isFinite(candidate.initialHeading) && Number.isFinite(candidate.finalHeading);
  if (!complete) reasons.push('缺少起點或終點方向，無法驗證完整銜接');
  const warnings = collision.minObstacleClearanceM !== null && collision.minObstacleClearanceM < RACK_CONFIG.rotationMargin
    ? [`外部最小淨空 ${(collision.minObstacleClearanceM * 1000).toFixed(1)} mm 小於 ${RACK_CONFIG.rotationMargin * 1000} mm 設計餘裕；幾何未穿透不代表餘裕充足`] : [];
  return { ...candidate, loadState: map.loadState, status: !collision.valid || !complete ? 'NOT_VERIFIED' : collision.collisions.length ? 'FAIL' : 'PASS', warnings,
    statusText: collision.valid && complete && !collision.collisions.length ? '離散取樣近似 PASS' : reasons[0], reasons,
    metrics: rackRouteMetrics(candidate, samples, collision, selectedSpeed), collisions: collision.collisions, endpointFailure: !!endpoints?.collisions.length,
    clearanceNotApplicable: collision.valid && map.loadState === 'CARRYING_RACK' && map.obstacles.length === 0,
    fixedRackYaw: map.snapshot.rackYaw, fixedLiftYaw: map.entryHeading, method: '逐 Mesh 凸投影＋Y；平移≤0.02m／含首末及每個 waypoint 轉向≤1°；非連續證明' };
}

function selectSafeRackRoute(candidates) {
  return candidates.filter(c => c.status === 'PASS' && !c.metrics.collisionCount).sort((a, b) =>
    (b.metrics.minimumClearanceM ?? Infinity) - (a.metrics.minimumClearanceM ?? Infinity)
    || a.metrics.totalDistanceM - b.metrics.totalDistanceM || a.metrics.turnCount - b.metrics.turnCount)[0] || null;
}

function buildRackRouteConnectors(slotId, snapshot) {
  const path = buildRackAccessPath(slotId, snapshot);
  if (!path) return null;
  const previous = slotId === 'P5' ? 'J29' : slotId === 'C8' ? 'P5' : null;
  const next = slotId === 'J29' ? 'P5' : slotId === 'P5' ? 'C8' : null;
  const previousPath = previous ? buildRackAccessPath(previous, snapshot) : null, nextPath = next ? buildRackAccessPath(next, snapshot) : null;
  const inboundLoad = slotId === 'J29' ? 'EMPTY' : 'CARRYING_RACK', outboundLoad = slotId === 'C8' ? 'EMPTY' : 'CARRYING_RACK';
  const build = (id, from, to, loadState, initialHeading, finalHeading, liftHeading) => {
    const map = buildRackObstacleMap(slotId, snapshot, loadState, { liftHeading, removeCargo: slotId === 'C8' && id === 'outbound', holdLiftYaw: true });
    const candidates = generateRackBypassCandidates(from, to, map, { initialHeading, finalHeading }).map(c => validateRackBypassCandidate(c, map, snapshot.selectedSpeed));
    return { id, from: { x: from.x, z: from.z }, to: { x: to.x, z: to.z }, loadState, candidates,
      selected: selectSafeRackRoute(candidates), status: candidates.some(c => c.status === 'PASS') ? 'PASS' : candidates.some(c => c.status === 'FAIL') ? 'FAIL' : 'NOT_VERIFIED' };
  };
  const inboundConnector = build('inbound', previousPath?.exitPoint || stations.H, path.waitingPoint, inboundLoad,
    previousPath?.exitHeading ?? snapshot.rootYaw, path.entryHeading, rackHeading(RACK_SLOTS.J29));
  const outboundConnector = build('outbound', path.exitPoint, nextPath?.waitingPoint || stations.H, outboundLoad,
    path.exitHeading, nextPath?.entryHeading ?? 0, rackHeading(RACK_SLOTS.J29));
  // Hypothetical state sequence only. Reuse reducers; never assign the result to rackEntities.
  const sourceReady = snapshot.actualSlotId === 'J29' && snapshot.actualRackCargo === 'blue' && snapshot.standaloneCargo === null
    && snapshot.payload.some(part => part.role === 'rackCargo');
  let rack = createInitialRackEntity(snapshot.groundY, snapshot.contactTravel), stateReason = sourceReady ? '' : 'RACK_001 需在 J29 載藍盒且 AGV 無獨立料盒；目前缺少此前提或實際料盒幾何，不能驗證完整載架流程';
  rack = { ...rack, worldQuaternion: { x: 0, y: Math.sin(snapshot.rackYaw / 2), z: 0, w: Math.cos(snapshot.rackYaw / 2) }, worldYaw: snapshot.rackYaw * 180 / Math.PI };
  const agv = (point, carried = null, lift = 0.06) => ({ id: 'AGV_001', position: { ...point, y: snapshot.groundY }, busy: false, carriedCargo: null, carriedRackId: carried, liftTravelM: lift });
  const apply = result => { if (!result.allowed) stateReason = result.reason; else rack = result.rack; };
  apply(transitionRackState(rack, { type: 'pickup' }, agv(RACK_SLOTS.J29)));
  if (slotId !== 'J29' && !stateReason) {
    apply(computeCarriedRackPose(rack, agv(RACK_SLOTS.P5, rack.id), 0));
    if (!stateReason) apply(transitionRackState(rack, { type: 'drop', slotId: 'P5' }, agv(RACK_SLOTS.P5, rack.id, 0)));
    if (!stateReason) apply(transitionRackState(rack, { type: 'cargo', cargo: 'none', stationId: 'P5' }));
    if (!stateReason) apply(transitionRackState(rack, { type: 'cargo', cargo: 'orange', stationId: 'P5' }));
    if (!stateReason) apply(transitionRackState(rack, { type: 'pickup' }, agv(RACK_SLOTS.P5)));
  }
  if (slotId === 'C8' && !stateReason) {
    apply(computeCarriedRackPose(rack, agv(RACK_SLOTS.C8, rack.id), 0));
    if (!stateReason) apply(transitionRackState(rack, { type: 'drop', slotId: 'C8' }, agv(RACK_SLOTS.C8, rack.id, 0)));
    if (!stateReason) apply(transitionRackState(rack, { type: 'cargo', cargo: 'none', stationId: 'C8' }));
  }
  const bypassCandidates = [];
  const edges = slotId === 'J29' ? [['H', 'A'], ['A', 'B']] : slotId === 'P5' ? [['E', 'F'], ['C', 'D'], ['D', 'E']] : [['B', 'G']];
  const map = buildRackObstacleMap(slotId, snapshot);
  for (const [a, b] of edges) {
    const heading = Math.atan2(-(stations[b].z - stations[a].z), stations[b].x - stations[a].x);
    const candidates = generateRackBypassCandidates(stations[a], stations[b], map, { initialHeading: heading, finalHeading: heading }).map(c => {
      const forward = validateRackBypassCandidate(c, map, snapshot.selectedSpeed);
      const reverse = validateRackBypassCandidate({ ...c, points: [...c.points].reverse(), initialHeading: heading + Math.PI, finalHeading: heading + Math.PI }, map, snapshot.selectedSpeed);
      return { ...forward, status: forward.status === 'NOT_VERIFIED' || reverse.status === 'NOT_VERIFIED' ? 'NOT_VERIFIED' : forward.status === 'FAIL' || reverse.status === 'FAIL' ? 'FAIL' : 'PASS',
        reasons: [...forward.reasons, ...reverse.reasons.map(reason => '反向：' + reason)], warnings: [...forward.warnings, ...reverse.warnings.map(reason => '反向：' + reason)],
        reverse: { status: reverse.status, metrics: reverse.metrics }, metrics: { ...forward.metrics,
          minimumClearanceM: forward.metrics.minimumClearanceM === null ? reverse.metrics.minimumClearanceM : reverse.metrics.minimumClearanceM === null ? forward.metrics.minimumClearanceM : Math.min(forward.metrics.minimumClearanceM, reverse.metrics.minimumClearanceM),
          collisionCount: forward.metrics.collisionCount + reverse.metrics.collisionCount } };
    });
    bypassCandidates.push({ routeId: `${a}↔${b}`, originalDistanceM: Math.hypot(stations[b].x - stations[a].x, stations[b].z - stations[a].z),
      original: candidates.find(c => c.label === '直接連線'), candidates, selected: selectSafeRackRoute(candidates) });
  }
  return { slotId, sourceStation: previous ? RACK_SLOTS[previous].station : 'H', destinationStation: next ? RACK_SLOTS[next].station : 'H',
    ...path, inboundConnector, outboundConnector, bypassCandidates, stateValidation: { status: !sourceReady ? 'NOT_VERIFIED' : stateReason ? 'FAIL' : 'PASS', reason: stateReason,
      inboundLoad, outboundLoad, outboundRackState: slotId === 'C8' ? 'RACK_GROUNDED' : 'CARRYING_RACK', finalTransport: rack.transport, finalCargo: rack.cargo, simulatedOnly: true },
    validationStatus: !sourceReady ? 'NOT_VERIFIED' : stateReason ? 'FAIL' : [inboundConnector, outboundConnector].every(c => c.status === 'PASS') ? 'PASS' : 'FAIL',
    validationReasons: [stateReason, ...[inboundConnector, outboundConnector].filter(c => !c.selected).map(c => `${c.id} 沒有通過完整首末轉向及掃掠的候選路徑`)].filter(Boolean),
    note: '純計畫：H→J29→P5→C8→H；換箱為既有 reducer 的假設狀態檢查，並未執行取放。原主線參照碰撞仍保留；工廠完整障礙未驗證。' };
}

function rackRoutePointText(points) {
  return points.map(p => `(${p.x.toFixed(3)}, ${p.z.toFixed(3)})`).join(' → ');
}

function diagnoseRackRouteConflicts(slotId, snapshot) {
  const path = buildRackAccessPath(slotId, snapshot), results = [];
  const method = '逐 Mesh 包圍盒水平凸投影＋Y 區間；平移≤0.02 m、旋轉≤1°；離散取樣近似，非三角面連續證明';
  const record = values => results.push({ slotId, routeId: '', scenario: 'all', category: 'NOT_VERIFIED', status: 'NOT_VERIFIED', obstacleId: null,
    location: `${slotId} 相關範圍`, minClearanceM: null, penetrationM: null, method, scope: path?.scope || 'unknown', ...values });
  if (!path) { record({ routeId: `RACK:${slotId}:model`, geometryIncomplete: true, detail: '缺少可用 GLB／貨架 Mesh 資訊，或 Cargo／接觸機構／縮放基準尚未驗證' }); return { slotId, path, results }; }
  const append = (scenario, routeId, swept, scope = path.scope, cachedResult = null) => {
    const result = cachedResult || checkSweptMeshCollision(swept, snapshot.external);
    const actualSlot = scope === 'actual' && scenario === 'main' ? snapshot.actualSlotId : slotId;
    if (!result.valid) record({ slotId: actualSlot, scenario, routeId, scope, geometryIncomplete: true, detail: result.reason });
    else if (!result.collisions.length) record({ slotId: actualSlot, scenario, routeId, scope, category: 'GEOMETRY_COLLISION', status: 'PASS',
      obstacleId: result.nearestObstacle, minClearanceM: result.minObstacleClearanceM,
      clearanceNotApplicable: result.allowedContacts?.length > 0 && snapshot.external.length === 0 && swept.vehicleState.loadState === 'CARRYING_RACK', location: `${swept.poses.length} 個姿態`,
      detail: '離散取樣近似 PASS' + (result.allowedContacts?.length ? '；允許的 Lift 頂面相切接觸：' + result.allowedContacts.join('、') : '；未檢出三維穿透'), allowedContacts: result.allowedContacts });
    else result.collisions.forEach(hit => record({ ...hit, slotId: actualSlot, scenario, routeId, scope, category: 'GEOMETRY_COLLISION', status: 'FAIL',
      location: `段 ${hit.segment}／命中取樣首末 ${hit.distanceFromM.toFixed(3)}～${hit.distanceToM.toFixed(3)} m` + (hit.angleFrom === null ? '' : `／${hit.angleFrom.toFixed(0)}～${hit.angleTo.toFixed(0)}°`),
      detail: `${hit.moverIds.join('、')} 與 ${hit.obstacleId} 包圍體三維穿透（保守近似；首末之間不保證連續命中）` }));
  };
  for (const scenario of ['enter', 'rotate', 'exit']) {
    const occupiedHere = snapshot.actualSlotId === slotId && snapshot.actualTransport === 'grounded';
    const loadState = scenario === 'enter' && occupiedHere || slotId === 'C8' && scenario !== 'enter' ? 'EMPTY' : slotId !== 'J29' || scenario !== 'enter' ? 'CARRYING_RACK' : 'EMPTY';
    const phaseSnapshot = slotId === 'C8' && scenario !== 'enter' ? { ...snapshot, payload: snapshot.payload.filter(p => p.role !== 'rackCargo') } : snapshot;
    append(scenario, `RACK:${slotId}:${scenario}`, sampleAgvSweptPath(path, { snapshot: phaseSnapshot, scenario, loadState, holdLiftYaw: true, rackPosition: path.rackCenter, rackYaw: snapshot.rackYaw, entryHeading: rackHeading(RACK_SLOTS.J29) }));
  }
  // Current reality always contains only the actual J29 rack. P5/C8 analysis separately relocates numeric templates, never scene objects.
  const mainCache = new Map();
  for (const scope of path.scope === 'actual' ? ['actual'] : ['actual', 'hypothetical']) for (const task of Object.values(tasks)) {
    const segments = task.stops.slice(1).map((stop, i) => ({ from: stations[task.stops[i]], to: stations[stop] }));
    const sampled = sampleAgvSweptPath({ ...path, segments }, { snapshot, scenario: 'main', rackPosition: scope === 'actual' ? snapshot.actualRack : path.rackCenter, rackYaw: snapshot.rackYaw });
    if (!sampled.valid) { append('main', task.id, sampled, scope); continue; }
    const sections = new Map(); for (const pose of sampled.poses) { if (!sections.has(pose.segment)) sections.set(pose.segment, []); sections.get(pose.segment).push(pose); }
    for (const poses of sections.values()) {
      const first = poses[0], last = poses[poses.length - 1];
      const sectionId = `${first.x},${first.z}→${last.x},${last.z} yaw ${first.heading.toFixed(6)}→${last.heading.toFixed(6)}`;
      const key = scope + '/' + sectionId;
      const section = { ...sampled, poses: poses.map(p => ({ ...p, segment: sectionId, distanceM: p.distanceM - first.distanceM })) };
      if (!mainCache.has(key)) mainCache.set(key, checkSweptMeshCollision(section, snapshot.external));
      append('main', task.id, section, scope, mainCache.get(key));
    }
  }
  const expanded = { minX: snapshot.footprint.minX - RACK_CONFIG.rotationMargin, maxX: snapshot.footprint.maxX + RACK_CONFIG.rotationMargin,
    minZ: snapshot.footprint.minZ - RACK_CONFIG.rotationMargin, maxZ: snapshot.footprint.maxZ + RACK_CONFIG.rotationMargin };
  for (const [a, b] of layoutEdges) {
    const corridor = rackTravelPolygon(stations[a], stations[b], expanded);
    const overlap = rackCircleHitsPolygon(path.rackCenter, Math.hypot(RACK_CONFIG.length, RACK_CONFIG.width) / 2 + RACK_CONFIG.rotationMargin, corridor)
      || rackPolygonsOverlap(rackTravelPolygon(path.waitingPoint, path.rackCenter, expanded), corridor)
      || rackPolygonsOverlap(rackTravelPolygon(path.rackCenter, path.exitPoint, expanded), corridor);
    record({ scenario: 'main', routeId: `${a}↔${b}`, category: 'ZONE_OVERLAP', status: overlap ? 'WARNING' : 'PASS', obstacleId: `route-zone:${a}↔${b}`,
      location: '主路線走廊／貨架保守周界／等待及進出區', detail: overlap ? '區域重疊；此列不等同實體碰撞，幾何結果另列' : '未檢出保守區域重疊', zonePolygon: overlap ? corridor : null });
  }
  const routePlan = buildRackRouteConnectors(slotId, snapshot);
  for (const [routeId, connector] of [['main→waiting', routePlan?.inboundConnector], ['exit→main', routePlan?.outboundConnector]]) {
    record({ routeId, scenario: 'connector', category: connector?.selected ? 'GEOMETRY_COLLISION' : connector?.status === 'FAIL' ? 'GEOMETRY_COLLISION' : 'NOT_VERIFIED', status: connector?.status || 'NOT_VERIFIED',
      minClearanceM: connector?.selected?.metrics.minimumClearanceM ?? null, clearanceNotApplicable: !!connector?.selected?.clearanceNotApplicable,
      location: connector ? rackRoutePointText(connector.selected?.points || [connector.from, connector.to]) : '未定義銜接',
      detail: connector?.selected ? connector.loadState + '；完整首末方向及每個轉向掃掠近似 PASS，僅已建模場景' : '所有有限候選均未通過，禁止強制連接；請查看候選失敗原因' });
  }
  record({ routeId: 'rack-state-plan', category: routePlan?.stateValidation.status === 'PASS' ? 'GEOMETRY_COLLISION' : 'NOT_VERIFIED', status: routePlan?.stateValidation.status || 'NOT_VERIFIED',
    detail: routePlan ? routePlan.stateValidation.inboundLoad + ' → ' + routePlan.stateValidation.outboundLoad + '；' + (routePlan.stateValidation.reason || '沿用既有純 reducer 驗證，尚未執行搬運／換箱') : '缺少狀態計畫' });
  record({ routeId: 'factory', detail: '缺少完整工廠障礙資料，不能代表實際工廠無碰撞' });
  record({ routeId: 'task-initial/Lift/Cargo', scenario: 'main', detail: '主線幾何基準為空車／原位 Lift，含內部轉彎；各任務起始轉向及實際 Cargo／Lift 組態仍需獨立驗證' });
  if (!snapshot.cargoReady || snapshot.scaled || !snapshot.mechanismValid) record({ routeId: 'model', detail: 'Cargo 尚未就緒、父階層非均勻縮放或頂升接觸機構尚未通過' });
  return { slotId, path, results, routePlan, actualRack: snapshot.actualRack,
    rackFootprint: rackPolygon({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, path.rackCenter, snapshot.rackYaw),
    legFootprints: snapshot.payload.filter(p => p.id.includes('/RACK_LEG_')).map(p => rackSafetyCollider(p, { ...path.rackCenter, y: snapshot.groundY }, snapshot.rackYaw).polygon),
    scopeNote: slotId + (path.scope === 'actual' ? '：現況正式貨架；' : '：獨立數值假設停放，沒有新增實體；')
      + 'Cargo 閘門只讀真實占用，絕不採虛擬格位。Rack 固定 yaw ' + (snapshot.rackYaw * 180 / Math.PI).toFixed(1) + '°，不為對齊入口而旋轉。' };
}

function summarizeRackRouteSafety(slotId, diagnosis) {
  const results = diagnosis?.slotId === slotId ? diagnosis.results : [];
  const geometry = results.filter(r => r.category === 'GEOMETRY_COLLISION');
  const zones = results.filter(r => r.category === 'ZONE_OVERLAP'), connections = results.filter(r => ['main→waiting', 'exit→main'].includes(r.routeId));
  return { ...diagnosis, slotId, results, geometry: geometry.some(r => r.status === 'FAIL') ? 'FAIL' : !geometry.length || results.some(r => r.geometryIncomplete) ? 'NOT_VERIFIED' : 'PASS（離散取樣近似）',
    zones: !zones.length ? 'NOT_VERIFIED' : zones.some(r => r.status === 'WARNING') ? 'WARNING' : 'PASS',
    connection: connections.length !== 2 || connections.some(r => r.status !== 'PASS') ? 'NOT_VERIFIED' : 'PASS' };
}

function canExecuteRackOperation(slotId, operation, report = rackSafetyReports.value[slotId]) {
  const blockingReasons = [], warnings = [];
  if (!RACK_SLOTS[slotId] || !['all', 'enter', 'rotate', 'exit'].includes(operation)) blockingReasons.push('未知格位或 Rack 作業');
  if (!report?.results?.length || report.slotId !== slotId || report.stale) blockingReasons.push('診斷不存在或快照已過期，需重新計算');
  if (!Number.isInteger(report?.revision) || report.revision < 1) blockingReasons.push('缺少有效診斷版本');
  for (const scenario of operation === 'all' ? ['enter', 'rotate', 'exit'] : [operation]) {
    if (!report?.results?.some(r => r.scenario === scenario && r.category === 'GEOMETRY_COLLISION' && ['PASS', 'FAIL'].includes(r.status))) blockingReasons.push(`${scenario} 三維檢查尚未完成`);
  }
  for (const routeId of ['main→waiting', 'exit→main', 'factory']) if (!report?.results?.some(r => r.routeId === routeId && r.status === 'PASS')) blockingReasons.push(`${routeId} 必要路徑／場景資料尚未驗證`);
  if (!report?.routePlan || report.routePlan.validationStatus !== 'PASS') blockingReasons.push('缺少完整 Rack 銜接／狀態計畫或必要候選路徑不通過');
  if (report?.routePlan && !['inboundConnector', 'outboundConnector'].every(key => report.routePlan[key]?.selected?.status === 'PASS')) blockingReasons.push('必要首末轉向／車體及載架掃掠尚未通過');
  if (report?.routePlan) {
    const plan = report.routePlan, state = plan.stateValidation;
    if (plan.slotId !== slotId || state?.status !== 'PASS' || state.inboundLoad !== (slotId === 'J29' ? 'EMPTY' : 'CARRYING_RACK')
      || state.outboundLoad !== (slotId === 'C8' ? 'EMPTY' : 'CARRYING_RACK')
      || state.outboundRackState !== (slotId === 'C8' ? 'RACK_GROUNDED' : 'CARRYING_RACK')) blockingReasons.push('格位進出載運／落地狀態不符');
    for (const connector of [plan.inboundConnector, plan.outboundConnector].filter(Boolean)) {
      const route = connector.selected, points = route?.points;
      const same = (a, b) => a && b && Math.hypot(a.x - b.x, a.z - b.z) <= 1e-7;
      if (!points?.length || !same(points[0], connector.from) || !same(points[points.length - 1], connector.to)
        || !Number.isFinite(route?.initialHeading) || !Number.isFinite(route?.finalHeading) || route.loadState !== connector.loadState || route.metrics.collisionCount !== 0)
        blockingReasons.push(`${connector.id} 起終點／方向／載運掃掠資料不完整`);
      warnings.push(...(route?.warnings || []));
    }
  }
  for (const r of report?.results || []) {
    if (r.scenario === 'main') { if (r.status !== 'PASS') warnings.push('原主線參照（未修改）：' + r.routeId + ' ' + r.detail); continue; }
    if (r.category === 'GEOMETRY_COLLISION' && r.status === 'FAIL') blockingReasons.push(`${r.slotId} ${r.scope} ${r.routeId}：${r.obstacleId} ${r.location}`);
    if (r.category === 'NOT_VERIFIED') blockingReasons.push(`${r.routeId}：${r.detail}`);
    if (r.category === 'ZONE_OVERLAP' && r.status === 'WARNING') warnings.push(`${r.routeId}：${r.detail}`);
  }
  const minimumRequiredClearanceM = 0.100;
  const required = (report?.results || []).filter(r => r.scenario !== 'main' && ['enter', 'rotate', 'exit', 'connector'].includes(r.scenario));
  const routeContinuityVerified = report?.connection === 'PASS';
  const approachVerified = required.some(r => r.scenario === 'enter' && r.status === 'PASS');
  const departureVerified = required.some(r => r.scenario === 'exit' && r.status === 'PASS');
  const turnSweepVerified = required.some(r => r.scenario === 'rotate' && r.status === 'PASS');
  const carriedRackSweepVerified = routeContinuityVerified && required.length >= 5 && !required.some(r => r.status !== 'PASS');
  const occupancyVerified = !!report?.occupancySignature && report.occupancySignature === rackOccupancySignature.value
    && rackOccupancySnapshot.value.every(r => r.valid) && Number.isFinite(report?.path?.rackYaw)
    && !!report?.actualRack && rackOccupancySnapshot.value.every(r => rackAligned(r.worldPosition, report.actualRack) && Math.abs(r.worldPosition.y - report.actualRack.y) <= 0.001)
    && rackOccupancySnapshot.value.every(r => Math.abs(Math.atan2(Math.sin(r.worldYaw * Math.PI / 180 - report.path.rackYaw), Math.cos(r.worldYaw * Math.PI / 180 - report.path.rackYaw))) < 1e-6)
    && !report?.stale;
  const collisionFree = required.length >= 5 && required.every(r => r.category === 'GEOMETRY_COLLISION' && r.status === 'PASS');
  const clearances = required.filter(r => !r.clearanceNotApplicable);
  const bypasses = report?.routePlan?.bypassCandidates.filter(route => route.selected).map(route => ({ routeId: route.routeId, minClearanceM: route.selected.metrics.minimumClearanceM })) || [];
  let clearanceSatisfied = required.length > 0;
  for (const row of [...clearances, ...bypasses]) if (!Number.isFinite(row.minClearanceM) || row.minClearanceM < minimumRequiredClearanceM - 1e-9) {
    clearanceSatisfied = false;
    blockingReasons.push(row.routeId + ' 最小淨空 ' + (Number.isFinite(row.minClearanceM) ? (row.minClearanceM * 1000).toFixed(1) + ' mm，低於要求 100 mm' : '未知，不能視為無限安全'));
  }
  if (!occupancyVerified) blockingReasons.push('貨架占用／世界朝向快照已改變或未驗證，需重新掃掠');
  if (!clearanceSatisfied) blockingReasons.push('100 mm 設計安全餘裕未通過');
  return { allowed: blockingReasons.length === 0, blockingReasons: [...new Set(blockingReasons)], warnings: [...new Set(warnings)], diagnosticsRevision: report?.revision ?? null,
    minimumRequiredClearanceM, routeContinuityVerified, approachVerified, departureVerified, turnSweepVerified, carriedRackSweepVerified, occupancyVerified, collisionFree, clearanceSatisfied };
}

function clearRackSafetyPreview() {
  if (rackSafetyHelpers) { rackSafetyHelpers.removeFromParent(); disposeObjects(rackSafetyHelpers); rackSafetyHelpers = null; }
  rackSafetyLayers.value = { entry: false, exit: false, hits: false, zones: false, plans: false };
}

function buildRackSafetyPreview(report) {
  if (rackSafetyHelpers) { rackSafetyHelpers.removeFromParent(); disposeObjects(rackSafetyHelpers); }
  const group = new THREE.Group(); group.name = 'RACK_SAFETY_PREVIEW';
  const addLine = (name, points, color) => { const part = new THREE.Group(); part.name = name;
    part.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points.map(p => new THREE.Vector3(p.x, 0.04, p.z))), new THREE.LineBasicMaterial({ color }))); group.add(part); };
  addLine('entry', [report.path.waitingPoint, report.path.entryPoint, report.path.rackCenter], 0x318aff);
  for (const polygon of [report.rackFootprint, ...(report.legFootprints || [])].filter(Boolean)) group.getObjectByName('entry').add(
    new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(polygon.map(p => new THREE.Vector3(p.x, 0.025, p.z))), new THREE.LineBasicMaterial({ color: 0x598a98 })));
  addLine('exit', [report.path.rackCenter, report.path.exitPoint], 0x15d8e5);
  const hits = new THREE.Group(); hits.name = 'hits'; const geometry = new THREE.SphereGeometry(0.035, 8, 6), material = new THREE.MeshBasicMaterial({ color: 0xed5145, depthTest: true });
  const positions = report.results.filter(r => r.status === 'FAIL' && r.position);
  positions.slice(0, 80).forEach(r => { const mesh = new THREE.Mesh(geometry, material); mesh.position.set(r.position.x, 0.07, r.position.z); hits.add(mesh); });
  if (!hits.children.length) { geometry.dispose(); material.dispose(); } group.add(hits);
  const zones = new THREE.Group(); zones.name = 'zones';
  report.results.filter(r => r.zonePolygon).forEach(r => { const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(r.zonePolygon.map(p => new THREE.Vector3(p.x, 0.045, p.z))), new THREE.LineBasicMaterial({ color: 0xe29931, transparent: true, opacity: 0.65 })); zones.add(line); }); group.add(zones);
  const plans = new THREE.Group(); plans.name = 'plans'; group.add(plans);
  const planLine = (points, color) => { if (!points?.length) return;
    plans.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points.map(p => new THREE.Vector3(p.x, 0.065, p.z))), new THREE.LineBasicMaterial({ color, depthTest: true }))); };
  const plan = report.routePlan;
  if (plan) {
    if (['original', 'bypass', 'full'].includes(rackRouteType.value)) for (const edge of plan.bypassCandidates) {
      if (rackRouteType.value === 'original') planLine(edge.original?.points, edge.original?.status === 'FAIL' ? 0xf44c45 : edge.original?.status === 'PASS' ? 0x28c06d : 0xe6b733);
      else planLine(edge.selected?.points || edge.candidates[0]?.points, edge.selected ? 0x28c06d : 0xe6b733);
    }
    if (rackRouteType.value === 'full') for (const connector of [plan.inboundConnector, plan.outboundConnector]) planLine(connector.selected?.points || [connector.from, connector.to], connector.selected ? 0x28c06d : 0xe6b733);
    if (['entry', 'full'].includes(rackRouteType.value)) planLine([plan.waitingPoint, plan.entryPoint, plan.rackCenter], 0x318aff);
    if (['exit', 'full'].includes(rackRouteType.value)) planLine([plan.rackCenter, plan.exitPoint], 0x15d8e5);
  }
  group.children.forEach(part => { part.visible = rackSafetyLayers.value[part.name]; }); scene.add(group); rackSafetyHelpers = group;
}

function setRackRouteType(value) {
  if (disposed || !rackPreviewReady.value || !rackRouteTypes.some(t => t.value === value)) return;
  rackRouteType.value = value;
  if (rackSafetyReport.value?.path && !rackSafetyReport.value.stale) buildRackSafetyPreview(rackSafetyReport.value);
}

function setRackSafetyLayer(layer, value) {
  if (disposed || !rackPreviewReady.value || !rackSafetyLayerOptions.some(o => o.value === layer) || !rackSafetyReport.value?.path || rackSafetyReport.value.stale) return;
  rackSafetyLayers.value = { ...rackSafetyLayers.value, [layer]: !!value };
  if (!rackSafetyHelpers) buildRackSafetyPreview(rackSafetyReport.value);
  rackSafetyHelpers.children.forEach(part => { part.visible = rackSafetyLayers.value[part.name]; });
}

function runRackSafetyDiagnostics() {
  if (disposed || !rackPreviewReady.value) return;
  const snapshot = captureRackSafetyScene();
  const report = { ...summarizeRackRouteSafety(rackSafetySlot.value, diagnoseRackRouteConflicts(rackSafetySlot.value, snapshot)), revision: ++rackSafetyRevision, occupancySignature: rackOccupancySignature.value, stale: false };
  rackSafetyReports.value = { ...rackSafetyReports.value, [rackSafetySlot.value]: report };
  rackRoutePlans.value = { ...rackRoutePlans.value, [rackSafetySlot.value]: report.routePlan || null };
  if (report.path) buildRackSafetyPreview(report);
  else clearRackSafetyPreview();
}

function setRackSafetySlot(id) {
  if (disposed || !rackPreviewReady.value || !RACK_SLOTS[id]) return;
  clearRackSafetyPreview(); rackSafetySlot.value = id; runRackSafetyDiagnostics();
}

function captureRackPoseBaseline() {
  agvRoot.updateWorldMatrix(true, true);
  rackPoseBaseline = { rootWorld: agvRoot.getWorldQuaternion(new THREE.Quaternion()),
    parentWorld: liftNode.parent.getWorldQuaternion(new THREE.Quaternion()),
    liftWorld: liftNode.getWorldQuaternion(new THREE.Quaternion()), localPosition: liftNode.position.clone(),
    localQuaternion: liftNode.quaternion.clone(), localScale: liftNode.scale.clone(),
    parentName: liftNode.parent.name, scaled: false };
  for (let parent = liftNode.parent; parent; parent = parent.parent) {
    const s = parent.scale;
    if (Math.max(s.x, s.y, s.z) - Math.min(s.x, s.y, s.z) > 1e-6 || Math.min(s.x, s.y, s.z) <= 0) rackPoseBaseline.scaled = true;
  }
  rackBodyBoxes = [];
  agvRoot.traverse(mesh => {
    if (!mesh.isMesh) return;
    for (let parent = mesh; parent; parent = parent.parent) if (parent === liftNode) return;
    rackBodyBoxes.push({ name: mesh.name, bounds: rootLocalMeshBounds(mesh) });
  });
}

// Pure quaternion calculation: retain the imported pose offset; never accumulate frame rotations.
function rackLiftCompensation(bodyWorldQuaternion, entryBodyWorldQuaternion) {
  if (!rackPoseBaseline) return null;
  const b = rackPoseBaseline;
  const entryDelta = entryBodyWorldQuaternion.clone().multiply(b.rootWorld.clone().invert());
  const desiredWorldQuaternion = entryDelta.multiply(b.liftWorld).normalize();
  const parentWorldQuaternion = bodyWorldQuaternion.clone().multiply(b.rootWorld.clone().invert()).multiply(b.parentWorld).normalize();
  return { desiredWorldQuaternion, parentWorldQuaternion,
    localQuaternion: parentWorldQuaternion.clone().invert().multiply(desiredWorldQuaternion).normalize(),
    localPosition: b.localPosition.clone(), localScale: b.localScale.clone(), requiresWorldCarrier: b.scaled };
}

function rackRotationPose(id, angle, lifted = true) {
  const slot = RACK_SLOTS[id], entry = new THREE.Quaternion().setFromAxisAngle(worldUp, rackHeading(slot));
  const body = new THREE.Quaternion().setFromAxisAngle(worldUp, -THREE.MathUtils.degToRad(angle)).multiply(entry);
  const compensation = rackLiftCompensation(body, entry);
  const fixedRack = rackEntity.value ? new THREE.Quaternion().copy(rackEntity.value.worldQuaternion) : entry.clone();
  const groundY = rackGroundReport.value?.groundY ?? 0;
  return { rackId, rackSlotId: id, rackRoot, rackCargoAnchor,
    rackWorldQuaternion: fixedRack, entryBodyWorldQuaternion: entry, rackWorldPosition: new THREE.Vector3(slot.x, groundY + (lifted ? Math.max(0, rackGeometryReport.value.maxRackLift) : 0), slot.z),
    bodyWorldQuaternion: body, liftWorldQuaternion: compensation.desiredWorldQuaternion.clone(), compensation,
    bodyYaw: rackHeading(slot) - THREE.MathUtils.degToRad(angle), lifted, followTranslationOnly: lifted };
}

// Future carrier interface, calculation only. Reference must be a grounded snapshot (rackRotationPose(..., false)).
function rackCarrierPose(reference, entryAgvWorldPosition, agvWorldPosition, liftTravelM, grounded = false) {
  const position = reference.rackWorldPosition.clone();
  if (!grounded) {
    position.x += agvWorldPosition.x - entryAgvWorldPosition.x;
    position.z += agvWorldPosition.z - entryAgvWorldPosition.z;
    position.y += Math.max(0, Math.min(RACK_CONFIG.liftClearance, liftTravelM) - rackGeometryReport.value.contactTravel);
  }
  return { rackId: reference.rackId, rackSlotId: reference.rackSlotId, rackRoot: reference.rackRoot,
    rackCargoAnchor: reference.rackCargoAnchor, rackWorldPosition: position,
    rackWorldQuaternion: reference.rackWorldQuaternion.clone(), followTranslationOnly: !grounded };
}

function rackOverlap3D(a, b) {
  const height = Math.min(a.maxY, b.maxY) - Math.max(a.minY, b.minY);
  if (height <= 1e-6) return 0;
  let penetration = Infinity;
  for (const polygon of [a.polygon, b.polygon]) for (let i = 0; i < polygon.length; i++) {
    const p = polygon[i], q = polygon[(i + 1) % polygon.length], length = Math.hypot(q.x - p.x, q.z - p.z);
    if (length < 1e-10) continue;
    const nx = -(q.z - p.z) / length, nz = (q.x - p.x) / length;
    const pa = a.polygon.map(v => v.x * nx + v.z * nz), pb = b.polygon.map(v => v.x * nx + v.z * nz);
    const overlap = Math.min(Math.max(...pa), Math.max(...pb)) - Math.max(Math.min(...pa), Math.min(...pb));
    if (overlap <= 1e-6) return 0;
    penetration = Math.min(penetration, overlap);
  }
  return Math.min(height, penetration);
}

function diagnoseRackRotation(id) {
  const slot = RACK_SLOTS[id], heading = rackHeading(slot), report = rackGeometryReport.value;
  const fixedRackYaw = rackEntity.value ? Math.atan2(-new THREE.Vector3(1, 0, 0).applyQuaternion(rackEntity.value.worldQuaternion).z, new THREE.Vector3(1, 0, 0).applyQuaternion(rackEntity.value.worldQuaternion).x) : heading;
  const groundY = rackGroundReport.value?.groundY ?? 0;
  const collider = (box, yaw, offsetY = 0) => ({ polygon: rackPolygon({ minX: box.min.x, maxX: box.max.x, minZ: box.min.z, maxZ: box.max.z }, slot, yaw), minY: box.min.y + offsetY, maxY: box.max.y + offsetY });
  const pieces = [...rackLegRects().map((r, i) => ({ ...r, minY: 0, maxY: RACK_CONFIG.height, name: 'RACK_LEG_' + i })),
    ...rackSupportPieces().map((r, i) => ({ ...r, name: 'RACK_LOW_SUPPORT_' + i }))];
  const hits = new Map();
  const addHit = (mode, bodyName, piece, angle, amount) => {
    const key = mode + '/' + bodyName + '/' + piece;
    if (!hits.has(key)) hits.set(key, { mode, bodyName, piece, angles: [], penetrationM: 0 });
    const hit = hits.get(key); hit.angles.push(angle); hit.penetrationM = Math.max(hit.penetrationM, amount);
  };
  const fixedPieces = [false, true].map(lifted => pieces.map(piece => ({ ...piece, polygon: rackPolygon(piece, slot, fixedRackYaw),
    minY: piece.minY + groundY + (lifted ? Math.max(0, report.maxRackLift) : 0),
    maxY: piece.maxY + groundY + (lifted ? Math.max(0, report.maxRackLift) : 0) })));
  for (let angle = 0; angle <= 180; angle++) for (const body of rackBodyBoxes) {
    const bodyBox = collider(body.bounds, heading - THREE.MathUtils.degToRad(angle), groundY);
    fixedPieces.forEach((obstacles, mode) => obstacles.forEach(piece => {
      const depth = rackOverlap3D(bodyBox, piece);
      if (depth > 0) addHit(mode ? '頂升架固定／車體旋轉' : '落地架／空車旋轉', body.name, piece.name, angle, depth);
    }));
  }
  const liftAtMax = collider(rackMeasuredLiftBounds, heading, groundY + RACK_CONFIG.liftClearance);
  const liftHits = rackSupportPieces().map((piece, i) => ({ name: 'RACK_LOW_SUPPORT_' + i,
    depth: rackOverlap3D(liftAtMax, { polygon: rackPolygon(piece, slot, fixedRackYaw), minY: piece.minY + groundY + report.maxRackLift, maxY: piece.maxY + groundY + report.maxRackLift }) })).filter(hit => hit.depth > 0);
  const fixedRack = { polygon: rackPolygon({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, slot, fixedRackYaw),
    minY: groundY + Math.max(0, report.maxRackLift), maxY: groundY + RACK_CONFIG.height + 0.16 + Math.max(0, report.maxRackLift) };
  const obstacleHits = rackModeledObstacles().filter(o => o.ownerRackId !== rackId).map(o => ({ name: o.name, depth: rackOverlap3D(fixedRack, o) })).filter(o => o.depth > 0);
  const ranges = angles => {
    const groups = []; for (const a of angles) { const last = groups[groups.length - 1]; if (last && a === last[1] + 1) last[1] = a; else groups.push([a, a]); }
    return groups.map(([a, b]) => `${a}～${b}°`).join('、');
  };
  const checks = [{ name: '完整取樣／五階段', status: hits.size ? 'FAIL' : 'PASS', detail: '含 0/45/90/135/180°；181 個角度 × 落地／頂升兩種高度' },
    ...Array.from(hits.values()).map(hit => ({ name: hit.mode + '：' + hit.bodyName + '／' + hit.piece, status: 'FAIL', detail: ranges(hit.angles) + `；近似穿透上界 ${ (hit.penetrationM * 1000).toFixed(2) } mm` })),
    { name: '頂升盤／承載結構', status: liftHits.length ? 'FAIL' : report.mechanismValid ? 'PASS' : 'FAIL', detail: liftHits.length ? liftHits.map(h => h.name).join('、') : '最大頂升接觸面相切，不把設計接觸視為穿透；朝向固定' },
    { name: '固定貨架外框／外部障礙（粗檢）', status: obstacleHits.length ? 'WARNING' : 'PASS', detail: obstacleHits.length ? obstacleHits.map(h => `${h.name}（整架外框重疊 ${(h.depth * 1000).toFixed(1)} mm；非實體碰撞證明）`).join('、') : '已建模物件未檢出；空格位非實體障礙' },
    { name: '父階層補償', status: rackPoseBaseline.scaled ? 'WARNING' : 'PASS', detail: rackPoseBaseline.scaled ? '父階層非均勻縮放／反射，僅使用獨立世界 rackCarrierGroup 預覽，不直接套用 local quaternion' : '由固定初始姿態計算 inverse(parentWorldQuaternion) × desiredWorldQuaternion' },
    { name: '精度與既有警告', status: 'WARNING', detail: 'Box3/OBB 近似與 1° 離散取樣；主路線周界 WARNING 保留，逐 Mesh 路徑碰撞 FAIL 請看貨架路徑安全診斷' }];
  return { checks: checks.map(c => ({ ...c, slotId: id, routeId: `RACK:${id}:rotate:legacy`,
    category: /外框/.test(c.name) ? 'ZONE_OVERLAP' : /父階層|精度/.test(c.name) ? 'NOT_VERIFIED' : 'GEOMETRY_COLLISION',
    obstacleId: null, location: '中心 0～180°', minClearanceM: null, penetrationM: null, method: '舊版中心粗檢；新路徑診斷逐 Mesh 分析' })), hits: Array.from(hits.values()), status: checks.some(c => c.status === 'FAIL') ? 'FAIL' : 'WARNING' };
}

function setRackRotationPreview(value) {
  if (disposed || !rackPreviewReady.value || !rackPreviewSlot.value || ![0, 45, 90, 135, 180].includes(value)) return;
  rackRotationAngle.value = value;
  if (rackRotationHelpers) { rackRotationHelpers.removeFromParent(); disposeObjects(rackRotationHelpers); }
  const id = rackPreviewSlot.value, slot = RACK_SLOTS[id], pose = rackRotationPose(id, value);
  const group = new THREE.Group(); group.name = 'RACK_FIXED_DIRECTION_PREVIEW';
  const body = rackPreviewRoot.children[0]; body.quaternion.setFromAxisAngle(worldUp, -THREE.MathUtils.degToRad(value));
  const center = rackMeasuredBounds.getCenter(new THREE.Vector3());
  body.position.copy(center.applyQuaternion(body.quaternion));
  const addBox = (name, size, position, quaternion, color) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(size.x, size.y, size.z), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.18, depthWrite: false }));
    mesh.name = name; mesh.position.copy(position); mesh.quaternion.copy(quaternion); group.add(mesh);
  };
  addBox('FIXED_RACK_FRAME', new THREE.Vector3(RACK_CONFIG.length, 0.012, RACK_CONFIG.width), pose.rackWorldPosition.clone().add(new THREE.Vector3(0, RACK_CONFIG.height, 0)), pose.rackWorldQuaternion, 0xe68a20);
  const liftCenter = rackMeasuredLiftBounds.getCenter(new THREE.Vector3()).applyQuaternion(pose.entryBodyWorldQuaternion).add(new THREE.Vector3(slot.x, RACK_CONFIG.liftClearance, slot.z));
  addBox('FIXED_LIFT_PLATFORM', rackMeasuredLiftBounds.getSize(new THREE.Vector3()), liftCenter, pose.entryBodyWorldQuaternion, 0x21cbd0);
  const forward = localForward.clone().applyQuaternion(pose.bodyWorldQuaternion), start = new THREE.Vector3(slot.x, 0.72, slot.z);
  const bodyArrow = rackPathArrow(start, start.clone().addScaledVector(forward, 0.65), 0x9163cc);
  bodyArrow.position.y = start.y - 0.035; group.add(bodyArrow);
  const fixedForward = localForward.clone().applyQuaternion(pose.liftWorldQuaternion), fixedStart = new THREE.Vector3(slot.x, 0.76, slot.z);
  const liftArrow = rackPathArrow(fixedStart, fixedStart.clone().addScaledVector(fixedForward, 0.45), 0x21cbd0);
  liftArrow.position.y = fixedStart.y - 0.035; group.add(liftArrow);
  scene.add(group); rackRotationHelpers = group; group.visible = rackHelpersEnabled.value;
  if (!rackRotationDiagnostics.has(id)) rackRotationDiagnostics.set(id, diagnoseRackRotation(id));
  const diagnosis = rackRotationDiagnostics.get(id);
  const yaw = q => THREE.MathUtils.radToDeg(Math.atan2(-new THREE.Vector3(1, 0, 0).applyQuaternion(q).z, new THREE.Vector3(1, 0, 0).applyQuaternion(q).x));
  const bodyYaw = yaw(pose.bodyWorldQuaternion), rackYaw = yaw(pose.rackWorldQuaternion);
  rackRotationReport.value = { ...diagnosis, bodyYaw, liftYaw: yaw(pose.liftWorldQuaternion), rackYaw, relativeYaw: (bodyYaw - rackYaw + 540) % 360 - 180,
    hierarchy: `${rackPoseBaseline.parentName} → KMP_LIFT_PLATFORM；初始 local p=${rackPoseBaseline.localPosition.toArray().map(n => n.toFixed(4)).join('/')}；q=${rackPoseBaseline.localQuaternion.toArray().map(n => n.toFixed(4)).join('/')}；升降軸 local +Y` };
}

function measureRackGrounding() {
  if (!rackRoot || !scene) return;
  const ground = scene.getObjectByProperty('type', 'GridHelper');
  if (!ground) { rackGroundReport.value = null; return; }
  rackRoot.updateWorldMatrix(true, true); ground.updateWorldMatrix(true, true);
  // Exclude cargo, anchors, contact cues and all diagnostic helpers.
  const frame = rackRoot.getObjectByName('RACK_METAL_FRAME');
  const frameBox = new THREE.Box3().setFromObject(frame);
  const groundBox = new THREE.Box3().setFromObject(ground);
  const groundY = groundBox.min.y;
  const legs = [0, 1, 2, 3].map(i => rackRoot.getObjectByName('RACK_LEG_' + i));
  const legMinY = legs.filter(Boolean).map(leg => new THREE.Box3().setFromObject(leg).min.y);
  const gapsMm = legMinY.map(y => (y - groundY) * 1000);
  const valid = legs.every(Boolean) && legMinY.length === 4 && groundBox.max.y - groundY < 1e-6
    && [frameBox.min.y, groundY, ...legMinY].every(Number.isFinite);
  rackGroundReport.value = { minY: frameBox.min.y, legMinY, groundY, gapsMm,
    maxGapMm: Math.max(0, ...gapsMm), status: valid && gapsMm.every(gap => Math.abs(gap) <= 1 + 1e-6) ? 'PASS' : 'FAIL' };
}

function refreshRackDiagnostics() {
  if (disposed || !rackRoot || !rackMeasuredBounds || !rackMeasuredLiftBounds) return;
  rackSafetyReports.value = Object.fromEntries(Object.entries(rackSafetyReports.value).map(([id, r]) => [id, { ...r, stale: true }]));
  rackRotationDiagnostics.clear();
  const result = validateRackSlots(rackMeasuredBounds, rackMeasuredLiftBounds, rackMeasuredBodyBounds);
  rackGeometryReport.value = result.report; rackChecks.value = result.checks;
  measureRackGrounding();
  rackDiagnosticNote.value = cargoInitialized.value ? '已檢查目前可見站邊料盒；移動料盒或 Lift 後請重新計算診斷。' : '料盒尚未初始化，請載入完成後再檢查。';
  buildRackPathHelpers(result.footprint);
  if (rackPreviewSlot.value && rackPreviewReady.value) setRackRotationPreview(rackRotationAngle.value);
}

function setRackPathPreview(value) {
  if (!value) { rackPathPreviewEnabled.value = false; updateRackPathVisibility(); return; }
  if (disposed || !rackPreviewReady.value) return;
  refreshRackDiagnostics();
  if (!rackPreviewSlot.value) setRackPreview('J29');
  setRackHelpers(true);
  rackPathPreviewEnabled.value = true; updateRackPathVisibility();
}

function initializeRacks() {
  if (disposed || !scene || !agvRoot || !liftNode || rackRoot) return;
  try {
    agvRoot.updateWorldMatrix(true, true);
    const front = agvRoot.getObjectByName('KMP_FRONT_DEPTH_CAMERA'), rear = agvRoot.getObjectByName('KMP_REAR_DEPTH_CAMERA');
    if (!front || !rear || front.getWorldPosition(new THREE.Vector3()).sub(rear.getWorldPosition(new THREE.Vector3()))
      .transformDirection(agvRoot.matrixWorld.clone().invert()).dot(localForward) < 0.99) throw new Error('未確認 GLB 車頭為局部 +X，未建立貨架');
    // Measure before warning-light/cargo children are added to the imported Root.
    const bounds = rootLocalMeshBounds(agvRoot), liftBounds = rootLocalMeshBounds(liftNode), bodyBounds = rootLocalMeshBounds(agvRoot, liftNode);
    rackMeasuredBounds = bounds.clone(); rackMeasuredLiftBounds = liftBounds.clone(); rackMeasuredBodyBounds = bodyBounds.clone();
    captureRackPoseBaseline();
    const result = validateRackSlots(bounds, liftBounds, bodyBounds);
    if (bounds.isEmpty() || liftBounds.isEmpty() || !result.checks.every(check => check.mappingValid)) throw new Error('車體尺寸或格位座標基準不符，未建立貨架');
    rackGeometryReport.value = result.report; rackChecks.value = result.checks;
    const initialCargo = materialCargoState.value === 'waiting' && !pendingCargo.value && !carriedCargo.value ? 'blue' : 'none';
    const instance = createAgvRack({ rackId, rackSlotId, cargoPreview: initialCargo === 'blue' });
    ({ rackRoot, rackDimensions, rackLiftAnchor, rackCargoAnchor } = instance);
    registerRackControlModel(rackRoot);
    const slot = RACK_SLOTS[rackSlotId];
    rackRoot.position.set(slot.x, 0, slot.z); rackRoot.quaternion.setFromAxisAngle(worldUp, rackHeading(slot));
    rackRoot.userData = { rackId, rackSlotId, rackDimensions, rackLiftAnchor: rackLiftAnchor.name, rackCargoAnchor: rackCargoAnchor.name };
    scene.add(rackRoot);
    measureRackGrounding();
    rackEntities.value = [createInitialRackEntity(rackGroundReport.value?.groundY ?? 0, result.report.contactTravel, initialCargo)];
    rackSlotMarkers = new THREE.Group(); rackSlotMarkers.name = 'RACK_SLOT_MARKERS'; scene.add(rackSlotMarkers);
    rackHelpers = new THREE.Group(); rackHelpers.name = 'RACK_POSITION_HELPERS'; scene.add(rackHelpers);
    for (const [id, position] of Object.entries(RACK_SLOTS)) {
      const marker = new THREE.Group(); marker.name = 'RACK_SLOT_' + id;
      marker.position.set(position.x, 0, position.z); marker.rotation.y = rackHeading(position);
      marker.add(rackOutline({ minX: -RACK_CONFIG.length / 2, maxX: RACK_CONFIG.length / 2, minZ: -RACK_CONFIG.width / 2, maxZ: RACK_CONFIG.width / 2 }, id === 'J29' ? 0x178baf : 0x738c9b));
      rackSlotMarkers.add(marker);
      const dock = new THREE.Group(); dock.position.copy(marker.position); dock.quaternion.copy(marker.quaternion);
      dock.add(rackOutline(result.footprint, 0x9163cc, 0.018));
      const centerMark = new THREE.Mesh(new THREE.CircleGeometry(0.045, 16), new THREE.MeshBasicMaterial({ color: 0xe68a20 }));
      centerMark.rotation.x = -Math.PI / 2; centerMark.position.y = 0.02; dock.add(centerMark);
      const circlePoints = Array.from({ length: 64 }, (_, i) => new THREE.Vector3(Math.cos(i / 64 * Math.PI * 2) * result.report.sweepRadius, 0.023, Math.sin(i / 64 * Math.PI * 2) * result.report.sweepRadius));
      dock.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(circlePoints), new THREE.LineBasicMaterial({ color: 0xc96848 })));
      for (const [radius, color] of [[result.report.rackRotationRadius, 0x267ab8], [result.report.loadedSweepRadius, 0xd18627]]) {
        const points = Array.from({ length: 64 }, (_, i) => new THREE.Vector3(Math.cos(i / 64 * Math.PI * 2) * radius, 0.025, Math.sin(i / 64 * Math.PI * 2) * radius));
        const ring = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color }));
        ring.name = radius === result.report.loadedSweepRadius ? 'RACK_LOADED_SWEEP_MARGIN' : 'RACK_LOADED_SWEEP'; dock.add(ring);
      }
      rackLegRects().forEach(rect => dock.add(rackOutline(rect, 0x333333, 0.03)));
      rackHelpers.add(dock);
      const station = stations[position.station], direction = new THREE.Vector3(position.approachX, 0, position.approachZ).normalize();
      const arrow = new THREE.Group(); arrow.name = 'RACK_ENTRY_' + id;
      arrow.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(station.x, 0.03, station.z), new THREE.Vector3(position.x, 0.03, position.z)]), new THREE.LineBasicMaterial({ color: 0xe68a20 })));
      const tip = new THREE.Mesh(new THREE.ConeGeometry(0.025, 0.10, 8), new THREE.MeshBasicMaterial({ color: 0xe68a20 }));
      tip.position.set(position.x - direction.x * 0.05, 0.03, position.z - direction.z * 0.05); tip.quaternion.setFromUnitVectors(worldUp, direction); arrow.add(tip);
      arrow.userData.direction = [direction.x, direction.z]; rackHelpers.add(arrow);
      const label = rackLabel(`${id} ${position.name} · 0.500 m`); label.position.set(position.x + 0.8, 0.70, position.z); rackHelpers.add(label);
    }
    rackPreviewRoot = new THREE.Group(); rackPreviewRoot.name = 'RACK_AGV_FOOTPRINT_PREVIEW';
    const preview = new THREE.Mesh(new THREE.BoxGeometry(result.report.length, result.report.height, result.report.width),
      new THREE.MeshStandardMaterial({ color: 0x8a6ac8, transparent: true, opacity: 0.22, depthWrite: false, metalness: 0, roughness: 0.7 }));
    preview.position.set((bounds.min.x + bounds.max.x) / 2, result.report.height / 2, (bounds.min.z + bounds.max.z) / 2);
    rackPreviewRoot.add(preview); rackPreviewRoot.visible = false; scene.add(rackPreviewRoot);
    mountLegacyMaterialOnRack();
    refreshRackDiagnostics();
    setRackHelpers(rackHelpersEnabled.value);
  } catch (error) {
    cleanupRackScene();
    rackWarning.value = '貨架診斷初始化失敗，不影響 AGV：' + (error?.message || '未知錯誤');
  }
}

function setRackHelpers(value) {
  rackHelpersEnabled.value = !!value;
  if (rackHelpers) rackHelpers.visible = rackHelpersEnabled.value;
  if (rackPreviewRoot) rackPreviewRoot.visible = rackHelpersEnabled.value && !!rackPreviewSlot.value && rackPreviewReady.value;
  if (!rackHelpersEnabled.value) rackPathPreviewEnabled.value = false;
  if (rackRotationHelpers) rackRotationHelpers.visible = rackHelpersEnabled.value && !!rackPreviewSlot.value && rackPreviewReady.value;
  updateRackPathVisibility();
}

function setRackPreview(id) {
  if (!id) { rackPreviewSlot.value = ''; rackPathPreviewEnabled.value = false; if (rackPreviewRoot) rackPreviewRoot.visible = false;
    if (rackRotationHelpers) { rackRotationHelpers.removeFromParent(); disposeObjects(rackRotationHelpers); rackRotationHelpers = null; }
    rackRotationReport.value = null; rackRotationAngle.value = 0; updateRackPathVisibility(); return; }
  if (disposed || !rackPreviewReady.value || !rackPreviewRoot || !Object.hasOwn(RACK_SLOTS, id)) return;
  const slot = RACK_SLOTS[id];
  rackPreviewRoot.position.set(slot.x, 0, slot.z); rackPreviewRoot.quaternion.setFromAxisAngle(worldUp, rackHeading(slot));
  rackPreviewSlot.value = id; rackPreviewRoot.visible = rackHelpersEnabled.value;
  setRackRotationPreview(rackRotationAngle.value);
  updateRackPathVisibility();
}

function cleanupRackScene() {
  cleanupRackSandbox();
  cancelRackLayoutSearch();
  clearRackSafetyPreview();
  rackSafetyReports.value = {}; rackRoutePlans.value = {};
  // Imported CargoBox geometry is shared with the product/template. Detach before rack-owned disposal.
  if (rackRoot && scene) Object.values(cargoMeshes).forEach(mesh => {
    for (let parent = mesh.parent; parent; parent = parent.parent) if (parent === rackRoot) { scene.attach(mesh); break; }
  });
  const objects = [rackRoot, rackSlotMarkers, rackHelpers, rackPreviewRoot, rackPathHelpers, rackRotationHelpers].filter(Boolean);
  objects.forEach(object => object.removeFromParent());
  disposeObjects(...objects); // Rack-only geometry/material/texture; never imported GLB resources.
  rackRotationHelpers = null; // Clear before reactive readiness changes invoke preview cancellation.
  rackRoot = null; rackSlotMarkers = null; rackHelpers = null; rackPreviewRoot = null;
  rackLiftAnchor = null; rackCargoAnchor = null; rackDimensions = null;
  rackPathHelpers = null; rackPathPreviewEnabled.value = false; rackDiagnosticNote.value = '';
  rackMeasuredBounds = null; rackMeasuredLiftBounds = null; rackMeasuredBodyBounds = null;
  rackChecks.value = []; rackGeometryReport.value = null; rackPreviewSlot.value = '';
  rackGroundReport.value = null;
  rackRotationHelpers = null; rackRotationReport.value = null; rackRotationAngle.value = 0; rackPoseBaseline = null; rackBodyBoxes = [];
  rackRotationDiagnostics.clear();
  rackEntities.value = []; legacyCargoBeforeRack.value = null;
}

function getForward() {
  agvRoot.updateWorldMatrix(true, false);
  const direction = localForward.clone().applyQuaternion(agvRoot.quaternion);
  if (agvRoot.parent) direction.applyQuaternion(agvRoot.parent.getWorldQuaternion(new THREE.Quaternion()));
  direction.y = 0;
  return direction.normalize();
}

function syncPose() {
  const position = agvRoot.getWorldPosition(new THREE.Vector3());
  refreshTaskOptions(position);
  const forward = getForward();
  const angle = THREE.MathUtils.radToDeg(Math.atan2(
    initialForward.clone().cross(forward).dot(worldUp), initialForward.dot(forward),
  ));
  const heading = ((angle + 180) % 360 + 360) % 360 - 180;
  const format = (value, digits) => (Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value).toFixed(digits);
  pose.value = { x: format(position.x, 3), z: format(position.z, 3), heading: format(heading, 1) };
}

function refreshTaskOptions(position = agvRoot?.getWorldPosition(new THREE.Vector3())) {
  rootWorldXZ.value = position ? { x: position.x, z: position.z } : null;
  if (!simulationBusy.value && !availableTasks.value.some(task => task.id === selectedTaskId.value)) {
    selectedTaskId.value = '';
  }
}

function moveAgv(distance) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('moveAgv');
  try {
  if (blockRackControlCommand()) return;
  if (disposed || !manualReady.value || !agvRoot) return;
  const position = agvRoot.getWorldPosition(new THREE.Vector3()).addScaledVector(getForward(), distance);
  // Root.position is parent-local; convert the world displacement if a parent exists.
  if (agvRoot.parent) agvRoot.parent.worldToLocal(position);
  agvRoot.position.copy(position);
  agvRoot.updateWorldMatrix(true, true);
  warningManualMotion = true;
  syncPose();

  } finally { legacySyncOperations.value.pop(); }
}

function turnAgv(degrees) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('turnAgv');
  try {
  if (blockRackControlCommand()) return;
  if (disposed || !manualReady.value || !agvRoot) return;
  const delta = new THREE.Quaternion().setFromAxisAngle(worldUp, THREE.MathUtils.degToRad(degrees));
  if (agvRoot.parent) {
    const parentRotation = agvRoot.parent.getWorldQuaternion(new THREE.Quaternion());
    delta.premultiply(parentRotation.clone().invert()).multiply(parentRotation);
  }
  agvRoot.quaternion.premultiply(delta).normalize();
  agvRoot.updateWorldMatrix(true, true);
  warningManualMotion = true;
  syncPose();

  } finally { legacySyncOperations.value.pop(); }
}

function canResetAgv() {
  try {
    if (disposed || legacyCleanupStarted || !manualReady.value || !agvRoot
        || legacyLeavePhase.value !== 'ACTIVE' || legacyLeaveToken !== null || legacyLeaveRevision !== null
        || !Number.isSafeInteger(legacyOwner) || legacyOwner < 0 || lifecycleProps.lifecycleOwner !== legacyOwner
        || !Number.isSafeInteger(legacyLeaveGeneration) || legacyLeaveGeneration < 0
        || carriedCargo.value !== null || pendingCargo.value !== null || cargoAction.value !== 'idle'
        || liftHeightMm.value !== 0) return false;
    // Do not infer an empty vehicle from a lost cargo reference or an attached mesh.
    for (const kind of ['material', 'product']) {
      const cargo = cargoMeshes[kind];
      if (!cargo?.isObject3D || !cargo.parent) return false;
      let inScene = false;
      for (let node = cargo; node; node = node.parent) {
        if (node === agvRoot || node === liftNode) return false;
        if (node === scene) { inScene = true; break; }
      }
      if (!inScene) return false;
    }
    const snapshot = getLifecycleSnapshot();
    return snapshot.owner === legacyOwner && snapshot.leavePhase === 'ACTIVE'
      && snapshot.status === 'IDLE' && snapshot.canRequestLeave === true
      && snapshot.liftHeightMm === 0 && snapshot.hasPendingMotion === false
      && snapshot.hasPendingAsyncWork === false;
  } catch { return false; }
}

function resetAgv() {
  // Check before recording this synchronous operation, which itself blocks leave.
  if (!canResetAgv()) return false;
  legacySyncOperations.value.push('resetAgv');
  try {
  if (blockRackControlCommand()) return;
  if (disposed || !manualReady.value || !agvRoot) return;
  agvRoot.position.copy(initialPosition);
  agvRoot.quaternion.copy(initialQuaternion);
  agvRoot.updateWorldMatrix(true, true);
  syncPose();

  } finally { legacySyncOperations.value.pop(); }
}

function liftAxisIsWorldUp() {
  if (!liftNode?.parent) return false;
  liftNode.parent.updateWorldMatrix(true, false);
  // Local position is expressed in the parent's coordinates, not Lift's own rotation.
  const axis = new THREE.Vector3(0, 1, 0).applyMatrix3(
    new THREE.Matrix3().setFromMatrix4(liftNode.parent.matrixWorld),
  );
  return axis.distanceTo(worldUp) < 1e-6;
}

function initializeLift() {
  liftReady.value = false;
  liftHeightMm.value = 0;
  initialLiftPosition = liftNode?.position.clone() || null;
  if (!liftNode) return;
  if (!liftAxisIsWorldUp()) {
    liftWarning.value = '頂升已停用：父節點的局部 Y 軸未對應世界向上或比例不是 1。';
    return;
  }
  liftWarning.value = '';
  liftReady.value = true;
}

function changeLift(deltaMm) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('changeLift');
  try {
  if (blockRackControlCommand()) return;
  if (disposed || cargoBusy.value || queueOwnsTask.value || (operationMode.value === 'auto' && simulationBusy.value)
    || !liftReady.value || !liftNode || !initialLiftPosition) return;
  setLiftHeight(liftHeightMm.value + deltaMm);

  } finally { legacySyncOperations.value.pop(); }
}

function setLiftHeight(heightMm) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('setLiftHeight');
  try {
  if (blockRackControlCommand()) return false;
  if (disposed || !liftReady.value || !liftNode || !initialLiftPosition) return false;
  if (!liftAxisIsWorldUp()) {
    liftReady.value = false;
    liftWarning.value = '頂升已停用：父節點 Transform 已改變，無法確認垂直行程。';
    return false;
  }
  liftHeightMm.value = THREE.MathUtils.clamp(heightMm, 0, 60);
  liftNode.position.y = initialLiftPosition.y + liftHeightMm.value / 1000;
  liftNode.updateWorldMatrix(true, true);
  return true;

  } finally { legacySyncOperations.value.pop(); }
}

function resetLift() {
  changeLift(-liftHeightMm.value);
}

function createProceduralCargoBox(color) {
  if (!cargoBoxGeometry) {
    const platformSize = liftNode.geometry.boundingBox.getSize(new THREE.Vector3());
    const length = Math.min(0.5, platformSize.x * 0.8);
    const width = Math.min(0.32, platformSize.z * 0.8);
    const height = cargoHeight;
    const t = Math.min(0.008, length / 30, width / 25, height / 25);
    const parts = [];
    const add = (x, y, z, px, py, pz) => {
      const geometry = new RoundedBoxGeometry(x, y, z, 2, Math.min(t * 0.2, x / 4, y / 4, z / 4));
      geometry.translate(px, py, pz);
      parts.push(geometry);
    };
    // All molding stays inside the original centered length/height/width envelope.
    add(length - 2 * t, t, width - 2 * t, 0, -height / 2 + t / 2, 0);
    for (const sign of [-1, 1]) {
      // Continuous long walls, with vertical ribs and two exterior reinforcing belts.
      add(length - 2 * t, height - 2 * t, t, 0, 0, sign * (width / 2 - 1.5 * t));
      for (let i = -2; i <= 2; i++) {
        add(t, height * 0.68, t, i * length * 0.18, -height * 0.08, sign * (width / 2 - t / 2));
      }
      for (const y of [-height * 0.28, height * 0.08]) {
        add(length - 2 * t, t, t, 0, y, sign * (width / 2 - t / 2));
        add(t, t, width - 2 * t, sign * (length / 2 - t / 2), y, 0);
      }
      // Short end walls surround a recessed grip: an inset back, sill and overhanging lip.
      const gripWidth = width * 0.38;
      const gripHeight = height * 0.16;
      const gripY = height * 0.25;
      const lower = gripY - gripHeight / 2;
      const upper = gripY + gripHeight / 2;
      const bottom = -height / 2 + t;
      const top = height / 2 - t;
      const x = sign * (length / 2 - 1.5 * t);
      add(t, lower - bottom, width - 2 * t, x, (lower + bottom) / 2, 0);
      add(t, top - upper, width - 2 * t, x, (top + upper) / 2, 0);
      for (const side of [-1, 1]) {
        const sideWidth = (width - 2 * t - gripWidth) / 2;
        add(t, gripHeight, sideWidth, x, gripY, side * (gripWidth + sideWidth) / 2);
        add(t, height * 0.68, t, sign * (length / 2 - t / 2), -height * 0.08, side * width * 0.32);
      }
      add(t * 0.35, gripHeight, gripWidth, sign * (length / 2 - 2.2 * t), gripY, 0);
      add(t * 1.5, t * 0.6, gripWidth, sign * (length / 2 - 1.25 * t), lower, 0);
      add(t * 1.5, t * 0.8, gripWidth + t, sign * (length / 2 - 1.25 * t), upper, 0);
      // Thick top rim and corner columns; no lid or interior dividers.
      add(length, t * 1.8, t * 1.8, 0, height / 2 - t * 0.9, sign * (width / 2 - t * 0.9));
      add(t * 1.8, t * 1.8, width - 3.6 * t, sign * (length / 2 - t * 0.9), height / 2 - t * 0.9, 0);
      for (const side of [-1, 1]) {
        add(t * 3, height - 2 * t, t * 3, sign * (length / 2 - 1.5 * t), 0, side * (width / 2 - 1.5 * t));
      }
    }
    // One draw call per box, shared geometry for both colors. Temporary geometries are released.
    cargoBoxGeometry = mergeGeometries(parts, false);
    parts.forEach(geometry => geometry.dispose());
    const pixels = new Uint8Array(64 * 64 * 4);
    let noise = 431;
    for (let i = 0; i < pixels.length; i += 4) {
      noise = (Math.imul(noise, 1664525) + 1013904223) >>> 0;
      pixels[i] = pixels[i + 1] = pixels[i + 2] = 124 + (noise >>> 28);
      pixels[i + 3] = 255;
    }
    cargoBoxTexture = new THREE.DataTexture(pixels, 64, 64, THREE.RGBAFormat);
    cargoBoxTexture.wrapS = cargoBoxTexture.wrapT = THREE.RepeatWrapping;
    cargoBoxTexture.repeat.set(12, 12);
    cargoBoxTexture.magFilter = THREE.LinearFilter;
    cargoBoxTexture.minFilter = THREE.LinearMipmapLinearFilter;
    cargoBoxTexture.generateMipmaps = true;
    cargoBoxTexture.needsUpdate = true;
  }
  const material = new THREE.MeshPhysicalMaterial({ color, metalness: 0, roughness: 0.55,
    clearcoat: 0.18, clearcoatRoughness: 0.45, bumpMap: cargoBoxTexture, bumpScale: 0.00012 });
  const box = new THREE.Group();
  const shell = new THREE.Mesh(cargoBoxGeometry, material);
  shell.name = 'CARGO_MOLDED_SHELL';
  box.add(shell);
  return box;
}

function createCargoBox(color) {
  if (!cargoTemplate) return createProceduralCargoBox(color);
  const instance = cargoTemplate.clone(true);
  const materials = new Map();
  instance.traverse(child => {
    if (!child.isMesh) return;
    const recolor = source => {
      if (!materials.has(source)) {
        const material = source.clone();
        material.color.setHex(color);
        materials.set(source, material);
      }
      return materials.get(source);
    };
    child.material = Array.isArray(child.material) ? child.material.map(recolor) : recolor(child.material);
  });
  // The GLB is bottom-centered. A centered wrapper preserves the existing Lift/dock placement math.
  instance.position.sub(cargoModelCenter);
  const box = new THREE.Group();
  box.add(instance);
  return box;
}

function loadCargoModel() {
  if (disposed || cargoLoadStarted || !liftReady.value) return;
  cargoLoadStarted = true;
  cargoAssetStatus.value = '正在載入 CargoBox.glb…';
  const base = process.env.BASE_URL || '/';
  const url = base.replace(/\/?$/, '/') + 'models/CargoBox.glb';
  const fallback = error => {
    if (disposed) return;
    cargoAssetError.value = `CargoBox.glb 載入或驗證失敗（${url}）：${error?.message || '未知錯誤'}；已使用原有程序式搬運箱。`;
    cargoAssetStatus.value = '使用程序式搬運箱（fallback）';
    initializeCargo();
  };
  try {
    new GLTFLoader().load(url, gltf => {
      if (disposed) { disposeObjects(gltf.scene); return; }
      const bounds = new THREE.Box3().setFromObject(gltf.scene);
      const extent = bounds.getSize(new THREE.Vector3());
      liftNode.geometry?.computeBoundingBox();
      const platform = liftNode.geometry?.boundingBox?.getSize(new THREE.Vector3());
      if (!gltf.scene.getObjectByName('CARGO_BOX_ROOT') || !gltf.scene.getObjectByName('CargoBox')?.isMesh
          || bounds.isEmpty() || ![extent.x, extent.y, extent.z].every(value => Number.isFinite(value) && value > 0)
          || !platform || extent.x > platform.x || extent.z > platform.z) {
        disposeObjects(gltf.scene);
        fallback(new Error('缺少 CargoBox 節點、尺寸無效或箱體超過 Lift 平台範圍'));
        return;
      }
      cargoTemplate = gltf.scene;
      cargoHeight = extent.y;
      bounds.getCenter(cargoModelCenter);
      cargoAssetError.value = '';
      cargoAssetStatus.value = `CargoBox.glb 已載入（X/Y/Z：${extent.x.toFixed(3)} × ${extent.y.toFixed(3)} × ${extent.z.toFixed(3)} m）`;
      initializeCargo();
    }, undefined, fallback);
  } catch (error) { fallback(error); }
}

function initializeCargo() {
  if (disposed || cargoInitialized.value) return;
  if (!liftNode || !liftReady.value) return;
  // Read the platform's original local mesh bounds, never a box containing already attached cargo.
  liftNode.geometry?.computeBoundingBox();
  const bounds = liftNode.geometry?.boundingBox;
  if (!bounds || bounds.isEmpty()) {
    cargoWarning.value = '無法確認 Lift 平台範圍，貨物操作已停用。';
    return;
  }
  cargoLiftY = bounds.max.y + 0.003 + cargoHeight / 2;
  for (const [kind, color, station] of [['material', 0x2176d2, 'A'], ['product', 0xef831c, 'F']]) {
    const mesh = createCargoBox(color);
    mesh.name = kind === 'material' ? 'AGV_MATERIAL_CARGO' : 'AGV_PRODUCT_CARGO';
    // Waiting cargo is beside the route; picking places it on the platform before lifting.
    mesh.position.set(stations[station].x + (kind === 'material' ? -0.9 : 0),
      cargoHeight / 2 + 0.003, stations[station].z + (kind === 'product' ? -0.8 : 0));
    mesh.visible = kind === 'material';
    scene.add(mesh);
    cargoMeshes[kind] = mesh;
  }
  mountLegacyMaterialOnRack();
  cargoInitialized.value = true;
}

function prepareProduct() {
  if (blockRackControlCommand()) return;
  refreshTaskOptions();
  if (disposed || !canPrepareProduct.value) return;
  productReady.value = true;
  cargoMeshes.product.visible = true;
  cargoWarning.value = '';
}

function changeOperationMode(mode) {
  if (blockRackControlCommand()) return;
  if (disposed || simulationBusy.value || cargoBusy.value || queueOwnsTask.value || !['manual', 'auto'].includes(mode)) return;
  operationMode.value = mode;
  activeOperationPlan.value = null;
  operationMessage.value = '';
  if (simulationState.value === 'error') simulationState.value = 'idle';
}

function setCargoOperation(checkpoint, operation) {
  if (blockRackControlCommand()) return;
  if (simulationBusy.value || cargoBusy.value || executionMode.value === 'queue' || operationMode.value !== 'auto') return;
  const options = checkpoint === 'start' ? startOperationOptions : endOperationOptions;
  if (!options.some(item => item.value === operation)) return;
  const task = simulationState.value === 'error' ? tasks[activeTaskId.value] : selectedTask.value;
  if (!task || !['start', 'end'].includes(checkpoint)) return;
  task.cargoOperations[checkpoint] = operation;
  (checkpoint === 'start' ? startCargoOperation : endCargoOperation).value = operation;
  // An idle error can be corrected explicitly and retried without restarting or moving the vehicle.
  if (simulationState.value === 'error' && activeOperationPlan.value) {
    activeOperationPlan.value = { ...activeOperationPlan.value, [checkpoint]: operation };
  }
}

function setAutomaticError(message, recovery = false) {
  stopTurnVoice();
  finishTaskHistory('error', message);
  simulationState.value = 'error';
  autoRecoveryRequired.value = recovery;
  operationMessage.value = message;
  if (queueOwnsTask.value) failQueue(message);
  updateTravelStatus();
}

function finishAutomaticCargo() {
  automaticCargoOwned = false;
  autoRecoveryRequired.value = false;
  if (stopAfterCargo) {
    stopAfterCargo = false;
    activeOperationPlan.value = null;
    simulationState.value = 'idle';
    operationMessage.value = '中斷的取卸貨已恢復完成；車輛保持原位，請重新選擇任務。';
  } else {
    simulationState.value = operationCheckpoint === 'start' ? 'running' : 'completed';
    operationMessage.value = operationCheckpoint === 'start' ? '起點作業完成，開始行走。' : '終點作業完成。';
  }
  previousFrameTime = null;
}

function beginAutomaticCheckpoint(checkpoint) {
  operationCheckpoint = checkpoint;
  if (!approveCargoTask(activeTaskId.value, { remaining: true })) {
    cargoSafetyPendingCheckpoint = checkpoint; suspendCargoForSafety(); return;
  }
  cargoSafetyPendingCheckpoint = null;
  const operation = activeOperationPlan.value?.[checkpoint] || 'none';
  if (operation === 'none') {
    simulationState.value = checkpoint === 'start' ? 'running' : 'completed';
    operationMessage.value = checkpoint === 'start' ? '本任務起點不執行貨物操作。' : '任務完成，終點不執行貨物操作。';
    return;
  }
  simulationState.value = 'preparing';
  refreshTaskOptions();
  const task = tasks[activeTaskId.value];
  const endpoint = task?.stops[checkpoint === 'start' ? 0 : task.stops.length - 1];
  const at = stations[endpoint];
  const position = agvRoot?.getWorldPosition(new THREE.Vector3());
  if (!at || !position || Math.hypot(position.x - at.x, position.z - at.z) > stationTolerance) {
    setAutomaticError('車輛不在設定的作業端點，未移動或執行貨物操作。'); return;
  }
  const kind = cargoKindForOperation(operation, endpoint);
  const context = `${task.name} ${checkpoint === 'start' ? '起點' : '終點'} ${endpoint}：${operation === 'pickup' ? '取貨' : '卸貨'}`;
  if (!cargoInitialized.value || !liftReady.value || !liftAxisIsWorldUp()) {
    setAutomaticError(`${context}失敗：貨物或 Lift 尚未就緒，或無法確認垂直頂升方向。`); return;
  }
  if (!kind) {
    setAutomaticError(`${context}不支援；請修改此任務的起點／終點作業設定。`); return;
  }
  if (queueOwnsTask.value && checkpoint === 'end' && operation === 'pickup' && kind === 'product'
      && !carriedCargo.value && !pendingCargo.value && productCargoState.value === 'waiting' && !productReady.value) {
    queueWaitPhase = 'end';
    queueState.value = 'waiting_product';
    simulationState.value = 'waiting_product';
    queueMessage.value = '等待成品準備完成';
    return;
  }
  const cargoState = kind === 'material' ? materialCargoState.value : productCargoState.value;
  if (operation === 'pickup') {
    // A start pickup already completed by the preceding task is satisfied, not repeated.
    if (checkpoint === 'start' && carriedCargo.value === kind && cargoState === 'carried'
        && !pendingCargo.value && cargoMeshes[kind]?.parent === liftNode && Math.abs(liftHeightMm.value - 60) < 1e-6) {
      simulationState.value = 'running';
      operationMessage.value = `${context}已滿足：已載有相同貨物，不重複取貨。`;
      return;
    }
    if (carriedCargo.value || pendingCargo.value) {
      setAutomaticError(`${context}失敗：AGV 非空車。若要卸下目前貨物，請將終點作業改為「卸貨」後重試。`); return;
    }
    if (cargoState !== 'waiting' || (kind === 'product' && !productReady.value)) {
      setAutomaticError(`${context}失敗：取貨需要貨物為 waiting${kind === 'product' ? '，且須先按「成品準備完成」' : ''}。`); return;
    }
  } else if (carriedCargo.value !== kind || cargoState !== 'carried' || pendingCargo.value
      || cargoMeshes[kind]?.parent !== liftNode) {
    setAutomaticError(`${context}失敗：卸貨需要 AGV 載有對應貨物、狀態為 carried 且附著於 Lift；不要求 waiting 或成品準備完成。`); return;
  }
  automaticCargoOwned = true;
  operationMessage.value = (operation === 'pickup' ? '自動取貨：頂升至 60 mm。' : '自動卸貨：下降至 0 mm。');
  if (operation === 'pickup') pickupCargo(kind, true);
  else unloadCargo(kind, true);
}

function retryAutomaticOperation() {
  if (blockRackControlCommand()) return;
  if (disposed || queueOwnsTask.value || operationMode.value !== 'auto' || simulationState.value !== 'error'
      || !activeOperationPlan.value || cargoBusy.value || autoRecoveryRequired.value) return;
  if (!approveCargoTask(activeTaskId.value, { remaining: true })) { taskWarning.value = cargoSafetyMessage.value; return; }
  beginAutomaticCheckpoint(operationCheckpoint);
}

function pickupCargo(kind, automatic = false) {
  if (blockRackControlCommand()) return;
  refreshTaskOptions();
  const allowed = automatic ? automaticCargoOwned && simulationState.value === 'preparing'
    : kind === 'material' ? canPickMaterial.value : kind === 'product' && canPickProduct.value;
  if (disposed || !allowed || !liftAxisIsWorldUp()) return;
  const mesh = cargoMeshes[kind];
  releaseLegacyRackCargo(kind);
  // The hierarchy makes the load follow both Lift travel and Root translation/rotation.
  liftNode.add(mesh);
  mesh.position.set(0, cargoLiftY, 0);
  mesh.quaternion.identity();
  mesh.visible = true;
  if (automatic) {
    pendingCargo.value = kind;
    simulationState.value = 'lifting';
  } else {
    carriedCargo.value = kind;
    if (kind === 'material') materialCargoState.value = 'carried';
    else productCargoState.value = 'carried';
  }
  cargoAction.value = kind === 'material' ? 'pickupMaterial' : 'pickupProduct';
  cargoWarning.value = '';
  updateCargoAction(0);
}

function unloadCargo(kind, automatic = false) {
  if (blockRackControlCommand()) return;
  refreshTaskOptions();
  const allowed = automatic ? automaticCargoOwned && simulationState.value === 'preparing'
    : kind === 'material' ? canDropMaterial.value : kind === 'product' && canDropProduct.value;
  if (disposed || !allowed || !liftAxisIsWorldUp()) return;
  if (automatic) simulationState.value = 'lowering';
  cargoAction.value = kind === 'material' ? 'unloadMaterial' : 'unloadProduct';
  cargoWarning.value = '';
  updateCargoAction(0);
}

function updateCargoAction(deltaTime) {
  if (disposed || !cargoBusy.value || !(carriedCargo.value || pendingCargo.value)) return;
  if (blockRackControlCommand()) return;
  if (automaticCargoOwned && !ensureCargoSafetyBeforeFrame()) return;
  if (automaticCargoOwned && ['paused', 'error'].includes(simulationState.value)) return;
  const picking = cargoAction.value.startsWith('pickup');
  const target = picking ? 60 : 0;
  const step = 30 * THREE.MathUtils.clamp(deltaTime, 0, 0.1); // mm/s; same RAF and background-time cap.
  const remaining = target - liftHeightMm.value;
  const nextHeight = Math.abs(remaining) <= step ? target : liftHeightMm.value + Math.sign(remaining) * step;
  if (!setLiftHeight(nextHeight)) {
    cargoWarning.value = '頂升方向無法確認，動作已停止；貨物仍維持載運狀態。';
    if (automaticCargoOwned) setAutomaticError('頂升軸驗證失敗，作業未完成；請人工檢查後再恢復。', true);
    else cargoAction.value = 'idle';
    return;
  }
  if (Math.abs(liftHeightMm.value - target) > 1e-6) return;
  if (!picking) {
    const kind = carriedCargo.value;
    const mesh = cargoMeshes[kind];
    const station = stations[kind === 'material' ? 'F' : 'G'];
    scene.attach(mesh); // Preserve world pose when detaching from Lift.
    // Fixed station-side world dock: clear of both the route and the other cargo at F.
    mesh.position.set(station.x - 0.9, cargoHeight / 2 + 0.003, station.z);
    mesh.quaternion.identity();
    if (kind === 'material') materialCargoState.value = 'delivered';
    else productCargoState.value = 'delivered';
    carriedCargo.value = null;
  }
  if (picking && pendingCargo.value) {
    carriedCargo.value = pendingCargo.value;
    if (pendingCargo.value === 'material') materialCargoState.value = 'carried';
    else productCargoState.value = 'carried';
    pendingCargo.value = null;
  }
  cargoAction.value = 'idle';
  if (automaticCargoOwned) finishAutomaticCargo();
}

function placeFirstLoadedAgvRoot(root, position) {
  if (firstRootPlacementAttempted || disposed) return false;
  firstRootPlacementAttempted = true; // Never rearmed by readiness, Rack cleanup, Stop or model reload.
  if (!root || root !== agvRoot || model?.getObjectByName('KMP_400i_ROOT') !== root || model.parent !== scene) return false;
  const permit = { root, used: false };
  firstRootPlacementPermit = permit;
  try { return setRootWorldPosition(position, permit); }
  finally { firstRootPlacementPermit = null; }
}

function setRootWorldPosition(position, permit = null) {
  const initialPlacement = permit !== null && permit === firstRootPlacementPermit && permit.root === agvRoot && !permit.used;
  if (initialPlacement) permit.used = true;
  if (blockRackControlCommand(false, initialPlacement ? permit : null)) return false;
  const local = position.clone();
  if (agvRoot.parent) {
    agvRoot.parent.updateWorldMatrix(true, false);
    agvRoot.parent.worldToLocal(local);
  }
  agvRoot.position.copy(local);
  agvRoot.updateWorldMatrix(true, true);
  return true;
}

function setRootWorldQuaternion(quaternion) {
  if (blockRackControlCommand()) return false;
  const local = quaternion.clone();
  if (agvRoot.parent) {
    local.premultiply(agvRoot.parent.getWorldQuaternion(new THREE.Quaternion()).invert());
  }
  agvRoot.quaternion.copy(local).normalize();
  agvRoot.updateWorldMatrix(true, true);
}

function taskItemProps(task) {
  return { disabled: !controlReady.value || executionMode.value === 'queue' || simulationBusy.value || cargoBusy.value || task.stops[0] !== taskStartStation.value };
}

function selectTaskOption(option) {
  if (executionMode.value === 'queue' || queueOwnsTask.value) return;
  if (disposed || !controlReady.value || simulationBusy.value || cargoBusy.value) return;
  refreshTaskOptions();
  // Accept only a canonical task ID, never free text or caller-supplied route data.
  const task = option && typeof option === 'object' ? tasks[option.id] : null;
  if (!task || !availableTasks.value.some(item => item.id === task.id)) {
    taskWarning.value = '此任務起點與 AGV 實際位置不符，未變更任務。';
    return;
  }
  selectedTaskId.value = task.id;
  configureTask();
}

function configureTask() {
  if (queueOwnsTask.value || simulationBusy.value || cargoBusy.value) return;
  refreshTaskOptions();
  if (!selectedTask.value) { routePoints = []; return; }
  activeTaskId.value = '';
  activeOperationPlan.value = null;
  startCargoOperation.value = selectedTask.value.cargoOperations.start;
  endCargoOperation.value = selectedTask.value.cargoOperations.end;
  operationMessage.value = '';
  routePoints = selectedTask.value.stops.map(id => new THREE.Vector3(stations[id].x,
    agvRoot ? agvRoot.getWorldPosition(new THREE.Vector3()).y : 0, stations[id].z));
  stationIndex.value = 0;
  routeDistance.value = 0;
  simulationState.value = 'idle';
  taskWarning.value = '';
  actualSpeed.value = 0;
  travelState.value = '停止';
}

function initializeRoute() {
  configureTask();
  const points = layoutEdges.flatMap(edge => edge.map(id => new THREE.Vector3(stations[id].x, 0.003, stations[id].z)));
  routeLine = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points),
    new THREE.LineBasicMaterial({ color: 0x16853b }));
  routeLine.name = 'AGV_FACTORY_ROUTES';
  scene.add(routeLine);
  for (const [id, point] of Object.entries(stations)) {
    const marker = new THREE.Mesh(new THREE.CircleGeometry(0.12, 24), new THREE.MeshBasicMaterial({ color: 0x16853b }));
    marker.rotation.x = -Math.PI / 2;
    marker.position.set(point.x, 0.006, point.z);
    marker.name = 'STATION_' + id;
    scene.add(marker);
    // All eight station markers/waypoints remain; only four areas need text labels.
    if (!['H', 'A', 'F', 'G'].includes(id)) continue;
    const canvas = document.createElement('canvas');
    const text = point.name;
    const context = canvas.getContext('2d');
    context.font = 'bold 56px "Microsoft JhengHei", sans-serif';
    canvas.width = Math.ceil(context.measureText(text).width) + 64;
    canvas.height = 96;
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = '#134a28';
    context.font = 'bold 56px "Microsoft JhengHei", sans-serif';
    context.textAlign = 'center'; context.textBaseline = 'middle';
    context.fillText(text, canvas.width / 2, canvas.height / 2);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const label = new THREE.Sprite(new THREE.SpriteMaterial({
      map: texture, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, sizeAttenuation: false,
    }));
    label.name = 'STATION_LABEL_' + id;
    const side = id === 'F' ? 1 : -1;
    label.position.set(point.x + side * 0.8, 0.2, point.z);
    label.renderOrder = 10;
    label.userData.aspect = canvas.width / canvas.height;
    label.userData.text = text;
    stationLabels.push(label);
    scene.add(label);
  }
}

function updateStationLabels() {
  if (!camera || !container.value || !stationLabels.length) return;
  const { width, height } = container.value.getBoundingClientRect();
  if (width <= 0 || height <= 0) return;
  camera.updateMatrixWorld(true);
  const labelHeight = 28; // 12.5% smaller than the previous 32px label.
  const scale = 2 * Math.tan(THREE.MathUtils.degToRad(camera.getEffectiveFOV()) / 2) * labelHeight / height;
  const occupied = [];
  // Reserve the projected routes and nodes, so transparent text stays beside the layout.
  for (const [from, to] of layoutEdges) {
    const a = new THREE.Vector3(stations[from].x, 0.006, stations[from].z).project(camera);
    const b = new THREE.Vector3(stations[to].x, 0.006, stations[to].z).project(camera);
    if (Math.abs(a.z) > 1 || Math.abs(b.z) > 1) continue;
    const count = Math.min(200, Math.max(1, Math.ceil(Math.hypot((b.x - a.x) * width / 2, (b.y - a.y) * height / 2) / 8)));
    for (let i = 0; i <= count; i += 1) {
      const t = i / count;
      occupied.push({ x: (a.x + (b.x - a.x) * t + 1) * width / 2 - 7,
        y: (1 - a.y - (b.y - a.y) * t) * height / 2 - 7, width: 14, height: 14 });
    }
  }
  for (const label of stationLabels) {
    const labelWidth = labelHeight * label.userData.aspect;
    label.scale.set(scale * label.userData.aspect, scale, 1);
    label.center.set(0.5, 0.5);
    const projected = label.position.clone().project(camera);
    if (Math.abs(projected.x) > 1 || Math.abs(projected.y) > 1 || Math.abs(projected.z) > 1) continue;
    const anchorX = (projected.x + 1) * width / 2;
    const anchorY = (1 - projected.y) * height / 2;
    let x = Math.max(4, Math.min(width - labelWidth - 4, anchorX - labelWidth / 2));
    let y = Math.max(4, Math.min(height - labelHeight - 4, anchorY - labelHeight / 2));
    let placed = false;
    for (const dy of [0, -34, 34, -68, 68, -102, 102, -136, 136]) {
      for (const dx of [0, -labelWidth / 2 - 12, labelWidth / 2 + 12, -labelWidth - 16, labelWidth + 16]) {
        const candidateX = Math.max(4, Math.min(width - labelWidth - 4, anchorX - labelWidth / 2 + dx));
        const candidateY = Math.max(4, Math.min(height - labelHeight - 4, anchorY - labelHeight / 2 + dy));
        if (!occupied.some(rect => candidateX < rect.x + rect.width + 4 && candidateX + labelWidth + 4 > rect.x
          && candidateY < rect.y + rect.height + 4 && candidateY + labelHeight + 4 > rect.y)) {
          x = candidateX; y = candidateY; placed = true; break;
        }
      }
      if (placed) break;
    }
    label.center.set((anchorX - x) / labelWidth, 1 - (anchorY - y) / labelHeight);
    occupied.push({ x, y, width: labelWidth, height: labelHeight });
  }
}

function cargoKindForOperation(operation, station) {
  if (operation === 'pickup') return station === 'A' ? 'material' : station === 'F' ? 'product' : null;
  if (operation === 'unload') return station === 'F' ? 'material' : station === 'G' ? 'product' : null;
  return null;
}

function evaluateRackControlRelease(snapshot) {
  const reasons = [];
  const finite = values => Array.isArray(values) && values.every(Number.isFinite);
  const near = (a, b, tolerance) => finite(a) && finite(b) && a.length === b.length
    && a.length > 0 && Math.hypot(...a.map((value, i) => value - b[i])) <= tolerance;
  const sameQuaternion = (a, b) => finite(a) && finite(b) && a.length === 4 && b.length === 4
    && Math.abs(Math.hypot(...a) - 1) < 1e-6 && Math.abs(Math.hypot(...b) - 1) < 1e-6
    && 1 - Math.abs(a.reduce((sum, value, i) => sum + value * b[i], 0)) < 1e-10;
  if (!snapshot) return { allowed: false, reasons: ['缺少可信的正式 Rack／AGV／Lift 世界姿態資料'] };
  const { rack, slot, model, lift, agv } = snapshot;
  if (snapshot.recoverySupported !== true) reasons.push('需要人工處理，暫不支援安全解除：尚無可信的取消／恢復確認接口');
  if (snapshot.modelsReady !== true || !Number.isFinite(snapshot.groundY)
      || !Number.isFinite(rack?.groundY) || Math.abs(snapshot.groundY - rack.groundY) > 1e-6)
    reasons.push('正式模型 readiness 或地面基準未確認');
  const registeredSlot = slot && Object.hasOwn(RACK_SLOTS, slot.id) ? RACK_SLOTS[slot.id] : null;
  if (!rackStateValid(rack) || rack.id !== 'RACK_001' || rack.transport !== 'grounded' || rack.carrierId !== null
      || !['blue', 'orange', 'none'].includes(rack.cargo))
    reasons.push('Rack 必須 grounded 且 carrierId 為 null');
  if (!registeredSlot || slot.id !== rack?.slotId || !near([slot.x, slot.z], [registeredSlot?.x, registeredSlot?.z], 1e-9)
      || !near([rack?.worldPosition?.x, rack?.worldPosition?.z], [slot?.x, slot?.z], 0.01))
    reasons.push('正式 slotId 與 Rack 實際位置未確認一致');
  if (!Number.isFinite(rack?.groundY) || !Number.isFinite(rack?.worldPosition?.y)
      || Math.abs(rack.worldPosition.y - rack.groundY) > 0.001 || rack.liftOffsetM !== 0)
    reasons.push('Rack entity 接地／離地資料無效');
  if (!model || model.inScene !== true || model.independent !== true
      || !near(model.position, [rack?.worldPosition?.x, rack?.worldPosition?.y, rack?.worldPosition?.z], 1e-6)
      || !sameQuaternion(model.quaternion, [rack?.worldQuaternion?.x, rack?.worldQuaternion?.y, rack?.worldQuaternion?.z, rack?.worldQuaternion?.w])
      || !near(model.scale, [1, 1, 1], 1e-6) || !Array.isArray(model.legBottoms) || model.legBottoms.length !== 4
      || !model.legBottoms.every(y => Number.isFinite(y) && Math.abs(y - rack?.groundY) <= 0.001)
      || model.cargo !== rack?.cargo)
    reasons.push('正式 Rack 模型、四腳、料箱與 entity 不一致或缺資料');
  if (!agv || agv.inScene !== true || !finite(agv.position) || agv.position.length !== 3 || !sameQuaternion(agv.quaternion, agv.quaternion)
      || !near(agv.scale, [1, 1, 1], 1e-6) || agv.upright !== true || agv.poseMatches !== true)
    reasons.push('正式 AGV 世界姿態／位置快照不可信');
  if (!lift || lift.parentVerified !== true || lift.axisVerified !== true || !near(lift.position, lift.restPosition, 1e-6)
      || !sameQuaternion(lift.quaternion, lift.restQuaternion) || !near(lift.scale, lift.restScale, 1e-6)
      || !Number.isFinite(lift.heightMm) || Math.abs(lift.heightMm) > 0.001
      || !Number.isFinite(lift.topY) || !Number.isFinite(model?.contactBottomY) || model.contactBottomY - lift.topY <= 1e-5)
    reasons.push('Lift 尚未確認原位、初始姿態或與 Rack 分離');
  if (snapshot.pendingCargo !== false || snapshot.otherTaskBusy !== false || snapshot.activeHistory !== false)
    reasons.push('仍有 Cargo／其他正式任務或狀態未確認');
  return { allowed: reasons.length === 0, reasons };
}

function captureRackControlReleaseSnapshot() {
  try {
    const rack = rackEntity.value, slot = rack && RACK_SLOTS[rack.slotId];
    if (!rack || rackEntities.value.length !== 1 || !rackStateValid(rack) || !slot || !rackRoot || !agvRoot
        || !liftNode?.geometry || !rackPoseBaseline || rackPoseBaseline.scaled || !initialLiftPosition || !grid || !cargoInitialized.value
        || !controlReady.value || !liftReady.value || !cargoMeshes.material || !cargoMeshes.product || !rackCargoAnchor
        || !rackOccupancySnapshot.value.every(row => row.valid)) return null;
    const under = (object, ancestor) => { for (let node = object; node; node = node.parent) if (node === ancestor) return true; return false; };
    if (!scene || !under(agvRoot, scene) || !under(rackRoot, scene) || !under(grid, scene)
        || !under(rackCargoAnchor, rackRoot) || under(rackRoot, agvRoot) || under(rackRoot, liftNode)) return null;
    const position = agvRoot.getWorldPosition(new THREE.Vector3());
    const ground = new THREE.Box3().setFromObject(grid);
    if (Math.abs(ground.min.y - rack.groundY) > 1e-6 || ground.max.y - ground.min.y > 1e-6) return null;
    const support = rackRoot.getObjectByName('RACK_LOW_LIFT_SUPPORT');
    if (!support) return null;
    liftNode.updateWorldMatrix(true, false); liftNode.geometry.computeBoundingBox();
    const liftBox = liftNode.geometry.boundingBox?.clone().applyMatrix4(liftNode.matrixWorld);
    if (!liftBox || liftBox.isEmpty()) return null;
    const boxes = [0, 1, 2, 3].map(i => rackRoot.getObjectByName('RACK_LEG_' + i));
    let parentVerified = false;
    for (let node = liftNode.parent; node; node = node.parent) if (node === agvRoot) parentVerified = true;
    const visible = object => { for (let node = object; node; node = node.parent) if (!node.visible) return false; return !!object; };
    const materialHere = cargoMeshes.material?.parent === rackCargoAnchor && visible(cargoMeshes.material);
    const productHere = cargoMeshes.product?.parent === rackCargoAnchor && visible(cargoMeshes.product);
    const cargo = materialHere && productHere ? 'invalid' : materialHere ? 'blue' : productHere ? 'orange' : 'none';
    return {
      // No recovery interface exists in this stage. This is never an execution permit or an automatic unlock.
      recoverySupported: false, modelsReady: true, groundY: ground.min.y,
      rack: { ...rack, worldPosition: { ...rack.worldPosition }, worldQuaternion: { ...rack.worldQuaternion } }, slot: { id: rack.slotId, x: slot.x, z: slot.z },
      model: { inScene: true, independent: true, position: rackRoot.getWorldPosition(new THREE.Vector3()).toArray(), quaternion: rackRoot.getWorldQuaternion(new THREE.Quaternion()).toArray(),
        scale: rackRoot.getWorldScale(new THREE.Vector3()).toArray(), legBottoms: boxes.map(leg => leg ? new THREE.Box3().setFromObject(leg).min.y : NaN),
        cargo, contactBottomY: new THREE.Box3().setFromObject(support).min.y },
      agv: { inScene: true, position: position.toArray(), quaternion: agvRoot.getWorldQuaternion(new THREE.Quaternion()).toArray(), scale: agvRoot.getWorldScale(new THREE.Vector3()).toArray(),
        upright: new THREE.Vector3(0, 1, 0).applyQuaternion(agvRoot.getWorldQuaternion(new THREE.Quaternion())).distanceTo(worldUp) < 1e-6,
        poseMatches: !!rootWorldXZ.value && Math.hypot(position.x-rootWorldXZ.value.x, position.z-rootWorldXZ.value.z) < 1e-6 },
      lift: { parentVerified, axisVerified: liftAxisIsWorldUp(), position: liftNode.position.toArray(), restPosition: initialLiftPosition.toArray(),
        quaternion: liftNode.quaternion.toArray(), restQuaternion: rackPoseBaseline.localQuaternion.toArray(), scale: liftNode.scale.toArray(),
        restScale: rackPoseBaseline.localScale.toArray(), heightMm: liftHeightMm.value, topY: liftBox.max.y },
      pendingCargo: cargoBusy.value || !!pendingCargo.value || !!carriedCargo.value || automaticCargoOwned || autoRecoveryRequired.value,
      otherTaskBusy: simulationBusy.value || queueAwaitingTask || queueOwnsTask.value,
      activeHistory: !!activeTaskHistoryId || !!activeQueueHistoryId
        || taskHistory.value.some(record => record.status === 'running') || queueHistory.value.some(record => record.status === 'running'),
    };
  } catch { return null; }
}

function registerRackControlModel(root) {
  if (!root) return;
  rackControlModelEstablished = true;
  rackControlModels.add(root); // Keep evidence even if reactive state or rackRoot is later lost.
}

function rackControlPhysicalRisk() {
  const entities = rackEntities.value;
  const validEntities = Array.isArray(entities);
  const roots = new Set(rackControlModels);
  if (rackRoot) roots.add(rackRoot);
  // Check the actual formal AGV subtree, never Sandbox models, for lost attached Rack references.
  agvRoot?.traverse(node => {
    if (node !== agvRoot && (node.name === 'AGV_RACK_ROOT' || node.userData?.rackId === rackId)) roots.add(node);
  });
  let attached = false;
  for (const root of roots) {
    for (let parent = root.parent; parent; parent = parent.parent) {
      if (parent === agvRoot || parent === liftNode) { attached = true; break; }
    }
  }
  const inScene = root => {
    for (let parent = root; parent; parent = parent.parent) if (parent === scene) return true;
    return false;
  };
  const lost = rackControlModelEstablished && (!rackRoot || !rackControlModels.has(rackRoot)
    || rackControlModels.size !== 1 || !inScene(rackRoot));
  const pristine = !rackControlModelEstablished && roots.size === 0 && validEntities && entities.length === 0;
  return {
    pristine, established: rackControlModelEstablished, lost,
    confirmed: attached || (validEntities && entities.some(rack => rack && (rack.transport === 'carried' || rack.carrierId != null))),
    unknown: lost || !rackRoot || !agvRoot || !liftNode || !validEntities || entities.length !== 1
      || entities.some(rack => !rackStateValid(rack) || rack.transport !== 'grounded')
  };
}

function validPendingRackControlCargo() {
  return pendingCargo.value === null || pendingCargo.value === 'material' || pendingCargo.value === 'product';
}

function hasRackControlWork() {
  return simulationBusy.value || cargoBusy.value || pendingCargo.value !== null || !validPendingRackControlCargo()
    || autoRecoveryRequired.value || automaticCargoOwned || queueAwaitingTask
    || queueOwnsTask.value || !!activeTaskHistoryId || !!activeQueueHistoryId;
}

function rackConflictWorkKey() {
  // Only finite primitives enter serialization; retain abnormal payloads unchanged for diagnosis.
  const scalar = value => value === null || typeof value === 'string' || typeof value === 'boolean'
    || (typeof value === 'number' && Number.isFinite(value)) ? value : 'invalid:' + typeof value;
  const pending = validPendingRackControlCargo() ? pendingCargo.value : 'invalid-pending:' + typeof pendingCargo.value;
  const plan = Array.isArray(queueRunPlan) ? queueRunPlan.map(item => scalar(item?.uid)) : ['invalid-plan'];
  return JSON.stringify([queueState.value, simulationState.value, cargoAction.value, pending, carriedCargo.value,
    autoRecoveryRequired.value, automaticCargoOwned, activeTaskHistoryId, activeQueueHistoryId,
    queueAwaitingTask, queueActiveUid, ...plan].map(scalar));
}

function blockRackControlCommand(initializingCargo = false, rootPermit = null) {
  if (legacyLeavePhase.value !== 'ACTIVE') return true;
  return interruptRackControlConflict('正式 Rack 控制衝突；安全停止，保留貨物與模型狀態', initializingCargo, rootPermit);
}

function interruptRackControlConflict(reason, initializingCargo = false, rootPermit = null) {
  if (disposed) return false;
  const risk = rackControlPhysicalRisk();
  const hadWork = hasRackControlWork();
  const ready = controlReady.value && liftReady.value && cargoInitialized.value;
  const latched = !!rackControl.value.ownerTaskId || rackControl.value.recoveryRequired || rackControl.value.interrupted;
  const incident = latched || risk.confirmed || risk.lost || !validPendingRackControlCargo()
    || (risk.unknown && (ready || hadWork || risk.established));
  if (!incident) {
    const rootAuthorized = rootPermit !== null && rootPermit === firstRootPlacementPermit
      && rootPermit.root === agvRoot && rootPermit.used === true;
    if (!hadWork && rootAuthorized && risk.pristine) return false;
    if (!hadWork && initializingCargo === true && controlReady.value && liftReady.value && !risk.unknown) return false;
    if (ready && !risk.unknown) return false;
    if (rackControl.value.message !== '初始化尚未完成，操作已拒絕；尚未建立事故鎖。') {
      rackControl.value = { ...rackControl.value, message: '初始化尚未完成，操作已拒絕；尚未建立事故鎖。' };
    }
    return true;
  }
  const workKey = rackConflictWorkKey();
  const notify = !rackControl.value.conflictHandled || rackControl.value.conflictWorkKey !== workKey;
  // Essential stopping and record-ID settlement NEVER depend on notification deduplication.
  finishTaskHistory('stopped', reason);
  finishQueueHistory('stopped', reason);
  if (hadWork) {
    pausedSimulationState = simulationState.value === 'paused' ? pausedSimulationState : simulationState.value;
    simulationState.value = 'paused';
  }
  // Preserve Cargo attachment, raw pending payload, unfinished actions and physical transforms.
  queueState.value = 'stopped'; queueAwaitingTask = false;
  queueActiveUid = null; queueWaitPhase = null; queuePausedFrom = null;
  if (!Array.isArray(queueRunPlan) || queueRunPlan.length) queueRunPlan = [];
  const message = reason + '；需要人工處理，暫不支援安全解除；F5 不代表已恢復。';
  const nextKey = rackConflictWorkKey();
  if (notify || !rackControl.value.recoveryRequired || (hadWork && !rackControl.value.interrupted)
      || rackControl.value.conflictWorkKey !== nextKey) {
    rackControl.value = { ...rackControl.value, recoveryRequired: true,
      interrupted: rackControl.value.interrupted || hadWork, conflictHandled: true,
      conflictWorkKey: nextKey, message };
    queueMessage.value = message;
  }
  if (notify) { stopTurnVoice(); silenceAudio(); previousFrameTime = null; updateTravelStatus(); }
  return true;
}

function stopProtectedRackControl() {
  if (!interruptRackControlConflict('使用者停止 Rack 保護中的作業')) return false;
  const result = evaluateRackControlRelease(captureRackControlReleaseSnapshot());
  // Deliberately no unlock implementation: geometry consistency alone cannot confirm recovery/cancellation.
  rackControl.value = { ...rackControl.value,
    message: '需要人工處理，暫不支援安全解除。' + result.reasons.join('；') };
  queueMessage.value = rackControl.value.message;
  return true;
}

function getQueueTask(taskId) {
  return Object.hasOwn(queueTaskDefinitions, taskId) ? queueTaskDefinitions[taskId] : null;
}

function rackQueueRefusal(items) {
  return items.some(item => getQueueTask(item.taskId)?.kind === 'rack')
    ? '拒絕啟動 Rack 任務：正式 Rack 執行器尚未實作；正式完整安全許可尚未取得。整個佇列未啟動。' : '';
}

function rejectRackQueue(message) {
  queueState.value = 'idle';
  queueAwaitingTask = false;
  queueActiveUid = null;
  queueWaitPhase = null;
  queuePausedFrom = null;
  queueRunPlan = [];
  queueMessage.value = message;
}

function createQueueItem(taskId) {
  const task = getQueueTask(taskId);
  if (!task) throw new Error('未知 Queue 任務 ID');
  if (task.kind === 'rack') return Object.freeze({ uid: 'queue-' + (++queueItemSerial), taskId,
    kind: 'rack', rackId: task.rackId, start: 'none', end: 'none',
    description: 'RACK_001：正式 J29 → P5 → C8 → H；執行器與安全許可未完成，禁止執行' });
  const { start, end } = task.cargoOperations;
  const describe = (operation, station, prefix) => operation === 'none' ? ''
    : prefix + (operation === 'pickup' ? '取' : '卸') + (cargoKindForOperation(operation, station) === 'material' ? '備料' : '成品');
  return Object.freeze({ uid: 'queue-' + (++queueItemSerial), taskId, start, end,
    description: [describe(start, task.stops[0], '起點'), describe(end, task.stops[task.stops.length - 1], '終點')].filter(Boolean).join('，') || '無貨物操作' });
}

function resetQueueAfterEdit() {
  cancelQueueDrag();
  queueIndex.value = 0;
  queueCompletedCount.value = 0;
  queueState.value = 'idle';
  queueMessage.value = '';
  queueRunPlan = [];
  queueActiveUid = null;
  queueWaitPhase = null;
  queueAwaitingTask = false;
  queuePausedFrom = null;
}

const historyTimeFormatter = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Taipei', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
});

function formatHistoryTime(value) {
  if (typeof value !== 'string' || !value.trim()) return '—';
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return '—';
  const parts = Object.fromEntries(historyTimeFormatter.formatToParts(date).map(part => [part.type, part.value]));
  return `${parts.year}/${parts.month}/${parts.day} ${parts.hour}:${parts.minute}:${parts.second}`;
}

function historyDetail(record) {
  return JSON.stringify(record, (key, value) => ['startedAt', 'endedAt', 'checkpointAt'].includes(key)
    ? formatHistoryTime(value) : value, 2);
}

const dashboardStatusItems = [...historyFilterItems, { title: '執行中', value: 'running' }];

function taipeiDateKey(value) {
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return null;
  const parts = Object.fromEntries(historyTimeFormatter.formatToParts(date).map(part => [part.type, part.value]));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

function parseDashboardDay(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const [year, month, day] = value.split('-').map(Number);
  const stamp = Date.UTC(year, month - 1, day);
  const date = new Date(stamp);
  if (year < 1000 || date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) return null;
  return stamp / 86400000;
}

function dashboardDayKey(ordinal) {
  const date = new Date(ordinal * 86400000);
  return `${String(date.getUTCFullYear()).padStart(4, '0')}-${String(date.getUTCMonth() + 1).padStart(2, '0')}-${String(date.getUTCDate()).padStart(2, '0')}`;
}

function dashboardDateRange(period, start, end, now) {
  const today = taipeiDateKey(now);
  const todayOrdinal = parseDashboardDay(today);
  let first; let last;
  if (period === 'custom') {
    first = parseDashboardDay(start); last = parseDashboardDay(end);
  } else if (['today', '7', '30'].includes(period) && todayOrdinal !== null) {
    last = todayOrdinal;
    first = last - (period === 'today' ? 0 : Number(period) - 1);
  }
  if (first == null || last == null) return { error: '請輸入有效的起迄日期。' };
  if (first > last) return { error: '開始日期不可晚於結束日期。' };
  return { error: '', first, last, dayCount: last - first + 1, startKey: dashboardDayKey(first), endKey: dashboardDayKey(last) };
}

const dashboardRange = computed(() => dashboardDateRange(dashboardPeriod.value, dashboardCustomStart.value, dashboardCustomEnd.value, dashboardNow.value));

function snapshotDashboardRecords(records, queue = false) {
  return records.map(record => {
    // Subscribe only to lifecycle/checkpoint changes, not per-frame distance/activeSec.
    const status = record.status;
    const checkpointAt = record.checkpointAt;
    if (queue) { void record.completedCount; void record.taskRecordIds.length; }
    const raw = toRaw(record);
    return { ...raw, status, checkpointAt };
  });
}

const dashboardRecords = computed(() => dashboardOpen.value ? {
  tasks: snapshotDashboardRecords(taskHistory.value), queues: snapshotDashboardRecords(queueHistory.value, true),
} : { tasks: [], queues: [] });

function dashboardNumber(value) {
  return Number.isFinite(value) && value >= 0 ? value : 0;
}

function summarizeDashboardTasks(records) {
  const completed = records.filter(record => record.status === 'completed');
  const settled = records.filter(record => historyStatuses.includes(record.status));
  return { count: records.length, completed: completed.length,
    settled: settled.length, stopped: records.filter(record => record.status === 'stopped').length,
    failed: records.filter(record => ['error', 'interrupted'].includes(record.status)).length,
    running: records.filter(record => record.status === 'running').length,
    rate: settled.length ? completed.length / settled.length * 100 : 0,
    distance: records.reduce((sum, record) => sum + dashboardNumber(record.distanceM), 0),
    activeAverage: completed.length ? completed.reduce((sum, record) => sum + dashboardNumber(record.activeSec), 0) / completed.length : 0,
    durationAverage: completed.length ? completed.reduce((sum, record) => sum + dashboardNumber(record.durationSec), 0) / completed.length : 0 };
}

function computeDashboard(taskRecords, queueRecords, range) {
  const inRange = record => {
    if (range.error || typeof record.startedAt !== 'string' || !record.startedAt.trim()) return false;
    const key = taipeiDateKey(record.startedAt);
    return key !== null && key >= range.startKey && key <= range.endKey;
  };
  const selected = taskRecords.filter(inRange);
  const totals = summarizeDashboardTasks(selected);
  const width = Math.max(1, Math.ceil((range.dayCount || 1) / 31));
  const trend = [];
  if (!range.error) for (let day = range.first; day <= range.last; day += width) {
    trend.push({ start: dashboardDayKey(day), end: dashboardDayKey(Math.min(day + width - 1, range.last)), counts: [0, 0, 0] });
  }
  for (const record of selected) {
    const category = record.status === 'completed' ? 0 : record.status === 'stopped' ? 1 : ['error', 'interrupted'].includes(record.status) ? 2 : -1;
    if (category < 0) continue;
    const index = Math.floor((parseDashboardDay(taipeiDateKey(record.startedAt)) - range.first) / width);
    if (trend[index]) trend[index].counts[category] += 1;
  }
  trend.forEach(bucket => { bucket.label = `${bucket.start}～${bucket.end}：completed ${bucket.counts[0]}，stopped ${bucket.counts[1]}，error／interrupted ${bucket.counts[2]}`; });
  const byId = new Map(taskRecords.map(record => [record.recordId, record]));
  const queues = queueRecords.filter(inRange).map(record => {
    const children = record.taskRecordIds.map(id => byId.get(id)).filter(child => child && child.queueRunId === record.queueRunId);
    return { ...record, retainedCount: children.length,
      childDistance: children.reduce((sum, child) => sum + dashboardNumber(child.distanceM), 0) };
  });
  const completedQueues = queues.filter(record => record.status === 'completed');
  return { tasks: selected, settledCount: totals.settled, trend, trendMax: Math.max(1, ...trend.flatMap(bucket => bucket.counts)),
    kpis: [{ label: '任務總數', value: totals.count }, { label: '完成任務數', value: totals.completed },
      { label: '任務完成率（已結算）', value: totals.rate.toFixed(1) + '%' }, { label: '總行走距離 m', value: totals.distance.toFixed(3) },
      { label: '平均有效作業 s（完成）', value: totals.activeAverage.toFixed(1) }, { label: '平均經過時間 s（完成）', value: totals.durationAverage.toFixed(1) },
      { label: '停止任務數', value: totals.stopped }, { label: '中斷／錯誤任務數', value: totals.failed }, { label: '執行中任務數', value: totals.running }],
    types: Object.values(tasks).map(task => ({ taskId: task.id, name: task.name, ...summarizeDashboardTasks(selected.filter(record => record.taskId === task.id)) })),
    queues, queueSummary: { count: queues.length, completed: completedQueues.length,
      stopped: queues.filter(record => record.status === 'stopped').length,
      failed: queues.filter(record => ['error', 'interrupted'].includes(record.status)).length,
      running: queues.filter(record => record.status === 'running').length,
      durationAverage: completedQueues.length ? completedQueues.reduce((sum, record) => sum + dashboardNumber(record.durationSec), 0) / completedQueues.length : 0 } };
}

const dashboardStats = computed(() => computeDashboard(dashboardRecords.value.tasks, dashboardRecords.value.queues, dashboardRange.value));
const dashboardDetails = computed(() => dashboardStats.value.tasks.filter(record => dashboardStatus.value === 'all' || record.status === dashboardStatus.value));

function refreshDashboardClock() { dashboardNow.value = Date.now(); }

function openDashboard() {
  refreshDashboardClock();
  const today = taipeiDateKey(dashboardNow.value);
  if (!dashboardCustomStart.value) dashboardCustomStart.value = today;
  if (!dashboardCustomEnd.value) dashboardCustomEnd.value = today;
  dashboardMessage.value = '';
  dashboardOpen.value = true;
}

function releaseDashboardCsv() {
  if (dashboardCsvUrl) { URL.revokeObjectURL(dashboardCsvUrl); dashboardCsvUrl = null; }
}

watch(dashboardOpen, open => { if (!open) releaseDashboardCsv(); });
watch(() => dashboardOpen.value ? [...taskHistory.value, ...queueHistory.value]
  .map(record => record.status + record.checkpointAt).join('|') : '', () => {
  if (dashboardOpen.value) refreshDashboardClock();
});

function dashboardCsvCell(value) {
  let text = String(value ?? '');
  if (/^[\s\u0000-\u001F\uFEFF]*[=+\-@]/u.test(text)) text = "'" + text;
  return '"' + text.replace(/"/g, '""') + '"';
}

function buildDashboardCsv(records) {
  const rows = [['開始時間（Asia/Taipei）', '任務 ID', '任務名稱', '執行模式', '執行結果', '實際距離 m', '有效時間 s', '經過時間 s', 'queueRunId'],
    ...records.map(record => [formatHistoryTime(record.startedAt), record.taskId, record.taskName, record.mode, record.status,
      dashboardNumber(record.distanceM), dashboardNumber(record.activeSec), dashboardNumber(record.durationSec), record.queueRunId || ''])];
  return '\uFEFF' + rows.map(row => row.map(dashboardCsvCell).join(',')).join('\r\n');
}

function exportDashboardCsv() {
  if (!dashboardOpen.value || dashboardRange.value.error || !dashboardDetails.value.length) return;
  let link;
  try {
    releaseDashboardCsv();
    dashboardCsvUrl = URL.createObjectURL(new Blob([buildDashboardCsv(dashboardDetails.value)], { type: 'text/csv;charset=utf-8' }));
    link = document.createElement('a');
    link.href = dashboardCsvUrl;
    link.download = 'AGV_History_' + formatHistoryTime(new Date().toISOString()).replaceAll('/', '').replaceAll(':', '').replace(' ', '_') + '.csv';
    document.body.appendChild(link); link.click();
    dashboardMessage.value = `已匯出目前篩選的 ${dashboardDetails.value.length} 筆任務。`;
  } catch (error) {
    releaseDashboardCsv();
    dashboardMessage.value = 'CSV 匯出失敗：' + (error?.message || '瀏覽器下載不可用');
  } finally { link?.remove(); }
}

function historyId(prefix) {
  return `${prefix}-${Date.now().toString(36)}-${++historySerial}-${Math.random().toString(36).slice(2, 10)}`;
}

function saveHistory() {
  try {
    window.localStorage.setItem(taskHistoryKey, JSON.stringify({ version: 1, records: taskHistory.value }));
    window.localStorage.setItem(queueHistoryKey, JSON.stringify({ version: 1, records: queueHistory.value }));
    historySnapshotAt = Date.now();
  } catch (error) {
    // Back off even on quota/privacy errors; never retry on every RAF.
    historySnapshotAt = Date.now();
    historyMessage.value = '歷史紀錄儲存失敗，不影響 AGV：' + (error?.message || '儲存不可用');
  }
}

function loadHistory() {
  const load = (key, queue, limit) => {
    try {
      const raw = window.localStorage.getItem(key);
      if (raw === null) return [];
      const data = JSON.parse(raw);
      const numeric = value => Number.isFinite(value) && value >= 0;
      const validTask = id => typeof id === 'string' && Object.hasOwn(tasks, id);
      const validTime = value => typeof value === 'string' && Number.isFinite(Date.parse(value));
      if (data?.version !== 1 || !Array.isArray(data.records)) throw new Error('版本或格式無效');
      const seen = new Set();
      for (const record of data.records) {
        const id = queue ? record?.queueRunId : record?.recordId;
        if (!record || typeof id !== 'string' || !id || seen.has(id)
            || ![...historyStatuses, 'running'].includes(record.status) || !validTime(record.startedAt)
            || !validTime(record.checkpointAt) || !numeric(record.durationSec) || typeof record.reason !== 'string'
            || (record.status === 'running' ? record.endedAt !== null : !validTime(record.endedAt))) throw new Error('紀錄欄位無效');
        seen.add(id);
        if (queue) {
          if (!Array.isArray(record.taskIds) || !record.taskIds.every(validTask)
              || !Array.isArray(record.taskRecordIds) || !record.taskRecordIds.every(value => typeof value === 'string')
              || !Number.isInteger(record.totalCount) || record.totalCount !== record.taskIds.length
              || !Number.isInteger(record.completedCount) || record.completedCount < 0 || record.completedCount > record.totalCount) throw new Error('佇列紀錄無效');
        } else if (!validTask(record.taskId) || typeof record.taskName !== 'string'
            || !['single', 'queue'].includes(record.mode) || !numeric(record.activeSec)
            || !numeric(record.distanceM) || !numeric(record.plannedDistanceM)
            || !Array.isArray(record.route) || !record.route.every(id => Object.hasOwn(stations, id))
            || !(record.queueRunId === null || typeof record.queueRunId === 'string')
            || !(record.queueItemUid === null || typeof record.queueItemUid === 'string')) throw new Error('任務紀錄無效');
      }
      return data.records.slice(0, limit).map(record => record.status === 'running'
        ? { ...record, status: 'interrupted', endedAt: record.checkpointAt,
          durationSec: Math.max(0, (Date.parse(record.checkpointAt) - Date.parse(record.startedAt)) / 1000),
          reason: '上次頁面未正常結束；依最後快照標記中斷，未恢復執行。' } : record);
    } catch (error) {
      historyMessage.value += `歷史載入失敗（${queue ? '佇列' : '任務'}），略過損壞資料：${error?.message || '儲存不可用'}。`;
      return [];
    }
  };
  taskHistory.value = load(taskHistoryKey, false, 200);
  queueHistory.value = load(queueHistoryKey, true, 50);
  activeTaskHistoryId = null;
  activeQueueHistoryId = null;
  // Recovery writes only history keys and never starts a task.
  saveHistory();
}

function beginQueueHistory() {
  if (activeQueueHistoryId) return;
  const now = new Date().toISOString();
  const record = { queueRunId: historyId('queue-run'), taskIds: queueItems.value.map(item => item.taskId),
    startedAt: now, endedAt: null, checkpointAt: now, durationSec: 0, completedCount: 0,
    totalCount: queueItems.value.length, status: 'running', reason: '', taskRecordIds: [] };
  activeQueueHistoryId = record.queueRunId;
  queueHistory.value = [record, ...queueHistory.value].slice(0, 50);
  saveHistory();
}

function beginTaskHistory(task) {
  if (activeTaskHistoryId) return;
  const now = new Date().toISOString();
  const queue = queueCommand && activeQueueHistoryId;
  const record = { recordId: historyId('task-run'), taskId: task.id, taskName: task.name,
    route: [...task.stops], mode: queue ? 'queue' : 'single', queueRunId: queue || null,
    queueItemUid: queue ? queueActiveUid : null, startedAt: now, endedAt: null, checkpointAt: now,
    durationSec: 0, activeSec: 0, distanceM: 0, plannedDistanceM: task.distance, status: 'running', reason: '' };
  activeTaskHistoryId = record.recordId;
  taskHistory.value = [record, ...taskHistory.value].slice(0, 200);
  const parent = queueHistory.value.find(item => item.queueRunId === queue);
  if (parent) parent.taskRecordIds.push(record.recordId);
  saveHistory();
}

function finishTaskHistory(status, reason = '') {
  const record = taskHistory.value.find(item => item.recordId === activeTaskHistoryId);
  activeTaskHistoryId = null;
  if (!record || record.status !== 'running') return;
  record.endedAt = record.checkpointAt = new Date().toISOString();
  record.durationSec = Math.max(0, (Date.parse(record.endedAt) - Date.parse(record.startedAt)) / 1000);
  record.status = status; record.reason = reason;
  saveHistory();
}

function finishQueueHistory(status, reason = '') {
  const record = queueHistory.value.find(item => item.queueRunId === activeQueueHistoryId);
  activeQueueHistoryId = null;
  if (!record || record.status !== 'running') return;
  record.endedAt = record.checkpointAt = new Date().toISOString();
  record.durationSec = Math.max(0, (Date.parse(record.endedAt) - Date.parse(record.startedAt)) / 1000);
  record.completedCount = queueCompletedCount.value;
  record.status = status; record.reason = reason;
  saveHistory();
}

function beginHistoryFrame() {
  historyFrame = activeTaskHistoryId && agvRoot ? { id: activeTaskHistoryId,
    position: agvRoot.getWorldPosition(new THREE.Vector3()), quaternion: agvRoot.getWorldQuaternion(new THREE.Quaternion()),
    lift: liftHeightMm.value, state: simulationState.value } : null;
}

function updateHistoryFrame(deltaTime) {
  const record = taskHistory.value.find(item => item.recordId === activeTaskHistoryId);
  if (record && historyFrame?.id === record.recordId && record.status === 'running' && agvRoot) {
    const position = agvRoot.getWorldPosition(new THREE.Vector3());
    const distance = Math.hypot(position.x - historyFrame.position.x, position.z - historyFrame.position.z);
    const executing = ['running', 'lifting', 'lowering'].includes(historyFrame.state);
    if (executing) {
      record.distanceM += distance;
      const turning = agvRoot.getWorldQuaternion(new THREE.Quaternion()).angleTo(historyFrame.quaternion) > 1e-8;
      if (distance > 1e-9 || turning || Math.abs(liftHeightMm.value - historyFrame.lift) > 1e-8) {
        record.activeSec += THREE.MathUtils.clamp(deltaTime, 0, 0.1);
      }
    }
  }
  historyFrame = null;
  if (record?.mode === 'single' && simulationState.value === 'completed') finishTaskHistory('completed');
  if ((activeTaskHistoryId || activeQueueHistoryId) && Date.now() - historySnapshotAt >= 5000) checkpointHistory();
}

function checkpointHistory() {
  const now = new Date().toISOString();
  [taskHistory.value.find(item => item.recordId === activeTaskHistoryId),
    queueHistory.value.find(item => item.queueRunId === activeQueueHistoryId)].filter(Boolean).forEach(record => {
    record.checkpointAt = now;
    record.durationSec = Math.max(0, (Date.parse(now) - Date.parse(record.startedAt)) / 1000);
    if (record.taskIds) record.completedCount = queueCompletedCount.value;
  });
  saveHistory();
}

function interruptHistory() {
  finishTaskHistory('interrupted', '離開或重新整理頁面，任務未完成。');
  finishQueueHistory('interrupted', '離開或重新整理頁面，佇列未完成。');
}

function historyPageHide(event) {
  stopTurnVoice();
  if (event.persisted) checkpointHistory(); // BFCache may resume this very same component.
  else interruptHistory();
}

function clearHistory() {
  if (disposed || !historyCanClear.value || !window.confirm('確認清除所有任務及佇列歷史？不會清除佇列與聲音設定。')) return;
  taskHistory.value = []; queueHistory.value = []; historySelection.value = null;
  historyMessage.value = '歷史紀錄已清除。';
  saveHistory();
}

function saveQueue() {
  if (disposed || !canEditQueue.value) return;
  try {
    window.localStorage.setItem(queueStorageKey, JSON.stringify({ version: 1, taskIds: queueItems.value.map(item => item.taskId) }));
    queueStorageMessage.value = '佇列已儲存（只保存任務順序）。';
  } catch (error) {
    queueStorageMessage.value = '佇列儲存失敗：' + (error?.message || '瀏覽器儲存不可用');
  }
}

function loadPreferences() {
  try {
    const raw = window.localStorage.getItem(queueStorageKey);
    if (raw !== null) {
      const data = JSON.parse(raw);
      if (data?.version !== 1 || !Array.isArray(data.taskIds)
          || !data.taskIds.every(id => typeof id === 'string' && !!getQueueTask(id))) throw new Error('格式、版本或任務 ID 無效');
      queueItems.value = data.taskIds.map(createQueueItem);
      queueStorageMessage.value = '已載入佇列，尚未執行；開始前將重新驗證。';
    }
  } catch (error) {
    queueItems.value = ['task1', 'task4', 'task6', 'task8'].map(createQueueItem);
    queueStorageMessage.value = '無法載入佇列，已使用預設：' + (error?.message || '瀏覽器儲存不可用');
  }
  resetQueueAfterEdit();
  try {
    const raw = window.localStorage.getItem(audioStorageKey);
    if (raw !== null) {
      const data = JSON.parse(raw);
      if (data?.version !== 1 || typeof data.enabled !== 'boolean' || !Number.isFinite(data.volume)
          || data.volume < 0 || data.volume > 100) throw new Error('音訊偏好格式無效');
      audioEnabled.value = data.enabled;
      audioVolume.value = data.volume;
    }
  } catch (error) {
    audioStorageMessage.value = '音訊偏好載入失敗，使用預設：' + (error?.message || '瀏覽器儲存不可用');
  }
  audioStatus.value = audioEnabled.value ? '等待瀏覽器音訊授權' : '已關閉';
}

function saveAudioPreferences() {
  try {
    window.localStorage.setItem(audioStorageKey, JSON.stringify({ version: 1, enabled: audioEnabled.value, volume: audioVolume.value }));
    audioStorageMessage.value = '音訊偏好已儲存。';
  } catch (error) {
    audioStorageMessage.value = '音訊偏好儲存失敗：' + (error?.message || '瀏覽器儲存不可用');
  }
}

function silenceAudio() {
  audioElapsed = 1;
  audioGeneration += 1;
  if (audioMaster && audioContext) {
    audioMaster.gain.cancelScheduledValues(audioContext.currentTime);
    audioMaster.gain.setValueAtTime(0, audioContext.currentTime);
  }
  audioVoices.forEach(voice => {
    // Oscillators are scheduled to stop once at creation; disconnect immediately to mute.
    voice.oscillator.onended = null;
    voice.oscillator.disconnect();
    voice.gain.disconnect();
  });
  audioVoices.clear();
}

function unlockAudio() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed || !audioEnabled.value) return;
  let context;
  try {
    if (audioContext?.state === 'closed') {
      silenceAudio();
      audioContext.onstatechange = null;
      audioMaster?.disconnect();
      audioContext = null;
      audioMaster = null;
      audioUnlockPromise = null;
    }
    if (audioContext?.state === 'running') {
      audioStatus.value = '已開啟';
      return;
    }
    if (audioUnlockPromise) return audioUnlockPromise;
    if (!audioContext) {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) throw new Error('瀏覽器不支援 Web Audio');
      audioContext = new AudioContextClass();
      audioMaster = audioContext.createGain();
      audioMaster.gain.value = 0;
      audioMaster.connect(audioContext.destination);
      audioContext.onstatechange = () => {
        if (disposed) return;
        if (audioContext.state !== 'running') silenceAudio();
        audioStatus.value = !audioEnabled.value ? '已關閉' : audioContext.state === 'running' ? '已開啟' : '等待瀏覽器音訊授權';
      };
    }
    context = audioContext;
    // Invoke resume synchronously while the original click still has user activation.
    const resumed = context.resume();
    const pending = Promise.resolve(resumed).then(() => {
      if (disposed || context !== audioContext) return;
      audioStatus.value = !audioEnabled.value ? '已關閉' : context.state === 'running' ? '已開啟' : '等待瀏覽器音訊授權';
    }).catch(error => {
      if (!disposed && context === audioContext) audioStatus.value = !audioEnabled.value ? '已關閉' : '音訊無法啟用：' + (error?.message || '未知錯誤');
    }).finally(() => {
      const previousAudioPending = captureLegacyAudioPendingInputs();
      if (audioUnlockPromise === pending) audioUnlockPromise = null;
      publishLegacyAudioPendingChange(previousAudioPending);
    });
    audioUnlockPromise = pending;
    return pending;
  } catch (error) {
    if (!disposed) audioStatus.value = '音訊無法啟用：' + (error?.message || '未知錯誤');
  }

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function buildTurnVoiceIntervals(points) {
  const clean = [];
  points.forEach(point => {
    const flat = new THREE.Vector3(point.x, 0, point.z);
    if (!clean.length || flat.distanceTo(clean[clean.length - 1]) > 1e-8) clean.push(flat);
  });
  const distances = [0];
  for (let i = 1; i < clean.length; i++) distances.push(distances[i - 1] + clean[i].distanceTo(clean[i - 1]));
  const total = distances[distances.length - 1];
  const intervals = [];
  for (let i = 1; i < clean.length - 1; i++) {
    const incoming = clean[i].clone().sub(clean[i - 1]).normalize();
    const outgoing = clean[i + 1].clone().sub(clean[i]).normalize();
    if (Math.acos(THREE.MathUtils.clamp(incoming.dot(outgoing), -1, 1)) < THREE.MathUtils.degToRad(10) - 1e-9) continue;
    const start = Math.max(0, distances[i] - 1);
    const end = Math.min(total, distances[i] + 1);
    const previous = intervals[intervals.length - 1];
    if (previous && start <= previous.end + 1e-9) previous.end = Math.max(previous.end, end);
    else intervals.push({ start, end });
  }
  return intervals;
}

function inTurnVoiceZone() {
  return simulationState.value === 'running' && warningLightsOn.value
    && turnVoiceIntervals.some(interval => routeDistance.value >= interval.start - 1e-9 && routeDistance.value < interval.end - 1e-9);
}

function stopTurnVoice() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  turnVoiceGeneration += 1;
  turnVoicePending = null;
  turnVoiceWanted = false;
  turnVoicePlaying = false;
  turnVoicePriority = false;
  turnVoiceAttempted = false;
  if (turnVoiceAudio) {
    turnVoiceAudio.pause();
    try { turnVoiceAudio.currentTime = 0; } catch (_) { /* Metadata may not be available yet. */ }
  }

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function turnVoiceLoaded() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed || !turnVoiceAudio) return;
  turnVoiceReady = true;
  if (!turnVoiceFailed && !turnVoiceBlocked && !turnVoicePlaying && !turnVoicePending && !turnVoiceWanted) {
    turnVoiceStatus.value = turnVoiceEnabled.value ? '等待行走' : '已關閉';
  }

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function turnVoiceLoadError() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed) return;
  stopTurnVoice();
  turnVoiceFailed = true;
  turnVoiceReady = false;
  turnVoiceStatus.value = turnVoiceAudio?.error?.code === 4 ? '轉彎語音檔尚未提供或格式不支援' : '語音檔載入失敗';

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function initializeTurnVoice() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed || turnVoiceAudio) return;
  try {
    const base = process.env.BASE_URL || '/';
    turnVoiceAudio = new window.Audio(base.replace(/\/?$/, '/') + 'audio/turn-warning.mp3');
    turnVoiceAudio.preload = 'auto';
    turnVoiceAudio.volume = turnVoiceVolume.value / 100;
    turnVoiceAudio.addEventListener('canplay', turnVoiceLoaded);
    turnVoiceAudio.addEventListener('error', turnVoiceLoadError);
    turnVoiceAudio.addEventListener('ended', repeatTurnVoice);
    turnVoiceAudio.load();
  } catch (error) {
    turnVoiceFailed = true;
    turnVoiceStatus.value = '語音檔載入失敗：' + (error?.message || '音訊不可用');
  }

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function playTurnVoice(prime = false) {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed || !turnVoiceEnabled.value || !turnVoiceAudio || turnVoiceFailed || turnVoicePending) return;
  const audio = turnVoiceAudio;
  const token = ++turnVoiceGeneration;
  turnVoicePending = token;
  turnVoiceAttempted = true;
  // A silent play is invoked directly in the user's gesture to unlock this media element,
  // independently of the existing Web Audio AudioContext.
  audio.volume = prime ? 0 : turnVoiceVolume.value / 100;
  try {
    const result = audio.play();
    Promise.resolve(result).then(() => {
      const previousAudioPending = captureLegacyAudioPendingInputs();
      try {
      if (disposed || audio !== turnVoiceAudio || token !== turnVoiceGeneration) return;
      turnVoicePending = null;
      turnVoiceUnlocked = true;
      turnVoiceBlocked = false;
      if (turnVoiceEnabled.value && inTurnVoiceZone()) {
        audio.volume = turnVoiceVolume.value / 100;
        turnVoicePlaying = true;
        turnVoicePriority = turnVoiceVolume.value > 0;
        turnVoiceStatus.value = '正在播放';
        if (turnVoicePriority) silenceAudio();
      } else {
        stopTurnVoice();
        turnVoiceStatus.value = turnVoiceEnabled.value ? '等待行走' : '已關閉';
      }

      } finally { publishLegacyAudioPendingChange(previousAudioPending); }
    }).catch(error => {
      const previousAudioPending = captureLegacyAudioPendingInputs();
      try {
      if (disposed || audio !== turnVoiceAudio || token !== turnVoiceGeneration) return;
      stopTurnVoice();
      turnVoiceBlocked = true;
      turnVoiceStatus.value = error?.name === 'NotAllowedError' ? '等待瀏覽器音訊啟用' : '語音播放失敗：' + (error?.message || '未知錯誤');

      } finally { publishLegacyAudioPendingChange(previousAudioPending); }
    });
  } catch (error) {
    stopTurnVoice(); turnVoiceBlocked = true;
    turnVoiceStatus.value = '語音播放失敗：' + (error?.message || '未知錯誤');
  }

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function unlockTurnVoice() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  if (disposed || !turnVoiceEnabled.value) return;
  initializeTurnVoice();
  if (!turnVoiceAudio) return;
  if (turnVoiceFailed) {
    turnVoiceFailed = false;
    turnVoiceReady = false;
    turnVoiceAudio?.load();
  }
  turnVoiceBlocked = false;
  if (!turnVoicePlaying && !turnVoicePending) playTurnVoice(!inTurnVoiceZone());

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function repeatTurnVoice() {
  turnVoicePlaying = false;
  turnVoicePriority = false;
  if (!disposed && turnVoiceWanted && turnVoiceEnabled.value && inTurnVoiceZone()) {
    turnVoiceAudio.currentTime = 0;
    playTurnVoice();
  } else stopTurnVoice();
}

function updateTurnVoice() {
  const wanted = !disposed && turnVoiceEnabled.value && inTurnVoiceZone();
  if (!wanted) {
    if (turnVoiceWanted || turnVoicePlaying || turnVoicePriority) stopTurnVoice();
    if (!turnVoiceEnabled.value) turnVoiceStatus.value = '已關閉';
    else if (!turnVoiceFailed && !turnVoiceBlocked) turnVoiceStatus.value = '等待行走';
    return;
  }
  turnVoiceWanted = true;
  if (turnVoiceFailed || turnVoiceBlocked) return;
  if (!turnVoiceUnlocked) { turnVoiceStatus.value = '等待瀏覽器音訊啟用'; return; }
  if (!turnVoiceReady) { turnVoiceStatus.value = '語音載入中'; return; }
  if (turnVoicePlaying) return;
  turnVoiceStatus.value = '接近轉彎';
  if (!turnVoiceAttempted) playTurnVoice();
}

function loadTurnVoicePreferences() {
  try {
    const raw = window.localStorage.getItem(turnVoiceStorageKey);
    if (raw !== null) {
      const data = JSON.parse(raw);
      if (data?.version !== 1 || typeof data.enabled !== 'boolean' || !Number.isFinite(data.volume) || data.volume < 0 || data.volume > 100) throw new Error('格式或版本無效');
      turnVoiceEnabled.value = data.enabled;
      turnVoiceVolume.value = data.volume;
    }
  } catch (error) {
    turnVoiceStorageMessage.value = '語音偏好載入失敗，使用預設：' + (error?.message || '儲存不可用');
  }
  turnVoiceStatus.value = turnVoiceEnabled.value ? '等待行走' : '已關閉';
}

function saveTurnVoicePreferences() {
  try {
    window.localStorage.setItem(turnVoiceStorageKey, JSON.stringify({ version: 1, enabled: turnVoiceEnabled.value, volume: turnVoiceVolume.value }));
    turnVoiceStorageMessage.value = '轉彎語音偏好已儲存。';
  } catch (error) {
    turnVoiceStorageMessage.value = '轉彎語音偏好儲存失敗：' + (error?.message || '儲存不可用');
  }
}

function setTurnVoiceEnabled(value) {
  if (disposed) return;
  turnVoiceEnabled.value = !!value;
  saveTurnVoicePreferences();
  if (turnVoiceEnabled.value) unlockTurnVoice();
  else { stopTurnVoice(); turnVoiceStatus.value = '已關閉'; }
}

function setTurnVoiceVolume(value) {
  if (disposed || !Number.isFinite(value)) return;
  turnVoiceVolume.value = THREE.MathUtils.clamp(value, 0, 100);
  if (turnVoiceAudio && !turnVoicePending) turnVoiceAudio.volume = turnVoiceVolume.value / 100;
  turnVoicePriority = turnVoicePlaying && turnVoiceVolume.value > 0;
  if (turnVoicePriority) silenceAudio();
  saveTurnVoicePreferences();
}

function cleanupTurnVoice() {
  const previousAudioPending = captureLegacyAudioPendingInputs();
  try {
  stopTurnVoice();
  if (!turnVoiceAudio) return;
  turnVoiceAudio.removeEventListener('canplay', turnVoiceLoaded);
  turnVoiceAudio.removeEventListener('error', turnVoiceLoadError);
  turnVoiceAudio.removeEventListener('ended', repeatTurnVoice);
  turnVoiceAudio.removeAttribute('src');
  turnVoiceAudio.load();
  turnVoiceAudio = null;
  turnVoiceIntervals = [];

  } finally { publishLegacyAudioPendingChange(previousAudioPending); }
}

function unlockTaskAudio(event) {
  // Internal queue dispatch has no trusted click and must never attempt an unlock.
  if (event?.isTrusted && audioEnabled.value && audioContext?.state !== 'running') unlockAudio();
  if (event?.isTrusted && turnVoiceEnabled.value) unlockTurnVoice();
}

function setAudioEnabled(value) {
  if (disposed) return;
  audioEnabled.value = !!value;
  saveAudioPreferences();
  if (audioEnabled.value) unlockAudio(); // Called only by a user gesture, never by preference loading or RAF.
  else { silenceAudio(); audioStatus.value = '已關閉'; }
}

function setAudioVolume(value) {
  if (disposed || !Number.isFinite(value)) return;
  audioVolume.value = THREE.MathUtils.clamp(value, 0, 100);
  if (audioMaster && audioContext?.state === 'running') audioMaster.gain.setValueAtTime(audioVolume.value / 100 * 0.12, audioContext.currentTime);
  saveAudioPreferences();
}

function updateTravelAudio(deltaTime) {
  if (turnVoicePriority) { silenceAudio(); return; }
  if (disposed || !audioEnabled.value || !warningLightsOn.value || audioContext?.state !== 'running' || audioVolume.value === 0) {
    silenceAudio(); return;
  }
  audioElapsed += THREE.MathUtils.clamp(deltaTime, 0, 0.1);
  if (audioElapsed < 1) return;
  audioElapsed = 0;
  try {
    const context = audioContext;
    const now = context.currentTime;
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    const voice = { oscillator, gain };
    const generation = audioGeneration;
    oscillator.type = 'sine';
    oscillator.frequency.setValueAtTime(800, now);
    audioMaster.gain.setValueAtTime(audioVolume.value / 100 * 0.12, now);
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(1, now + 0.015);
    gain.gain.setValueAtTime(1, now + 0.11);
    gain.gain.linearRampToValueAtTime(0, now + 0.15);
    oscillator.connect(gain); gain.connect(audioMaster);
    audioVoices.add(voice);
    oscillator.onended = () => {
      if (generation !== audioGeneration) return;
      oscillator.disconnect(); gain.disconnect(); audioVoices.delete(voice);
    };
    oscillator.start(now); oscillator.stop(now + 0.16);
  } catch (error) {
    silenceAudio();
    audioStatus.value = '提示音播放失敗：' + (error?.message || '未知錯誤');
  }
}

function cleanupAudio() {
  silenceAudio();
  if (!audioContext) return;
  const context = audioContext;
  context.onstatechange = null;
  audioMaster?.disconnect();
  audioMaster = null; audioContext = null;
  legacyAudioClose = context.close().then(() => true, () => { legacyCleanupError = 'AUDIO_CLOSE_FAILED'; return false; });
}

function addQueueItem() {
  if (disposed || !canEditQueue.value || !getQueueTask(queueTaskToAdd.value)) return;
  queueItems.value = [...queueItems.value, createQueueItem(queueTaskToAdd.value)];
  resetQueueAfterEdit();
  saveQueue();
}

function cancelQueueDrag() {
  if (queueDragUid.value) queueOrderMessage.value = '拖曳已結束；未成功放下時順序保持不變。';
  queueDragUid.value = null;
  queueDropUid.value = null;
  queueDropAfter.value = false;
  queueDragSnapshot = null;
}

function startQueueDrag(event, uid) {
  cancelQueueDrag();
  if (disposed || !canEditQueue.value || !event.dataTransfer || !queueItems.value.some(item => item.uid === uid)) {
    event.preventDefault(); return;
  }
  queueDragUid.value = uid;
  queueDragSnapshot = [...queueItems.value];
  event.dataTransfer.effectAllowed = 'move';
  event.dataTransfer.setData('text/plain', uid);
  queueOrderMessage.value = '拖曳中；放下後才更新順序。';
}

function validQueueDrag() {
  return !disposed && canEditQueue.value && queueDragUid.value && queueDragSnapshot
    && queueDragSnapshot.length === queueItems.value.length
    && queueItems.value.every((item, index) => item === queueDragSnapshot[index]);
}

function overQueueItem(event, uid) {
  event.preventDefault(); event.stopPropagation();
  if (!validQueueDrag()) {
    if (event.dataTransfer) event.dataTransfer.dropEffect = 'none';
    cancelQueueDrag(); return;
  }
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move';
  const bounds = event.currentTarget.getBoundingClientRect();
  queueDropUid.value = uid === queueDragUid.value ? null : uid;
  queueDropAfter.value = event.clientY >= bounds.top + bounds.height / 2;
}

function dropQueueItem(event, uid) {
  event.preventDefault(); event.stopPropagation();
  if (!validQueueDrag() || uid === queueDragUid.value) { cancelQueueDrag(); return; }
  const moving = queueItems.value.find(item => item.uid === queueDragUid.value);
  const items = queueItems.value.filter(item => item.uid !== queueDragUid.value);
  const target = items.findIndex(item => item.uid === uid);
  if (!moving || target < 0) { cancelQueueDrag(); return; }
  const bounds = event.currentTarget.getBoundingClientRect();
  const after = event.clientY >= bounds.top + bounds.height / 2;
  items.splice(target + (after ? 1 : 0), 0, moving);
  if (items.every((item, index) => item.uid === queueItems.value[index].uid)) { cancelQueueDrag(); return; }
  queueItems.value = items;
  resetQueueAfterEdit();
  saveQueue();
  queueOrderMessage.value = '佇列順序已更新；開始前仍須通過路線與貨物驗證。';
}

function keyQueueOrder(event, uid) {
  if (!event.altKey || !['ArrowUp', 'ArrowDown'].includes(event.key)) return;
  event.preventDefault(); event.stopPropagation();
  if (disposed || !canEditQueue.value) return;
  moveQueueItem(uid, event.key === 'ArrowUp' ? -1 : 1);
  const index = queueItems.value.findIndex(item => item.uid === uid);
  queueOrderMessage.value = `目前項目位於第 ${index + 1} 項。`;
}

function moveQueueItem(uid, direction) {
  if (disposed || !canEditQueue.value || ![-1, 1].includes(direction)) return;
  const index = queueItems.value.findIndex(item => item.uid === uid);
  const target = index + direction;
  if (index < 0 || target < 0 || target >= queueItems.value.length) return;
  const items = [...queueItems.value];
  [items[index], items[target]] = [items[target], items[index]];
  queueItems.value = items;
  resetQueueAfterEdit();
  saveQueue();
}

function removeQueueItem(uid) {
  if (disposed || !canEditQueue.value || !queueItems.value.some(item => item.uid === uid)) return;
  queueItems.value = queueItems.value.filter(item => item.uid !== uid);
  resetQueueAfterEdit();
  saveQueue();
}

function restoreDefaultQueue() {
  if (disposed || !canEditQueue.value) return;
  queueItems.value = ['task1', 'task4', 'task6', 'task8'].map(createQueueItem);
  resetQueueAfterEdit();
  saveQueue();
}

function validateQueueRoute(items, position) {
  const refusal = rackQueueRefusal(items);
  if (refusal) return { valid: false, message: refusal };
  if (!items.length) return { valid: false, message: '佇列不為空才能開始，請先加入任務。' };
  for (let i = 0; i < items.length; i++) {
    const task = tasks[items[i].taskId];
    if (!task) return { valid: false, message: `第 ${i + 1} 項不是有效任務。` };
    if (i > 0) {
      const previous = tasks[items[i - 1].taskId];
      const end = previous.stops[previous.stops.length - 1];
      if (end !== task.stops[0]) return { valid: false, message: `${previous.name} 終點 ${end}，無法銜接${task.name} 起點 ${task.stops[0]}。` };
    }
  }
  const start = stations[tasks[items[0].taskId].stops[0]];
  if (!position) return { valid: false, message: '等待 AGV 世界座標就緒。' };
  if (Math.hypot(position.x - start.x, position.z - start.z) > stationTolerance) {
    return { valid: false, message: `第一項${tasks[items[0].taskId].name}起點 ${tasks[items[0].taskId].stops[0]} 與 AGV 實際位置不符（容許誤差 0.01 m），不會瞬移。` };
  }
  return { valid: true, message: `路線驗證通過：${items.length} 項任務連續。` };
}

function captureCargoState() {
  return { material: materialCargoState.value, product: productCargoState.value,
    ready: productReady.value, carried: carriedCargo.value, height: liftHeightMm.value };
}

function cargoStateMatches(expected) {
  if (!expected || carriedCargo.value !== expected.carried || pendingCargo.value
      || materialCargoState.value !== expected.material || productCargoState.value !== expected.product
      || Math.abs(liftHeightMm.value - expected.height) > 1e-6) return false;
  if (expected.carried && cargoMeshes[expected.carried]?.parent !== liftNode) return false;
  return ['material', 'product'].every(kind => expected[kind] !== 'delivered' || cargoMeshes[kind]?.parent === scene);
}

function forecastQueueCargo(items) {
  const refusal = rackQueueRefusal(items);
  if (refusal) return { error: refusal };
  const projected = captureCargoState();
  const plan = [];
  if (pendingCargo.value || (projected.carried && (projected[projected.carried] !== 'carried'
      || cargoMeshes[projected.carried]?.parent !== liftNode))
      || ['material', 'product'].some(kind => projected[kind] === 'carried' && projected.carried !== kind)) {
    return { error: '目前載貨與貨物狀態不一致，請先完成中斷取卸貨或人工處理。' };
  }
  // Dry-run only: validate existing operation semantics without modifying real cargo or Lift.
  for (const item of items) {
    const task = tasks[item.taskId];
    const entry = { ...item, before: { ...projected } };
    // No-op tasks support empty travel; never infer a cargo workflow from route continuity.
    if (projected.carried && item.start === 'none' && item.end === 'none') {
      return { error: `目前不支援此任務組合的自動貨物流程：${task.name}未設定貨物作業，但前序作業後仍載有${projected.carried === 'material' ? '備料' : '成品'}；請先設定對應的取卸貨作業。` };
    }
    for (const phase of ['start', 'end']) {
      if (phase === 'end') entry.beforeEnd = { ...projected };
      const operation = item[phase];
      if (operation === 'none') continue;
      const station = task.stops[phase === 'start' ? 0 : task.stops.length - 1];
      const kind = cargoKindForOperation(operation, station);
      const context = `${task.name}${phase === 'start' ? '起點' : '終點'} ${station}`;
      if (!kind) return { error: `${context}不支援設定的取卸貨作業。` };
      if (operation === 'pickup') {
        if (phase === 'start' && projected.carried === kind && projected[kind] === 'carried'
            && Math.abs(projected.height - 60) < 1e-6) continue;
        if (projected.carried) return { error: `${context}取貨需要空車，但預計仍載有${projected.carried === 'material' ? '備料' : '成品'}。` };
        if (projected[kind] !== 'waiting') return { error: `${context}取貨需要貨物為 waiting，目前／前序作業後為 ${projected[kind]}，不能重複取貨。` };
        // An unready product is a human-confirmation checkpoint, not an automatic production step.
        if (kind === 'product' && !projected.ready) projected.ready = true;
        projected.carried = kind; projected[kind] = 'carried'; projected.height = 60;
      } else {
        if (projected.carried !== kind || projected[kind] !== 'carried') {
          return { error: `${context}卸貨需要載有${kind === 'material' ? '備料' : '成品'}且狀態為 carried，前序任務無法滿足。` };
        }
        projected.carried = null; projected[kind] = 'delivered'; projected.height = 0;
      }
    }
    entry.expected = { ...projected };
    plan.push(Object.freeze(entry));
  }
  return { plan: Object.freeze(plan) };
}

function changeExecutionMode(mode) {
  if (blockRackControlCommand()) return;
  if (disposed || simulationBusy.value || cargoBusy.value || queueOwnsTask.value || !['single', 'queue'].includes(mode)) return;
  executionMode.value = mode;
  if (mode === 'single' && selectedTask.value) {
    startCargoOperation.value = selectedTask.value.cargoOperations.start;
    endCargoOperation.value = selectedTask.value.cargoOperations.end;
  }
}

function atQueueStation(id) {
  const point = stations[id];
  const position = agvRoot?.getWorldPosition(new THREE.Vector3());
  return !!point && !!position && Math.hypot(position.x - point.x, position.z - point.z) <= stationTolerance;
}

function withQueueExecutor(action) {
  if (blockRackControlCommand()) return;
  const previous = queueCommand;
  queueCommand = true;
  try { action(); } finally { queueCommand = previous; }
}

function failQueue(message) {
  stopTurnVoice();
  finishTaskHistory('error', message);
  finishQueueHistory('error', message);
  queueState.value = 'error';
  queueMessage.value = message + (autoRecoveryRequired.value ? ' 請先停止佇列，再恢復中斷作業或人工處理。' : '');
  queueAwaitingTask = false;
  // Freeze the existing executor if a queue invariant fails while it is still active.
  if (canPauseSimulation.value) withQueueExecutor(pauseSimulation);
}

function startQueue(event) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('startQueue');
  try {
  if (disposed || queueOwnsTask.value) return;
  const refusal = rackQueueRefusal(queueItems.value);
  if (refusal) { rejectRackQueue(refusal); return; }
  if (blockRackControlCommand()) return;
  let reason = '';
  const position = agvRoot?.getWorldPosition(new THREE.Vector3());
  const route = validateQueueRoute(queueItems.value, position);
  if (executionMode.value !== 'queue') reason = '請先切換為任務佇列。';
  else if (operationMode.value !== 'auto') reason = '請先開啟自動貨物模式。';
  else if (!controlReady.value || !liftReady.value || !cargoInitialized.value) reason = 'AGV、Lift 或搬運箱模型／fallback 尚未準備好。';
  else if (simulationBusy.value || cargoBusy.value || pendingCargo.value || simulationState.value === 'error') reason = '目前有任務、未完成取卸貨或錯誤，請先完成或安全停止。';
  else if (!liftAxisIsWorldUp()) reason = '無法確認 Lift 的垂直行程，不能開始佇列。';
  else if (!route.valid) reason = route.message;
  const forecast = reason ? null : forecastQueueCargo(queueItems.value);
  if (!reason && forecast.error) reason = forecast.error;
  if (reason) { queueMessage.value = reason; return; }
  if (!approveCargoTask(queueItems.value[0].taskId, { operations: forecast.plan[0] })) { queueMessage.value = cargoSafetyMessage.value; return; }
  cargoSafetyQueueBoundary = false;
  beginQueueHistory();
  queueRunPlan = forecast.plan;
  queueIndex.value = 0;
  queueCompletedCount.value = 0;
  queuePausedFrom = null;
  queueWaitPhase = null;
  queueActiveUid = null;
  queueAwaitingTask = false;
  queueState.value = 'running';
  queueMessage.value = '開始佇列：' + queueItems.value.map(item => tasks[item.taskId].name).join(' → ') + '。';
  launchQueueItem();
  if (['running', 'waiting_product'].includes(queueState.value)) unlockTaskAudio(event);

  } finally { legacySyncOperations.value.pop(); }
}

function currentQueuePlan() {
  const entry = queueRunPlan[queueIndex.value];
  return entry && entry.uid === queueItems.value[queueIndex.value]?.uid ? entry : null;
}

function launchQueueItem() {
  if (disposed || queueState.value !== 'running' || queueAwaitingTask) return;
  const refusal = rackQueueRefusal(queueItems.value);
  if (refusal) { rejectRackQueue(refusal); return; }
  if (blockRackControlCommand()) return;
  const item = currentQueuePlan();
  if (!item) { failQueue('佇列項目已改變或索引失效，未啟動任務。'); return; }
  const task = tasks[item.taskId];
  if (operationMode.value !== 'auto' || simulationBusy.value || cargoBusy.value
      || !cargoInitialized.value || !liftReady.value || !atQueueStation(task.stops[0]) || !cargoStateMatches(item.before)) {
    failQueue(`${task.name}未啟動：模式、模型、貨物狀態或實際起點不符，AGV 保持原位。`); return;
  }
  if (!approveCargoTask(task.id, { operations: item })) { suspendCargoForSafety(true); return; }
  cargoSafetyQueueBoundary = false;
  if (item.start === 'pickup' && cargoKindForOperation(item.start, task.stops[0]) === 'product'
      && !productReady.value && !carriedCargo.value) {
    queueWaitPhase = 'start';
    queueState.value = 'waiting_product';
    queueMessage.value = '等待成品準備完成';
    return;
  }
  selectedTaskId.value = task.id;
  startCargoOperation.value = item.start;
  endCargoOperation.value = item.end;
  queueActiveUid = item.uid;
  queueAwaitingTask = true;
  withQueueExecutor(startSimulation);
  if (queueState.value === 'running' && (activeTaskId.value !== task.id
      || !['running', 'preparing', 'lifting', 'lowering', 'completed'].includes(simulationState.value))) {
    failQueue(taskWarning.value || `${task.name}啟動失敗。`);
  }
}

function queueCompletionIsValid(index) {
  const item = queueRunPlan[index];
  const task = item && tasks[item.taskId];
  return !!task && item.uid === queueItems.value[index]?.uid
    && atQueueStation(task.stops[task.stops.length - 1]) && cargoStateMatches(item.expected);
}

function updateQueue() {
  if (disposed || !['running', 'waiting_product'].includes(queueState.value)) return;
  if (simulationState.value === 'error') { failQueue(operationMessage.value || taskWarning.value || '單一任務發生錯誤。'); return; }
  const item = currentQueuePlan();
  if (!item) { failQueue('佇列項目或索引失效，已停止後續任務。'); return; }
  if (queueState.value === 'waiting_product') {
    const task = tasks[item.taskId];
    const at = queueWaitPhase === 'start' ? task.stops[0] : task.stops[task.stops.length - 1];
    const expected = queueWaitPhase === 'start' ? item.before : item.beforeEnd;
    if (!atQueueStation(at) || cargoBusy.value || !cargoStateMatches(expected) || carriedCargo.value
        || productCargoState.value !== 'waiting') {
      failQueue('等待成品時站點、貨物或 Lift 狀態不符，後續任務已停止。'); return;
    }
    if (!productReady.value) return;
    if (!approveCargoTask(item.taskId, { remaining: queueWaitPhase === 'end', operations: item })) {
      suspendCargoForSafety(queueWaitPhase === 'start'); return;
    }
    const phase = queueWaitPhase;
    queueWaitPhase = null;
    queueState.value = 'running';
    queueMessage.value = '成品已由使用者確認，繼續' + task.name + '。';
    if (phase === 'start') launchQueueItem();
    else beginAutomaticCheckpoint('end');
    return;
  }
  if (!queueAwaitingTask || simulationState.value !== 'completed' || cargoBusy.value || pendingCargo.value) return;
  if (queueActiveUid !== item.uid || activeTaskId.value !== item.taskId || !queueCompletionIsValid(queueIndex.value)) {
    failQueue(`${tasks[item.taskId].name}尚未符合站點、貨物或頂升完成條件，未推進佇列。`); return;
  }
  queueAwaitingTask = false;
  queueActiveUid = null;
  queueCompletedCount.value = queueIndex.value + 1;
  const queueRecord = queueHistory.value.find(record => record.queueRunId === activeQueueHistoryId);
  if (queueRecord) queueRecord.completedCount = queueCompletedCount.value;
  finishTaskHistory('completed');
  if (queueIndex.value === queueItems.value.length - 1) {
    queueState.value = 'completed';
    finishQueueHistory('completed');
    queueMessage.value = atQueueStation('H') && !carriedCargo.value ? '充電站待命'
      : `佇列完成：${tasks[item.taskId].stops[tasks[item.taskId].stops.length - 1]}${carriedCargo.value ? '（仍載有貨物）' : ''}。`;
    return;
  }
  queueIndex.value += 1;
  queueMessage.value = `開始${tasks[queueItems.value[queueIndex.value].taskId].name}。`;
  launchQueueItem();
}

function pauseQueue() {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('pauseQueue');
  try {
  if (disposed) return;
  if (rackControlProtected.value) {
    interruptRackControlConflict('暫停時偵測 Rack 控制衝突；不提供未驗證的恢復');
    return;
  }
  if (disposed || !['running', 'waiting_product'].includes(queueState.value)) return;
  stopTurnVoice();
  queuePausedFrom = queueState.value;
  if (canPauseSimulation.value) withQueueExecutor(pauseSimulation);
  queueState.value = 'paused';
  queueMessage.value = '佇列已暫停，保留目前位置與作業階段。';

  } finally { legacySyncOperations.value.pop(); }
}

function resumeQueue(event) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('resumeQueue');
  try {
  if (blockRackControlCommand()) return;
  if (disposed) return;
  if (queueState.value === 'stopped' && autoRecoveryRequired.value) {
    let resumed = false; withQueueExecutor(() => { resumed = resumeSimulation(event) === true; });
    if (!resumed) { queueMessage.value = cargoSafetyMessage.value || '中斷作業尚未通過檢查。'; return; }
    queueMessage.value = '只恢復中斷的取卸貨；不會繼續佇列。';
    if (simulationState.value !== 'error') unlockTaskAudio(event);
    return;
  }
  if (queueState.value !== 'paused') return;
  if (cargoSafetyQueueBoundary) {
    queueState.value = 'running'; launchQueueItem();
    if (queueState.value === 'running') unlockTaskAudio(event);
    return;
  }
  if (queuePausedFrom === 'waiting_product' && simulationState.value !== 'paused') {
    const item = currentQueuePlan();
    if (!item || !approveCargoTask(item.taskId, { remaining: queueWaitPhase === 'end', operations: item })) {
      queueMessage.value = cargoSafetyMessage.value || '等待成品的任務資料尚未驗證。'; return;
    }
  }
  if (simulationState.value === 'paused') {
    let resumed = false; withQueueExecutor(() => { resumed = resumeSimulation(event) === true; });
    if (!resumed) { queueMessage.value = cargoSafetyMessage.value || taskWarning.value; return; }
  }
  if (queueState.value === 'paused') queueState.value = queuePausedFrom || 'running';
  queuePausedFrom = null;
  queueMessage.value = queueState.value === 'waiting_product' ? '等待成品準備完成' : '佇列繼續執行。';
  previousFrameTime = null;
  unlockTaskAudio(event);

  } finally { legacySyncOperations.value.pop(); }
}

function stopQueue() {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('stopQueue');
  try {
  if (disposed) return;
  if (stopProtectedRackControl()) return;
  if (disposed) return;
  stopTurnVoice();
  finishTaskHistory('stopped', '使用者停止佇列；保留車輛與貨物狀態。');
  finishQueueHistory('stopped', '使用者停止佇列；不執行後續項目。');
  queueActiveUid = null;
  queueWaitPhase = null;
  queueState.value = 'stopped';
  queueAwaitingTask = false;
  queuePausedFrom = null;
  withQueueExecutor(stopSimulation);
  queueMessage.value = autoRecoveryRequired.value
    ? '佇列已停止；取卸貨未完成，保留高度與貨物附著狀態。請恢復中斷作業或人工處理，不會啟動下一任務。'
    : '佇列已停止，保留目前位置及已完成的貨物狀態。';

  } finally { legacySyncOperations.value.pop(); }
}

function startSimulation(event) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('startSimulation');
  try {
  if (blockRackControlCommand()) return;
  if ((executionMode.value === 'queue' || queueOwnsTask.value) && !queueCommand) return;
  if (disposed || !controlReady.value || simulationBusy.value || cargoBusy.value
      || (operationMode.value === 'auto' && !cargoInitialized.value)) return;
  const position = agvRoot.getWorldPosition(new THREE.Vector3());
  refreshTaskOptions(position);
  if (!selectedTask.value || !availableTasks.value.some(task => task.id === selectedTaskId.value)) {
    taskWarning.value = '請依目前實際位置選擇可用任務；AGV 未移動。';
    return;
  }
  const start = stations[selectedTask.value.stops[0]];
  if (Math.hypot(position.x - start.x, position.z - start.z) > stationTolerance) {
    taskWarning.value = `AGV 不在任務起點 ${selectedTask.value.stops[0]}（${start.x}, ${start.z}）；請先手動移動或完成前一任務。未移動 AGV。`;
    return;
  }
  if (!approveCargoTask(selectedTaskId.value, { operations: { start: startCargoOperation.value, end: endCargoOperation.value } })) {
    taskWarning.value = cargoSafetyMessage.value; return;
  }
  // Preserve current position and heading. The existing turn phase aligns the next segment.
  stopTurnVoice();
  routePoints = selectedTask.value.stops.map(id => new THREE.Vector3(stations[id].x, position.y, stations[id].z));
  routeTurns = routePoints.map((point, index) => isTurnWaypoint(routePoints, index));
  // Within the accepted tolerance, travel from the actual position without snapping to a station.
  routePoints[0].copy(position);
  turnVoiceIntervals = buildTurnVoiceIntervals(routePoints);
  activeTaskId.value = selectedTaskId.value;
  taskWarning.value = '';
  stationIndex.value = 0;
  routeDistance.value = 0;
  stopAfterCargo = false;
  autoRecoveryRequired.value = false;
  activeOperationPlan.value = operationMode.value === 'auto'
    ? { start: startCargoOperation.value, end: endCargoOperation.value } : null;
  simulationState.value = 'running';
  beginTaskHistory(selectedTask.value);
  if (activeOperationPlan.value) beginAutomaticCheckpoint('start');
  previousFrameTime = null;
  updateTravelStatus();
  syncPose();
  // Task transitions preserve both vehicle and follow-camera continuity.
  if (followAgv.value) updateFollowCamera();
  else showRoute();
  if (!queueCommand && simulationState.value !== 'error') unlockTaskAudio(event);

  } finally { legacySyncOperations.value.pop(); }
}

function pauseSimulation() {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('pauseSimulation');
  try {
  if (disposed) return;
  if (rackControlProtected.value) { pauseQueue(); return; }
  if (queueOwnsTask.value && !queueCommand) { pauseQueue(); return; }
  if (!canPauseSimulation.value) return;
  stopTurnVoice();
  silenceAudio();
  pausedSimulationState = simulationState.value;
  simulationState.value = 'paused';
  previousFrameTime = null;
  updateTravelStatus();

  } finally { legacySyncOperations.value.pop(); }
}

function resumeSimulation(event) {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('resumeSimulation');
  try {
  if (blockRackControlCommand()) return;
  if (queueOwnsTask.value && !queueCommand) { resumeQueue(event); return; }
  if (disposed || (simulationState.value !== 'paused' && !(autoRecoveryRequired.value && cargoBusy.value))) return;
  if (!approveCargoTask(activeTaskId.value, { remaining: true })) { taskWarning.value = cargoSafetyMessage.value; return false; }
  if (autoRecoveryRequired.value && cargoBusy.value) {
    if (!liftAxisIsWorldUp()) return;
    autoRecoveryRequired.value = false;
    stopAfterCargo = true;
    simulationState.value = cargoAction.value.startsWith('pickup') ? 'lifting' : 'lowering';
    operationMessage.value = '只恢復未完成的取卸貨；完成後保持原位，不繼續行走。';
  } else {
    if (simulationState.value !== 'paused') return;
    simulationState.value = pausedSimulationState || 'running';
  }
  pausedSimulationState = null;
  previousFrameTime = null;
  updateTravelStatus();
  if (cargoSafetyPendingCheckpoint) {
    const checkpoint = cargoSafetyPendingCheckpoint; cargoSafetyPendingCheckpoint = null; beginAutomaticCheckpoint(checkpoint);
    if (simulationState.value === 'paused') return false;
  }
  if (!queueCommand) unlockTaskAudio(event);
  return true;

  } finally { legacySyncOperations.value.pop(); }
}

function stopSimulation() {
  if (legacyLeavePhase.value !== 'ACTIVE') return false;
  legacySyncOperations.value.push('stopSimulation');
  try {
  if (disposed) return;
  if (stopProtectedRackControl()) return;
  if (queueOwnsTask.value && !queueCommand) { stopQueue(); return; }
  activeCargoSafetyApproval = null; cargoSafetyQueueBoundary = false; cargoSafetyPendingCheckpoint = null;
  stopTurnVoice();
  finishTaskHistory(simulationState.value === 'completed' ? 'completed' : 'stopped', simulationState.value === 'completed' ? '' : '使用者停止任務；保留目前位置。');
  silenceAudio();
  if (automaticCargoOwned && cargoBusy.value) {
    stopAfterCargo = true;
    setAutomaticError('取卸貨中途停止，保留目前高度與附著狀態；請按「恢復未完成作業」完成處理。', true);
  } else {
    simulationState.value = 'idle';
    activeOperationPlan.value = null;
  }
  pausedSimulationState = null;
  previousFrameTime = null;
  refreshTaskOptions();
  updateTravelStatus();

  } finally { legacySyncOperations.value.pop(); }
}

function isTurnWaypoint(points, index) {
  if (index <= 0 || index >= points.length - 1) return false;
  const incoming = points[index].clone().sub(points[index - 1]);
  const outgoing = points[index + 1].clone().sub(points[index]);
  incoming.y = 0; outgoing.y = 0;
  if (incoming.lengthSq() < 1e-12 || outgoing.lengthSq() < 1e-12) return false;
  return incoming.normalize().dot(outgoing.normalize()) < 1 - 1e-6;
}

function segmentSpeedProfile(index, remainingDistance) {
  const length = routePoints[index].distanceTo(routePoints[index + 1]);
  const traveled = THREE.MathUtils.clamp(length - remainingDistance, 0, length);
  const beforeTurn = routeTurns[index + 1] && remainingDistance <= turnSlowDistance + 1e-9;
  const afterTurn = routeTurns[index] && traveled < turnSlowDistance - 1e-9;
  // Split movement at both boundaries, even when the two slow zones overlap.
  let boundaryDistance = remainingDistance;
  if (routeTurns[index + 1] && remainingDistance > turnSlowDistance + 1e-9) {
    boundaryDistance = Math.min(boundaryDistance, remainingDistance - turnSlowDistance);
  }
  if (afterTurn) boundaryDistance = Math.min(boundaryDistance, turnSlowDistance - traveled);
  return {
    speed: beforeTurn || afterTurn ? Math.min(Number(simulationSpeed.value), turnSpeedLimit) : Number(simulationSpeed.value),
    state: beforeTurn ? '轉彎前減速' : afterTurn ? '轉彎後限速' : '正常行走',
    boundaryDistance,
  };
}

function updateTravelStatus() {
  if (simulationState.value !== 'running' || !agvRoot || stationIndex.value >= routePoints.length - 1) {
    actualSpeed.value = 0; travelState.value = '停止'; return;
  }
  const index = stationIndex.value;
  const direction = routePoints[index + 1].clone().sub(routePoints[index]).normalize();
  const desired = new THREE.Quaternion().setFromAxisAngle(worldUp, Math.atan2(-direction.z, direction.x));
  if (agvRoot.getWorldQuaternion(new THREE.Quaternion()).angleTo(desired) > 1e-7) {
    actualSpeed.value = 0; travelState.value = '轉彎中'; return;
  }
  const profile = segmentSpeedProfile(index, agvRoot.getWorldPosition(new THREE.Vector3()).distanceTo(routePoints[index + 1]));
  actualSpeed.value = profile.speed;
  travelState.value = profile.state;
}

function initializeWarningLights() {
  if (disposed || !agvRoot || warningLightGroups.length) return;
  const body = agvRoot.getObjectByName('KMP_BODY_SHELL');
  const front = agvRoot.getObjectByName('KMP_FRONT_DEPTH_CAMERA');
  const rear = agvRoot.getObjectByName('KMP_REAR_DEPTH_CAMERA');
  if (!body?.isMesh || !front || !rear) {
    warning.value += '；無法確認車殼與前後方向，未建立警示燈。';
    return;
  }
  agvRoot.updateWorldMatrix(true, true);
  const inverseRoot = agvRoot.matrixWorld.clone().invert();
  const frontLocal = front.getWorldPosition(new THREE.Vector3()).applyMatrix4(inverseRoot);
  const rearLocal = rear.getWorldPosition(new THREE.Vector3()).applyMatrix4(inverseRoot);
  const forward = frontLocal.sub(rearLocal).setY(0).normalize();
  if (forward.dot(localForward) < 0.99) {
    warning.value += '；實際車頭與既有移動方向不符，未建立警示燈。';
    return;
  }
  const left = new THREE.Vector3().crossVectors(worldUp, forward).normalize();
  body.geometry.computeBoundingBox();
  const bodyBounds = body.geometry.boundingBox.clone().applyMatrix4(
    new THREE.Matrix4().multiplyMatrices(inverseRoot, body.matrixWorld),
  );
  const extent = bodyBounds.getSize(new THREE.Vector3());
  const middle = bodyBounds.getCenter(new THREE.Vector3());
  const reference = agvRoot.getObjectByName('KMP_FRONT_LED_L');
  const height = reference ? reference.getWorldPosition(new THREE.Vector3()).applyMatrix4(inverseRoot).y
    : bodyBounds.min.y + extent.y * 0.68;
  const mounts = [];
  for (const [name, frontSign, leftSign] of [
    ['FRONT_LEFT', 1, 1], ['FRONT_RIGHT', 1, -1], ['REAR_LEFT', -1, 1], ['REAR_RIGHT', -1, -1],
  ]) {
    const outward = forward.clone().multiplyScalar(frontSign).addScaledVector(left, leftSign).normalize();
    const target = middle.clone().addScaledVector(forward, frontSign * extent.x * 0.46)
      .addScaledVector(left, leftSign * extent.z * 0.46).setY(height);
    const origin = target.clone().addScaledVector(outward, extent.length() * 2).applyMatrix4(agvRoot.matrixWorld);
    const direction = outward.clone().negate().transformDirection(agvRoot.matrixWorld);
    const hit = new THREE.Raycaster(origin, direction).intersectObject(body, false)[0];
    if (!hit) { warning.value += '；找不到車殼角落表面，未建立警示燈。'; return; }
    const normal = hit.face.normal.clone().applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(body.matrixWorld))
      .transformDirection(inverseRoot).setY(0).normalize();
    if (normal.dot(outward) < 0) normal.negate();
    mounts.push({ name, surface: hit.point.clone().applyMatrix4(inverseRoot), normal });
  }
  const width = extent.x * 0.045;
  const lampHeight = extent.y * 0.07;
  const depth = extent.z * 0.015;
  const housingGeometry = new RoundedBoxGeometry(width, lampHeight, depth, 2, lampHeight * 0.12);
  const faceGeometry = new RoundedBoxGeometry(width * 0.88, lampHeight * 0.78, depth * 0.16, 2, depth * 0.05);
  const housingMaterial = new THREE.MeshStandardMaterial({ color: 0x34383d, roughness: 0.55, metalness: 0.1 });
  warningFaceMaterial = new THREE.MeshStandardMaterial({ color: 0x41474d, roughness: 0.25,
    metalness: 0, emissive: 0xfff1d6, emissiveIntensity: 0, toneMapped: false });
  const pixels = new Uint8Array(64 * 64 * 4);
  for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
    const i = (y * 64 + x) * 4;
    const radius = Math.hypot((x + 0.5) / 32 - 1, (y + 0.5) / 32 - 1);
    pixels[i] = pixels[i + 1] = pixels[i + 2] = 255;
    pixels[i + 3] = Math.round(255 * Math.max(0, 1 - radius * radius) ** 2);
  }
  const haloMap = new THREE.DataTexture(pixels, 64, 64, THREE.RGBAFormat);
  haloMap.magFilter = THREE.LinearFilter;
  haloMap.minFilter = THREE.LinearFilter;
  haloMap.needsUpdate = true;
  mounts.forEach(({ name, surface, normal }) => {
    const group = new THREE.Group();
    group.name = 'AGV_WARNING_' + name;
    group.position.copy(surface).addScaledVector(normal, depth / 2);
    group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), normal);
    const housing = new THREE.Mesh(housingGeometry, housingMaterial);
    const face = new THREE.Mesh(faceGeometry, warningFaceMaterial);
    face.name = 'WARNING_FACE';
    face.position.z = depth * 0.65;
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ color: 0xffdd99, map: haloMap, transparent: true,
      opacity: 0.72, blending: THREE.AdditiveBlending, depthTest: true, depthWrite: false,
      toneMapped: false, sizeAttenuation: true }));
    halo.scale.set(width * 2.1, lampHeight * 3, 1);
    halo.name = 'WARNING_HALO';
    halo.position.z = depth;
    halo.visible = false;
    group.add(housing, face, halo);
    agvRoot.add(group);
    warningLightGroups.push(group);
  });
  agvRoot.getWorldPosition(warningLastPosition);
  agvRoot.getWorldQuaternion(warningLastQuaternion);
  warningPoseReady = true;
  setWarningLights(false);
}

function setWarningLights(on) {
  const enabled = !!on && !disposed && warningLightGroups.length === 4;
  if (warningLightsOn.value === enabled) return;
  warningLightsOn.value = enabled;
  if (warningFaceMaterial) {
    warningFaceMaterial.emissiveIntensity = enabled ? 3.0 : 0;
    warningFaceMaterial.color.setHex(enabled ? 0xfff4df : 0x41474d);
  }
  warningLightGroups.forEach(group => { group.getObjectByName('WARNING_HALO').visible = enabled; });
}

function updateWarningLightHalos() {
  if (disposed || !agvRoot || !camera || !warningLightsOn.value) return;
  const body = agvRoot.getObjectByName('KMP_BODY_SHELL');
  if (!body) return;
  body.updateWorldMatrix(true, false);
  camera.getWorldPosition(warningHaloCamera);
  warningLightGroups.forEach(group => {
    const halo = group.getObjectByName('WARNING_HALO');
    halo.getWorldPosition(warningHaloPosition);
    warningHaloDirection.copy(warningHaloCamera).sub(warningHaloPosition);
    const distance = warningHaloDirection.length();
    warningHaloDirection.normalize();
    warningHaloNormal.set(0, 0, 1).transformDirection(group.matrixWorld);
    const facing = warningHaloNormal.dot(warningHaloDirection);
    // A billboard must not expose lamps on the far side of the vehicle.
    halo.visible = facing > 0.02;
    if (!halo.visible) return;
    warningHaloRaycaster.set(warningHaloCamera, warningHaloDirection.negate());
    warningHaloRaycaster.far = Math.max(0, distance - 0.001);
    if (warningHaloRaycaster.intersectObject(body, false).length) { halo.visible = false; return; }
    halo.material.opacity = 0.72 * THREE.MathUtils.clamp(facing * 3, 0, 1);
  });
}

function updateWarningLights(deltaTime) {
  if (disposed || !agvRoot || !warningPoseReady) { warningManualMotion = false; setWarningLights(false); return; }
  agvRoot.getWorldPosition(warningCurrentPosition);
  agvRoot.getWorldQuaternion(warningCurrentQuaternion);
  const dt = THREE.MathUtils.clamp(deltaTime, 0, 0.1);
  const distance = warningCurrentPosition.distanceTo(warningLastPosition);
  const angle = warningCurrentQuaternion.angleTo(warningLastQuaternion);
  const stopped = cargoBusy.value || autoRecoveryRequired.value
    || (!warningManualMotion && ['paused', 'completed', 'error', 'preparing', 'lifting', 'lowering', 'waiting_product'].includes(simulationState.value));
  // Actual Root motion, including in-place turns; Lift/camera movement is not sampled.
  const moving = dt > 1e-6 && ((distance > 1e-7 && distance / dt > 1e-5)
    || (angle > 1e-6 && angle / dt > 1e-4));
  setWarningLights(moving && !stopped);
  warningManualMotion = false;
  warningLastPosition.copy(warningCurrentPosition);
  warningLastQuaternion.copy(warningCurrentQuaternion);
}

function updateSimulation(deltaTime) {
  if (disposed || !hasRackControlWork()) return;
  if (blockRackControlCommand()) return;
  if (disposed || cargoBusy.value || simulationState.value !== 'running' || !agvRoot) return;
  if (!ensureCargoSafetyBeforeFrame()) return;
  let remainingTime = THREE.MathUtils.clamp(deltaTime, 0, 0.1);
  while (remainingTime > 1e-10 && stationIndex.value < routePoints.length - 1) {
    const target = routePoints[stationIndex.value + 1];
    const position = agvRoot.getWorldPosition(new THREE.Vector3());
    const direction = target.clone().sub(routePoints[stationIndex.value]).normalize();
    const desired = new THREE.Quaternion().setFromAxisAngle(worldUp, Math.atan2(-direction.z, direction.x));
    const current = agvRoot.getWorldQuaternion(new THREE.Quaternion());
    const angle = current.angleTo(desired);
    if (angle > 1e-7) {
      const usedTime = Math.min(remainingTime, angle / turnRate);
      current.rotateTowards(desired, turnRate * usedTime);
      setRootWorldQuaternion(current);
      remainingTime -= usedTime;
      if (usedTime < angle / turnRate) break;
    }
    setRootWorldQuaternion(desired);
    const distance = position.distanceTo(target);
    const profile = segmentSpeedProfile(stationIndex.value, distance);
    const step = Math.min(distance, profile.boundaryDistance, profile.speed * remainingTime);
    const usedTime = step / profile.speed;
    if (distance - step < 1e-9) {
      setRootWorldPosition(target);
      routeDistance.value += distance;
      remainingTime = Math.max(0, remainingTime - usedTime);
      stationIndex.value += 1;
      if (stationIndex.value === routePoints.length - 1) {
        routeDistance.value = displayedTask.value.distance;
        if (activeOperationPlan.value) beginAutomaticCheckpoint('end');
        else simulationState.value = 'completed';
        break;
      }
    } else {
      setRootWorldPosition(position.addScaledVector(direction, step));
      routeDistance.value += step;
      remainingTime = Math.max(0, remainingTime - usedTime);
    }
  }
  syncPose();
  updateTravelStatus();
}

function disposeObjects(...objects) {
  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();
  objects.forEach(object => object?.traverse((child) => {
    if (child.geometry) geometries.add(child.geometry);
    const entries = Array.isArray(child.material) ? child.material : [child.material];
    entries.filter(Boolean).forEach((material) => {
      materials.add(material);
      Object.values(material).forEach((value) => {
        if (value?.isTexture) textures.add(value);
      });
    });
  }));
  textures.forEach((texture) => {
    texture.dispose();
    const images = Array.isArray(texture.source?.data) ? texture.source.data : [texture.source?.data];
    images.forEach((image) => image?.close?.());
  });
  materials.forEach((material) => material.dispose());
  geometries.forEach((geometry) => geometry.dispose());
}

function toggleFollow(enabled) {
  resetRackSandboxCamera();
  followAgv.value = !!enabled && controlReady.value && !!agvRoot && !disposed;
  previousAgvWorldPosition = followAgv.value
    ? agvRoot.getWorldPosition(new THREE.Vector3()) : null;
  cameraFraming = null;
}

function updateFollowCamera() {
  if (!followAgv.value || !agvRoot || !camera || !controls || disposed) return;
  const current = agvRoot.getWorldPosition(new THREE.Vector3());
  if (previousAgvWorldPosition) {
    const delta = current.clone().sub(previousAgvWorldPosition);
    camera.position.add(delta);
    controls.target.add(delta);
  }
  previousAgvWorldPosition = current;
}

function clearCameraFraming() {
  // User gestures release Sandbox following and automatic resize framing.
  resetRackSandboxCamera();
  cameraFraming = null;
}

function currentCameraBounds(includeRoute) {
  const bounds = new THREE.Box3().setFromObject(agvRoot || model);
  if (includeRoute) {
    Object.values(cargoMeshes).filter(mesh => mesh.visible).forEach(mesh => bounds.expandByObject(mesh));
    Object.values(stations).forEach(point => {
      bounds.expandByPoint(new THREE.Vector3(point.x - 0.8, 0.003, point.z - 0.2));
      bounds.expandByPoint(new THREE.Vector3(point.x + 0.8, 0.9, point.z + 0.2));
    });
  }
  return bounds;
}

function frameBounds(bounds) {
  if (!camera || !controls || bounds.isEmpty()) return;
  const { width, height } = container.value.getBoundingClientRect();
  if (width <= 0 || height <= 0) return;
  camera.aspect = width / height;
  const verticalFov = THREE.MathUtils.degToRad(camera.getEffectiveFOV());
  const horizontalFov = 2 * Math.atan(Math.tan(verticalFov / 2) * camera.aspect);
  const radius = Math.max(bounds.getSize(new THREE.Vector3()).length() / 2, 0.01);
  const distance = radius / Math.sin(Math.min(verticalFov, horizontalFov) / 2) * 1.2;
  const target = bounds.getCenter(new THREE.Vector3());
  // Flush residual damping before an explicit view change so it cannot shift the new view.
  const damping = controls.enableDamping;
  controls.enableDamping = false;
  controls.update();
  camera.position.copy(target).addScaledVector(new THREE.Vector3(1, 0.8, 1).normalize(), distance);
  camera.near = Math.max(radius / 100, 0.001);
  camera.far = Math.max(distance * 100, 100);
  camera.updateProjectionMatrix();
  controls.target.copy(target);
  controls.minDistance = radius * 1.1;
  controls.maxDistance = distance * 10;
  controls.update();
  controls.enableDamping = damping;
}

function focusAgv() {
  if (!controlReady.value || !agvRoot || disposed) return;
  toggleFollow(false);
  cameraFraming = 'agv';
  frameBounds(currentCameraBounds(false));
}

function showRoute() {
  if (!controlReady.value || !agvRoot || disposed) return;
  toggleFollow(false);
  cameraFraming = 'route';
  frameBounds(currentCameraBounds(true));
}

function fitCamera() {
  if (!model || !camera || !controls) return;
  cameraFraming = 'agv';
  frameBounds(currentCameraBounds(false));
}

function resize() {
  if (disposed || !renderer || !container.value) return;
  const { width, height } = container.value.getBoundingClientRect();
  if (width <= 0 || height <= 0) return;
  const sizeChanged = width !== viewerWidth || height !== viewerHeight;
  if (!sizeChanged && (!model || fitted)) return;
  if (sizeChanged) {
    viewerWidth = width;
    viewerHeight = height;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }
  if (model && !fitted) {
    fitCamera();
    fitted = true;
  } else if (model && cameraFraming && !followAgv.value) {
    if (cameraFraming === 'sandbox-route') frameBounds(rackSandboxCameraBounds());
    else if (cameraFraming.startsWith('sandbox-slot:')) frameBounds(rackSandboxCameraBounds(cameraFraming.slice('sandbox-slot:'.length)));
    else frameBounds(currentCameraBounds(cameraFraming === 'route'));
  }
}

function cleanup() {
  if (legacyCleanupStarted) return;
  legacyCleanupStarted = true;
  activeCargoSafetyApproval = null; cargoSafetyObservedObjects = []; cargoRouteSafetyReports.value = []; cargoSafetyQueueBoundary = false;
  cleanupRackScene();
  releaseDashboardCsv();
  cleanupTurnVoice();
  cancelQueueDrag();
  interruptHistory();
  if (typeof window !== 'undefined') window.removeEventListener?.('pagehide', historyPageHide);
  disposed = true;
  cleanupAudio();
  setWarningLights(false);
  warningPoseReady = false;
  warningManualMotion = false;
  warningFaceMaterial = null;
  warningLightGroups.length = 0;
  queueRunPlan = [];
  queueActiveUid = null;
  queueWaitPhase = null;
  queueState.value = 'idle';
  queueIndex.value = 0;
  queueCompletedCount.value = 0;
  queueMessage.value = '';
  queueAwaitingTask = false;
  queuePausedFrom = null;
  queueCommand = false;
  automaticCargoOwned = false;
  activeOperationPlan.value = null;
  pendingCargo.value = null;
  autoRecoveryRequired.value = false;
  pausedSimulationState = null;
  stopAfterCargo = false;
  cargoAction.value = 'idle';
  cargoInitialized.value = false;
  carriedCargo.value = null;
  cargoMeshes = {};
  followAgv.value = false;
  previousAgvWorldPosition = null;
  cameraFraming = null;
  controls?.removeEventListener('start', clearCameraFraming);
  stopSimulation();
  routePoints = [];
  routeTurns = [];
  // The route is in scene: disposeObjects(scene) releases its geometry/material below.
  routeLine = null;
  stationLabels.length = 0;
  liftReady.value = false;
  liftNode = null;
  initialLiftPosition = null;
  liftHeightMm.value = 0;
  controlReady.value = false;
  agvRoot = null;
  initialPosition = null;
  initialQuaternion = null;
  initialForward = null;
  rootWorldXZ.value = null;
  selectedTaskId.value = '';
  activeTaskId.value = '';
  viewerWidth = 0;
  viewerHeight = 0;
  if (animationId !== null) cancelAnimationFrame(animationId);
  animationId = null;
  observer?.disconnect(); legacyObserverDisconnected = true;
  controls?.dispose(); legacyControlsDisposed = true;
  // Template and instances share geometry/textures; release them once across both trees.
  disposeObjects(scene, cargoTemplate);
  cargoTemplate = null;
  cargoModelCenter.set(0, 0, 0);
  cargoBoxGeometry = null;
  cargoBoxTexture = null;
  scene?.clear();
  renderer?.dispose(); legacyRendererDisposed = true;
  renderer?.forceContextLoss();
  renderer?.domElement.remove();
  legacyCleanupDone = true;
}

// B2 lifecycle metadata only: never an AGV/Rack execution permit or motion authority.
const lifecycleProps = defineProps({ lifecycleOwner: { type: Number, default: 0 }, lifecycleCleanupAck: { type: Function, default: null } });
const lifecycleEmit = defineEmits(['lifecycle-snapshot']);
const legacyOwner = lifecycleProps.lifecycleOwner;
const legacyLeavePhase = ref('ACTIVE'), legacySyncOperations = ref([]), legacyEverLoaded = ref(false);
const legacyLoadFailure = ref(null);
let legacyLeaveToken = null, legacyLeaveRevision = null, legacyLeaveGeneration = 0;
let legacyCleanupStarted = false, legacyCleanupDone = false, legacyCleanupError = null, legacyAudioClose = null;
let legacyObserverDisconnected = false, legacyControlsDisposed = false, legacyRendererDisposed = false;

// Audio notifications only: no stored pending state, timer, or execution authority.
function captureLegacyAudioPendingInputs() {
  return [!!audioUnlockPromise, turnVoicePending !== null, !!turnVoiceAudio, turnVoiceReady, turnVoiceFailed].join('|');
}

function publishLegacyAudioPendingChange(previous) {
  if (disposed || legacyCleanupStarted || legacyLeavePhase.value !== 'ACTIVE'
      || previous === captureLegacyAudioPendingInputs()) return;
  lifecycleEmit('lifecycle-snapshot', getLifecycleSnapshot());
}

function evaluateLegacyLifecycle(data) {
  const reasons = [];
  const routeStates = ['idle','running','paused','preparing','lifting','lowering','completed','error'];
  const queueStates = ['idle','running','waiting_product','paused','completed','stopped','error'];
  const cargoStates = ['idle','pickupMaterial','unloadMaterial','pickupProduct','unloadProduct'];
  const required = ['sync','cargo','pendingCargo','carriedCargo','automaticCargo','recovery','queueAwaiting','queueContext','history','rackProtection','layout','sandbox','preview','audio'];
  const sourceKnown = data && typeof data.isLoaded === 'boolean' && typeof data.everLoaded === 'boolean'
    && typeof data.loadError === 'boolean' && typeof data.asyncPending === 'boolean'
    && routeStates.includes(data.route) && queueStates.includes(data.queue) && cargoStates.includes(data.cargoAction)
    && data.flags && required.every(key => typeof data.flags[key] === 'boolean');
  if (!sourceKnown) return Object.freeze({status:'UNKNOWN',isLoaded:null,isRouteRunning:null,isRoutePaused:null,
    hasPendingMotion:null,liftHeightMm:null,hasPendingAsyncWork:null,canRequestLeave:false,
    blockedReasons:Object.freeze(['UNKNOWN_LIFECYCLE_SOURCE']),revision:'UNKNOWN'});
  const routeRunning = ['running','preparing','lifting','lowering'].includes(data.route);
  const paused = data.route === 'paused' || data.queue === 'paused';
  const queueActive = ['running','waiting_product','paused'].includes(data.queue);
  const liftKnown = Number.isFinite(data.liftMm) && data.liftMm >= 0 && data.liftMm <= 60;
  if (!data.isLoaded) reasons.push(data.everLoaded ? 'MODEL_READINESS_LOST' : 'MODELS_LOADING');
  if (routeRunning || queueActive) reasons.push('ACTIVE_ROUTE_OR_QUEUE');
  if (paused) reasons.push('PAUSED_UNFINISHED_ROUTE');
  if (!liftKnown) reasons.push('LIFT_NOT_VERIFIED');
  else if (Math.abs(data.liftMm) > 0.001) reasons.push('LIFT_NOT_ZERO');
  if (data.asyncPending) reasons.push('ASYNC_WORK_PENDING');
  for (const key of required) if (data.flags[key]) reasons.push('PENDING_'+key.toUpperCase());
  const error = data.loadError || data.route === 'error' || data.queue === 'error';
  if (error) reasons.push('LEGACY_ERROR');
  const status = error ? 'ERROR' : !data.isLoaded ? (data.everLoaded ? 'UNKNOWN' : 'LOADING')
    : paused ? 'PAUSED' : routeRunning || queueActive ? 'RUNNING' : reasons.length ? 'TRANSITIONING' : 'IDLE';
  return Object.freeze({status,isLoaded:data.isLoaded,isRouteRunning:routeRunning,isRoutePaused:paused,
    hasPendingMotion:routeRunning||queueActive||required.some(k=>data.flags[k]),liftHeightMm:liftKnown?data.liftMm:null,
    hasPendingAsyncWork:data.asyncPending,canRequestLeave:status==='IDLE'&&reasons.length===0,
    blockedReasons:Object.freeze(reasons),revision:JSON.stringify(data)});
}

function readLegacyLifecycleBase() {
  try {
    const under = (object, ancestor) => { if (!object || !ancestor) return false; for (let n=object;n;n=n.parent) if(n===ancestor)return true; return false; };
    const loaded = controlReady.value && liftReady.value && cargoInitialized.value
      && !!scene && model?.parent===scene && under(agvRoot,model) && under(liftNode,agvRoot)
      && !!initialLiftPosition && !!renderer?.domElement.isConnected && !!controls;
    let height = null;
    if (loaded && liftAxisIsWorldUp()) {
      const actual = (liftNode.position.y-initialLiftPosition.y)*1000;
      if (Number.isFinite(liftHeightMm.value) && Math.abs(actual-liftHeightMm.value)<=0.001
          && Math.abs(liftNode.position.x-initialLiftPosition.x)<=1e-9 && Math.abs(liftNode.position.z-initialLiftPosition.z)<=1e-9) height=actual;
    }
    const history = Array.isArray(taskHistory.value) && Array.isArray(queueHistory.value)
      ? !!activeTaskHistoryId || !!activeQueueHistoryId || [...taskHistory.value,...queueHistory.value].some(r=>!r||!['running','completed','stopped','error','interrupted'].includes(r.status)||r.status==='running') : true;
    const s=rackSandboxState.value;
    const data = {isLoaded:!!loaded,everLoaded:legacyEverLoaded.value,loadError:legacyLoadFailure.value!==null,
      route:simulationState.value,queue:queueState.value,cargoAction:cargoAction.value,liftMm:height,
      asyncPending:!controlReady.value||!cargoInitialized.value||!!audioUnlockPromise||turnVoicePending!==null||(!!turnVoiceAudio&&!turnVoiceReady&&!turnVoiceFailed),
      flags:{sync:legacySyncOperations.value.length>0,cargo:cargoBusy.value,pendingCargo:pendingCargo.value!==null,
        carriedCargo:carriedCargo.value!==null,automaticCargo:automaticCargoOwned,recovery:autoRecoveryRequired.value,
        queueAwaiting:queueAwaitingTask,queueContext:queueActiveUid!==null||queueWaitPhase!==null||queuePausedFrom!==null||queueCommand||activeOperationPlan.value!==null||cargoSafetyQueueBoundary||cargoSafetyPendingCheckpoint!==null,
        history,rackProtection:rackControlProtected.value,layout:rackLayoutSearching.value||rackLayoutWork!==null,
        sandbox:rackSandboxBusy.value||sandboxValidationWork!==null||!s||typeof s.enabled!=='boolean'
          ||(s.enabled&&(s.rackTransport!=='grounded'||!Number.isFinite(s.liftOffsetM)||Math.abs(s.liftOffsetM)>1e-9)),
        preview:!!rackPreviewSlot.value||rackRotationAngle.value!==0||dashboardOpen.value||!!queueDragUid.value,
        audio:!!audioUnlockPromise||turnVoicePending!==null||turnVoicePlaying||turnVoiceWanted||audioVoices.size>0},
      pose:loaded?[...agvRoot.position.toArray(),...agvRoot.quaternion.toArray(),agvRoot.uuid]:null};
    if (loaded && (!data.pose.slice(0,7).every(Number.isFinite)||Math.abs(agvRoot.quaternion.length()-1)>1e-6)) return evaluateLegacyLifecycle(null);
    return evaluateLegacyLifecycle(data);
  } catch { return evaluateLegacyLifecycle(null); }
}

function getLifecycleSnapshot() {
  const base=readLegacyLifecycleBase(), phase=legacyLeavePhase.value;
  return Object.freeze({...base,owner:legacyOwner,leavePhase:phase,
    status:phase==='ACTIVE'?base.status:phase,
    canRequestLeave:phase==='ACTIVE'&&base.canRequestLeave,
    blockedReasons:Object.freeze([...base.blockedReasons,...(phase==='ACTIVE'?[]:[phase])])});
}

function requestLeave() {
  const before=readLegacyLifecycleBase();
  if (legacyLeavePhase.value!=='ACTIVE'||disposed||!before.canRequestLeave) return Object.freeze({approved:false,snapshot:getLifecycleSnapshot()});
  legacyLeavePhase.value='LEAVE_PENDING';
  const fresh=readLegacyLifecycleBase();
  if (!fresh.canRequestLeave || fresh.revision!==before.revision) { legacyLeavePhase.value='LEAVE_FAILED'; return Object.freeze({approved:false,snapshot:getLifecycleSnapshot()}); }
  legacyLeaveRevision=fresh.revision;
  legacyLeaveToken=Object.freeze({owner:legacyOwner,generation:++legacyLeaveGeneration});
  legacyLeavePhase.value='LEAVE_APPROVED';
  return Object.freeze({approved:true,token:legacyLeaveToken,snapshot:getLifecycleSnapshot()});
}

function validateLeave(token) {
  const fresh=readLegacyLifecycleBase();
  return !disposed&&legacyLeavePhase.value==='LEAVE_APPROVED'&&token===legacyLeaveToken&&fresh.canRequestLeave&&fresh.revision===legacyLeaveRevision;
}

function cancelLeave(token) {
  if (token!==legacyLeaveToken||legacyLeavePhase.value!=='LEAVE_APPROVED') return false;
  const fresh=readLegacyLifecycleBase();
  if (!fresh.canRequestLeave) { legacyLeavePhase.value='LEAVE_FAILED'; return false; }
  legacyLeaveToken=null;legacyLeaveRevision=null;legacyLeavePhase.value='ACTIVE';return true;
}

defineExpose({getLifecycleSnapshot,requestLeave,validateLeave,cancelLeave});

watch(() => [controlReady.value,liftReady.value,cargoInitialized.value,simulationState.value,queueState.value,cargoAction.value,pendingCargo.value,carriedCargo.value,autoRecoveryRequired.value,rackControlProtected.value,rackSandboxBusy.value,rackLayoutSearching.value,liftHeightMm.value,legacyLeavePhase.value,legacySyncOperations.value.length,dashboardOpen.value,legacyLoadFailure.value,turnVoiceStatus.value,audioStatus.value], () => {
  if (controlReady.value && liftReady.value && cargoInitialized.value) legacyEverLoaded.value = true;
  lifecycleEmit('lifecycle-snapshot',getLifecycleSnapshot());
}, {flush:'post',immediate:true});

onMounted(() => {
  loadHistory();
  window.addEventListener('pagehide', historyPageHide);
  loadPreferences();
  loadTurnVoicePreferences();
  initializeTurnVoice();
  try {
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0xe9eef3);
    camera = new THREE.PerspectiveCamera(45, 1, 0.001, 100);
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.value.appendChild(renderer.domElement);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.addEventListener('start', clearCameraFraming);
    controls.enableDamping = true;
    controls.mouseButtons = {
      LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN,
    };
    scene.add(new THREE.HemisphereLight(0xffffff, 0x667080, 2));
    const light = new THREE.DirectionalLight(0xffffff, 3);
    light.position.set(2, 4, 3);
    scene.add(light);
    grid = new THREE.GridHelper(20, 40, 0x8c9aa8, 0xc7cfd8);
    grid.position.set(2.25, 0, -7);
    scene.add(grid);
    observer = new ResizeObserver(resize);
    observer.observe(container.value);
    resize();
    const animate = (timestamp) => {
      if (disposed) return;
      animationId = requestAnimationFrame(animate);
      const deltaTime = previousFrameTime === null || timestamp === undefined
        ? 0 : Math.min(Math.max((timestamp - previousFrameTime) / 1000, 0), 0.1);
      previousFrameTime = timestamp ?? null;
      beginHistoryFrame();
      const cargoWasBusy = cargoBusy.value;
      updateCargoAction(deltaTime);
      if (!cargoWasBusy) updateSimulation(deltaTime);
      updateHistoryFrame(deltaTime);
      updateQueue();
      updateTravelStatus();
      updateWarningLights(deltaTime);
      updateTurnVoice();
      updateTravelAudio(deltaTime);
      refreshTaskOptions();
      updateRackLayoutSearch();
      updateRackSandbox(deltaTime);
      updateFollowCamera();
      updateRackSandboxCamera(deltaTime);
      controls.update();
      updateWarningLightHalos();
      updateStationLabels();
      renderer.render(scene, camera);
    };
    animate();
    new GLTFLoader().load('/models/KMP_400i.glb', (gltf) => {
      if (disposed) {
        disposeObjects(gltf.scene);
        return;
      }
      controlReady.value = false;
      let initialPlacementSucceeded = false;
      let initialPlacementError = '';
      try {
        model = gltf.scene;
        scene.add(model);
        agvRoot = model.getObjectByName('KMP_400i_ROOT') || null;
        rootFound.value = !!agvRoot;
        const initialWorld = agvRoot ? agvRoot.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3();
        initialWorld.x = stations.H.x;
        initialWorld.z = stations.H.z;
        initialPlacementSucceeded = placeFirstLoadedAgvRoot(agvRoot, initialWorld) === true;
      } catch (error) {
        initialPlacementError = typeof error?.message === 'string' ? error.message : '定位過程發生例外';
      }
      if (!initialPlacementSucceeded) {
        // Close this failed attempt without retrying, unlocking, deleting models or erasing Rack evidence.
        firstRootPlacementAttempted = true;
        firstRootPlacementPermit = null;
        liftReady.value = false;
        legacyLoadFailure.value = 'INITIAL_PLACEMENT_FAILED';
        status.value = '首次 AGV 定位失敗；後續初始化已停止';
        warning.value = initialPlacementError || '首次定位授權或安全條件未通過；不開放 AGV／Lift／Cargo／Queue 操作。';
        return;
      }
      liftNode = model.getObjectByName('KMP_LIFT_PLATFORM') || null;
      liftFound.value = !!liftNode;
      initializeLift();
      const box = new THREE.Box3().setFromObject(model);
      box.getSize(size);
      box.getCenter(center);
      dimensions.value = { x: size.x.toFixed(3), y: size.y.toFixed(3), z: size.z.toFixed(3) };
      const warnings = [];
      if (!rootFound.value || !liftFound.value) warnings.push('模型缺少預期的 Root 或 Lift 節點');
      if (Math.abs(size.x - 0.850) > 0.005 || Math.abs(size.y - 0.265) > 0.005 || Math.abs(size.z - 0.550) > 0.005) {
        warnings.push('模型尺寸與預期 0.850 × 0.265 × 0.550 m（X/Y/Z）不同');
      }
      warning.value = warnings.join('；');
      status.value = '模型已載入（Y-up）';
      fitted = false;
      resize();
      if (agvRoot) {
        initialPosition = agvRoot.position.clone();
        initialQuaternion = agvRoot.quaternion.clone();
        initialForward = getForward();
        syncPose();
        controlReady.value = true;
        initializeRacks();
        initializeWarningLights();
        initializeRoute();
        loadCargoModel();
      }
    }, undefined, (error) => {
      if (disposed) return;
      legacyLoadFailure.value = 'AGV_MODEL_LOAD_FAILED';
      status.value = '模型載入失敗，請確認 /models/KMP_400i.glb 可存取';
      console.error('KMP 400i GLB load failed:', error);
    });
  } catch (error) {
    legacyLoadFailure.value = 'VIEWER_INITIALIZATION_FAILED';
    status.value = '3D 檢視器初始化失敗，請確認瀏覽器支援 WebGL 2';
    console.error('AGV viewer initialization failed:', error);
    cleanup();
  }
});

onBeforeUnmount(() => {
  legacyLeavePhase.value = 'UNMOUNTING';
  disposed = true;
  try { cleanup(); } catch (error) { legacyCleanupError = error?.message || 'CLEANUP_FAILED'; }
});
onUnmounted(async () => {
  if (legacyAudioClose) await legacyAudioClose;
  const resources=Object.freeze({rafCancelled:animationId===null,observerDisconnected:legacyObserverDisconnected,
    controlsDisposed:legacyControlsDisposed,rendererDisposed:legacyRendererDisposed,
    sceneCleared:!!scene&&scene.children.length===0,canvasDetached:!renderer?.domElement.parentNode,callbacksInvalidated:disposed});
  const complete=legacyCleanupDone&&!legacyCleanupError&&Object.values(resources).every(value=>value===true);
  legacyLeavePhase.value=complete?'UNMOUNTED':'LEAVE_FAILED';
  // Vue suppresses component emits after an awaited onUnmounted hook. A scoped callback
  // remains valid; the owner validates this one-use token before accepting the acknowledgement.
  lifecycleProps.lifecycleCleanupAck?.(Object.freeze({owner:legacyOwner,token:legacyLeaveToken,status:legacyLeavePhase.value,resources,error:legacyCleanupError}));
});
</script>

<style scoped>
.agv-viewer { width: 100%; min-width: 0; padding: 12px; box-sizing: border-box; }
.agv-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; flex-wrap: wrap; }
.agv-load-status { margin-left: 14px; font-size: 13px; color: #526170; }
.agv-workspace { position: relative; isolation: isolate; height: clamp(480px, calc(100dvh - 220px), 1100px); min-width: 0; overflow: hidden; }
.agv-sidebar-slot { position: absolute; top: 48px; right: 0; bottom: 26px; width: min(340px, 100%); z-index: 5; min-width: 0; min-height: 0; overflow: hidden; transform: translateX(0); transition: transform 280ms ease, visibility 0s; }
.agv-sidebar-slot .agv-sidebar { width: 100%; height: 100%; box-sizing: border-box; }
.is-collapsed .agv-sidebar-slot { transform: translateX(calc(100% + 1px)); pointer-events: none; visibility: hidden; transition: transform 280ms ease, visibility 0s 280ms; }
.agv-stage { display: flex; flex-direction: column; width: 100%; height: 100%; min-width: 0; min-height: 0; }
.agv-camera-tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 8px; background: #e4e9ee; border-radius: 6px 6px 0 0; font-size: 13px; }
.agv-camera-tools label { display: flex; gap: 5px; align-items: center; }
.agv-camera-tools span { margin-left: auto; color: #526170; }
.agv-canvas { flex: 1 1 0; min-height: 300px; min-width: 0; overflow: hidden; border: 1px solid #b9c2cb; border-radius: 0 0 6px 6px; }
.agv-canvas :deep(canvas) { display: block; width: 100%; height: 100%; touch-action: none; }
.agv-view-hint { padding: 6px 2px; color: #526170; font-size: 12px; }
.agv-sidebar { min-width: 0; min-height: 0; overflow-y: auto; overflow-x: hidden; overscroll-behavior: contain; color: #e6e9ed; background: #303238; border: 1px solid #44474e; border-radius: 6px; color-scheme: dark; }
.agv-sidebar-title { display: flex; justify-content: space-between; padding: 12px; font-weight: 600; border-bottom: 1px solid #494c54; }
.agv-sidebar-title span { color: #a2adbb; font-size: 10px; letter-spacing: 1px; align-self: center; }
.agv-sidebar details { border-bottom: 1px solid #494c54; }
.agv-sidebar summary { padding: 11px 12px; cursor: pointer; font-size: 14px; font-weight: 600; background: #383b42; }
.agv-panel { display: flex; flex-direction: column; gap: 9px; padding: 12px; font-size: 13px; }
.agv-panel label { display: flex; flex-direction: column; gap: 6px; }
.agv-button-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; }
.agv-sidebar button, .agv-sidebar select { width: 100%; min-width: 0; padding: 7px 9px; border: 1px solid #626772; border-radius: 4px; background: #494d56; color: #f0f2f5; font: inherit; }
.agv-sidebar button:not(:disabled):hover { background: #5a6170; }
.agv-sidebar button.agv-primary { background: #356c99; border-color: #5188b3; }
.agv-viewer button:disabled, .agv-viewer select:disabled { opacity: .45; cursor: not-allowed; }
.agv-viewer button:focus-visible, .agv-sidebar summary:focus-visible, .agv-sidebar select:focus-visible { outline: 2px solid #8ac8ff; outline-offset: 2px; }
.agv-toggle, .agv-camera-tools button { border: 1px solid #aeb9c4; border-radius: 4px; padding: 6px 10px; color: #253546; background: #f5f7fa; font-size: 13px; }
.agv-panel output, .agv-metrics { font-variant-numeric: tabular-nums; }
.agv-panel small { color: #b4bdca; line-height: 1.5; }
.agv-panel .agv-warning { color: #ffd098; }
:global(.agv-task-menu .v-list-item-title) { white-space: normal; line-height: 1.5; }
.agv-sidebar .agv-queue-icon { width: 32px; padding: 4px; display: inline-flex; justify-content: center; align-items: center; }
.agv-drag-handle:not(:disabled) { cursor: grab; }
.agv-drag-handle:active { cursor: grabbing; }
.agv-queue-content { min-width: 0; overflow-wrap: anywhere; }
.agv-history-list { display: flex; flex-direction: column; gap: 6px; max-height: 250px; overflow-y: auto; }
.agv-history-list button { text-align: left; overflow-wrap: anywhere; font-size: 12px; }
.agv-history-detail pre { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 11px; }
.agv-rack-table { max-width: 100%; overflow-x: auto; }
.agv-rack-table table { border-collapse: collapse; font-size: 11px; min-width: 440px; }
.agv-rack-table th, .agv-rack-table td { padding: 6px; border-bottom: 1px solid #626772; text-align: left; }
.agv-dashboard { background: #f7f9fc; color: #243344; border-radius: 10px; padding: 20px; max-height: 90vh; overflow-y: auto; overscroll-behavior: contain; }
.agv-dashboard-heading { display: flex; justify-content: space-between; gap: 12px; align-items: center; font-size: 20px; }
.agv-dashboard p { margin: 12px 0; font-size: 13px; }
.agv-dashboard h3 { margin: 24px 0 12px; font-size: 17px; }
.agv-dashboard button { padding: 8px 14px; border: 1px solid #9badbf; border-radius: 5px; background: #e5edf5; color: #243344; }
.agv-dashboard button:disabled { opacity: .45; cursor: not-allowed; }
.agv-dashboard button:focus-visible, .agv-dashboard input:focus-visible { outline: 2px solid #2878be; outline-offset: 2px; }
.agv-dashboard-filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); align-items: center; gap: 12px; }
.agv-dashboard-filters label { display: flex; flex-direction: column; gap: 4px; font-size: 13px; }
.agv-dashboard-filters input { padding: 9px; border: 1px solid #9badbf; border-radius: 4px; background: white; }
.agv-dashboard-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.agv-dashboard-kpis > div { padding: 15px; background: white; border: 1px solid #d5dfe9; border-radius: 7px; }
.agv-dashboard-kpis strong { display: block; font-size: 25px; margin-top: 7px; font-variant-numeric: tabular-nums; }
.agv-dashboard-trend { display: grid; grid-template-columns: repeat(auto-fit, minmax(44px, 1fr)); gap: 8px; }
.agv-dashboard-trend small { display: block; font-size: 10px; overflow-wrap: anywhere; text-align: center; }
.agv-dashboard-bars { height: 120px; display: flex; gap: 2px; align-items: flex-end; border-bottom: 1px solid #9badbf; }
.agv-dashboard-bars i { flex: 1; min-width: 4px; }
.agv-dashboard-bars .bar-0 { background: #33916a; }
.agv-dashboard-bars .bar-1 { background: #d68626; }
.agv-dashboard-bars .bar-2 { background: #c55259; }
.agv-dashboard-table { max-width: 100%; overflow-x: auto; }
.agv-dashboard table { border-collapse: collapse; width: 100%; font-size: 12px; }
.agv-dashboard th, .agv-dashboard td { padding: 9px; border-bottom: 1px solid #d5dfe9; text-align: left; white-space: nowrap; }
.agv-dashboard th { background: #e5edf5; }
.agv-dashboard-error { color: #aa2833; }
@media (max-width: 650px) {
  .agv-dashboard { padding: 12px; }
  .agv-dashboard-kpis, .agv-dashboard-filters { grid-template-columns: minmax(0, 1fr); }
  .agv-dashboard-heading { flex-wrap: wrap; font-size: 17px; }
}
.agv-queue-list { margin: 0; padding-left: 24px; }
.agv-queue-list li { display: grid; grid-template-columns: 32px minmax(0, 1fr) 32px; gap: 6px; align-items: start; padding: 6px; border-left: 3px solid transparent; border-top: 2px solid transparent; border-bottom: 2px solid transparent; }
.agv-queue-list .queue-dragging { opacity: .45; }
.agv-queue-list .queue-drop-before { border-top-color: #8ac8ff; }
.agv-queue-list .queue-drop-after { border-bottom-color: #8ac8ff; }
.agv-queue-list span, .agv-queue-list small { display: block; }
.agv-queue-list .queue-current { border-color: #72b5ec; background: #414b5a; }
.agv-queue-list .queue-done { color: #9ad5aa; }
.agv-panel progress { width: 100%; height: 8px; accent-color: #72b5ec; }
.agv-sandbox-flow-list { list-style: none; margin: 0; padding: 0; max-height: 330px; overflow-y: auto; overscroll-behavior: contain; }
.agv-sandbox-flow-list li { display: grid; grid-template-columns: 22px minmax(0, 1fr); gap: 7px; padding: 9px 6px; border-left: 3px solid transparent; border-bottom: 1px solid #494c54; color: #aab3bf; }
.agv-sandbox-flow-list strong, .agv-sandbox-flow-list div > span { display: block; overflow-wrap: anywhere; font-size: 12px; }
.agv-sandbox-flow-icon { font-weight: 700; text-align: center; }
.agv-sandbox-flow-list .flow-completed { color: #9ad5aa; }
.agv-sandbox-flow-list .flow-running { color: #a1d6ff; border-left-color: #72b5ec; background: #364a60; }
.agv-sandbox-flow-list .flow-paused { color: #f0d27a; border-left-color: #f0d27a; }
.agv-sandbox-flow-list .flow-stopped, .agv-sandbox-flow-list .flow-blocked { color: #ffb0a7; border-left-color: #ed887e; }
.agv-sandbox-payload .agv-metrics, .agv-sandbox-flow .agv-metrics { grid-template-columns: minmax(75px, auto) minmax(0, 1fr); font-size: 12px; }
.agv-sandbox-camera { display: flex; flex-direction: column; gap: 9px; min-width: 0; padding: 10px; border: 1px solid #626772; border-radius: 5px; }
.agv-sandbox-camera legend { padding: 0 5px; }
.agv-sandbox-camera .agv-sandbox-follow { flex-direction: row; align-items: center; }
.agv-sandbox-monitor { display: flex; flex-direction: column; gap: 9px; padding: 10px; border: 1px solid #626772; border-radius: 5px; }
.agv-sandbox-monitor .agv-metrics { grid-template-columns: minmax(75px, auto) minmax(0, 1fr); font-size: 12px; }
.agv-metrics { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 7px 12px; margin: 0; }
.agv-metrics dt { font-weight: 400; color: #b4bdca; }
.agv-metrics dd { margin: 0; text-align: right; overflow-wrap: anywhere; }
@media (max-width: 850px) {
  .agv-workspace { height: clamp(420px, 70dvh, 850px); }
  .agv-load-status { display: block; margin: 4px 0 0; }
}
@media (prefers-reduced-motion: reduce) {
  .agv-sidebar-slot, .is-collapsed .agv-sidebar-slot { transition: none; }
}
</style>
