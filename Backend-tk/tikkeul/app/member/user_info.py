# app/member/user_info.py
from flask import Blueprint, session, jsonify
from app.include.conn import get_db_connection

user_info_bp = Blueprint('user_info', __name__)

@user_info_bp.route('/user_info', methods=['GET'])
def user_info():
    user_id = session.get('id')

    if not user_id:
        return jsonify({'result': 'error', 'message': '로그인 상태가 아닙니다.'}), 401

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = "SELECT id, email, name, phone, postcode, address, address_detail, level FROM users WHERE id = %s"
            cursor.execute(sql, (user_id,))
            user = cursor.fetchone()

        if user:
            return jsonify({'result': 'ok', 'data': user})
        else:
            return jsonify({'result': 'error', 'message': '회원 정보를 찾을 수 없습니다.'})
    finally:
        conn.close()
