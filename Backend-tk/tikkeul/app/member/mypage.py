from flask import Blueprint, session, jsonify
from app.include.conn import get_db_connection

mypage_bp = Blueprint('mypage', __name__)

@mypage_bp.route('/mypage', methods=['GET'])
def mypage():
    if 'id' not in session:
        return jsonify({'result': 'error', 'message': '로그인이 필요합니다.'}), 401

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = """
                SELECT id, name, email, phone, address, level 
                FROM users 
                WHERE id = %s
            """
            cursor.execute(sql, (session['id'],))
            user = cursor.fetchone()

        if not user:
            return jsonify({'result': 'error', 'message': '사용자 정보가 존재하지 않습니다.'})

        return jsonify({'result': 'ok', 'data': user})

    except Exception as e:
        return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

    finally:
        conn.close()
