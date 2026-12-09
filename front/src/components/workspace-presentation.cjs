'use strict';
// Display text only. This module neither validates nor authorizes a mode change.
const modes=Object.freeze({
 LEGACY:Object.freeze({label:'原 AGV 控制',description:'既有控制面板、3D 場景與效率看板',icon:'01'}),
 SIMULATION:Object.freeze({label:'搬運模擬',description:'觀看搬運動畫與唯讀任務 Dashboard',icon:'02'}),
 MES_MONITOR:Object.freeze({label:'MES 即時監控',description:'唯讀監控介面，目前尚未接入資料',icon:'03'})
});
const reasons=Object.freeze({
 UNKNOWN_LIFECYCLE_SOURCE:'生命週期資料不完整，無法確認是否可離開。',MODELS_LOADING:'3D 模型仍在載入，請稍候再檢查。',MODEL_READINESS_LOST:'模型就緒資訊已失效，禁止切換。',ACTIVE_ROUTE_OR_QUEUE:'AGV 任務或佇列尚未結束。',PAUSED_UNFINISHED_ROUTE:'暫停中的任務仍未完成，不能直接離開。',LIFT_NOT_VERIFIED:'尚無法確認 Lift 的實際高度。',LIFT_NOT_ZERO:'Lift 尚未歸零，請先使用原控制面板完成歸零。',ASYNC_WORK_PENDING:'背景作業尚未完成，請稍候再檢查。',PENDING_SYNC:'移動、旋轉或控制操作正在處理。',PENDING_CARGO:'貨物取卸動作尚未完成。',PENDING_PENDINGCARGO:'仍有待處理的貨物動作。',PENDING_CARRIEDCARGO:'AGV 仍附著貨物，不能直接離開。',PENDING_AUTOMATICCARGO:'自動取卸貨流程尚未結束。',PENDING_RECOVERY:'仍有中斷作業需要處理，不能直接離開。',PENDING_QUEUEAWAITING:'佇列仍在等待任務結果。',PENDING_QUEUECONTEXT:'佇列執行上下文尚未結束。',PENDING_HISTORY:'仍有未結束或未確認的執行紀錄。',PENDING_RACKPROTECTION:'貨架控制保護尚未解除。',PENDING_LAYOUT:'場景配置作業仍在處理。',PENDING_SANDBOX:'Sandbox 尚有未完成或未確認的動作。',PENDING_PREVIEW:'請先關閉效率看板或結束預覽、拖曳操作。',PENDING_AUDIO:'提示音或語音作業尚未完成。',LEGACY_ERROR:'原 AGV 控制發生錯誤，目前禁止切換。',UNKNOWN_LEGACY_BRIDGE:'尚無法取得可信的原控制狀態。',LEAVE_REVALIDATION_FAILED:'離場前再次檢查未通過，切換已取消。',CLEANUP_NOT_CONFIRMED:'尚未確認資源清理完成，不能進入其他模式。',LEAVE_EXCEPTION:'切換過程發生異常，已保留阻擋。',LEAVE_PENDING:'正在重新確認本次離場條件。',LEAVE_APPROVED:'本次離場握手已核准，仍須等候清理完成。',UNMOUNTING:'正在卸載原控制場景。',UNMOUNTED:'原控制場景已完成卸載。',LEAVE_FAILED:'離場未完成，目前禁止切換。'
});
function describeReason(code){return reasons[code]||'有未辨識的阻擋資訊，禁止切換；請展開技術資訊查看。';}
function buildPresentation({mode,switchStatus,snapshot,blockedReasons=[],switching=false,leaveFailed=false}){
 let title='選擇工作模式',detail='請選擇下方模式。切換僅適用於視覺模擬元件，不代表實體設備已安全停車。',tone='neutral';
 if(leaveFailed||switchStatus==='LEGACY_LEAVE_FAILED'){title='切換未完成，已保留阻擋';detail='未確認離場或清理成功，不能進入其他模式。請查看下方原因與技術資訊。';tone='danger';}
 else if(switchStatus==='LEGACY_CLEANUP_PENDING'){title='正在清理原控制場景';detail='請等候實際清理完成；目前尚未進入目標模式。';tone='busy';}
 else if(switching){title='正在處理模式切換';detail='請稍候，避免重複操作。';tone='busy';}
 else if(mode==='SIMULATION'){title='搬運模擬已開啟';detail='資料來自本機展示模型，不是實體 AGV 遙測。';tone='info';}
 else if(mode==='MES_MONITOR'){title='MES 尚未接入資料';detail='維持 NO_DATA；沒有連線，也不會用模擬資料補上缺漏。';tone='neutral';}
 else if(mode==='LEGACY'){
  const status=snapshot?.status;
  const text={LOADING:['原控制場景載入中','請等候模型與背景作業完成後，再重新檢查。','busy'],RUNNING:['AGV 任務執行中，暫時無法切換','請先在原控制面板完成任務；本介面不會強制停止或解除保護。','warning'],PAUSED:['任務暫停中，無法切換','暫停仍保留未完成任務，請先依原控制流程處理。','warning'],TRANSITIONING:['正在處理狀態轉換','目前仍有未完成作業，請依下方原因處理後重新檢查。','warning'],UNKNOWN:['狀態未確認，禁止切換','目前缺少可信資訊，不能假定任務已停止或 Lift 已歸零。','danger'],ERROR:['原控制狀態異常，禁止切換','請先確認錯誤與未完成作業；不會自動解除保護。','danger']};
  if(status==='IDLE'&&snapshot.canRequestLeave===true){title='可申請安全切換';detail='原控制目前符合離場申請條件，選擇其他模式後仍會執行原有離場握手。';tone='ready';}
  else if(text[status]){[title,detail,tone]=text[status];}
  else {title='目前仍無法切換';detail='請重新檢查原控制狀態，並查看阻擋原因。';tone='warning';}
 }
 return Object.freeze({title,detail,tone,currentLabel:modes[mode]?.label||'尚未選擇',reasonTexts:Object.freeze([...new Set(blockedReasons.map(describeReason))])});
}
module.exports=Object.freeze({modes,describeReason,buildPresentation});
