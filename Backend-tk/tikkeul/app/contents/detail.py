import traceback
from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

detail_bp = Blueprint('detail_bp', __name__)

@detail_bp.route('/detail', methods=['POST'])
def detail():
    try:
        event_id = request.form.get('id')
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM events
                WHERE event_id = %s
            """, (event_id,))
            events_data = cursor.fetchone()

            if not events_data:
                return jsonify({'result': 'error', 'message': '해당하는 게시글을 찾을 수 없습니다.'}), 404

            cursor.execute("""
                SELECT *
                FROM events_price
                WHERE event_id = %s
            """, (event_id,))
            price_data = cursor.fetchall()

        # 최종 JSON 응답
        return jsonify({
            'result': 'ok',
            'data': {
                'event': events_data,
                'prices': price_data
            }
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 오류: {str(e)}'}), 500

    finally:
        try:
            conn.close()
        except:
            pass