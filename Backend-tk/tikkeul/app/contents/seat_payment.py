from flask import Blueprint, request, jsonify, session
from app.include.conn import get_db_connection
import pymysql

seat_summary_bp = Blueprint('seat_summary_bp', __name__)

@seat_summary_bp.route('/seat_summary', methods=['GET'])
def get_seat_summary():
    # 세션 체크
    if 'ticket_selection' not in session or 'id' not in session:
        return jsonify({"result": "fail", "message": "선택 정보 없음"}), 400

    ticket_selection = session['ticket_selection']  #저장한 데이터
    event_id = ticket_selection.get('event_id')
    seat_type = ticket_selection.get('date')  # 좌석 선택 시 저장한 날짜
    user_id = session['id']

    try:
        conn = get_db_connection()

        # 회원 정보 조회 (세션 기반)
        user_info = {
            "name": session.get('name', ''),
            "phone": session.get('phone', ''),
            "email": session.get('email', '')
        }

        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            # 이벤트 정보 조회
            cursor.execute("""
                    SELECT event_id, title, venue,
                           DATE_FORMAT(start_date, '%%Y.%%m.%%d') AS date,
                           DATE_FORMAT(start_date, '%%H:%%i') AS time
                    FROM events
                    WHERE event_id = %s
            """, (event_id,))
            event = cursor.fetchone()

            # 좌석 정보 조회
            cursor.execute("""
                SELECT seat_id, seat_number 
                FROM seats 
                WHERE event_id = %s AND user_id = %s AND seat_type = %s
            """, (event_id, user_id, seat_type))
            seats = cursor.fetchall()

        # 결제용 티켓 정보 (세션에서 저장한 티켓 가격 정보)
        tickets = ticket_selection.get('tickets', [])

        return jsonify({
            "result": "ok",
            "data": {
                "user": user_info,
                "event": event,
                "seats": seats,
                "tickets": tickets
            }
        })

    except Exception as e:
        print(f"[ERROR] 결제 요약 조회 실패: {e}")
        return jsonify({"result": "fail", "message": "서버 오류 발생"}), 500

    finally:
        conn.close()
