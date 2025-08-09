from flask import Blueprint, jsonify, session, request
from app.include.conn import get_db_connection
from datetime import timedelta

booking_bp = Blueprint('booking', __name__)

@booking_bp.route('/booking', methods=['GET'])
def get_booking():
    user_id = session.get('id')
    user_name = session.get('name')
    payment_id = request.args.get('payment_id')
    
    if not user_id:
        return jsonify({"error": "로그인이 필요합니다."}), 401
    
    conn = get_db_connection()
    cursor = conn.cursor()

    # 사용자 idx 가져오기
    cursor.execute("SELECT idx FROM users WHERE id = %s", (user_id,))
    user_row = cursor.fetchone()
    if not user_row:
        cursor.close()
        conn.close()
        return jsonify({"error": "로그인된 사용자 정보를 찾을 수 없습니다."}), 400

    user_idx = user_row["idx"]

    # 주문 및 결제 정보 조회
    query = """
        SELECT 
            o.order_id,
            o.user_idx,
            o.event_id,
            o.seat_id,
            o.status AS order_status,
            o.seat_select,
            o.reserved_at,
            e.title AS event_title,
            e.start_date AS event_date,
            e.venue,
            p.payment_id,
            p.payment_code,
            p.amount,
            p.method,
            p.status AS payment_status,
            p.paid_at
        FROM orders o
        JOIN events e ON o.event_id = e.event_id
        LEFT JOIN payments p ON o.order_id = p.order_id
    """
    if payment_id:
        query += " WHERE o.user_idx = %s AND p.payment_id = %s "
        params = (user_idx,payment_id)
    else:
        query += " WHERE o.user_idx = %s "
        params = (user_idx,)

    query += " ORDER BY o.reserved_at DESC;"

    cursor.execute(query, params)
    rows = cursor.fetchall()

    bookings = []
    for row in rows:
        event_id = row['event_id']

        # 이벤트 가격 정보 조회
        price_query = """
            SELECT price_title, price 
            FROM events_price 
            WHERE event_id = %s
            ORDER BY 
                CASE 
                    WHEN price_title = '일반(정가)' THEN 1
                    WHEN price_title = '학생 할인' THEN 2
                    WHEN price_title = '초등학생 이하' THEN 3
                    ELSE 4
                END
        """
        cursor.execute(price_query, (event_id,))
        prices = cursor.fetchall()

        # 좌석 정보
        seat_ids = row['seat_id'].split('|:|') if row['seat_id'] else []
        select_ids = row['seat_select'].split('|:|') if row['seat_select'] else []

        if seat_ids:
            format_strings = ','.join(['%s'] * len(seat_ids))
            cursor.execute(
                f"SELECT seat_id, seat_number, seat_type FROM seats WHERE seat_id IN ({format_strings})",
                tuple(seat_ids)
            )
            seat_rows = cursor.fetchall()
        else:
            seat_rows = []

        # 응답 구조 구성
        bookings.append({
            "order_id": row['order_id'],
            "select_ids": select_ids,
            "event_title": row['event_title'],
            "event_date": row['event_date'].strftime("%Y.%m.%d(%a) %H:%M") if row['event_date'] else None,
            "late_cancel_date": (row['event_date'] + timedelta(days=1)).strftime("%Y.%m.%d(%a) %H:%M") if row['event_date'] else None,
            "event_venue": row['venue'],
            "seat_ids": seat_ids,
            "order_status": row['order_status'],
            "payment_status": row['payment_status'],
            "reserved_at": row['reserved_at'].strftime("%Y.%m.%d(%a) %H:%M") if row['reserved_at'] else None,
            "user_name": user_name,
            "payment": {
                "payment_id": row['payment_id'],
                "payment_code": row['payment_code'],
                "amount": float(row['amount']) if row['amount'] else None,
                "method": row['method'],
                "payment_status": row['payment_status'],
                "paid_at": row['paid_at'].strftime("%Y.%m.%d(%a) %H:%M") if row['paid_at'] else None
            },
            "seat_rows": seat_rows,
            "seat_prices": prices  # <- 여기 포함됨
        })

    cursor.close()
    conn.close()

    return jsonify({"result": "ok", "bookings": bookings})