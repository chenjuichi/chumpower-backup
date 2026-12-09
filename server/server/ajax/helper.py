import datetime
from datetime import datetime as dt
from datetime import datetime, timedelta

from sqlalchemy import func, or_

from database.p_tables import P_Part
from database.tables import Material, Assemble, Process, Session
from database.tables import default_process_steps

from zoneinfo import ZoneInfo


# ------------------------------------------------------------------


TPE = ZoneInfo("Asia/Taipei")


def fmt_hhmmss(seconds: int):
    seconds = max(0, int(seconds or 0))
    h, r = divmod(seconds, 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def parse_dt_maybe_aw2(value):

    # 把 value(可能是 str/datetime/None) 轉成 Asia/Taipei 的 aware datetime。
    # 若無法解析回傳 None。

    if value in (None, "", "None"):
        return None

    parsed_dt = None

    # 已是 datetime
    if isinstance(value, dt):
        parsed_dt = value
    else:
        s = str(value).strip()

        # 常見格式先試
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
        ):
            try:
                parsed_dt = dt.strptime(s, fmt)
                break
            except ValueError:
                pass

        # 仍然不行再用 dateutil
        if parsed_dt is None:
            try:
                from dateutil import parser as dateparser
                parsed_dt = dateparser.parse(s)
            except Exception:
                return None

    # 補上/轉成 TPE 時區
    if parsed_dt.tzinfo is None:
        return parsed_dt.replace(tzinfo=TPE)
    else:
        return parsed_dt.astimezone(TPE)


def parse_dt_maybe_aw(value):

    # 把 value(可能是 str/datetime/None) 轉成 Asia/Taipei 的 aware datetime。
    # 若無法解析回傳 None。

    if value in (None, "", "None"):
        return None

    # 已是 datetime
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value).strip()
        dt = None

        # 常見格式先試
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
        ):
            try:
                dt = datetime.strptime(s, fmt)
                break
            except ValueError:
                pass

        # 仍然不行再用 dateutil
        if dt is None:
            try:
                from dateutil import parser as dateparser
                dt = dateparser.parse(s)
            except Exception:
                return None

    # 補上/轉成 TPE 時區
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TPE)
    else:
        return dt.astimezone(TPE)


def parse_dt_maybe(v):
    # 把 v 轉成 datetime；
    # 支援 'YYYY-MM-DD HH:MM:SS[.ffffff]'、'YYYY-MM-DDTHH:MM:SS[.ffffff]'、結尾 'Z'。失敗回 None。

    if not v:
        return None
    if isinstance(v, datetime):
        return v
    s = str(v).strip().replace('T', ' ')
    if s.endswith('Z'):
        s = s[:-1]  # 你資料看起來沒時區，先移除 'Z'
    try:
        return datetime.fromisoformat(s)  # 可吃微秒
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def normalize_create_at(raw):

    # 把前端丟來的 create_at 正常化成 datetime 物件：
    # - 若本來就是 datetime → 直接回傳
    # - 若是 timestamp(int/float) → 轉成 datetime
    # - 若是字串 → 嘗試用幾種格式解析（含 'Tue, 18 Nov 2025 13:11:52 GMT'）

    if raw is None:
        return None

    # 已經是 datetime.datetime，就直接用
    if isinstance(raw, dt):
        return raw

    # 若是 timestamp（秒或毫秒）
    if isinstance(raw, (int, float)):
        ts = raw / 1000.0 if raw > 10**10 else raw
        return dt.fromtimestamp(ts)

    # 若是字串
    if isinstance(raw, str):
        txt = raw.strip()
        if not txt:
            return None

        # 1) 先試 RFC 1123 / HTTP Date 格式: "Tue, 18 Nov 2025 13:11:52 GMT"
        try:
            # 注意：這個格式完全符合你 log 看到的字串
            return dt.strptime(txt, "%a, %d %b %Y %H:%M:%S GMT")
        except ValueError:
            pass

        # 2) 再試 ISO 格式（2025-11-18T13:11:52 或 2025-11-18 13:11:52）
        try:
            return dt.fromisoformat(txt.replace('Z', ''))
        except ValueError:
            pass

        # 3) 其它常見格式（看你 DB 實際有沒有用到）
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
        ):
            try:
                return dt.strptime(txt, fmt)
            except ValueError:
                continue

        # 4) 有小數秒的情況：2025-11-18 13:11:52.123456
        try:
            base, _, _ = txt.partition(".")
            return dt.strptime(base, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass

        raise ValueError(f"無法解析 create_at 字串格式: {txt}")

    # 其它型態不支援
    raise TypeError(f"不支援的 create_at 型態: {type(raw)}")


def safe_str(v, default=''):
  try:
      return '' if v is None else str(v)
  except Exception:
      return default


def _checked_ids(process_steps, group_name):
    return [
        int(x.get("id"))
        for x in (process_steps or {}).get(group_name, [])
        if x.get("checked") and not x.get("deleted", False) and x.get("id") is not None
    ]


def release_b109_batch_to_b110(session, material_id):

    # B109 組裝批次釋放到 B110 檢驗。
    #
    # 規則：
    # 1. 只看 process_steps['assemble'] 目前 checked 的組裝工序。
    # 2. 每個 schedule_id 取最大可釋放數量，避免剩餘補工序 0 擋住 min。
    # 3. release_qty = 各組裝工序可釋放數量的最小值。
    # 4. release_qty > 0 時，依 process_steps['check'] 建立 B110 批次檢驗列。
    # 5. 原始 B110 只當 template，不顯示在 Begin。
    # 6. B109 total_ask_qty_end 作為「已釋放到 B110 的數量」。

    def safe_str(v):
        try:
            return "" if v is None else str(v).strip()
        except Exception:
            return ""

    material = session.query(Material).filter(Material.id == material_id).first()
    if not material:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "message": "material not found"
        }

    process_steps = material.process_steps or default_process_steps()

    assemble_ids = _checked_ids(process_steps, "assemble")
    check_ids = _checked_ids(process_steps, "check")

    if not assemble_ids:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "message": "no assemble steps"
        }

    if not check_ids:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "message": "no check steps"
        }

    # ------------------------------------------------------------
    # 1) 只抓有完成 Process 的 B109 rows
    # ------------------------------------------------------------
    b109_rows = (
        session.query(Assemble)
        .join(Process, Process.assemble_id == Assemble.id)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == "B109")
        .filter(Assemble.schedule_id.isnot(None))
        .filter(Assemble.schedule_id > 0)
        .filter(Process.material_id == material_id)
        .filter(Process.process_type == 21)
        .filter(Process.has_started.is_(True))
        .filter(Process.end_time.isnot(None))
        .filter(Process.end_time != "")
        .group_by(Assemble.id)
        .order_by(Assemble.schedule_id.asc(), Assemble.id.asc())
        .all()
    )

    print(
        "b109_rows:",
        [(r.id, r.schedule_id, r.must_receive_qty, r.total_ask_qty_end, r.reason) for r in b109_rows]
    )

    if not b109_rows:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "message": "no B109 rows"
        }

    #
    # ✅ 只要還有任何 B109 未完成，就不能釋放 B110
    # 包含 a1[組裝]-異常
    remaining_b109_not_done = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == "B109")
        .filter(Assemble.process_step_code > 0)
        .filter(Assemble.schedule_id.isnot(None))
        .filter(Assemble.schedule_id > 0)
        .filter(or_(Assemble.reason.is_(None), Assemble.reason != "B109_RELEASED"))
        .all()
    )

    if remaining_b109_not_done:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "remaining_b109_ids": [r.id for r in remaining_b109_not_done],
            "message": "B109 still active, do not release B110"
        }

    # ------------------------------------------------------------
    # 異常返工：B109[異常] 完成後，只釋放它自己的 B110[異常]
    # 不要走一般 B109_RELEASE_BATCH 建立新 B110
    # ------------------------------------------------------------
    abnormal_b109_ids = [
        int(r.id)
        for r in b109_rows
        if safe_str(getattr(r, "reason", "")) == "異常返工"
    ]

    if abnormal_b109_ids:
        abnormal_b110_rows = (
            session.query(Assemble)
            .filter(Assemble.material_id == material_id)
            .filter(Assemble.work_num == "B110")
            .filter(Assemble.is_copied_from_id.in_(abnormal_b109_ids))
            .filter(Assemble.reason == "異常返工")
            .filter(Assemble.process_step_code > 0)
            .all()
        )

        if abnormal_b110_rows:
            created_ids = []

            for row in abnormal_b110_rows:
                row.isAssembleStationShow = True
                row.isWarehouseStationShow = False
                row.input_disable = False
                row.input_end_disable = False
                row.input_allOk_disable = False
                row.input_abnormal_disable = False
                row.show1_ok = 1
                row.show2_ok = 5
                row.show3_ok = 5
                row.reason = "異常返工"
                created_ids.append(row.id)

            for row in b109_rows:
                if int(row.id) in abnormal_b109_ids:
                    row.process_step_code = 0
                    row.isAssembleStationShow = False
                    row.input_disable = True
                    row.input_end_disable = True
                    row.input_abnormal_disable = True

            material.isAssembleStation3TakeOk = False

            return {
                "released": True,
                "release_qty": sum(int(r.must_receive_qty or 0) for r in abnormal_b110_rows),
                "created_ids": created_ids,
                "updated_b109_ids": abnormal_b109_ids,
                "message": "released abnormal B109 to abnormal B110"
            }
    #

    # ------------------------------------------------------------
    # 2) 計算每個 schedule_id 可釋放數量
    # ------------------------------------------------------------
    available_by_schedule = {}

    for row in b109_rows:
        sid = int(row.schedule_id or 0)

        if sid not in assemble_ids:
            continue

        done_qty = (
            session.query(func.coalesce(func.sum(Process.process_work_time_qty), 0))
            .filter(Process.material_id == material_id)
            .filter(Process.assemble_id == row.id)
            .filter(Process.process_type == 21)
            .filter(Process.has_started.is_(True))
            .filter(Process.end_time.isnot(None))
            .filter(Process.end_time != "")
            .scalar()
        ) or 0

        done_qty = int(done_qty or 0)

        released_qty = int(getattr(row, "total_ask_qty_end", 0) or 0)

        # ⭐ 原始排程的 total_ask_qty_end 可能是 1，不代表已釋放
        if safe_str(getattr(row, "reason", "")) != "B109_RELEASED":
            released_qty = 0

        available_qty = max(0, done_qty - released_qty)

        available_by_schedule[sid] = max(
            int(available_by_schedule.get(sid, 0) or 0),
            available_qty
        )

    if any(int(available_by_schedule.get(sid, 0) or 0) <= 0 for sid in assemble_ids):
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "available_by_schedule": available_by_schedule,
            "message": "no releasable B109 batch"
        }

    release_qty = min(int(available_by_schedule[sid] or 0) for sid in assemble_ids)

    if release_qty <= 0:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "available_by_schedule": available_by_schedule,
            "message": "release_qty <= 0"
        }

    # ------------------------------------------------------------
    # 3) 關掉原始 B110 template rows
    #    原始 B110 不應顯示在 Begin，只保留當 template
    # ------------------------------------------------------------
    original_b110_rows = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == "B110")
        #.filter(Assemble.reason != "B109_RELEASE_BATCH")
        .filter(or_(
            Assemble.reason.is_(None),
            Assemble.reason == "",
            ~Assemble.reason.in_(["B109_RELEASE_BATCH", "異常返工"])
        ))
        .all()
    )

    for row in original_b110_rows:
        row.process_step_code = 0
        row.isAssembleStationShow = False
        row.input_disable = True
        row.input_end_disable = True
        row.input_abnormal_disable = True

    # ------------------------------------------------------------
    # 4) 找 B110 template
    # ------------------------------------------------------------
    b110_template = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == "B110")
        .order_by(Assemble.id.asc())
        .first()
    )

    if not b110_template:
        b110_template = b109_rows[0]

    now_str_value = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    #
    # ------------------------------------------------------------
    # 4-1) 避免重複建立同一批 B110
    # 同 material + B109_RELEASE_BATCH + release_qty + schedule_id 已存在
    # 就直接回傳，不再新增 20/35/15 重複批次
    # ------------------------------------------------------------
    existed_b110_rows = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == "B110")
        .filter(Assemble.reason == "B109_RELEASE_BATCH")
        .filter(Assemble.must_receive_qty == release_qty)
        .filter(Assemble.schedule_id.in_(check_ids))
        .all()
    )

    existed_sids = {int(r.schedule_id or 0) for r in existed_b110_rows}
    if all(int(sid) in existed_sids for sid in check_ids):
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [r.id for r in existed_b110_rows],
            "available_by_schedule": available_by_schedule,
            "message": f"B110 batch qty={release_qty} already exists, skip duplicate"
        }
    #

    # ------------------------------------------------------------
    # 5) 建立 B110 批次檢驗 rows
    # ------------------------------------------------------------
    created_ids = []
    base_new_row = None

    for sid in check_ids:
        new_row = Assemble(
            material_id=material.id,
            material_num=material.material_num,
            material_comment=material.material_comment,

            seq_num=getattr(b110_template, "seq_num", 20) or 20,
            work_num="B110",
            process_step_code=2,

            Incoming1_Abnormal=getattr(b110_template, "Incoming1_Abnormal", "") or "",

            must_receive_qty=release_qty,
            ask_qty=release_qty,
            total_ask_qty=release_qty,
            total_ask_qty_end=0,
            must_receive_end_qty=release_qty,

            abnormal_qty=0,
            user_id="",
            writer_id=None,
            write_date=None,

            good_qty=0,
            total_good_qty=0,
            non_good_qty=0,
            meinh_qty=0,
            completed_qty=0,
            total_completed_qty=0,
            allOk_qty=0,

            reason="B109_RELEASE_BATCH",
            confirm_comment="",
            is_assemble_ok=0,

            currentStartTime=None,
            currentEndTime=None,

            input_disable=False,
            input_end_disable=False,
            input_allOk_disable=False,
            input_abnormal_disable=False,

            isAssembleStationShow=True,
            isWarehouseStationShow=False,

            alarm_enable=True,
            alarm_message="",

            isAssembleFirstAlarm=True,
            isAssembleFirstAlarm_message="",
            isAssembleFirstAlarm_qty=0,

            whichStation=getattr(material, "whichStation", 2) or 2,

            show1_ok=1,
            show2_ok=5,
            show3_ok=5,

            update_time=now_str_value,
            create_at=now_str_value,

            schedule_id=sid,
            is_copied_from_id=base_new_row.id if base_new_row else None,
        )

        session.add(new_row)
        session.flush()

        if base_new_row is None:
            base_new_row = new_row

        created_ids.append(new_row.id)

    # ------------------------------------------------------------
    # 6) 回寫 B109 已釋放數量，並關閉已完成/已釋放的 B109
    # ------------------------------------------------------------
    updated_b109_ids = []

    for row in b109_rows:
        sid = int(row.schedule_id or 0)

        if sid not in assemble_ids:
            continue

        done_qty = (
            session.query(func.coalesce(func.sum(Process.process_work_time_qty), 0))
            .filter(Process.material_id == material_id)
            .filter(Process.assemble_id == row.id)
            .filter(Process.process_type == 21)
            .filter(Process.has_started.is_(True))
            .filter(Process.end_time.isnot(None))
            .filter(Process.end_time != "")
            .scalar()
        ) or 0

        done_qty = int(done_qty or 0)

        released_qty = int(getattr(row, "total_ask_qty_end", 0) or 0)

        if safe_str(getattr(row, "reason", "")) != "B109_RELEASED":
            released_qty = 0

        available_qty = max(0, done_qty - released_qty)

        if available_qty < release_qty:
            continue

        row.total_ask_qty_end = released_qty + release_qty
        row.reason = "B109_RELEASED"

        updated_b109_ids.append(row.id)

        if done_qty <= int(row.total_ask_qty_end or 0):
            row.process_step_code = 0
            row.isAssembleStationShow = False
            row.input_disable = True
            row.input_end_disable = True
            row.input_abnormal_disable = True

            # ⭐ 同 schedule_id 的剩餘補工序 row 一起關掉
            sibling_rows = (
                session.query(Assemble)
                .filter(Assemble.material_id == material_id)
                .filter(Assemble.work_num == "B109")
                .filter(Assemble.schedule_id == row.schedule_id)
                .filter(Assemble.id != row.id)
                .filter(Assemble.process_step_code > 0)
                .all()
            )

            for sib in sibling_rows:
                sib.process_step_code = 0
                sib.isAssembleStationShow = False
                sib.input_disable = True
                sib.input_end_disable = True
                sib.input_abnormal_disable = True
                sib.reason = "B109_RELEASED"

    material.isAssembleStation3TakeOk = False

    return {
        "released": True,
        "release_qty": release_qty,
        "created_ids": created_ids,
        "updated_b109_ids": updated_b109_ids,
        "available_by_schedule": available_by_schedule,
        "message": f"released B109 batch qty={release_qty} to B110"
    }


