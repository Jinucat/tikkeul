import base64
import os
import uuid
import requests
from flask import Blueprint, request, jsonify, render_template, session
from app.include.conn import get_db_connection  # DB 연결 함수 추가

payment_bp = Blueprint('payment_bp', __name__)

# 테스트 시크릿 키
TOSS_SECRET_KEY = os.getenv("TOSS_SECRET_KEY", "test_sk_Z61JOxRQVEBOqMmEmMqyrW0X9bAq")
TOSS_API_URL = "https://api.tosspayments.com/v1/payments/confirm"


@payment_bp.route('/payment_api', methods=['POST'])
def create_payment():
    data = request.get_json()
    name = session.get('name')
    user_id = session.get('id')

    if data is None:
        return jsonify({"error": "Invalid or missing JSON in request"}), 400

    uuid_order_ref = str(uuid.uuid4())  # 결제용 UUID (Toss에 전달할 orderId)
    amount = data.get('amount')
    order_name = data.get('title')
    venue = data.get('venue')
    event_date = data.get('event_date')
    seat_info = data.get('seat_info')
    seat_id = data.get('seat_id')
    event_id = data.get('event_id')
    seat_select = data.get('seat_select')

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 사용자 idx 조회
        cursor.execute("SELECT idx FROM users WHERE id = %s", (user_id,))
        user_row = cursor.fetchone()
        if not user_row:
            return jsonify({"error": "로그인된 사용자 정보를 찾을 수 없습니다."}), 400
        user_idx = user_row["idx"]

        # 기존 동일 예약 존재 여부 확인
        cursor.execute("""
            SELECT order_id, status FROM orders
            WHERE user_idx = %s AND event_id = %s AND seat_id = %s
        """, (user_idx, event_id, seat_id))
        existing_order = cursor.fetchone()

        if existing_order:
            if existing_order["status"] == "CONFIRMED":
                # 이미 결제 완료 상태 → 재결제 불가
                return jsonify({"error": "이미 결제가 완료된 주문입니다."}), 400

            # 기존 주문이 PENDING 또는 CANCELLED 상태라면 업데이트
            order_pk = existing_order["order_id"]
            cursor.execute("""
                UPDATE orders 
                SET status='PENDING', reserved_at=NOW() 
                WHERE order_id=%s
            """, (order_pk,))
        else:
            # 신규 주문 → INSERT
            cursor.execute("""
                INSERT INTO orders (user_idx, event_id, seat_id, seat_select, status, reserved_at)
                VALUES (%s, %s, %s, %s, %s, NOW())
            """, (user_idx, event_id, seat_id, seat_select, 'PENDING'))
            order_pk = cursor.lastrowid

        conn.commit()
        cursor.close()
        conn.close()

        # 세션에 결제 관련 데이터 저장
        session['payment_info'] = {
            'uuid_order_ref': uuid_order_ref,  # Toss 결제용 UUID
            'order_id': order_pk,             # DB PK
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

    except Exception as e:
        print(f"❌ 주문 생성 중 DB 오류: {str(e)}")
        return jsonify({"error": "주문 생성 중 오류가 발생했습니다."}), 500


@payment_bp.route('/success')
def success():
    payment_key = request.args.get("paymentKey")
    uuid_order_ref = request.args.get("orderId")  # Toss에서 넘어온 UUID
    amount = request.args.get("amount")

    # 세션에서 결제 관련 데이터 불러오기
    payment_info = session.get('payment_info', {})
    order_id = payment_info.get('order_id')
    venue = payment_info.get('venue')
    order_name = payment_info.get('order_name')
    event_date = payment_info.get('event_date')
    seat_info = payment_info.get('seat_info')
    existing_payment = None
    
    try:
        # Toss 결제 승인 요청
        encoded_secret_key = base64.b64encode((TOSS_SECRET_KEY + ":").encode("utf-8")).decode("utf-8")
        headers = {"Authorization": f"Basic {encoded_secret_key}", "Content-Type": "application/json"}
        response = requests.post(
            TOSS_API_URL,
            json={"paymentKey": payment_key, "orderId": uuid_order_ref, "amount": amount},
            headers=headers
        )
        response.raise_for_status()

        toss_data = response.json()
        # 트랜잭션 시작 (자동 관리)
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                # orders 상태를 CONFIRMED로 변경
                cursor.execute("UPDATE orders SET status=%s, order_code=%s WHERE order_id=%s", ('CONFIRMED', toss_data.get("orderId"), order_id))

                # payments 테이블 중복 체크 후 UPSERT
                cursor.execute("SELECT payment_id FROM payments WHERE order_id=%s", (order_id,))
                existing_payment = cursor.fetchone()

                if existing_payment:
                    cursor.execute("""
                        UPDATE payments 
                        SET payment_code=%s, amount=%s, method=%s, status=%s, paid_at=NOW()
                        WHERE payment_id=%s
                    """, (
                        toss_data.get("paymentKey"),
                        toss_data.get("totalAmount"),
                        toss_data.get("method").upper(),
                        'APPROVED',
                        existing_payment["payment_id"]
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO payments (payment_code, order_id, amount, method, status, paid_at)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                    """, (
                        toss_data.get("paymentKey"),
                        order_id,
                        toss_data.get("totalAmount"),
                        toss_data.get("method").upper(),
                        'APPROVED'
                    ))
                conn.commit()

        # 결제 성공 페이지 렌더링
        return render_template("/payments/success.html", payment_data={
            "orderId": toss_data.get("orderId"),
            "paymentKey": toss_data.get("paymentKey"),
            "totalAmount": toss_data.get("totalAmount"),
            "method": toss_data.get("method"),
            "ticketName": order_name,
            "place": venue,
            "date": event_date,
            "seat": seat_info,
            "payment_id": existing_payment["payment_id"]
        })
        
    except Exception as e:
        print(f"❌ 결제 승인 실패: {str(e)}")
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("UPDATE orders SET status=%s WHERE order_id=%s", ('CANCELLED', order_id))
                cursor.execute("""
                    INSERT INTO payments (order_id, amount, method, status, paid_at)
                    VALUES (%s, %s, %s, %s, NOW())
                """, (order_id, amount, 'CARD', 'FAILED'))
                conn.commit()

        return render_template("/payments/fail.html",
                               message="결제 승인 처리 중 오류가 발생했습니다.",
                               code="UNKNOWN")