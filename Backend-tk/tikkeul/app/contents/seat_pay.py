from flask import Blueprint, request, jsonify, session
from app.include.conn import get_db_connection
import pymysql

seat_pay_bp = Blueprint('seat_pay_bp', __name__)

#Git Update 테스트용 (0826)

@seat_pay_bp.route('/seat_pay', methods=['POST'])
def get_seat_pay():
    # 로그인 체크
    if 'id' not in session:
        return jsonify({"result": "fail", "message": "로그인이 필요합니다."}), 401

    data = request.get_json()
    event_id = data.get('event_id')
    date = data.get('date')
    user_id = session['id']  # 세션에서 로그인 유저 ID 추출

    if not event_id:
        return jsonify({"result": "fail", "message": "event_id가 필요합니다."}), 400

    try:
        conn = get_db_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            seat_query = """
                SELECT COUNT(*) AS seat_count 
                FROM seats 
                WHERE event_id = %s AND user_id = %s AND seat_type = %s
            """
            cursor.execute(seat_query, (event_id, user_id, date))
            result = cursor.fetchone()
            seat_count = result['seat_count'] if result else 0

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

        return jsonify({
            "result": "ok",
            "selected_seats": seat_count,
            "prices": prices
        })

    except Exception as e:
        print(f"[ERROR] 좌석/가격 조회 실패: {e}")
        return jsonify({"result": "fail", "message": "서버 오류 발생"}), 500
    finally:
        conn.close()
        
@seat_pay_bp.route('/seat_pay/next', methods=['POST'])
def save_ticket_selection():
    if 'id' not in session:
        return jsonify({"result": "fail", "message": "로그인이 필요합니다."}), 401

    data = request.get_json()
    event_id = data.get('event_id')
    date = data.get('date')
    tickets = data.get('tickets', [])

    if not event_id or not tickets:
        return jsonify({"result": "fail", "message": "필수 데이터 누락"}), 400

    session['ticket_selection'] = {
        "event_id": event_id,
        "date": date,
        "tickets": tickets
    }

    return jsonify({"result": "ok"})

@seat_pay_bp.route('/seat_pay/reset', methods=['POST'])
def reset_seats():
    if 'id' not in session:
        return jsonify({"result": "fail", "message": "로그인이 필요합니다."}), 401

    try:
        if request.is_json:
            data = request.get_json()
        else:
            import json
            data = json.loads(request.data.decode('utf-8'))
    except Exception:
        return jsonify({"result": "fail", "message": "잘못된 요청 데이터"}), 400

    event_id = data.get('event_id')
    date = data.get('date')
    user_id = session['id']

    if not event_id or not date:
        return jsonify({"result": "fail", "message": "필수 데이터 누락"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                DELETE FROM seats 
                WHERE event_id = %s AND user_id = %s AND seat_type = %s
            """, (event_id, user_id, date))
            conn.commit()

        return jsonify({"result": "ok", "message": "좌석 초기화 완료"})

    except Exception as e:
        print(f"[ERROR] 좌석 초기화 실패: {e}")
        return jsonify({"result": "fail", "message": "좌석 초기화 중 오류 발생"}), 500
    finally:
        conn.close()