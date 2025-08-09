from flask import Blueprint, jsonify, request
from app.include.conn import get_db_connection

popular_bp = Blueprint('popular_bp', __name__)
@popular_bp.route('/popular', methods=['POST'])
def popular():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = """
                SELECT event_id, title, category, venue, address, age, IMG_URL, start_date, end_date
                FROM events
                ORDER BY start_date DESC, end_date DESC
                LIMIT 0, 6
            """
            cursor.execute(sql)
            rows = cursor.fetchall()

        return jsonify({'result': 'ok', 'data': rows})
    except Exception as e:
        return jsonify({'result': 'error', 'message': str(e)})
    finally:
        conn.close()