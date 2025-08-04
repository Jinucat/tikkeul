import threading
from flask import request
from flask_socketio import emit
from app import socketio
from app.include.conn import get_db_connection

# 좌석 선택 해제 타이머를 관리하는 딕셔너리: {seat_number: Timer 객체}
seat_timers = {}

# 좌석 상태 조회 함수
def fetch_seat_status(event_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT seat_id, seat_number, seat_type, price, is_reserved
                FROM seats
                WHERE event_id = %s
            """, (event_id,))
            return cursor.fetchall()
    finally:
        conn.close()

# 좌석 상태 요청
@socketio.on('request_seat_status')
def handle_request_seat_status(data):
    event_id = data.get('event_id')
    seats = fetch_seat_status(event_id)
    emit('seat_status_update', seats, room=request.sid)

# 좌석 선택
@socketio.on('select_seat')
def handle_select_seat(data):
    event_id = data.get('event_id')
    seat_number = data.get('seat_number')
    user_id = data.get('user_id')

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # 현재 좌석 상태 확인
            cursor.execute("""
                SELECT is_reserved FROM seats
                WHERE event_id=%s AND seat_number=%s
            """, (event_id, seat_number))
            seat = cursor.fetchone()

            if seat is None:
                emit('error', {'message': '좌석 정보가 존재하지 않습니다.'}, room=request.sid)
                return

            if seat['is_reserved'] == 1:
                emit('seat_unavailable', {'seat_number': seat_number}, room=request.sid)
                return

            # 좌석 임시 선택(예약 확정은 아님)
            # 별도의 selected_by 컬럼이 없으므로 선택만 서버 메모리 타이머로 관리
            if seat_number in seat_timers:
                emit('seat_unavailable', {'seat_number': seat_number}, room=request.sid)
                return

            # 선택 타이머 시작 (120초 후 자동 해제)
            def release_seat():
                seat_timers.pop(seat_number, None)
                emit('seat_released', {'seat_number': seat_number}, broadcast=True)

            timer = threading.Timer(480, release_seat)
            timer.start()
            seat_timers[seat_number] = timer

        # 상태 업데이트
        updated_seats = fetch_seat_status(event_id)
        emit('seat_status_update', updated_seats, broadcast=True)
        emit('seat_selected', {'seat_number': seat_number, 'user_id': user_id}, broadcast=True)

    except Exception as e:
        emit('error', {'message': str(e)}, room=request.sid)
    finally:
        conn.close()

# 좌석 예약 확정
@socketio.on('reserve_seat')
def handle_reserve_seat(data):
    event_id = data.get('event_id')
    seats = data.get('seats')  # ["6열 14번", "7열 12번"]
    user_id = data.get('user_id')

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            for seat_number in seats:
                # 선택 타이머 제거
                if seat_number in seat_timers:
                    seat_timers[seat_number].cancel()
                    seat_timers.pop(seat_number, None)

                # 좌석 예약 확정
                cursor.execute("""
                    UPDATE seats
                    SET is_reserved=1
                    WHERE event_id=%s AND seat_number=%s AND is_reserved=0
                """, (event_id, seat_number))
            conn.commit()

        updated_seats = fetch_seat_status(event_id)
        emit('seat_status_update', updated_seats, broadcast=True)
        emit('reserve_seat_response', {'result': 'ok', 'message': '좌석 예약 완료'}, room=request.sid)

    except Exception as e:
        emit('error', {'message': str(e)}, room=request.sid)
    finally:
        conn.close()