def sync_assemble_schedule_rows(session, material_id, process_steps, qty=None):
    material = session.query(Material).filter(Material.id == material_id).first()
    if not material:
        print("material not found:", material_id)
        return

    process_steps = process_steps or default_process_steps()

    all_rows = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .all()
    )

    def get_base_by_work_num(work_num):
        for row in all_rows:
            if row.is_copied_from_id is None and (row.work_num or '').strip() == work_num:
                return row
        return None

    def get_any_template_base():
        for row in all_rows:
            if row.is_copied_from_id is None:
                return row
        return all_rows[0] if all_rows else None

    def build_base_row_from_template(template, work_num, process_step_code):
        new_base = Assemble(
            material_id=material.id,
            material_num=material.material_num,
            material_comment=material.material_comment,
            seq_num=getattr(template, 'seq_num', 10) if template else 10,
            work_num=work_num,
            process_step_code=process_step_code,
            Incoming1_Abnormal=getattr(template, 'Incoming1_Abnormal', '') if template else '',
            must_receive_qty=getattr(template, 'must_receive_qty', material.delivery_qty or 0) if template else (material.delivery_qty or 0),
            ask_qty=getattr(template, 'ask_qty', material.delivery_qty or 0) if template else (material.delivery_qty or 0),
            total_ask_qty=getattr(template, 'total_ask_qty', material.delivery_qty or 0) if template else (material.delivery_qty or 0),
            total_ask_qty_end=getattr(template, 'total_ask_qty_end', 0) if template else 0,
            must_receive_end_qty=getattr(template, 'must_receive_end_qty', material.delivery_qty or 0) if template else (material.delivery_qty or 0),
            abnormal_qty=getattr(template, 'abnormal_qty', 0) if template else 0,
            user_id=getattr(template, 'user_id', material.isOpenEmpId) if template else material.isOpenEmpId,
            writer_id=getattr(template, 'writer_id', None) if template else None,
            write_date=getattr(template, 'write_date', None) if template else None,
            good_qty=getattr(template, 'good_qty', 0) if template else 0,
            total_good_qty=getattr(template, 'total_good_qty', 0) if template else 0,
            non_good_qty=getattr(template, 'non_good_qty', 0) if template else 0,
            meinh_qty=getattr(template, 'meinh_qty', 0) if template else 0,
            completed_qty=getattr(template, 'completed_qty', 0) if template else 0,
            total_completed_qty=getattr(template, 'total_completed_qty', 0) if template else 0,
            allOk_qty=getattr(template, 'allOk_qty', 0) if template else 0,
            reason='',
            confirm_comment=getattr(template, 'confirm_comment', '') if template else '',
            is_assemble_ok=getattr(template, 'is_assemble_ok', 0) if template else 0,
            currentStartTime=None,
            currentEndTime=None,
            input_disable=True,
            input_end_disable=True,
            input_allOk_disable=True,
            input_abnormal_disable=True,
            isAssembleStationShow=False,
            isWarehouseStationShow=False,
            alarm_enable=getattr(template, 'alarm_enable', 1) if template else 1,
            alarm_message=getattr(template, 'alarm_message', '') if template else '',
            isAssembleFirstAlarm=getattr(template, 'isAssembleFirstAlarm', 1) if template else 1,
            isAssembleFirstAlarm_message=getattr(template, 'isAssembleFirstAlarm_message', '') if template else '',
            isAssembleFirstAlarm_qty=getattr(template, 'isAssembleFirstAlarm_qty', 0) if template else 0,
            whichStation=getattr(template, 'whichStation', material.whichStation) if template else material.whichStation,
            show1_ok=0,
            show2_ok=0,
            show3_ok=0,
            schedule_id=None,
            is_copied_from_id=None
        )
        session.add(new_base)
        session.flush()
        return new_base

    def close_schedule_row(row):
        row.schedule_id = None
        row.process_step_code = 0
        row.isAssembleStationShow = False
        row.isWarehouseStationShow = False
        row.input_disable = True
        row.input_end_disable = True
        row.input_allOk_disable = True
        row.input_abnormal_disable = True
        row.show1_ok = 0
        row.show2_ok = 0
        row.show3_ok = 0
        row.must_receive_qty = 0
        row.ask_qty = 0
        row.total_ask_qty = 0
        row.must_receive_end_qty = 0
        row.total_ask_qty_end = 0
        row.currentStartTime = None
        row.currentEndTime = None

    def apply_schedule_row(row, sid, process_step_code, base_qty, work_num, base):
        row.schedule_id = sid
        row.process_step_code = process_step_code
        row.work_num = work_num
        row.material_num = base.material_num
        row.material_comment = base.material_comment
        row.seq_num = base.seq_num

        row.input_disable = False
        row.input_end_disable = False
        row.input_allOk_disable = False
        row.input_abnormal_disable = False

        row.isAssembleStationShow = True
        row.isWarehouseStationShow = False

        row.show1_ok = 1
        if work_num == "B110":
            row.show2_ok = 5
            row.show3_ok = 5
        else:
            row.show2_ok = 3
            row.show3_ok = 3

        row.must_receive_qty = base_qty
        row.ask_qty = base_qty
        #row.total_ask_qty = base_qty
        # total_ask_qty 不做累加，永遠等於本列 ask_qty
        row.total_ask_qty = row.ask_qty
        row.must_receive_end_qty = base_qty

        if qty is not None and qty != '':
            row.abnormal_qty = int(base_qty or 0)
            row.reason = '異常返工'
        else:
            if row.reason == '異常返工':
                row.reason = ''

    def ensure_base_row(work_num, process_step_code, target_steps):
        if work_num == 'B109':
            process_type = 21
        elif work_num == 'B110':
            process_type = 22
        else:
            process_type = None

        completed_schedule_ids = set()

        if process_type:
            completed_schedule_ids = {
                int(r[0])
                for r in (
                    session.query(Assemble.schedule_id)
                    .join(Process, Process.assemble_id == Assemble.id)
                    .filter(Assemble.material_id == material_id)
                    .filter(Assemble.work_num == work_num)
                    .filter(Assemble.schedule_id.isnot(None))
                    .filter(Process.process_type == process_type)
                    .filter(Process.has_started.is_(True))
                    .filter(Process.end_time.isnot(None))
                    .filter(Process.end_time != '')
                    .all()
                )
                if r[0] is not None
            }

        checked_ids = [
            int(x.get('id'))
            for x in (target_steps or [])
            if (
                x.get('checked')
                and not x.get('deleted', False)
                and x.get('id') is not None
                and int(x.get('id')) not in completed_schedule_ids
            )
        ]

        print("sync schedule:", material_id, work_num, checked_ids)

        base = get_base_by_work_num(work_num)

        if not base and checked_ids:
            template = get_any_template_base()
            base = build_base_row_from_template(template, work_num, process_step_code)
            all_rows.append(base)

        if not base:
            return

        base_qty = (
            qty
            or material.total_delivery_qty
            or material.delivery_qty
            or material.material_qty
            or 0
        )
        base_qty = int(base_qty or 0)

        schedule_rows = (
            session.query(Assemble)
            .filter(Assemble.material_id == material_id)
            .filter(Assemble.work_num == work_num)
            .filter(or_(Assemble.reason.is_(None), Assemble.reason != '異常返工'))
            .order_by(Assemble.id)
            .all()
        )

        usable_rows = [base] + [r for r in schedule_rows if r.id != base.id]

        for idx, sid in enumerate(checked_ids):
            if idx < len(usable_rows):
                row = usable_rows[idx]
            else:
                row = Assemble(
                    material_id=base.material_id,
                    material_num=base.material_num,
                    material_comment=base.material_comment,
                    seq_num=base.seq_num,
                    work_num=base.work_num,
                    process_step_code=base.process_step_code,
                    Incoming1_Abnormal=base.Incoming1_Abnormal,
                    must_receive_qty=base.must_receive_qty,
                    ask_qty=base.ask_qty,
                    total_ask_qty=base.total_ask_qty,
                    total_ask_qty_end=base.total_ask_qty_end,
                    must_receive_end_qty=base.must_receive_end_qty,
                    abnormal_qty=base.abnormal_qty,
                    user_id=base.user_id,
                    writer_id=base.writer_id,
                    write_date=base.write_date,
                    good_qty=base.good_qty,
                    total_good_qty=base.total_good_qty,
                    non_good_qty=base.non_good_qty,
                    meinh_qty=base.meinh_qty,
                    completed_qty=base.completed_qty,
                    total_completed_qty=base.total_completed_qty,
                    allOk_qty=base.allOk_qty,
                    reason='',
                    confirm_comment=base.confirm_comment,
                    is_assemble_ok=base.is_assemble_ok,
                    currentStartTime=None,
                    currentEndTime=None,
                    input_disable=False,
                    input_end_disable=False,
                    input_allOk_disable=False,
                    input_abnormal_disable=False,
                    isAssembleStationShow=True,
                    isWarehouseStationShow=False,
                    alarm_enable=base.alarm_enable,
                    alarm_message=base.alarm_message,
                    isAssembleFirstAlarm=base.isAssembleFirstAlarm,
                    isAssembleFirstAlarm_message=base.isAssembleFirstAlarm_message,
                    isAssembleFirstAlarm_qty=base.isAssembleFirstAlarm_qty,
                    whichStation=base.whichStation,
                    show1_ok=1,
                    show2_ok=5 if work_num == "B110" else 3,
                    show3_ok=5 if work_num == "B110" else 3,
                    schedule_id=sid,
                    is_copied_from_id=base.id
                )
                session.add(row)
                session.flush()
                usable_rows.append(row)

            apply_schedule_row(row, sid, process_step_code, base_qty, work_num, base)

        for row in usable_rows[len(checked_ids):]:
            close_schedule_row(row)

    ensure_base_row(
        work_num='B109',
        process_step_code=3,
        target_steps=process_steps.get('assemble', [])
    )

    ensure_base_row(
        work_num='B110',
        process_step_code=2,
        target_steps=process_steps.get('check', [])
    )


