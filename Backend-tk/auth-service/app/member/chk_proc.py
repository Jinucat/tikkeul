from flask import Blueprint, request, session, jsonify
from app.include.conn import get_db_connection

chk_bp = Blueprint('chk', __name__)

#Git Update 테스트용 (0826)

@chk_bp.route('/chk_proc', methods=['POST'])
def chk_proc():
    chk_mode = request.form.get('chk_mode', '').strip()

    if chk_mode == 'id_chk':
        user_id = request.form.get('id', '').strip()

        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = "SELECT 1 FROM users WHERE id = %s"
                cursor.execute(sql, (user_id,))
                result = cursor.fetchone()

            if result:
                return jsonify({'result': 'duple'})
            else:
                return jsonify({'result': 'ok'})
        finally:
            conn.close()

    elif chk_mode == 'email_chk':
        email = request.form.get('email', '').strip()
        my_email = session.get('email', '').strip()
        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = "SELECT email FROM users WHERE email = %s"
                cursor.execute(sql, (email,))
                result = cursor.fetchone()

            if result:
                if (my_email == email):
                    return jsonify({'result': 'ok'})
                else:
                    return jsonify({'result': 'duple'})
            else:
                return jsonify({'result': 'ok'})
        finally:
            conn.close()

    else:
        return jsonify({'result': 'error', 'message': 'Invalid chk_mode'}), 400