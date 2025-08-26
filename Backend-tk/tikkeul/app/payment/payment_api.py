import base64
import os
import uuid
import requests
import logging
from flask import Blueprint, request, jsonify, render_template, session
from app.include.conn import get_db_connection

#Git Update 테스트용 (0826)

payment_bp = Blueprint('payment_bp', __name__)
log = logging.getLogger(__name__)

TOSS_SECRET_KEY = os.getenv("TOSS_SECRET_KEY", "test_sk_Z61JOxRQVEBOqMmEmMqyrW0X9bAq")
TOSS_API_URL = "https://api.tosspayments.com/v1/payments/confirm"


@payment_bp.route('/payment_api', methods=['POST'])
def create_payment():
    data = request.get_json(silent=True) or {}
    name = session.get('name')
    user_id = session.get('id')

    if not user_id:
        return jsonify({"error": "로그인이 필요합니다."}), 401

    # 입력 검증
    uuid_order_ref = str(uuid.uuid4())
    try:
        amount = int(data.get('amount'))
    except Exception:
        return jsonify({"error": "금액 형식이 올바르지 않습니다."}), 400

    order_name = data.get('title') or ''
    venue = data.get('venue') or ''
    event_date = data.get('event_date') or ''
    seat_info = data.get('seat_info') or ''
    seat_id = data.get('seat_id')
    event_id = data.get('event_id')
    seat_select = data.get('seat_select')

    if not (event_id and seat_id):
        return jsonify({"error": "필수 파라미터 누락 (event_id, seat_id)"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # 사용자 idx
            cursor.execute("SELECT idx FROM users WHERE id = %s", (user_id,))
            user_row = cursor.fetchone()
            if not user_row:
                return jsonify({"error": "로그인된 사용자 정보를 찾을 수 없습니다."}), 400
            user_idx = user_row["idx"]

            # 기존 주문 조회 (같은 좌석이면 재사용)
            cursor.execute("""
                SELECT order_id, status
                FROM orders
                WHERE user_idx=%s AND event_id=%s AND seat_id=%s
                LIMIT 1
            """, (user_idx, event_id, seat_id))
            existing_order = cursor.fetchone()

            if existing_order:
                if existing_order["status"] == "CONFIRMED":
                    return jsonify({"error": "이미 결제가 완료된 주문입니다."}), 400

                order_pk = existing_order["order_id"]
                cursor.execute("""
                    UPDATE orders
                    SET status='PENDING',
                        reserved_at=NOW(),
                        order_uuid=%s
                    WHERE order_id=%s
                """, (uuid_order_ref, order_pk))
            else:
                cursor.execute("""
                    INSERT INTO orders (user_idx, event_id, seat_id, seat_select, status, reserved_at, order_uuid)
                    VALUES (%s, %s, %s, %s, %s, NOW(), %s)
                """, (user_idx, event_id, seat_id, seat_select, 'PENDING', uuid_order_ref))
                order_pk = cursor.lastrowid

        conn.commit()
    except Exception as e:
        log.exception("❌ 주문 생성 중 DB 오류")
        return jsonify({"error": "주문 생성 중 오류가 발생했습니다."}), 500
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # 세션에 결제 정보 (있으면 편리, 없더라도 콜백은 DB로 처리 가능)
    session['payment_info'] = {
        'uuid_order_ref': uuid_order_ref,
        'order_id': order_pk,
        'order_name': order_name,
        'venue': venue,
        'event_date': event_date,
        'seat_info': seat_info,
        'seat_id': seat_id,
        'event_id': event_id,
        'amount': amount
    }

    return jsonify({
        'orderId': uuid_order_ref,
        'orderName': order_name,
        'amount': amount,
        'customerName': name
    })


@payment_bp.route('/success')
def success():
    # Toss 리다이렉트 파라미터 (참고용)
    payment_key = request.args.get("paymentKey")
    order_uuid = request.args.get("orderId")  # Toss가 돌려준 orderId (우리가 보낸 uuid)
    amount_qs = request.args.get("amount")

    if not (payment_key and order_uuid):
        return render_template("/payments/fail.html",
                               message="필수 결제 정보가 없습니다.",
                               code="PARAM_MISSING")

    # 서버 기준 결제 정보: 세션 없이도 DB에서 추적 (세션은 있으면 보조)
    payment_info = session.get('payment_info') or {}

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                # 1) 주문 조회 + 잠금 (동시성 방지)
                cursor.execute("""
                    SELECT order_id, status, user_idx, event_id
                    FROM orders
                    WHERE order_uuid=%s
                    FOR UPDATE
                """, (order_uuid,))
                order_row = cursor.fetchone()

                if not order_row:
                    # 세션 fallback (예외적)
                    order_id = payment_info.get('order_id')
                    if not order_id:
                        return render_template("/payments/fail.html",
                                               message="주문을 찾을 수 없습니다.",
                                               code="ORDER_NOT_FOUND")
                    cursor.execute("""
                        SELECT order_id, status, user_idx, event_id
                        FROM orders WHERE order_id=%s
                        FOR UPDATE
                    """, (order_id,))
                    order_row = cursor.fetchone()
                    if not order_row:
                        return render_template("/payments/fail.html",
                                               message="주문을 찾을 수 없습니다.",
                                               code="ORDER_NOT_FOUND")

                order_id = order_row["order_id"]
                current_status = order_row["status"]

                # 2) 이미 확정된 주문이면 멱등 처리: 결제 정보만 읽어 템플릿 렌더
                cursor.execute("SELECT payment_id, payment_code, amount, method, status FROM payments WHERE order_id=%s", (order_id,))
                pay_row = cursor.fetchone()
                if pay_row and pay_row.get("status") == "APPROVED":
                    return render_template("/payments/success.html", payment_data={
                        "orderId": order_uuid,
                        "paymentKey": pay_row.get("payment_code"),
                        "totalAmount": pay_row.get("amount"),
                        "method": pay_row.get("method"),
                        "ticketName": payment_info.get('order_name'),
                        "place": payment_info.get('venue'),
                        "date": payment_info.get('event_date'),
                        "seat": payment_info.get('seat_info'),
                        "payment_id": pay_row.get("payment_id")
                    })

                # 3) 서버 기준 금액 확보 (세션 → 없으면 DB에 저장하도록 확장 가능)
                try:
                    session_amount = int(payment_info.get('amount'))
                except Exception:
                    # 필요 시 orders에 amount를 저장해 두고 여기서 읽도록 권장
                    return render_template("/payments/fail.html",
                                           message="결제 금액 정보가 유효하지 않습니다.",
                                           code="AMOUNT_INVALID")

                if amount_qs and str(session_amount) != str(amount_qs):
                    print(f"⚠️ amount mismatch (query={amount_qs}, session={session_amount})")

                # 4) Toss 승인 요청 (서버가 가진 값으로 보냄)
                encoded_secret_key = base64.b64encode((TOSS_SECRET_KEY + ":").encode("utf-8")).decode("utf-8")
                headers = {"Authorization": f"Basic {encoded_secret_key}", "Content-Type": "application/json"}
                payload = {"paymentKey": payment_key, "orderId": order_uuid, "amount": session_amount}
                print(f"➡️ Toss confirm payload: {payload}")

                resp = requests.post(TOSS_API_URL, json=payload, headers=headers, timeout=8)
                try:
                    resp.raise_for_status()
                except requests.HTTPError:
                    print(f"❌ Toss 응답: {resp.text[:500]}")
                    raise

                toss = resp.json() or {}
                method_val = toss.get("method")
                method_str = method_val.upper() if isinstance(method_val, str) else "CARD"
                total_amount = toss.get("totalAmount") if toss.get("totalAmount") is not None else session_amount

                # 5) 주문 확정 + 결제 업서트 (멱등)
                cursor.execute("""
                    UPDATE orders
                    SET status='CONFIRMED', order_code=%s
                    WHERE order_id=%s
                """, (toss.get("orderId"), order_id))

                cursor.execute("""
                    INSERT INTO payments (order_id, payment_code, amount, method, status, paid_at)
                    VALUES (%s, %s, %s, %s, %s, NOW())
                    ON DUPLICATE KEY UPDATE
                        payment_code = VALUES(payment_code),
                        amount       = VALUES(amount),
                        method       = VALUES(method),
                        status       = 'APPROVED',
                        paid_at      = NOW()
                """, (order_id, toss.get("paymentKey"), total_amount, method_str, 'APPROVED'))

                # 렌더용 payment_id 확보
                cursor.execute("SELECT payment_id FROM payments WHERE order_id=%s", (order_id,))
                row = cursor.fetchone()
                payment_id_for_view = row["payment_id"] if row else None

            conn.commit()

        return render_template("/payments/success.html", payment_data={
            "orderId": toss.get("orderId"),
            "paymentKey": toss.get("paymentKey"),
            "totalAmount": total_amount,
            "method": method_str,
            "ticketName": payment_info.get('order_name'),
            "place": payment_info.get('venue'),
            "date": payment_info.get('event_date'),
            "seat": payment_info.get('seat_info'),
            "payment_id": payment_id_for_view
        })

    except requests.HTTPError:
        return render_template("/payments/fail.html",
                               message="결제 승인 요청이 거절되었습니다. 요청 값을 확인하세요.",
                               code="TOSS_400")
    except Exception as e:
        print(f"❌ 결제 승인 실패: {str(e)}")
        # 실패 기록 (이미 CONFIRMED 된 상태이면 덮지 않음)
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # 주문이 존재하면 CANCELLED로
                    if 'order_id' in locals():
                        cursor.execute("UPDATE orders SET status=%s WHERE order_id=%s AND status!='CONFIRMED'", ('CANCELLED', order_id))
                        cursor.execute("""
                            INSERT INTO payments (order_id, amount, method, status, paid_at)
                            VALUES (%s, %s, %s, %s, NOW())
                            ON DUPLICATE KEY UPDATE
                                status='FAILED',
                                paid_at=NOW()
                        """, (order_id, payment_info.get('amount') or 0, 'CARD', 'FAILED'))
                conn.commit()
        except Exception as ee:
            print(f"결제 실패 기록 중 오류: {str(ee)}")

        return render_template("/payments/fail.html",
                               message="결제 승인 처리 중 오류가 발생했습니다.",
                               code="UNKNOWN")
