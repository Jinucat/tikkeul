from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

main_search_bp = Blueprint('main_search', __name__)

#Git Update 테스트용 (0826)

@main_search_bp.route('/main_search', methods=['POST'])
def main_search():
    keyword = request.form.get('keyword', '').strip()
    if not keyword:
        return jsonify({'results': []})

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """
        SELECT 'event' AS result_type, event_id AS id, title, created_at AS created_date
        FROM events
        WHERE title LIKE %s
        ORDER BY created_date DESC;
        """
    cursor.execute(sql, (f"%{keyword}%"))
    results = cursor.fetchall()
    cursor.close()
    conn.close()

    return jsonify({'results': results})