def to_int(v, default=0):
    try:
        return int(v or default)
    except Exception:
        return default


"""
def mark_assemble_finished(row, qty=None):
    done_qty = to_int(qty)

    if done_qty <= 0:
        done_qty = to_int(row.completed_qty)

    if done_qty <= 0:
        done_qty = to_int(row.must_receive_end_qty or row.ask_qty)

    row.process_step_code = 0
    row.completed_qty = done_qty
    row.total_completed_qty = done_qty
    row.allOk_qty = done_qty

    if not row.currentEndTime:
        row.currentEndTime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    row.input_disable = True
    row.input_end_disable = True
    row.input_abnormal_disable = True

    return done_qty
"""
# 20261117版
def mark_assemble_finished(row, qty=None, preserve_totals=False):
    done_qty = to_int(qty)

    if done_qty <= 0:
        done_qty = to_int(row.completed_qty)

    if done_qty <= 0:
        done_qty = to_int(
            row.must_receive_end_qty or row.ask_qty
        )

    row.process_step_code = 0
    row.completed_qty = done_qty

    # B110 的累計量由 updateTable 負責
    if not preserve_totals:
        row.total_completed_qty = done_qty
        row.allOk_qty = done_qty

    if not row.currentEndTime:
        row.currentEndTime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    row.input_disable = True
    row.input_end_disable = True
    row.input_abnormal_disable = True

    return done_qty
#

def count_running_process(session, assemble_ids, process_type):
    if not assemble_ids:
        return 0

    return (
        session.query(Process)
        .filter(Process.assemble_id.in_(assemble_ids))
        .filter(Process.process_type == process_type)
        .filter(Process.has_started.is_(True))
        .filter(Process.begin_time.isnot(None))
        .filter(Process.begin_time != '')
        .filter(or_(
            Process.end_time.is_(None),
            Process.end_time == ''
        ))
        .count()
    )


def mark_waiting_send(material_record, assemble_record, qty):
    assemble_record.isAssembleStationShow = True
    assemble_record.isWarehouseStationShow = False

    assemble_record.show1_ok = 1
    assemble_record.show2_ok = 9
    assemble_record.show3_ok = 9

    assemble_record.input_disable = True
    assemble_record.input_end_disable = True
    assemble_record.input_abnormal_disable = True
    assemble_record.input_allOk_disable = False

    material_record.isAssembleStationShow = True
    material_record.isAssembleStation3TakeOk = True
    material_record.whichStation = 2
    material_record.show1_ok = 3
    material_record.show2_ok = 9
    material_record.show3_ok = 9
    material_record.assemble_qty = qty
    material_record.total_assemble_qty = qty

    material_record.isOpen = False
    material_record.isOpenEmpId = ''
    material_record.hasStarted = False
    material_record.startStatus = 1


def mark_finished_hidden(row):
    row.isAssembleStationShow = False
    row.isWarehouseStationShow = False

    row.input_disable = True
    row.input_end_disable = True
    row.input_abnormal_disable = True
    row.input_allOk_disable = True

    row.show1_ok = 1
    row.show2_ok = 7
    row.show3_ok = 7


def ensure_process_log(s, material_id, process_type, user_id, begin_time, end_time):
    exists = s.query(Process).filter(
        Process.material_id == material_id,
        Process.process_type == process_type
    ).first()

    if exists:
        return

    seconds = max(int((end_time - begin_time).total_seconds()), 1)

    p = Process(
        material_id=material_id,
        assemble_id=0,
        has_started=False,
        user_id=user_id,
        user_delegate_id='',
        begin_time=begin_time,
        end_time=end_time,
        period_time=f"0:00:{seconds:02d}",
        pause_time=0,
        pause_started_at=None,
        elapsedActive_time=0,
        str_elapsedActive_time=None,
        is_pause=True,
        process_type=process_type,
        process_work_time_qty=0,
        must_allOk_qty=0,
        allOk_qty=0,
        isAllOk=False,
        normal_work_time=1,
        abnormal_cause_message='',
        create_at=datetime.now()
    )
    s.add(p)


from datetime import datetime


def _is_empty_datetime(value):
    # 相容資料庫中 datetime 欄位可能是 NULL 或 空字串

    return value is None or str(value).strip() == ''


