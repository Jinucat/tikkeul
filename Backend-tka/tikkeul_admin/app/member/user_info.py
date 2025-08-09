from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

user_info_bp = Blueprint('user_info', __name__)

@user_info_bp.route('/user_info', methods=['GET'])
def user_info():
    idx = request.args.get('idx')

    if not idx:
        return jsonify({'result': 'error', 'message': '해당 사용자의 정보가 없습니다.'}), 401

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = "SELECT idx, id, email, name, phone, postcode, address, address_detail, level FROM users WHERE idx = %s"
            cursor.execute(sql, (idx,))
            user = cursor.fetchone()

        if user:
            return jsonify({'result': 'ok', 'data': user})
        else:
            return jsonify({'result': 'error', 'message': '회원 정보를 찾을 수 없습니다.'})
    finally:
        conn.close()
