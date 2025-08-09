from flask import Blueprint, jsonify, request
from app.include.conn import get_db_connection

popup_store_bp = Blueprint('popup_store_bp', __name__)

@popup_store_bp.route('/popup_store', methods=['POST'])
def popup_store():
    data = request.get_json()
    page = int(data.get('page', 1))
    limit = int(10)
    offset = (page - 1) * limit
    
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM events WHERE category = 'POPUPSTORE'")
            total = cursor.fetchone()['total']
            
            sql = """
                SELECT 
                    event_id, title, venue, address, IMG_URL, start_date, end_date,
                    CASE 
                        WHEN NOW() BETWEEN start_date AND end_date THEN 'ongoing'
                        WHEN NOW() < start_date THEN 'upcoming'
                        ELSE 'finished'
                    END AS status
                FROM events
                WHERE category = 'POPUPSTORE'
                ORDER BY start_date ASC
                LIMIT %s OFFSET %s
            """
            
            cursor.execute(sql, (limit, offset))
            rows = cursor.fetchall()

        return jsonify({'result': 'ok', 'data': rows, 'total': total})
    except Exception as e:
        return jsonify({'result': 'error', 'message': str(e)})
    finally:
        conn.close()