def _has_real_process_time(process_record):

    # 判斷 process 是否已經真正執行過。
    # 只要 begin_time / end_time / elapsedActive_time 任一有值，
    # 就視為已有實際紀錄，不可任意刪除。

    if not process_record:
        return False

    if not _is_empty_datetime(process_record.begin_time):
        return True

    if not _is_empty_datetime(process_record.end_time):
        return True

    if int(process_record.elapsedActive_time or 0) > 0:
        return True

    return False


# 20260716版
def move_assemble_to_warehouse(
    session,
    material_record,
    assemble_record,
    mode,
    operator_user=None,
    agv_wait_user='AGV2-1',
    agv_run_user='AGV2-2',
    handle_transport=True
):

    # 將一筆 assemble 完成列移往 Warehouse。
    #
    # mode:
    #     agv       -> 使用 AGV
    #     forklift  -> 使用堆高機
    #
    # 注意：
    # 1. 此函式不 commit，由呼叫端統一 commit。
    # 2. 此函式不累加 material.total_assemble_qty。
    # 3. 此函式不建立任何搬運 Process。
    #    - process_type=29 / 3：由 AGV callback/API 建立
    #    - process_type=6：由 createTable.py 的 /createProcess 建立
    # 4. 同一 material 有多筆 assemble 時，只有第一筆
    #    handle_transport=True 才執行搬運 placeholder 清理。

    mode = str(mode or '').strip().lower()

    if mode not in ('agv', 'forklift'):
        raise ValueError('mode 必須為 agv 或 forklift')

    if material_record is None:
        raise ValueError('material_record 不可為空')

    if assemble_record is None:
        raise ValueError('assemble_record 不可為空')

    material_id = int(material_record.id)
    assemble_id = int(assemble_record.id)

    work_num = str(getattr(assemble_record, 'work_num', '') or '').strip()

    process_step_code = int(getattr(assemble_record, 'process_step_code', 0) or 0)

    completed_qty = int(getattr(assemble_record, 'completed_qty', 0) or 0)

    show2_ok = int(getattr(assemble_record, 'show2_ok', 0) or 0)

    # ------------------------------------------------------------
    # 1. 確認這筆 assemble 是可送出的完成列
    # ------------------------------------------------------------
    if process_step_code != 0:
        raise ValueError(
            f'assemble_id={assemble_id} 尚未成為結束列，'
            f'process_step_code={process_step_code}'
        )

    if completed_qty <= 0:
        raise ValueError(
            f'assemble_id={assemble_id} completed_qty 必須大於 0'
        )

    if show2_ok not in (9, 10):
        raise ValueError(
            f'assemble_id={assemble_id} 尚未進入待送出狀態，'
            f'show2_ok={show2_ok}'
        )

    # B109-only 與 B110 都允許送出
    if work_num not in ('B109', 'B110'):
        print(
            '[move_assemble_to_warehouse] warning:',
            f'material_id={material_id}, '
            f'assemble_id={assemble_id}, '
            f'work_num={work_num}'
        )

    deleted_empty_forklift_ids = []
    deleted_empty_agv_ids = []

    # helper 不再新增搬運 Process，永遠維持空陣列
    created_process_ids = []

    # ------------------------------------------------------------
    # 2. 只有第一筆 assemble 才處理搬運 placeholder
    #
    # process_type:
    # 29 = 等待 AGV（組裝區）
    # 3  = AGV 組裝區 -> 成品區
    # 6  = 堆高機 組裝區 -> 成品區
    # ------------------------------------------------------------
    if handle_transport:
        transport_rows = (
            session.query(Process)
            .filter(
                Process.material_id == material_id,
                Process.process_type.in_([3, 6, 29])
            )
            .order_by(Process.id.asc())
            .with_for_update()
            .all()
        )

        agv_wait_rows = [
            row
            for row in transport_rows
            if int(row.process_type or 0) == 29
        ]

        agv_run_rows = [
            row
            for row in transport_rows
            if int(row.process_type or 0) == 3
        ]

        forklift_rows = [
            row
            for row in transport_rows
            if int(row.process_type or 0) == 6
        ]

        # --------------------------------------------------------
        # 2-1. AGV 模式
        #
        # 選擇 AGV：
        # - 刪除完全未執行的空白堆高機 placeholder
        # - 不建立 process_type=29
        # - 不建立 process_type=3
        # --------------------------------------------------------
        if mode == 'agv':
            for forklift_process in forklift_rows:
                if not _has_real_process_time(forklift_process):
                    deleted_empty_forklift_ids.append(
                        forklift_process.id
                    )
                    session.delete(forklift_process)

            session.flush()

        # --------------------------------------------------------
        # 2-2. 堆高機模式
        #
        # 選擇堆高機：
        # - 刪除完全未執行的 AGV placeholder
        # - 不建立 process_type=6
        #
        # 正式的 type=6 統一由 /createProcess 建立。
        # --------------------------------------------------------
        elif mode == 'forklift':
            for agv_process in agv_wait_rows + agv_run_rows:
                if not _has_real_process_time(agv_process):
                    deleted_empty_agv_ids.append(
                        agv_process.id
                    )
                    session.delete(agv_process)

            session.flush()

    # ------------------------------------------------------------
    # 3. 更新 assemble 為 Warehouse 待入庫
    #
    # B109-only 維持 B109，不轉成 B110。
    # ------------------------------------------------------------
    assemble_record.isAssembleStationShow = False
    assemble_record.isWarehouseStationShow = True

    if hasattr(assemble_record, 'isStockIn'):
        assemble_record.isStockIn = False

    assemble_record.whichStation = 3

    assemble_record.show1_ok = 3
    assemble_record.show2_ok = 10
    assemble_record.show3_ok = 10

    assemble_record.input_disable = True
    assemble_record.input_end_disable = True
    assemble_record.input_abnormal_disable = True

    # Warehouse 等待入庫時，入庫數量欄位應可操作
    if hasattr(assemble_record, 'input_allOk_disable'):
        assemble_record.input_allOk_disable = False

    if hasattr(assemble_record, 'update_time'):
        assemble_record.update_time = datetime.now()

    # ------------------------------------------------------------
    # 4. 同步 material 為 Warehouse 待入庫狀態
    #
    # 不修改 total_assemble_qty，避免多筆 assemble 重複累加。
    # ------------------------------------------------------------
    if hasattr(material_record, 'isShow'):
        material_record.isShow = True

    if hasattr(material_record, 'isTakeOk'):
        material_record.isTakeOk = True

    if hasattr(material_record, 'isAssembleStation3TakeOk'):
        material_record.isAssembleStation3TakeOk = True

    material_record.isAssembleStationShow = False
    material_record.whichStation = 3

    material_record.show1_ok = 3
    material_record.show2_ok = 10
    material_record.show3_ok = 11

    material_record.isOpen = False
    material_record.isOpenEmpId = ''
    material_record.hasStarted = False
    material_record.startStatus = 1

    if hasattr(material_record, 'update_time'):
        material_record.update_time = datetime.now()

    session.flush()

    return {
        'status': True,
        'mode': mode,

        'material_id': material_id,
        'assemble_id': assemble_id,

        'work_num': work_num,
        'process_step_code': process_step_code,
        'completed_qty': completed_qty,

        'handle_transport': bool(handle_transport),

        'isWarehouseStationShow': bool(
            assemble_record.isWarehouseStationShow
        ),

        'deleted_empty_forklift_ids':
            deleted_empty_forklift_ids,

        'deleted_empty_agv_ids':
            deleted_empty_agv_ids,

        # 此 helper 不再新增搬運 process
        'created_process_ids':
            created_process_ids
    }


# ------------------------------------------------------------------
# batch 批次識別
# ------------------------------------------------------------------


"""
def get_next_release_batch_no_batch(session, material_id):
    max_no = (
        session.query(func.coalesce(func.max(Assemble.release_batch_no), 0))
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == 'B110')
        .scalar()
    ) or 0

    return int(max_no) + 1
"""


# 20260830版
def get_next_release_batch_no_batch(
    session,
    material_id
):

    max_no = (
        session.query(
            func.coalesce(
                func.max(
                    Assemble.release_batch_no
                ),
                0
            )
        )

        .filter(
            Assemble.material_id
            == material_id
        )

        .filter(
            Assemble.work_num
            == 'B110'
        )

        # 只計真正由 B109 釋放出來的 B110 batch
        .filter(
            Assemble.reason
            == 'B109_RELEASE_BATCH'
        )

        .filter(
            Assemble.release_batch_no
            > 0
        )

        .scalar()
    ) or 0


    next_no = int(
        max_no
    ) + 1


    print(
        "[NEXT B110 RELEASE BATCH]",
        {
            "material_id":
                material_id,

            "max_no":
                int(
                    max_no or 0
                ),

            "next_no":
                next_no,
        }
    )


    return next_no


"""
def calc_b109_releasable_qty_batch(session, material_id):
    material = session.query(Material).filter(Material.id == material_id).first()
    if not material:
        return {
            "ok": False,
            "release_qty": 0,
            "message": "material not found",
        }

    process_steps = material.process_steps or default_process_steps()

    assemble_step_ids = [
        int(x.get("id"))
        for x in (process_steps.get("assemble") or [])
        if x.get("checked") and not x.get("deleted", False) and x.get("id") is not None
    ]

    if not assemble_step_ids:
        return {
            "ok": False,
            "release_qty": 0,
            "message": "no B109 assemble steps",
        }

    done_qty_list = []

    for sid in assemble_step_ids:
        rows = (
            session.query(Assemble)
            .filter(Assemble.material_id == material_id)
            .filter(Assemble.work_num == 'B109')
            .filter(Assemble.schedule_id == sid)
            .all()
        )

        if not rows:
            done_qty_list.append(0)
            continue

        total_done = 0

        for r in rows:
            '''
            process_done = (
                session.query(func.coalesce(func.sum(Process.process_work_time_qty), 0))
                .filter(Process.material_id == material_id)
                .filter(Process.assemble_id == r.id)
                .filter(Process.process_type == 21)
                .filter(Process.has_started.is_(True))
                .filter(Process.end_time.isnot(None))
                .filter(Process.end_time != '')
                .scalar()
            ) or 0
            '''
            #
            process_done = (
                session.query(
                    func.coalesce(
                        func.sum(
                            Process.process_work_time_qty
                        ),
                        0
                    )
                )
                .filter(
                    Process.material_id == material_id
                )
                .filter(
                    Process.assemble_id == r.id
                )
                .filter(
                    Process.process_type == 21
                )
                .filter(
                    Process.end_time.isnot(None)
                )
                .filter(
                    Process.end_time != ''
                )
                .scalar()
            ) or 0
            #

            '''
            row_done = max(
                int(process_done or 0),
                int(r.completed_qty or 0),
                int(r.total_completed_qty or 0),
                int(r.allOk_qty or 0),
            )
            '''
            #row_done = max(
            #    int(process_done or 0),
            #    int(r.completed_qty or 0) + int(r.total_completed_qty or 0),
            #    int(r.allOk_qty or 0),
            #)
            #
            row_done = max(
                int(process_done or 0),
                int(r.total_completed_qty or 0),
                int(r.allOk_qty or 0),
                int(r.completed_qty or 0),
            )

            total_done += row_done

        done_qty_list.append(total_done)

    min_done_qty = min(done_qty_list) if done_qty_list else 0

    # 每批 B110 有 b1/b2 多筆，所以每批只算一次 ask_qty
    released_total = 0
    #
    released_batches = (
        session.query(
            func.coalesce(Assemble.release_batch_no, Assemble.id),
            func.max(Assemble.ask_qty)
        )
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == 'B110')
        .filter(Assemble.reason == 'B109_RELEASE_BATCH')
        .filter(Assemble.schedule_id.isnot(None))
        .filter(Assemble.schedule_id > 0)
        .filter(Assemble.ask_qty > 0)
        .group_by(func.coalesce(Assemble.release_batch_no, Assemble.id))
        .all()
    )

    for _, qty in released_batches:
        released_total += int(qty or 0)
    #

    release_qty = max(min_done_qty - released_total, 0)

    return {
        "ok": True,
        "min_done_qty": min_done_qty,
        "released_total": released_total,
        "release_qty": release_qty,
        "message": "ok",
    }
"""


