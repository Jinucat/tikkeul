from flask import Blueprint, request, jsonify, session
from app.include.conn import get_db_connection

suggest_bp = Blueprint('suggest', __name__)

@suggest_bp.route('/suggest', methods=['POST'])
def suggest():
    keyword = request.args.get('keyword', '').strip()
    if not keyword:
        return jsonify({'results': []})

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "SELECT idx, title, event_id AS id FROM performances WHERE title ILIKE %s ORDER BY title LIMIT 10"
    cursor.execute(sql, (f"%{keyword}%",))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({'results': results})
