from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

member_list_bp = Blueprint('member_list_bp', __name__)

@member_list_bp.route('/member_list', methods=['POST'])
def member_list():
    conn = get_db_connection()
    data = request.get_json()
    page = int(data.get('page', 1))
    limit = int(10)
    offset = (page - 1) * limit

    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM users")
    total = cursor.fetchone()['total']

    cursor.execute("""
        SELECT idx, name, email, join_date 
        FROM users 
        ORDER BY idx DESC 
        LIMIT %s OFFSET %s
    """, (limit, offset))
    rows = cursor.fetchall()

    result = [{
        "idx": row["idx"],
        "name": row["name"],
        "email": row["email"],
        "join_date": row['join_date']
    } for row in rows]

    return jsonify(result="ok", data=result, total=total)