# 20260830版
def calc_b109_releasable_qty_batch(session, material_id):

    # ============================================================
    # B109 -> B110 可釋放數量計算
    #
    # 核心規則：
    #
    #   可釋放累計量
    #       =
    #   所有正常 B109 工序中，
    #   最小的累計完成量
    #
    #   本次 release_qty
    #       =
    #   min_done_qty
    #       -
    #   已建立的 B109_RELEASE_BATCH 累計量
    #
    #
    # 例如：
    #
    #   a1 完成 28
    #   a2 完成 28
    #
    #   min_done_qty = 28
    #
    # 第一次：
    #   released_total = 0
    #   release_qty = 28
    #
    # 第二次 API 又進來：
    #   released_total = 28
    #   release_qty = 0
    #
    # → 不可再建立第二個 28
    # ============================================================


    # ------------------------------------------------------------
    # 1. Material
    # ------------------------------------------------------------

    material = (
        session.query(Material)
        .filter(
            Material.id == material_id
        )
        .first()
    )

    if not material:

        return {
            "ok": False,
            "release_qty": 0,
            "min_done_qty": 0,
            "released_total": 0,
            "message": "material not found",
        }


    # ------------------------------------------------------------
    # 2. 取得有勾選的正常 B109 組裝工序
    # ------------------------------------------------------------

    process_steps = (
        material.process_steps
        or default_process_steps()
    )


    assemble_step_ids = [

        int(
            x.get("id")
        )

        for x
        in (
            process_steps.get(
                "assemble"
            )
            or []
        )

        if (
            x.get("checked")
            and
            not x.get(
                "deleted",
                False
            )
            and
            x.get("id")
            is not None
        )
    ]


    if not assemble_step_ids:

        return {
            "ok": False,
            "release_qty": 0,
            "min_done_qty": 0,
            "released_total": 0,
            "message": "no B109 assemble steps",
        }

    '''
    # ============================================================
    # 3. 計算每一個 B109 schedule 的真正累計完成量
    # ============================================================

    done_qty_list = []


    for sid in assemble_step_ids:

        # --------------------------------------------------------
        # 只抓正常 B109 工序
        #
        # 不可把這些衍生 row 再算進完成量：
        #
        #   異常返工
        #   B109_DIRECT_WAIT_SEND
        #   B109_DONE_COPY
        #
        # 否則：
        #
        #   原始 B109 = 28
        #   DONE_COPY = 28
        #
        # 會錯算成 56。
        # --------------------------------------------------------

        rows = (
            session.query(Assemble)

            .filter(
                Assemble.material_id
                == material_id
            )

            .filter(
                Assemble.work_num
                == 'B109'
            )

            .filter(
                Assemble.schedule_id
                == sid
            )

            .filter(
                or_(
                    Assemble.reason.is_(None),

                    ~Assemble.reason.in_(
                        [
                            '異常返工',
                            'B109_DIRECT_WAIT_SEND',
                            'B109_DONE_COPY',
                        ]
                    )
                )
            )

            .order_by(
                Assemble.id.asc()
            )

            .all()
        )


        if not rows:

            done_qty_list.append(
                0
            )

            continue


        # --------------------------------------------------------
        # 同一個 schedule_id 正常情況通常只有一個原始 row。
        #
        # 若舊資料真的存在多個正常 row，
        # 這裡仍可逐 row 加總它們自己的 Process 完成量。
        # --------------------------------------------------------

        total_done = 0


        for r in rows:

            # ----------------------------------------------------
            # 優先以已結束的 Process(type=21) 實際完成數量為準
            #
            # 注意：
            # 不再限定 has_started=True。
            #
            # FULL END 後程式會：
            #
            #   has_started = False
            #
            # 所以如果保留：
            #
            #   Process.has_started.is_(True)
            #
            # 已完成 Process 反而會查不到。
            # ----------------------------------------------------

            process_done = (
                session.query(
                    func.coalesce(
                        func.sum(
                            Process.process_work_time_qty
                        ),
                        0
                    )
                )

                .filter(
                    Process.material_id
                    == material_id
                )

                .filter(
                    Process.assemble_id
                    == r.id
                )

                .filter(
                    Process.process_type
                    == 21
                )

                .filter(
                    Process.end_time.isnot(
                        None
                    )
                )

                .filter(
                    Process.end_time
                    != ''
                )

                .scalar()
            ) or 0


            # ----------------------------------------------------
            # 取這一個 B109 row 真正累計完成量
            #
            # 不可以：
            #
            # completed_qty + total_completed_qty
            #
            # 因為 total_completed_qty 通常已經包含歷史完成量。
            # ----------------------------------------------------

            row_done = max(

                int(
                    process_done or 0
                ),

                int(
                    r.total_completed_qty
                    or 0
                ),

                int(
                    r.allOk_qty
                    or 0
                ),

                int(
                    r.completed_qty
                    or 0
                ),

                0
            )


            total_done += (
                row_done
            )


        done_qty_list.append(
            total_done
        )
    '''
    #
    # ============================================================
    # 3. 計算每一個 B109 schedule 的「有效累計完成量」
    #
    # 20260907
    #
    # 規則：
    #
    #   正常 B109 完成
    #       +
    #   同 schedule_id 的 B109 異常返工完成
    #       =
    #   此 B109 schedule 的有效完成量
    #
    # 例如：
    #
    #   a1 正常 = 2
    #   a1-異常 = 1
    #
    #   a1 effective = 3
    #
    #   a2 正常 = 3
    #
    #   a2 effective = 3
    #
    #   min(3, 3) = 3
    #
    #   → B110 b1/b2 qty=3
    #
    # 注意：
    #
    #   is_copied_from_id != NULL
    #
    # 不代表一定是異常返工。
    #
    # 像 a2 也可能是 copy row。
    #
    # 必須以：
    #
    #   work_num == B109
    #   reason == 異常返工
    #
    # 才認定為返工完成量。
    # ============================================================

    done_qty_list = []


    # ------------------------------------------------------------
    # 取得一筆 B109 row 真正完成量
    #
    # 優先：
    #   已結束 Process(type=21) 的數量
    #
    # fallback：
    #   total_completed_qty
    #   allOk_qty
    #   completed_qty
    # ------------------------------------------------------------
    def get_b109_row_done(row):

        process_done = (
            session.query(
                func.coalesce(
                    func.sum(
                        Process.process_work_time_qty
                    ),
                    0
                )
            )
            .filter(
                Process.material_id == material_id
            )
            .filter(
                Process.assemble_id == row.id
            )
            .filter(
                Process.process_type == 21
            )
            .filter(
                Process.end_time.isnot(None)
            )
            .filter(
                Process.end_time != ''
            )
            .scalar()
        ) or 0

        return max(
            int(process_done or 0),
            int(
                getattr(
                    row,
                    'total_completed_qty',
                    0
                ) or 0
            ),
            int(
                getattr(
                    row,
                    'allOk_qty',
                    0
                ) or 0
            ),
            int(
                getattr(
                    row,
                    'completed_qty',
                    0
                ) or 0
            ),
            0
        )


    # ------------------------------------------------------------
    # 訂單 / material 原始應完成總數量
    #
    # effective done 不允許超過它。
    #
    # 本案例 = 3
    # ------------------------------------------------------------
    original_required_qty = max(
        int(
            getattr(
                material,
                'total_delivery_qty',
                0
            ) or 0
        ),
        int(
            getattr(
                material,
                'delivery_qty',
                0
            ) or 0
        ),
        int(
            getattr(
                material,
                'material_qty',
                0
            ) or 0
        ),
        0
    )


    for sid in assemble_step_ids:

        # ========================================================
        # A. 正常 B109
        #
        # 不包含：
        #   異常返工
        #   B109_DIRECT_WAIT_SEND
        #   B109_DONE_COPY
        # ========================================================
        normal_rows = (
            session.query(Assemble)

            .filter(
                Assemble.material_id
                == material_id
            )

            .filter(
                Assemble.work_num
                == 'B109'
            )

            .filter(
                Assemble.schedule_id
                == sid
            )

            .filter(
                or_(
                    Assemble.reason.is_(None),

                    ~Assemble.reason.in_(
                        [
                            '異常返工',
                            'B109_DIRECT_WAIT_SEND',
                            'B109_DONE_COPY',
                        ]
                    )
                )
            )

            .order_by(
                Assemble.id.asc()
            )

            .all()
        )


        # ========================================================
        # B. 同 schedule_id 的 B109 異常返工
        #
        # 只抓：
        #
        #   reason = 異常返工
        #
        # 因此 a2 雖然 is_copied_from_id != NULL，
        # 也不會被誤判成返工。
        # ========================================================
        rework_rows = (
            session.query(Assemble)

            .filter(
                Assemble.material_id
                == material_id
            )

            .filter(
                Assemble.work_num
                == 'B109'
            )

            .filter(
                Assemble.schedule_id
                == sid
            )

            .filter(
                Assemble.reason
                == '異常返工'
            )

            .order_by(
                Assemble.id.asc()
            )

            .all()
        )


        # --------------------------------------------------------
        # 正常完成量
        # --------------------------------------------------------
        normal_done = sum(
            get_b109_row_done(r)
            for r in normal_rows
        )


        # --------------------------------------------------------
        # 異常返工完成量
        #
        # 只有真正完成：
        #
        #   process_step_code == 0
        #
        # 才能合併。
        #
        # 尚在 Begin / End 執行中的異常返工不可算進去。
        # --------------------------------------------------------
        rework_done = sum(
            get_b109_row_done(r)
            for r in rework_rows
            if int(
                getattr(
                    r,
                    'process_step_code',
                    0
                ) or 0
            ) == 0
        )


        effective_done = (
            normal_done
            + rework_done
        )


        # --------------------------------------------------------
        # 不可以超過訂單應完成數量
        # --------------------------------------------------------
        if original_required_qty > 0:
            effective_done = min(
                effective_done,
                original_required_qty
            )


        print(
            "[B109 EFFECTIVE DONE]",
            {
                "material_id":
                    material_id,

                "schedule_id":
                    sid,

                "normal_ids":
                    [
                        r.id
                        for r in normal_rows
                    ],

                "rework_ids":
                    [
                        r.id
                        for r in rework_rows
                    ],

                "normal_done":
                    normal_done,

                "rework_done":
                    rework_done,

                "effective_done":
                    effective_done,

                "original_required_qty":
                    original_required_qty,
            }
        )


        done_qty_list.append(
            effective_done
        )
    #

    # ============================================================
    # 4. B109 可以共同往 B110 釋放到哪裡
    #
    # 例如：
    #
    # a1 = 28
    # a2 = 28
    #
    # → 28
    #
    # a1 = 28
    # a2 = 20
    #
    # → 20
    # ============================================================

    min_done_qty = (
        min(
            done_qty_list
        )
        if done_qty_list
        else 0
    )


    # ============================================================
    # 5. 計算已經釋放到 B110 的數量
    #
    # 非常重要：
    #
    # 每一個 release_batch_no
    # 只能算一次。
    #
    #
    # 例如：
    #
    # batch 1：
    #
    #   b1 = 28
    #   b2 = 28
    #
    # 是代表：
    #
    #   已釋放 28
    #
    # 不是：
    #
    #   28 + 28 = 56
    # ============================================================

    released_batches = (
        session.query(

            Assemble.release_batch_no,

            func.max(
                func.coalesce(
                    Assemble.ask_qty,
                    0
                )
            ).label(
                "batch_qty"
            )
        )

        .filter(
            Assemble.material_id
            == material_id
        )

        .filter(
            Assemble.work_num
            == 'B110'
        )

        .filter(
            Assemble.reason
            == 'B109_RELEASE_BATCH'
        )

        # --------------------------------------------------------
        # release batch 必須是真正建立出來的 batch
        # --------------------------------------------------------

        .filter(
            Assemble.release_batch_no
            > 0
        )

        .filter(
            Assemble.schedule_id.isnot(
                None
            )
        )

        .filter(
            Assemble.schedule_id
            > 0
        )

        .filter(
            Assemble.ask_qty
            > 0
        )

        .group_by(
            Assemble.release_batch_no
        )

        .order_by(
            Assemble.release_batch_no.asc()
        )

        .all()
    )


    released_total = 0


    for (
        batch_no,
        qty
    ) in released_batches:

        released_total += int(
            qty or 0
        )


    # ============================================================
    # 6. 本次真正可以再釋放多少
    # ============================================================

    release_qty = max(

        int(
            min_done_qty or 0
        )
        -
        int(
            released_total or 0
        ),

        0
    )


    # ============================================================
    # DEBUG
    # ============================================================

    print(
        "[CALC B109 RELEASE]",
        {
            "material_id":
                material_id,

            "assemble_step_ids":
                assemble_step_ids,

            "done_qty_list":
                done_qty_list,

            "min_done_qty":
                min_done_qty,

            "released_batches":
                [
                    {
                        "batch_no":
                            int(
                                batch_no or 0
                            ),

                        "qty":
                            int(
                                qty or 0
                            ),
                    }

                    for (
                        batch_no,
                        qty
                    )
                    in released_batches
                ],

            "released_total":
                released_total,

            "release_qty":
                release_qty,
        }
    )


    # ============================================================
    # 7. return
    # ============================================================

    return {

        "ok":
            True,

        "min_done_qty":
            int(
                min_done_qty or 0
            ),

        "released_total":
            int(
                released_total or 0
            ),

        "release_qty":
            int(
                release_qty or 0
            ),

        "message":
            "ok",
    }


