# app/member/cancel_seats.py
from flask import Blueprint, jsonify, request
from app.include.conn import get_db_connection
import logging, traceback

log = logging.getLogger(__name__)
cancel_seats_bp = Blueprint('cancel_seats_bp', __name__)

SEAT_DELIM = "|:|"
PRICE_TITLES_ORDER = ["일반(정가)", "학생 할인", "초등학생 이하"]  # seat_select 순서 가정

# 🔧 좌석 해제 시 user_id 를 무엇으로 비울지 설정
# - seats.user_id 가 NOT NULL 이라면 빈 문자열('') 같은 non-null 값으로!
# - user_id 를 건드리지 않으려면 None 으로 두세요(= is_reserved 만 0으로).
CLEAR_USER_ID_TO = None   # 예: '' 또는 'unassigned' / 건드리지 않으려면 None

def _err(msg, status=400, **extra):
    p = {"result": "error", "message": msg}
    p.update(extra)
    return jsonify(p), status

def _parse_seat_list(seat_str):
    s = (seat_str or "").strip()
    return [x for x in s.split(SEAT_DELIM) if x] if s else []

def _parse_select_counts(sel_str):
    try:
        parts = (sel_str or "").split(SEAT_DELIM)
        nums = [int(x) if str(x).strip() != "" else 0 for x in parts]
    except Exception:
        nums = [0]
    while len(nums) < 3:
        nums.append(0)
    return nums[:3]

def _distribute_titles_to_seats(seat_ids, select_counts):
    a, b, c = select_counts
    caps = {
        PRICE_TITLES_ORDER[0]: max(0, a),
        PRICE_TITLES_ORDER[1]: max(0, b),
        PRICE_TITLES_ORDER[2]: max(0, c),
    }
    out = {}
    for sid in seat_ids:
        title = None
        for t in PRICE_TITLES_ORDER:
            if caps[t] > 0:
                title = t
                caps[t] -= 1
                break
        if title is None:
            title = PRICE_TITLES_ORDER[0]
        out[str(sid)] = title
    return out

def _count_by_title(seat_ids, seatid_to_title):
    cnt = {t: 0 for t in PRICE_TITLES_ORDER}
    for sid in seat_ids:
        t = seatid_to_title.get(str(sid), PRICE_TITLES_ORDER[0])
        if t in cnt:
            cnt[t] += 1
    return [cnt[PRICE_TITLES_ORDER[0]], cnt[PRICE_TITLES_ORDER[1]], cnt[PRICE_TITLES_ORDER[2]]]

@cancel_seats_bp.route('/cancel_seats', methods=['POST'])
def cancel_seats():
    data = request.get_json(silent=True) or {}
    seat_ids_raw = data.get('seat_ids')
    order_id = data.get('order_id')

    if not seat_ids_raw or not order_id:
        return _err('필수 데이터(seat_ids, order_id)가 없습니다.')

    if not isinstance(seat_ids_raw, list):
        seat_ids_raw = [seat_ids_raw]

    try:
        seat_ids_req = [str(int(s)) for s in seat_ids_raw]
    except Exception:
        return _err('seat_ids는 숫자 또는 숫자 문자열이어야 합니다.')

    # 중복 제거(순서 보존)
    seat_ids_req = list(dict.fromkeys(seat_ids_req))

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # 1) 주문 잠금
            cur.execute("""
                SELECT order_id, order_code, user_idx, event_id, seat_id, seat_select, status
                FROM orders
                WHERE order_id=%s
                FOR UPDATE
            """, (order_id,))
            o = cur.fetchone()
            if not o:
                return _err('해당 주문이 없습니다.', 404)

            original_seat_list = _parse_seat_list(o.get('seat_id'))
            if not original_seat_list:
                return _err('취소할 좌석이 없습니다.')

            # 소유권 검증
            original_set = set(original_seat_list)
            req_set = set(seat_ids_req)
            invalid = sorted(req_set - original_set)
            if invalid:
                return _err('요청한 좌석 중 주문에 포함되지 않은 항목이 있습니다.', invalid_seat_ids=invalid)

            # 2) 좌석 분리(취소 / 잔여)
            cancel_list = [sid for sid in original_seat_list if sid in req_set]
            remain_list  = [sid for sid in original_seat_list if sid not in req_set]

            if len(cancel_list) == 0:
                return _err('유효한 취소 좌석이 없습니다.')

            # 3) seat_select 기반 좌석-카테고리 매핑
            select_counts = _parse_select_counts(o.get('seat_select'))
            seatid_to_title = _distribute_titles_to_seats(original_seat_list, select_counts)

            # 취소/잔여 카운트 계산
            cancel_counts = _count_by_title(cancel_list, seatid_to_title)
            remain_counts = _count_by_title(remain_list, seatid_to_title)

            # 4) 좌석 해제 (NOT NULL 대응)
            ph = ",".join(["%s"] * len(cancel_list))
            if CLEAR_USER_ID_TO is None:
                # user_id 유지, 예약만 해제
                cur.execute(f"""
                    UPDATE seats
                    SET is_reserved=0
                    WHERE seat_id IN ({ph})
                """, tuple(int(s) for s in cancel_list))
            else:
                # user_id 를 non-null 값으로 초기화
                params = tuple([CLEAR_USER_ID_TO] + [int(s) for s in cancel_list])
                cur.execute(f"""
                    UPDATE seats
                    SET is_reserved=0, user_id=%s
                    WHERE seat_id IN ({ph})
                """, params)

            # 5) 주문 처리
            if len(remain_list) == 0:
                # 전체 취소: 기존 주문만 CANCELLED
                cur.execute("""
                    UPDATE orders
                    SET status='CANCELLED'
                    WHERE order_id=%s
                """, (order_id,))
                new_cancel_order_id = None
                new_status = 'CANCELLED'
            else:
                # 부분 취소
                # 5-1) 기존 주문은 잔여 좌석/매수로 업데이트
                cur.execute("""
                    UPDATE orders
                    SET seat_id=%s,
                        seat_select=%s
                    WHERE order_id=%s
                """, (SEAT_DELIM.join(remain_list),
                      SEAT_DELIM.join(str(x) for x in remain_counts),
                      order_id))

                # 5-2) 취소분만 담긴 새 주문(취소 기록용) 생성
                cur.execute("""
                    INSERT INTO orders (order_code, user_idx, event_id, seat_id, seat_select, status, reserved_at)
                    VALUES (%s, %s, %s, %s, %s, 'PARTIAL_CANCELLED', NOW())
                """, (o['order_code'], o['user_idx'], o['event_id'],
                      SEAT_DELIM.join(cancel_list),
                      SEAT_DELIM.join(str(x) for x in cancel_counts)))
                new_cancel_order_id = cur.lastrowid
                new_status = 'PARTIAL_CANCELLED'

        conn.commit()
        return jsonify({
            "result": "ok",
            "order_id": int(order_id),
            "cancel_order_id": new_cancel_order_id,
            "cancelled_count": len(cancel_list),
            "remaining_count": len(remain_list),
            "status": new_status,
            "cancel_select_ids": cancel_counts,
            "remain_select_ids": remain_counts
        })

    except Exception:
        if conn:
            conn.rollback()
        log.error("cancel_seats error:\n%s", traceback.format_exc())
        return _err('서버 오류가 발생했습니다. 다시 시도해주세요.', 500)
    finally:
        try:
            if conn: conn.close()
        except Exception:
            pass
