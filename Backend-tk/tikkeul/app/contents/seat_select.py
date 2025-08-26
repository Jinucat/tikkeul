from flask import Blueprint, request, jsonify, current_app, session
from app.include.conn import get_db_connection
from flask_socketio import emit
import threading
import traceback

reserve_bp = Blueprint('reserve_bp', __name__)

#Git Update 테스트용 (0826)

# 좌석 타이머 (임시 선택 유지)
seat_timers = {}
seat_timers_lock = threading.Lock()

# socketio 객체 가져오기
def get_socketio():
    return current_app.extensions['socketio']


# 좌석 상태 조회 (회차별로 분리)
def fetch_seat_status(event_id, contents_date=None, rows=14, cols=18):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if contents_date:
                cursor.execute("""
                    SELECT seat_id, seat_number, seat_type, is_reserved
                    FROM seats
                    WHERE event_id = %s AND seat_type = %s
                """, (event_id, contents_date))
            else:
                cursor.execute("""
                    SELECT seat_id, seat_number, seat_type, is_reserved
                    FROM seats
                    WHERE event_id = %s
                """, (event_id,))

            seats = cursor.fetchall()

            # DB에 좌석 데이터 없을 경우 초기 생성
            if not seats:
                seats = []
                for r in range(1, rows+1):
                    for c in range(1, cols+1):
                        seat_number = f"{r}열 {c}번"
                        seats.append({
                            'seat_id': None,
                            'seat_number': seat_number,
                            'seat_type': contents_date if contents_date else 'default',
                            'is_reserved': 0,
                            'row_num': r,
                            'col_num': c,
                            'status': 'available',
                            'user_id': None
                        })
                return seats

            # 좌석 정보 파싱
            for seat in seats:
                seat_num = seat['seat_number'].replace('열', ' ').replace('번', '').strip()
                parts = seat_num.split()
                row, col = parts if len(parts) == 2 else (seat_num[0], seat_num[1:])
                seat['row_num'] = int(row)
                seat['col_num'] = int(col)
                seat['status'] = 'reserved' if seat['is_reserved'] == 1 else 'available'
            return seats
    finally:
        conn.close()


# API: 좌석 상태 요청 (REST)
@reserve_bp.route('/socket/request_seat_status', methods=['POST'])
def handle_request_seat_status():
    data = request.get_json()
    event_id = data.get('event_id')
    contents_date = data.get('contents_date')
    seats = fetch_seat_status(event_id, contents_date)
    return jsonify(seats)


# ✅ Socket.IO 이벤트 핸들러 등록
def register_socketio_handlers(socketio):
    # 좌석 상태 요청
    @socketio.on('request_seat_status')
    def handle_socket_request_seat_status(data):
        event_id = data.get('event_id')
        contents_date = data.get('contents_date')
        seats = fetch_seat_status(event_id, contents_date)
        emit('seat_status_update', seats, broadcast=True)


@reserve_bp.route('/socket/reserve_seat', methods=['POST'])
def handle_reserve_seat():
    if 'id' not in session:
        return jsonify({"result": "fail", "message": "로그인이 필요합니다."})
    
    user_id = session['id']
    data = request.get_json()
    contents_date = data.get('contents_date')
    event_id = data.get('event_id')
    seats = data.get('seats')

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            for seat_number in seats:
                cursor.execute("""
                    SELECT seat_id, is_reserved FROM seats
                    WHERE event_id=%s AND seat_number=%s AND seat_type=%s
                """, (event_id, seat_number, contents_date))
                seat = cursor.fetchone()

                if seat:
                    if seat['is_reserved'] == 1:
                        return jsonify({
                            "result": "fail",
                            "message": f"{seat_number}은 이미 예약된 좌석입니다."
                        })

                    cursor.execute("""
                        UPDATE seats
                        SET is_reserved=1, user_id=%s
                        WHERE seat_id=%s AND is_reserved=0
                    """, (user_id, seat['seat_id']))

                else:
                    cursor.execute("""
                        INSERT INTO seats (user_id, event_id, seat_number, seat_type, is_reserved)
                        VALUES (%s, %s, %s, %s, 1)
                    """, (user_id, event_id, seat_number, contents_date))

            conn.commit()

        updated_seats = fetch_seat_status(event_id, contents_date)
        socketio = get_socketio()

        # Flask 앱 컨텍스트 안에서 emit 호출
        with current_app.app_context():
            socketio.emit('seat_status_update', updated_seats, namespace='/')

        return jsonify({"result": "ok", "message": "좌석 예약 완료"})

    except Exception:
        traceback.print_exc()
        return jsonify({"result": "fail", "message": "서버 오류가 발생했습니다."})

    finally:
        conn.close()