"""
def create_b110_batch_rows_batch(session, material_id, release_qty):
    material = session.query(Material).filter(Material.id == material_id).first()
    if not material:
        return []

    process_steps = material.process_steps or default_process_steps()

    check_step_ids = [
        int(x.get("id"))
        for x in (process_steps.get("check") or [])
        if x.get("checked") and not x.get("deleted", False) and x.get("id") is not None
    ]

    if not check_step_ids:
        return []

    template = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == 'B110')
        .order_by(Assemble.id.asc())
        .first()
    )

    if not template:
        template = (
            session.query(Assemble)
            .filter(Assemble.material_id == material_id)
            .order_by(Assemble.id.asc())
            .first()
        )

    #
    # 關閉原始 B110 template，避免 Begin 顯示 qty=35
    old_b110_rows = (
        session.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == 'B110')
        .filter(or_(
            Assemble.reason.is_(None),
            Assemble.reason == '',
            Assemble.reason != 'B109_RELEASE_BATCH'
        ))
        .all()
    )

    for r in old_b110_rows:
        r.process_step_code = 0
        r.isAssembleStationShow = False
        r.isWarehouseStationShow = False
        r.input_disable = True
        r.input_end_disable = True
        r.input_abnormal_disable = True
        r.input_allOk_disable = True
        r.show1_ok = 1
        r.show2_ok = 7
        r.show3_ok = 7
    #

    batch_no = get_next_release_batch_no_batch(session, material_id)
    created_ids = []

    for sid in check_step_ids:
        row = Assemble(
            material_id=material.id,
            material_num=material.material_num,
            material_comment=material.material_comment,
            seq_num=getattr(template, 'seq_num', 10) if template else 10,
            work_num='B110',
            process_step_code=2,

            must_receive_qty=release_qty,
            ask_qty=release_qty,
            total_ask_qty=release_qty,
            total_ask_qty_end=0,
            must_receive_end_qty=release_qty,

            abnormal_qty=0,
            user_id=getattr(template, 'user_id', '') if template else '',
            writer_id=getattr(template, 'writer_id', None) if template else None,
            write_date=getattr(template, 'write_date', None) if template else None,

            good_qty=0,
            total_good_qty=0,
            non_good_qty=0,
            meinh_qty=0,
            completed_qty=0,
            total_completed_qty=0,
            allOk_qty=0,

            reason='B109_RELEASE_BATCH',
            confirm_comment='',
            is_assemble_ok=0,

            currentStartTime=None,
            currentEndTime=None,

            input_disable=False,
            input_end_disable=False,
            input_allOk_disable=True,
            input_abnormal_disable=False,

            isAssembleStationShow=True,
            isWarehouseStationShow=False,

            alarm_enable=True,
            alarm_message='',
            isAssembleFirstAlarm=True,
            isAssembleFirstAlarm_message='',
            isAssembleFirstAlarm_qty=0,

            whichStation=2,
            show1_ok=1,
            show2_ok=5,
            show3_ok=5,

            schedule_id=sid,
            is_copied_from_id=None,
            release_batch_no=batch_no,
        )

        session.add(row)
        session.flush()
        created_ids.append(row.id)

    return created_ids
"""


