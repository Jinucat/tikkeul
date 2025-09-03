from flask import Blueprint, jsonify
from app.include.conn import get_db_connection

notice_list_bp = Blueprint('notice_list_bp', __name__)

#Git Update 테스트용 (0826)

@notice_list_bp.route('/notice_list', methods=['GET'])
def notice_list():
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = """
                SELECT idx, title, is_top, w_name, reg_date
                FROM board
                ORDER BY is_top DESC, idx DESC
                LIMIT 30
            """
            cursor.execute(sql)
            rows = cursor.fetchall()

        return jsonify({'result': 'ok', 'data': rows})
    except Exception as e:
        return jsonify({'result': 'error', 'message': str(e)})
    finally:
        conn.close()