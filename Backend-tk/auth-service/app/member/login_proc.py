from flask import Blueprint, request, session, jsonify
from werkzeug.security import check_password_hash
from app.include.conn import get_db_connection
import requests

login_bp = Blueprint('login', __name__)

# 개발/테스트 키 (운영 시 환경변수로 주입 권장)
TURNSTILE_SECRET = "0x4AAAAAABuDqyJhD8f5aVYmYDQ3x51E80I"
VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

def _client_ip():
    # 프록시/Ingress 뒤에 있을 수 있으므로 X-Forwarded-For 고려
    xff = request.headers.get("X-Forwarded-For", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.remote_addr

@login_bp.route('/login_proc', methods=['POST'])
def login_proc():
    # 0) 캡챠 토큰 확인
    token = request.form.get('cf-turnstile-response', '').strip()
    if not token:
        return jsonify({'result': 'error', 'message': '캡챠 토큰이 없습니다.'}), 400

    # 1) Turnstile 서버 검증 (필수)
    try:
        verify = requests.post(
            VERIFY_URL,
            data={
                "secret": TURNSTILE_SECRET,
                "response": token,
                "remoteip": _client_ip()
            },
            timeout=3
        ).json()
    except Exception as e:
        return jsonify({'result': 'error', 'message': f'캡챠 검증 오류: {str(e)}'}), 502

    if not verify.get("success", False):
        # 필요 시 error-codes 로깅
        return jsonify({'result': 'error', 'message': '캡챠 인증 실패'}), 403

    # 2) 기존 로그인 로직
    id = request.form.get('id', '').strip()
    password = request.form.get('password', '').strip()

    if not id or not password:
        return jsonify({'result': 'error', 'message': '필수 입력값이 없습니다.'}), 400

    conn = None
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
            # 무엇이 틀렸는지 구체적으로 알려주지 않음(보안상)
            return jsonify({'result': 'error', 'message': '아이디 또는 비밀번호가 틀렸습니다.'}), 401

    except Exception as e:
        return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'}), 500

    finally:
        if conn:
            conn.close()