# 20260830版
def create_b110_batch_rows_batch(
    session,
    material_id,
    release_qty
):

    # ============================================================
    # B109 -> B110 建立新 release batch
    #
    # 規則：
    #
    # 1. release_qty 必須 > 0
    #
    # 2. 只關閉原始 B110 template：
    #       release_batch_no = 0
    #
    #    不可誤關：
    #       B109_RELEASE_BATCH
    #       B110_DONE_COPY
    #       異常返工
    #
    # 3. 同一次 release：
    #       b1 / b2 / b3
    #    必須使用同一個 release_batch_no
    #
    # 4. 每個 checked B110 schedule_id
    #    只建立一筆。
    #
    # 5. 此函式本身再次鎖 Material，
    #    防止未來被其他 API 直接呼叫時產生重複 batch_no。
    # ============================================================

    release_qty = int(
        release_qty or 0
    )

    if release_qty <= 0:

        print(
            "[CREATE B110 BATCH] "
            "release_qty <= 0",
            {
                "material_id":
                    material_id,

                "release_qty":
                    release_qty,
            }
        )

        return []


    # ------------------------------------------------------------
    # 1. 鎖 Material
    # ------------------------------------------------------------

    material = (
        session.query(Material)
        .filter(
            Material.id == material_id
        )
        .with_for_update()
        .first()
    )


    if not material:

        return []


    # ------------------------------------------------------------
    # 2. 取得有勾選的 B110 檢驗工序
    # ------------------------------------------------------------

    process_steps = (
        material.process_steps
        or default_process_steps()
    )


    check_step_ids = [

        int(
            x.get("id")
        )

        for x
        in (
            process_steps.get("check")
            or []
        )

        if (
            x.get("checked")
            and
            not x.get(
                "deleted",
                False
            )
            and
            x.get("id")
            is not None
        )
    ]


    # 去除重複 schedule_id
    check_step_ids = list(
        dict.fromkeys(
            check_step_ids
        )
    )


    if not check_step_ids:

        return []


    # ------------------------------------------------------------
    # 3. 找原始 B110 template
    #
    # 優先：
    #   work_num = B110
    #   release_batch_no = 0
    #   非異常返工
    #
    # 不要抓已經 release 出來的 B110 當 template。
    # ------------------------------------------------------------

    template = (
        session.query(Assemble)

        .filter(
            Assemble.material_id
            == material_id
        )

        .filter(
            Assemble.work_num
            == 'B110'
        )

        .filter(
            func.coalesce(
                Assemble.release_batch_no,
                0
            ) == 0
        )

        .filter(
            or_(
                Assemble.reason.is_(None),
                Assemble.reason == ''
            )
        )

        .order_by(
            Assemble.id.asc()
        )

        .first()
    )


    # ------------------------------------------------------------
    # 舊資料防呆：
    # 若找不到正常 B110 template，
    # 才退回找最早一筆 B110。
    # ------------------------------------------------------------

    if not template:

        template = (
            session.query(Assemble)

            .filter(
                Assemble.material_id
                == material_id
            )

            .filter(
                Assemble.work_num
                == 'B110'
            )

            .filter(
                Assemble.reason
                != '異常返工'
            )

            .order_by(
                Assemble.id.asc()
            )

            .first()
        )


    # ------------------------------------------------------------
    # 再找不到，最後才使用最早 Assemble
    # ------------------------------------------------------------

    if not template:

        template = (
            session.query(Assemble)

            .filter(
                Assemble.material_id
                == material_id
            )

            .order_by(
                Assemble.id.asc()
            )

            .first()
        )


    if not template:

        return []


    # ============================================================
    # 4. 關閉「原始正常 B110 template」
    #
    # 非常重要：
    #
    # 只處理：
    #   release_batch_no = 0
    #   reason NULL / ''
    #
    # 不可使用：
    #
    #   reason != 'B109_RELEASE_BATCH'
    #
    # 因為那會把：
    #   異常返工
    #   B110_DONE_COPY
    #
    # 也一起關掉。
    # ============================================================

    old_b110_rows = (
        session.query(Assemble)

        .filter(
            Assemble.material_id
            == material_id
        )

        .filter(
            Assemble.work_num
            == 'B110'
        )

        .filter(
            func.coalesce(
                Assemble.release_batch_no,
                0
            ) == 0
        )

        .filter(
            or_(
                Assemble.reason.is_(None),
                Assemble.reason == ''
            )
        )

        .with_for_update()

        .all()
    )


    for r in old_b110_rows:

        r.process_step_code = 0

        r.isAssembleStationShow = False
        r.isWarehouseStationShow = False

        r.input_disable = True
        r.input_end_disable = True
        r.input_abnormal_disable = True
        r.input_allOk_disable = True

        r.currentStartTime = None
        r.currentEndTime = None

        r.show1_ok = 1
        r.show2_ok = 7
        r.show3_ok = 7


    # ============================================================
    # 5. 產生新的 release_batch_no
    #
    # Material 已經 with_for_update，
    # 所以同一 material 的 transaction
    # 不會同時取得相同 next batch_no。
    # ============================================================

    batch_no = (
        get_next_release_batch_no_batch(
            session,
            material_id
        )
    )


    batch_no = int(
        batch_no or 0
    )


    if batch_no <= 0:

        print(
            "[CREATE B110 BATCH] "
            "invalid batch_no",
            {
                "material_id":
                    material_id,

                "batch_no":
                    batch_no,
            }
        )

        return []


    # ============================================================
    # 6. 最後一道 batch 內防重複
    #
    # 理論上新 batch_no 尚不存在。
    #
    # 但若舊資料／異常 transaction 已經有相同 batch_no +
    # schedule_id，就不要再次建立。
    # ============================================================

    existing_rows = (
        session.query(Assemble)

        .filter(
            Assemble.material_id
            == material_id
        )

        .filter(
            Assemble.work_num
            == 'B110'
        )

        .filter(
            Assemble.reason
            == 'B109_RELEASE_BATCH'
        )

        .filter(
            Assemble.release_batch_no
            == batch_no
        )

        .all()
    )


    existing_schedule_ids = {
        int(
            r.schedule_id or 0
        )
        for r in existing_rows
    }


    # ============================================================
    # 7. 建立 b1 / b2 / b3
    # ============================================================

    created_ids = []


    for sid in check_step_ids:

        # --------------------------------------------------------
        # 同一 batch + schedule_id 不可重複
        # --------------------------------------------------------

        if sid in existing_schedule_ids:

            print(
                "[CREATE B110 BATCH] "
                "skip duplicated schedule",
                {
                    "material_id":
                        material_id,

                    "batch_no":
                        batch_no,

                    "schedule_id":
                        sid,
                }
            )

            continue


        row = Assemble(

            material_id=
                material.id,

            material_num=
                material.material_num,

            material_comment=
                material.material_comment,


            # ----------------------------------------------------
            # 目前實際工序識別主要使用 schedule_id。
            # seq_num 保留 template 原值。
            # ----------------------------------------------------

            seq_num=(
                getattr(
                    template,
                    'seq_num',
                    10
                )
                if template
                else 10
            ),


            work_num='B110',

            process_step_code=2,


            # ----------------------------------------------------
            # 此 batch 應完成數量
            # ----------------------------------------------------

            must_receive_qty=
                release_qty,

            ask_qty=
                release_qty,

            total_ask_qty=
                release_qty,

            total_ask_qty_end=0,

            must_receive_end_qty=
                release_qty,


            abnormal_qty=0,


            user_id=(
                getattr(
                    template,
                    'user_id',
                    ''
                )
                if template
                else ''
            ),

            writer_id=(
                getattr(
                    template,
                    'writer_id',
                    None
                )
                if template
                else None
            ),

            write_date=(
                getattr(
                    template,
                    'write_date',
                    None
                )
                if template
                else None
            ),


            good_qty=0,
            total_good_qty=0,

            non_good_qty=0,
            meinh_qty=0,


            completed_qty=0,
            total_completed_qty=0,
            allOk_qty=0,


            reason=
                'B109_RELEASE_BATCH',

            confirm_comment='',

            is_assemble_ok=0,


            currentStartTime=None,
            currentEndTime=None,


            input_disable=False,
            input_end_disable=False,

            input_allOk_disable=True,

            input_abnormal_disable=False,


            isAssembleStationShow=True,

            isWarehouseStationShow=False,


            alarm_enable=True,
            alarm_message='',


            isAssembleFirstAlarm=True,

            isAssembleFirstAlarm_message='',

            isAssembleFirstAlarm_qty=0,


            whichStation=2,

            show1_ok=1,
            show2_ok=5,
            show3_ok=5,


            schedule_id=sid,


            # release batch 本身不是異常 copy，
            # 目前維持 None。
            is_copied_from_id=None,


            release_batch_no=
                batch_no,
        )


        session.add(
            row
        )

        session.flush()


        created_ids.append(
            row.id
        )


        existing_schedule_ids.add(
            sid
        )


    # ============================================================
    # DEBUG
    # ============================================================

    print(
        "[CREATE B110 RELEASE BATCH]",
        {
            "material_id":
                material_id,

            "release_qty":
                release_qty,

            "batch_no":
                batch_no,

            "check_step_ids":
                check_step_ids,

            "created_ids":
                created_ids,
        }
    )


    return created_ids


"""
def release_b109_to_b110_batch(session, material_id):
    calc = calc_b109_releasable_qty_batch(session, material_id)

    if not calc.get("ok"):
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "message": calc.get("message", ""),
        }

    release_qty = int(calc.get("release_qty", 0) or 0)

    if release_qty <= 0:
        return {
            "released": False,
            "release_qty": 0,
            "created_ids": [],
            "min_done_qty": calc.get("min_done_qty", 0),
            "released_total": calc.get("released_total", 0),
            "message": "no new B110 batch to release",
        }

    created_ids = create_b110_batch_rows_batch(
        session=session,
        material_id=material_id,
        release_qty=release_qty,
    )

    return {
        "released": len(created_ids) > 0,
        "release_qty": release_qty,
        "created_ids": created_ids,
        "min_done_qty": calc.get("min_done_qty", 0),
        "released_total": calc.get("released_total", 0),
        "message": "B109 released new B110 batch",
    }
"""


