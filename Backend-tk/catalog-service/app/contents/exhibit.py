from flask import Blueprint, jsonify, request
from app.include.conn import get_db_connection

exhibit_bp = Blueprint('exhibit_bp', __name__)

#Git Update 테스트용 (0826)

@exhibit_bp.route('/exhibit', methods=['POST'])
def exhibit():
    data = request.get_json()
    page = int(data.get('page', 1))
    limit = int(10)
    offset = (page - 1) * limit
    
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM events WHERE category = 'EXHIBITION'")
            total = cursor.fetchone()['total']
            
            sql = """
                SELECT event_id, title, venue, address, IMG_URL, start_date, end_date
                FROM events WHERE category = 'EXHIBITION'
                ORDER BY start_date DESC, end_date DESC
                LIMIT %s OFFSET %s
            """
            cursor.execute(sql, (limit, offset))
            rows = cursor.fetchall()

        return jsonify({'result': 'ok', 'data': rows, 'total': total})
    except Exception as e:
        return jsonify({'result': 'error', 'message': str(e)})
    finally:
        conn.close()