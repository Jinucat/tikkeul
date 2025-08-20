from flask import Blueprint, request, jsonify, session
from app.include.conn import get_db_connection
from datetime import timedelta
import traceback, logging

log = logging.getLogger(__name__)
booking_bp = Blueprint("booking_bp", __name__)

PRICE_TITLES_ORDER = ["일반(정가)", "학생 할인", "초등학생 이하"]
SEAT_DELIM = "|:|"

def _fmt(dt):
    return dt.strftime("%Y.%m.%d(%a) %H:%M") if dt else None

def _parse_seat_ids(seat_str: str):
    s = (seat_str or "").strip()
    return [int(x) for x in s.split(SEAT_DELIM) if x] if s else []

def _parse_seat_select(sel_str: str):
    parts = (sel_str or "").split(SEAT_DELIM)
    out = []
    for i in range(3):
        try:
            out.append(int(parts[i]))
        except Exception:
            out.append(0)
    return out[:3]

@booking_bp.route("/booking", methods=["GET"])
def get_booking():
    payment_id = request.args.get("payment_id")
    order_id   = request.args.get("order_id")

    # ===== 목록 =====
    if not payment_id:
        user_id = session.get("id")
        if not user_id:
            return jsonify({"result": "error", "message": "로그인이 필요합니다."}), 401

        conn = None
        try:
            conn = get_db_connection()
            with conn.cursor() as cur:
                cur.execute("SELECT idx FROM users WHERE id=%s", (user_id,))
                u = cur.fetchone()
                if not u:
                    return jsonify({"result": "error", "message": "사용자를 찾을 수 없습니다."}), 400
                user_idx = u["idx"]

                where_extra = " AND o.order_id = %s" if order_id else ""
                params = (user_idx,) + ((order_id,) if order_id else ())
                
                cur.execute(f"""
                    SELECT
                        pm.payment_id, pm.payment_code, pm.amount, pm.method,
                        pm.status AS payment_status, pm.paid_at,
                        o.order_id, o.order_code, o.seat_id, o.seat_select,
                        o.status AS order_status, o.reserved_at,
                        o.event_id,
                        e.title AS event_title, e.venue AS event_venue, e.start_date AS event_date
                    FROM orders o
                    JOIN events e ON e.event_id = o.event_id
                    LEFT JOIN payments pm ON pm.order_id = o.order_id
                    WHERE o.user_idx = %s{where_extra}
                    ORDER BY o.reserved_at DESC, pm.payment_id DESC
                """, params)
                rows = cur.fetchall() or []

                price_cache = {}

                def get_price_map(event_id: int):
                    if event_id in price_cache:
                        return price_cache[event_id]
                    cur.execute("""
                        SELECT price_title, price
                        FROM events_price
                        WHERE event_id=%s
                    """, (event_id,))
                    m = {'일반(정가)': 0, '학생 할인': 0, '초등학생 이하': 0}
                    for rp in (cur.fetchall() or []):
                        try:
                            m[rp["price_title"]] = int(rp["price"])
                        except Exception:
                            m[rp["price_title"]] = 0
                    price_cache[event_id] = m
                    return m

                bookings = []
                for r in rows:
                    seat_ids   = _parse_seat_ids(r.get("seat_id"))
                    sel_counts = _parse_seat_select(r.get("seat_select"))
                    prices     = get_price_map(r["event_id"])

                    cancle_amount = (
                        sel_counts[0] * prices['일반(정가)'] +
                        sel_counts[1] * prices['학생 할인'] +
                        sel_counts[2] * prices['초등학생 이하']
                    )

                    bookings.append({
                        "order_id": r["order_id"],
                        "order_code": r["order_code"],
                        "reserved_at": _fmt(r["reserved_at"]),
                        "event_title": r["event_title"],
                        "event_date": _fmt(r["event_date"]),
                        "event_venue": r["event_venue"],
                        "seat_ids": seat_ids,
                        "order_status": r["order_status"],
                        "cancle_amount": cancle_amount,
                        "payment_status": r["payment_status"],
                        "payment": {
                            "payment_id": r["payment_id"],
                            "payment_code": r["payment_code"],
                            "amount": int(r["amount"]) if r["amount"] is not None else None,
                            "method": r["method"],
                            "paid_at": _fmt(r["paid_at"]) if r["paid_at"] else None
                        },
                    })

            return jsonify({"result": "ok", "bookings": bookings})

        except Exception:
            log.error("booking list error:\n%s", traceback.format_exc())
            return jsonify({"result": "error", "message": "서버 오류"}), 500
        finally:
            try:
                if conn: conn.close()
            except:
                pass

    # ===== 상세 =====
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # seat_select 만 orders에서 읽어오면 됨
            cur.execute("""
                SELECT
                    pm.payment_id, pm.order_id, pm.amount, pm.method, pm.payment_code,
                    o.user_idx, o.event_id, o.seat_id, o.seat_select,  -- ★ seat_select 사용
                    o.reserved_at, o.status,
                    e.title AS event_title, e.venue AS event_venue,
                    e.start_date AS event_date
                FROM payments pm
                JOIN orders o ON o.order_id = pm.order_id
                JOIN events e ON e.event_id = o.event_id
                WHERE pm.payment_id = %s
                LIMIT 1
            """, (payment_id,))
            row = cur.fetchone()
            if not row:
                return jsonify({"result": "error", "message": "예매 정보를 찾을 수 없습니다."}), 404

            event_date = row["event_date"]
            late_cancel_date = event_date + timedelta(days=1) if event_date else None

            # 좌석 id 파싱
            remaining_ids = _parse_seat_ids(row.get("seat_id"))
            # ★ select_ids = orders.seat_select 그대로
            select_ids = _parse_seat_select(row.get("seat_select"))

            # 관람자명
            cur.execute("SELECT name FROM users WHERE idx=%s", (row["user_idx"],))
            u = cur.fetchone()
            user_name = u["name"] if u else ""

            # 좌석 상세(번호 표시용)
            seat_rows = []
            if remaining_ids:
                placeholders = ",".join(["%s"] * len(remaining_ids))
                cur.execute(f"""
                    SELECT seat_id, seat_number
                    FROM seats
                    WHERE seat_id IN ({placeholders})
                    ORDER BY FIELD(seat_id, {placeholders})   -- 원래 순서 유지
                """, tuple(remaining_ids) + tuple(remaining_ids))
                seat_rows = [{"seat_id": r["seat_id"], "seat_number": r["seat_number"]} for r in cur.fetchall()]

            # 가격표
            cur.execute("""
                SELECT price_title, price
                FROM events_price
                WHERE event_id=%s
            """, (row["event_id"],))
            raw_prices = cur.fetchall() or []
            price_by_title = {rp["price_title"]: int(rp["price"]) for rp in raw_prices}
            seat_prices = [{"price_title": t, "price": price_by_title.get(t, 0)} for t in PRICE_TITLES_ORDER]

            bookings = [{
                "order_id": row["order_id"],
                "event_title": row["event_title"],
                "event_date": _fmt(event_date),
                "event_venue": row["event_venue"],
                "reserved_at": _fmt(row["reserved_at"]),
                "late_cancel_date": _fmt(late_cancel_date),
                "user_name": user_name,
                "seat_rows": seat_rows,        # [{seat_id, seat_number}]
                "seat_prices": seat_prices,    # [{price_title, price}] * 3
                "select_ids": select_ids,      # ★ orders.seat_select
                "payment": {
                    "payment_id": row["payment_id"],
                    "payment_code": row["payment_code"],
                    "amount": int(row["amount"]) if row["amount"] is not None else None,
                    "method": row["method"]
                }
            }]

        return jsonify({"result": "ok", "bookings": bookings})

    except Exception:
        log.error("booking detail error:\n%s", traceback.format_exc())
        return jsonify({"result": "error", "message": "서버 오류"}), 500
    finally:
        try:
            if conn: conn.close()
        except:
            pass
