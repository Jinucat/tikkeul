from flask import Blueprint, jsonify, request
from app.include.conn import get_db_connection
import traceback
import logging  

logging.basicConfig(level=logging.INFO)

cancel_seats_bp = Blueprint('cancel_seats', __name__)

@cancel_seats_bp.route('/cancel_seats', methods=['POST'])
def cancel_seats():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'result': 'error', 'message': 'JSON 형식의 데이터가 필요합니다.'}), 400

        seat_ids_raw = data.get('seat_ids')
        order_id = data.get('order_id')

        if not seat_ids_raw or not order_id:
            return jsonify({'result': 'error', 'message': '필수 데이터(seat_ids, order_id)가 없습니다.'}), 400

        if not isinstance(seat_ids_raw, list):
            seat_ids_raw = [seat_ids_raw]
        
        try:
            seat_ids = [int(s) for s in seat_ids_raw]
        except (ValueError, TypeError):
            return jsonify({'result': 'error', 'message': 'seat_ids는 숫자 또는 숫자로 변환 가능한 문자열이어야 합니다.'}), 400

    except Exception as e:
        return jsonify({'result': 'error', 'message': '요청 데이터를 파싱하는 중 오류가 발생했습니다.'}), 400

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT seat_id FROM orders WHERE order_id = %s", (order_id,))
            result = cursor.fetchone()

            if not result:
                return jsonify({'result': 'error', 'message': '해당 주문이 없습니다.'}), 404

            seat_ids_to_compare = [str(s) for s in seat_ids]
            
            seat_str = result.get('seat_id', '') or ''
            original_seats = seat_str.split('|:|') if seat_str else []

            updated_seats = [s for s in original_seats if s not in seat_ids_to_compare]

            if seat_ids:
                placeholders = ','.join(['%s'] * len(seat_ids))
                query = f"DELETE FROM seats WHERE seat_id IN ({placeholders})"
                
                logging.info(f"Executing query: {query} with params: {tuple(seat_ids)}")
                cursor.execute(query, tuple(seat_ids))

            new_seat_string = '|:|'.join(updated_seats)
            cursor.execute("UPDATE orders SET seat_id = %s WHERE order_id = %s", (new_seat_string, order_id))

        conn.commit()
        return jsonify({'result': 'ok'})

    except Exception as e:
        if conn:
            conn.rollback()
            
        logging.error("좌석 취소 중 오류 발생:")
        logging.error(traceback.format_exc())
        return jsonify({'result': 'error', 'message': '서버 오류가 발생했습니다. 다시 시도해주세요.'}), 500

    finally:
        if conn:
            conn.close()
