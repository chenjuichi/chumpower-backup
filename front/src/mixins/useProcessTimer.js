import { ref, nextTick } from "vue";

import { apiOperation } from './crud.js';

import { materials }  from './crud.js';

// 封裝各 API
const dialog2StartProcess = apiOperation('post', '/dialog2StartProcess');
const dialog2UpdateProcess = apiOperation('post', '/dialog2UpdateProcess');
const dialog2ToggleProcess = apiOperation('post', '/dialog2ToggleProcess');
const dialog2CloseProcess = apiOperation('post', '/dialog2CloseProcess');

const updateMaterial = apiOperation('post', '/updateMaterial');

export function useProcessTimer(getTimerRef) {
//export function useProcessTimer(timerRef) {
  // 後端資料
  const processId = ref(null);

  // 與 TimerDisplay 同步的狀態
  const isPaused  = ref(true);
  const elapsedMs = ref(0);

  let _ticker = null;
  let _lastTs = null;
  let _autoUpd = null;
  let _toggleBusy = false;
  let _updateBusy = false;

  let _frozenElapsedOnPause = null;

  const pauseTime = ref(0);   // 後端回報的總暫停秒數（可顯示用）
  const pauseCount= ref(0);   // 後端回報的暫停次數（可顯示用）
  const for_vue3_has_started =ref(false)
  const for_vue3_pause_or_start_status =ref(false)

  const materialId  = ref(0);
  const processType = ref(0);
  const userId      = ref(null);
  const assembleId  = ref(0);

  //const elapsedMs = ref(0);
  //const isPaused = ref(true);
  const hasStarted = ref(false);

  function syncToTimer() {
    const seconds = Math.floor((elapsedMs.value || 0) / 1000);
    timer()?.setState(seconds, !!isPaused.value);
  }

  function _startAutoUpdate() {
    _stopAutoUpdate();
    _autoUpd = setInterval(() => {
      // 不中斷：只要有 process 且沒暫停，就定期回寫
      if (processId.value && !isPaused.value && !_toggleBusy && !_updateBusy) {
        updateProcess().catch(err => console.error("[Timer] auto update failed:", err));
      }
    }, 5000); // 每 5 秒回寫一次；可依需要調整
  }

  function _stopAutoUpdate() {
    if (_autoUpd) clearInterval(_autoUpd);
    _autoUpd = null;
  }

  function _startLocalTicker() {
    _stopLocalTicker();
    _lastTs = Date.now();
    _ticker = setInterval(() => {
      const now = Date.now();
      const delta = now - (_lastTs || now);
      elapsedMs.value += delta;     // ✅ 就算沒有 TimerDisplay，也會自己累加
      _lastTs = now;
    }, 1000);
  }

  function _stopLocalTicker() {
    if (_ticker) clearInterval(_ticker);
    _ticker = null;
    _lastTs = null;
  }
  /*
  function timer() {
    // 每次要用時才取，避免還沒掛載時為 null
    return getTimerRef?.() || null;
  }
  */
  function timer() {
    // 每次要用時才取，避免還沒掛載時為 null
    const t = getTimerRef?.() || null;
    if (!t) return null;

    // 兩種都支援：
    // 1) 直接就是元件實例（有 resume/pause/getElapsedMs）
    // 2) 是 Vue ref 包一層（value 才是實例）
    const inst = (typeof t?.getElapsedMs === 'function' || typeof t?.resume === 'function')
      ? t
      : (t?.value ?? null);

    return inst || null;
  }

  // 給 <TimerDisplay @update:time> 綁的：每秒同步毫秒
  function onTick(ms) {
    if (isPaused.value || _toggleBusy) return;
    elapsedMs.value = Number(ms) || 0;
  }

  // 進入 dialog：後端建立/還原 + 同步 TimerDisplay
  async function startProcess(mId, pType, uId, aId=0) {
    const assemble_id = Number(aId ?? 0);
    const payload = {
      material_id: mId,
      process_type: pType,
      user_id: uId,
    };
    if (assemble_id != 0)
      payload.assemble_id = assemble_id;

    materialId.value  = mId;
    processType.value = pType;
    userId.value      = uId;
    assembleId.value  = assemble_id;

    const res  = await dialog2StartProcess(payload);
    const data = res?.data ?? res;

    // 後端回傳建議包含：process_id, elapsed_time(秒), is_paused
    processId.value = data?.process_id ?? processId.value;

    // 還原 TimerDisplay（秒 → ms）
    //const seconds   = Number(res.elapsed_time || 0);
    //const seconds = Number(res.elapsed_time ?? 0);
    const seconds = Number(data?.elapsed_time ?? 0);
    const paused = !!data?.is_paused;
    //const paused = !!res.is_paused;
    const pauseTotal  = Number(data?.pause_time ?? 0);   // 總暫停秒數

    pauseTime.value  = Number(data?.pause_time ?? 0);
    pauseCount.value = Number(data?.pause_count ?? 0);

    //elapsed_time.value = data?.elapsed_time ?? 0
    elapsedMs.value = (data?.elapsed_time ?? 0) * 1000;
    isPaused.value  = data?.is_paused ?? true;
    userId.value    = data?.started_user_id ?? uId;
    hasStarted.value = data?.has_started ?? false;

    // 先把狀態喂進子元件
    timer()?.setState(seconds, paused);
    isPaused.value = paused;

    // 若後端狀態是「暫停」，凍結當下秒數；否則清空
    _frozenElapsedOnPause = isPaused.value ? (data?.elapsed_time ?? 0) : null;

    // 用明確的 resume()/pause() 讓 UI 與本地 ticker 對齊
    if (paused) {
      timer()?.pause();
      _stopLocalTicker();
      _stopAutoUpdate();
    } else {
      await nudgeResume();
      _startLocalTicker();
      _startAutoUpdate();
    }

    console.log("🔹 後端回傳 pause_time =", pauseTotal, "秒");

    return processId.value;
  }

  // 暫停/恢復切換：不使用排隊機制，避免重複操作
  async function toggleTimer() {
    if (!processId.value || _toggleBusy || _updateBusy) return;

    _toggleBusy = true;
    _stopAutoUpdate();
    const currentProcessId = processId.value;
    const wantPause = !isPaused.value;
    let committed = false;

    try {
      const ms = timer()?.getElapsedMs?.() ?? elapsedMs.value;
      const seconds = Math.max(0, Math.floor(Number(ms) / 1000));
      const payload = {
        process_id: currentProcessId,
        is_paused: wantPause,
        ...(wantPause ? { elapsed_time: seconds } : {}),
      };

      // Process 先成功，才改畫面及 Material
      const res = await dialog2ToggleProcess(payload);
      const data = res?.data ?? res;
      if (data?.success !== true) {
        throw new Error(data?.message || data?.error || "切換計時狀態失敗");
      }
      committed = true;

      const paused = !!data.is_paused;
      const savedSeconds = Number(data.elapsed_time ?? seconds);
      isPaused.value = paused;
      elapsedMs.value = savedSeconds * 1000;
      hasStarted.value = data?.has_started ?? hasStarted.value;
      pauseTime.value = Number(data?.pause_time ?? pauseTime.value);
      pauseCount.value = Number(data?.pause_count ?? pauseCount.value);
      _frozenElapsedOnPause = paused ? savedSeconds : null;
      timer()?.setState(savedSeconds, paused);

      if (paused) {
        timer()?.pause?.();
        _stopLocalTicker();
      } else {
        await nudgeResume();
        _startLocalTicker();
      }
      for_vue3_pause_or_start_status.value = !paused;

      // Material 同步失敗不可誤判 Process 切換失敗
      try {
        if (!paused && !for_vue3_has_started.value) {
          await updateMaterial({
            id: materialId.value,
            record_name: "hasStarted",
            record_data: true,
          });
          await updateMaterial({
            id: materialId.value,
            record_name: "isOpenEmpId",
            record_data: userId.value,
          });
          await updateMaterial({
            id: materialId.value,
            record_name: "show2_ok",
            record_data: 1,
          });
          for_vue3_has_started.value = true;
        }
        await updateMaterial({
          id: materialId.value,
          record_name: "startStatus",
          record_data: !paused,
        });
        const idx = materials.value.findIndex(r => r.id === materialId.value);
        if (idx !== -1) {
          materials.value[idx] = {
            ...materials.value[idx],
            ...(!paused ? { hasStarted: true } : {}),
            startStatus: !paused,
          };
        }
      } catch (materialErr) {
        console.error("[Timer] Material 同步失敗，請檢查狀態:", materialErr);
      }
      return data;
    } catch (err) {
      console.error("[Timer] toggleTimer failed:", err);
      // HTTP 超時可能是後端已成功：不可盲目反轉狀態
      if (!committed) {
        timer()?.pause?.();
        _stopLocalTicker();
        try {
          await startProcess(
            materialId.value, processType.value, userId.value, assembleId.value
          );
        } catch (restoreErr) {
          console.error("[Timer] 後端狀態重新讀取失敗:", restoreErr);
          _stopAutoUpdate();
          isPaused.value = true;
        }
      }
      throw err;
    } finally {
      _toggleBusy = false;
      if (processId.value && !isPaused.value) _startAutoUpdate();
    }
  }

  // 週期性/關閉前更新：單一請求保護，不排隊
  async function updateProcess() {
    if (!processId.value || _toggleBusy || _updateBusy) return;
    _updateBusy = true;
    const currentProcessId = processId.value;
    const pausedAtRequest = isPaused.value;
    try {
      const ms = timer()?.getElapsedMs?.() ?? elapsedMs.value;
      const secs = pausedAtRequest && _frozenElapsedOnPause != null
        ? Number(_frozenElapsedOnPause)
        : Math.floor(Number(ms) / 1000);
      const res = await dialog2UpdateProcess({
        process_id: currentProcessId,
        elapsed_time: Math.max(0, secs),
        is_paused: pausedAtRequest,
      });
      const data = res?.data ?? res;
      if (data?.success === false) {
        throw new Error(data?.message || data?.error || "更新計時失敗");
      }
      if (_toggleBusy || currentProcessId !== processId.value ||
          pausedAtRequest !== isPaused.value) return data;
      if (data?.elapsed_time != null) {
        const serverMs = Number(data.elapsed_time) * 1000;
        if (Number.isFinite(serverMs)) elapsedMs.value = Math.max(elapsedMs.value, serverMs);
      }
      if (typeof data?.is_paused === "boolean") isPaused.value = data.is_paused;
      pauseTime.value = Number(data?.pause_time ?? pauseTime.value);
      pauseCount.value = Number(data?.pause_count ?? pauseCount.value);
      return data;
    } finally {
      _updateBusy = false;
    }
  }

  // ESC/外點關閉時使用 —— 維持「計時中」
  async function updateActiveNoPause() {
    if (isPaused.value)             // 當前其實是暫停，誤用就轉成「維持暫停」
      return updateKeepPaused();

    if (!processId.value) return;

    _frozenElapsedOnPause = null;  // ← 確認維持在跑時，不再使用凍結值

    const ms = timer()?.getElapsedMs?.() ?? elapsedMs.value;
    const res = await dialog2UpdateProcess({
      process_id: processId.value,
      elapsed_time: Math.floor(ms / 1000),
      is_paused: false,              // 強制維持運行
    });

    // 前端也保守地維持「運行中」狀態，避免重開後 UI 以為是暫停
    isPaused.value = false;
    //timer()?.resume();
    await nudgeResume();
    _startLocalTicker();
    _startAutoUpdate();
  }

  async function updateKeepPaused() {
    if (!processId.value || _toggleBusy || _updateBusy) return;
    const ms = timer()?.getElapsedMs?.() ?? elapsedMs.value;
    const secs = Math.max(0, Math.floor(Number(ms) / 1000));
    _toggleBusy = true;
    _stopAutoUpdate();
    try {
      const res = await dialog2ToggleProcess({
        process_id: processId.value,
        is_paused: true,
        elapsed_time: secs,
      });
      const data = res?.data ?? res;
      if (data?.success !== true) throw new Error(data?.message || "維持暫停失敗");
      const saved = Number(data?.elapsed_time ?? secs);
      _frozenElapsedOnPause = saved;
      elapsedMs.value = saved * 1000;
      isPaused.value = true;
      timer()?.setState(saved, true);
      timer()?.pause?.();
      _stopLocalTicker();
      pauseTime.value = Number(data?.pause_time ?? pauseTime.value);
      return data;
    } finally {
      _toggleBusy = false;
    }
  }

  async function forceResume() {
    const t = timer();
    if (!t) return;
    // 先喚醒一次
    t.resume?.();
    // 若元件需要 start() 才真正跑，補打一槍
    if (t.start && (t.isRunning === false || typeof t.isRunning === 'undefined')) {
      t.start?.();
    }
  }

  async function nudgeResume() {
    // 有些元件第一次 resume 還沒掛到 raf，用 nextTick/微延遲再喚一次
    await nextTick();
    await forceResume();
    setTimeout(() => { forceResume(); }, 0);
  }

  // 結束（關閉 dialog 時用）
  async function closeProcess(extra = {}) {
    if (!processId.value) {
      return {  success: false,
                message: 'no process'
      };
    }

    _frozenElapsedOnPause = null;  // 這筆作業收掉，清乾淨

    const live = timer()?.getElapsedMs?.();
    const ms = (live ?? elapsedMs.value ?? 0);

    // 先停本地 ticker + 自動回寫
    _stopLocalTicker();
    _stopAutoUpdate();

    // 先停表（視覺）
    timer()?.pause();
    isPaused.value = true;

    console.log("processId.value:", processId.value)
    const closingProcessId = processId.value;

    // 通知後端關閉
    const payload = {
      // 先展開 extra
      ...extra,
      // 再覆蓋為正確值（確保不被 extra 蓋掉）
      process_id: closingProcessId,
      elapsed_time: Math.floor(ms / 1000),
    }
    const res = await dialog2CloseProcess(payload)
    const data = res?.data ?? res;

    // 後端沒有成功時，不要假裝已關閉, 20260727 add
    if (data?.success !== true) {
      return {
        success: false,
        message: data?.message || 'process close failed',
        process_id: closingProcessId
      };
    }

    // 視覺重置（可選）
    timer()?.reset();

    processId.value = null;
    elapsedMs.value = 0;

    isPaused.value = true;  // 20260727 add

    const pauseTotal = Number(data?.pause_time ?? 0);
    console.log("🔸 累計暫停時間:", pauseTotal, "秒");

    pauseTime.value  = Number(data?.pause_time ?? pauseTime.value);
    pauseCount.value = Number(data?.pause_count ?? pauseCount.value);

    // 20260727 add
    return {
      success: true,
      process_id: closingProcessId,
      end_time: data?.end_time,
      elapsed_time: data?.elapsed_time
    };
  }

  // 👉 新增：釋放資源
  function dispose() {
    try { timer()?.pause?.(); } catch (e) {}
    _stopLocalTicker();
    _stopAutoUpdate();
  }

    return {
      // 狀態
      processId,
      isPaused,
      elapsedMs,
      pauseTime,
      pauseCount,

      for_vue3_has_started,
      for_vue3_pause_or_start_status,

      materialId,
      processType,
      userId,
      assembleId,

      hasStarted,

      // 提供給 <TimerDisplay @update:time>
      onTick,
      // 動作
      startProcess,
      toggleTimer,
      updateProcess,
      closeProcess,

      updateActiveNoPause,
      updateKeepPaused,
      nudgeResume,

      dispose,
    };
  }