# 20260830版
def release_b109_to_b110_batch(session, material_id):

    # ============================================================
    # 20260830
    # B109 -> B110 增量釋放
    #
    # 防止：
    #
    #   B109 已完成 28
    #
    #   第一次：
    #       released_total = 0
    #       release_qty    = 28
    #       → 建立 batch 1
    #
    #   第二次 API 又進來：
    #       DB 已經有 batch 1 = 28
    #       min_done_qty   = 28
    #
    #       28 - 28 = 0
    #
    #       → 不得再建立 batch 2
    #
    # 注意：
    # 一個 release_batch_no 可能有 b1 / b2 / b3 多筆 B110，
    # 所以不能直接 SUM(B110.must_receive_qty)，
    # 否則：
    #
    #   batch 1 qty=28
    #   b1=28
    #   b2=28
    #
    # 會錯算成 56。
    #
    # 必須：
    #   每個 release_batch_no 只計一次 qty，
    #   再把各 batch 加總。
    # ============================================================

    try:

        # ------------------------------------------------------------
        # 1. 鎖 Material
        #
        # 即使外層 updateAssembleProcessStep() 已經鎖過，
        # 這裡仍保留防呆。
        #
        # 若未來其他 API 直接呼叫此 helper，
        # 也能避免同一 material 同時 release。
        # ------------------------------------------------------------

        material_record = (
            session.query(Material)
            .filter(
                Material.id == material_id
            )
            .with_for_update()
            .first()
        )

        if not material_record:

            return {
                "released": False,
                "release_qty": 0,
                "created_ids": [],
                "min_done_qty": 0,
                "released_total": 0,
                "message": (
                    f"material_id={material_id} not found"
                ),
            }


        # ------------------------------------------------------------
        # 2. 計算目前 B109 可以釋放到哪裡
        # ------------------------------------------------------------

        calc = calc_b109_releasable_qty_batch(
            session,
            material_id
        )


        if not calc.get("ok"):

            return {
                "released": False,
                "release_qty": 0,
                "created_ids": [],
                "min_done_qty":
                    int(
                        calc.get(
                            "min_done_qty",
                            0
                        ) or 0
                    ),
                "released_total":
                    int(
                        calc.get(
                            "released_total",
                            0
                        ) or 0
                    ),
                "message":
                    calc.get(
                        "message",
                        ""
                    ),
            }


        # ------------------------------------------------------------
        # 3. B109 目前真正可釋放累計量
        #
        # 例如：
        #   a1 = 28
        #
        # min_done_qty = 28
        # ------------------------------------------------------------

        min_done_qty = int(
            calc.get(
                "min_done_qty",
                0
            ) or 0
        )


        # ============================================================
        # 4. 重新從 DB 計算「已經釋放多少」
        #
        # 不完全相信 calc.released_total。
        #
        # reason = B109_RELEASE_BATCH
        #
        # 每一個 release_batch_no 只取一次 qty。
        # ============================================================

        released_batch_rows = (
            session.query(
                Assemble.release_batch_no,

                func.max(
                    func.coalesce(
                        Assemble.must_receive_qty,
                        0
                    )
                ).label(
                    "batch_qty"
                )
            )
            .filter(
                Assemble.material_id
                == material_id
            )
            .filter(
                Assemble.work_num
                == "B110"
            )
            .filter(
                Assemble.reason
                == "B109_RELEASE_BATCH"
            )
            .filter(
                Assemble.release_batch_no
                > 0
            )
            .group_by(
                Assemble.release_batch_no
            )
            .all()
        )


        released_total = 0


        for (
            batch_no,
            batch_qty
        ) in released_batch_rows:

            released_total += int(
                batch_qty or 0
            )


        # ============================================================
        # 5. 真正本次增量
        #
        # 本次 release =
        #
        #   B109 可釋放累計
        #       -
        #   B110 已釋放累計
        # ============================================================

        release_qty = max(
            min_done_qty
            - released_total,
            0
        )


        print(
            "[B109 -> B110 RELEASE CHECK]",
            {
                "material_id":
                    material_id,

                "calc_release_qty":
                    int(
                        calc.get(
                            "release_qty",
                            0
                        ) or 0
                    ),

                "min_done_qty":
                    min_done_qty,

                "db_released_total":
                    released_total,

                "real_release_qty":
                    release_qty,

                "existing_batches":
                    [
                        {
                            "batch_no":
                                int(
                                    batch_no or 0
                                ),

                            "qty":
                                int(
                                    batch_qty or 0
                                ),
                        }
                        for (
                            batch_no,
                            batch_qty
                        )
                        in released_batch_rows
                    ],
            }
        )


        # ============================================================
        # 6. 沒有新的數量可以釋放
        #
        # 很重要：
        #
        # 第二次 API 若又進來，
        #
        #   min_done_qty  = 28
        #   released_total = 28
        #
        # → release_qty = 0
        #
        # 直接 return，
        # 不建立第二個 batch。
        # ============================================================

        if release_qty <= 0:

            return {
                "released": False,
                "release_qty": 0,
                "created_ids": [],
                "min_done_qty":
                    min_done_qty,
                "released_total":
                    released_total,
                "message":
                    "no new B110 batch to release",
            }


        # ============================================================
        # 7. 建立新的 B110 batch
        # ============================================================

        created_ids = (
            create_b110_batch_rows_batch(
                session=session,
                material_id=material_id,
                release_qty=release_qty,
            )
        )


        # ------------------------------------------------------------
        # create helper 防呆
        # ------------------------------------------------------------

        if not created_ids:

            return {
                "released": False,
                "release_qty": 0,
                "created_ids": [],
                "min_done_qty":
                    min_done_qty,
                "released_total":
                    released_total,
                "message":
                    "B110 batch row was not created",
            }


        # ============================================================
        # 8. 成功
        # ============================================================

        return {
            "released": True,
            "release_qty":
                release_qty,
            "created_ids":
                created_ids,
            "min_done_qty":
                min_done_qty,
            "released_total":
                released_total
                + release_qty,
            "message":
                "B109 released new B110 batch",
        }


    except Exception as e:

        print(
            "release_b109_to_b110_batch ERROR:",
            repr(e)
        )

        raise


def pick_user_list(bucket, pt: str, mid: str):
    # 從 user_ids_by_type 取出該製程/料號的名單（兼容 list 或字串)
    val = (bucket.get(pt) or {}).get(mid)
    if val is None:
        return []
    # 目前 user_ids_by_type(as_string=False) 回 list，若未來改成字串也可相容
    if isinstance(val, str):
        return [u.strip() for u in val.split(',') if u.strip()]
    return list(val)


# 20260731版 add
def sync_b110_remaining_qty(
    s,
    material_id,
    release_batch_no,
    remain_qty,
    now_str=None,
    source_assemble_id=None,
):
    """同步尚未開始的同批 B110 後續工序；保留所有歷史報工。

    來源工序由呼叫端更新。遇到其他進行中或部分完成的工序時，
    拒絕同步並讓呼叫端 rollback，避免靜默產生數量不一致。
    """
    material_id = int(material_id)
    release_batch_no = int(release_batch_no or 0)
    remain_qty = int(remain_qty)
    if remain_qty < 0:
        raise ValueError("B110 剩餘數量不可小於 0")
    if source_assemble_id is None:
        raise ValueError("必須提供 source_assemble_id，避免同步覆寫來源工序")
    source_assemble_id = int(source_assemble_id)

    rows = (
        s.query(Assemble)
        .filter(Assemble.material_id == material_id)
        .filter(Assemble.work_num == 'B110')
        .filter(func.coalesce(Assemble.release_batch_no, 0) == release_batch_no)
        .filter(Assemble.reason == 'B109_RELEASE_BATCH')
        .order_by(Assemble.id.asc())
        .with_for_update()
        .all()
    )
    # 先檢查整批，再執行更新；任何不安全狀態均拒絕此次異常操作。
    to_update = []
    for row in rows:
        if int(row.id) == source_assemble_id:
            continue
        stock_in = (
            s.query(Process.id)
            .filter(Process.assemble_id == row.id, Process.process_type == 31)
            .first()
        )
        completed = (
            s.query(Process.id)
            .filter(Process.assemble_id == row.id, Process.process_type == 22,
                    Process.end_time.isnot(None))
            .first()
        )
        if (stock_in or completed or int(row.whichStation or 0) == 3
                or bool(row.isWarehouseStationShow)):
            continue  # 已完成/入庫：絕對不改歷史數量

        any_process = (
            s.query(Process.id)
            .filter(Process.assemble_id == row.id, Process.process_type == 22)
            .first()
        )
        if (any_process or int(row.total_completed_qty or 0) != 0
                or int(row.completed_qty or 0) != 0
                or int(row.allOk_qty or 0) != 0):
            raise ValueError(
                f"B110 工序 assemble_id={row.id} 已開始或有報工，"
                "不可自動同步異常剩餘量，請人工檢查"
            )
        to_update.append(row)

    for row in to_update:
        row.must_receive_qty = remain_qty
        row.ask_qty = remain_qty
        row.must_receive_end_qty = remain_qty
        # 尚未開始、沒有歷史報工的後續工序，才可調整批次要求上限。
        row.total_ask_qty = remain_qty
        if now_str:
            row.update_time = now_str
    return to_update


# 20260806版 add
def _normalize_bool(value, default=False):
    # 將資料庫、JSON、字串值安全轉成 bool。
    #
    # False:
    #     False, 0, '0', 'false', 'False',
    #     'no', 'off', '', None
    #
    # True:
    #     True, 1, '1', 'true', 'True',
    #     'yes', 'on'

    if value is None:
        return default

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        return value != 0

    text = str(value).strip().lower()

    if text in {
        '1',
        'true',
        'yes',
        'y',
        'on',
    }:
        return True

    if text in {
        '0',
        'false',
        'no',
        'n',
        'off',
        '',
        'none',
        'null',
    }:
        return False

    return default



# 20260812版
def get_parallel_orders(session, process):

    # 回傳同一位員工、同製程(Process Type)、
    # 且與目前 Process 時間重疊的工單資訊。

    # 尚未開始或尚未結束，不分析
    if not process.begin_time or not process.end_time:
        return {
            "is_parallel": False,
            "parallel_order_count": 0,
            "parallel_total_orders": 1,
            "parallel_orders": [],
        }

    parallel_processes = (
        session.query(Process)
        .join(Material, Material.id == Process.material_id)
        .filter(
            Process.id != process.id,

            Process.user_id == process.user_id,

            Process.process_type == process.process_type,

            Process.begin_time < process.end_time,

            Process.end_time > process.begin_time
        )
        .all()
    )

    parallel_orders = sorted({
        p.material.order_num
        for p in parallel_processes
        if p.material
    })

    return {

        "is_parallel":
            len(parallel_orders) > 0,

        "parallel_order_count":
            len(parallel_orders),

        "parallel_total_orders":
            len(parallel_orders) + 1,

        "parallel_orders":
            parallel_orders,
    }


def read_all_p_part_process_code_p():
    #
    # 從 p_part 資料表讀取所有製程資料，組出：
    #
    #     code_to_assembleStep = { '100-01': step_code, '100-02': step_code, ... }
    #
    # 規則：
    #   - 使用 P_Part.part_code 當 key 的來源，例如 'B100-01'
    #   - 若 part_code 以 'B' 開頭，就去掉 'B'，變成 '100-01' 當 dict 的 key
    #   - value 直接使用 P_Part.process_step_code

    session = Session()
    code_to_assembleStep = {}

    try:
        parts = session.query(P_Part).order_by(P_Part.id).all()
        print(f"read_all_p_part_process_code_p(): 從 p_part 讀到 {len(parts)} 筆資料")

        for part in parts:
            raw_code = (part.part_code or "").strip()
            if not raw_code:
                continue

            # 去掉開頭 'B'，跟原本 Excel 版的行為一致
            if raw_code.startswith("B"):
                key = raw_code[1:]   # 'B100-01' -> '100-01'
            else:
                key = raw_code

            step = part.process_step_code or 0
            if not step:
                # 若 process_step_code 為 0 或 None，就略過（必要時可以改成保留）
                continue

            # 若同一個 key 被多筆覆蓋，印出提示（最後一筆會生效）
            if key in code_to_assembleStep and code_to_assembleStep[key] != step:
                print(
                    f"  ⚠️ key={key} 已有 step={code_to_assembleStep[key]}，"
                    f"這筆 part_code={raw_code} 的 step={step} 會覆蓋前一筆"
                )

            code_to_assembleStep[key] = step

    finally:
        session.close()

    print("read_all_p_part_process_code_p(), 從 p_part 組完，總筆數:", len(code_to_assembleStep))
    return code_to_assembleStep


def map_pt(row):
    #
    # 3 -> 21, 2 -> 22, 1 -> 23，其餘預設 23。
    # 支援欄位名：process_step_code / process_step / step_code
    # row 可為 dict 或 ORM 物件。

    code = get_val(row, 'process_step_code')
    if code is None:
        code = get_val(row, 'process_step')
    if code is None:
        code = get_val(row, 'step_code')

    try:
        code = int(code) if code is not None else None
    except Exception:
        code = None

    if code == 3:
        return 21
    if code == 2:
        return 22
    if code == 1:
        return 23
    return 23


def get_val(row, key, default=None):
    # 同時支援 dict 與 ORM 物件取值。
    if isinstance(row, dict):
        return row.get(key, default)
    return getattr(row, key, default)

