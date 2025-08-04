from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

notice_list_bp = Blueprint('notice_list_bp', __name__)

@notice_list_bp.route('/notice_list', methods=['POST'])
def notice_list():
    data = request.get_json()
    page = int(data.get('page', 1))
    limit = int(10)
    offset = (page - 1) * limit

    cursor = get_db_connection()

    cursor.execute("SELECT COUNT(*) AS total FROM board")
    total = cursor.fetchone()['total']

    cursor.execute("""
        SELECT idx, title, w_name, reg_date 
        FROM board 
        ORDER BY idx DESC 
        LIMIT %s OFFSET %s
    """, (limit, offset))
    rows = cursor.fetchall()

    result = [{
        "idx": row["idx"],
        "title": row["title"],
        "w_name": row["w_name"],
        "reg_date": row["reg_date"]
    } for row in rows]

    return jsonify(result="ok", data=result, total=total)