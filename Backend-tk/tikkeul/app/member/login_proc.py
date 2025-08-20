from flask import Blueprint, request, session, jsonify
from werkzeug.security import check_password_hash
from app.include.conn import get_db_connection

login_bp = Blueprint('login', __name__)

@login_bp.route('/login_proc', methods=['POST'])
def login_proc():
    id = request.form.get('id', '').strip()
    password = request.form.get('password', '').strip()

    if not id or not password:
        return jsonify({'result': 'error', 'message': '필수 입력값이 없습니다.'})

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = "SELECT id, level, password, name, email, phone FROM users WHERE id = %s"
            cursor.execute(sql, (id,))
            user = cursor.fetchone()

        if user and check_password_hash(user['password'], password):
            session['id'] = user['id']
            session['name'] = user['name']
            session['email'] = user['email']
            session['phone'] = user['phone']
            session['level'] = user['level']
            
            return jsonify({'result': 'ok', 'message': '로그인 성공', 'redirect_url': '/index.html'})
        else:
            return jsonify({'result': 'error', 'message': '아이디 또는 비밀번호가 틀렸습니다.'})

    except Exception as e:
        return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

    finally:
        conn.close()