import os
import secrets
import hashlib
import traceback
import requests
import re
from flask import Blueprint, session, request
from urllib.parse import urlencode
from app.include.conn import get_db_connection

kakao_bp = Blueprint('kakao_bp', __name__)

KAKAO_CLIENT_ID = os.getenv("KAKAO_CLIENT_ID", "test_kakao_client_id")
KAKAO_REDIRECT_URI = os.getenv("KAKAO_REDIRECT_URI", "https://tikkeul.store/api/social_login/kakao_callback")

@kakao_bp.route('/kakao_login')
def kakao_login():
    state = secrets.token_hex(16)
    session['kakao_state'] = state

    params = {
        'client_id': KAKAO_CLIENT_ID,
        'redirect_uri': KAKAO_REDIRECT_URI,
        'response_type': 'code',
        'state': state
    }
    auth_url = f"https://kauth.kakao.com/oauth/authorize?{urlencode(params)}"
    return f'<script>location.href="{auth_url}"</script>'


@kakao_bp.route('/kakao_callback')
def kakao_callback():
    conn = None
    try:
        state = request.args.get('state')
        code = request.args.get('code')
        saved_state = session.get('kakao_state')

        if state != saved_state:
            return "잘못된 접근입니다.", 400

        # 1. 토큰 요청
        token_url = "https://kauth.kakao.com/oauth/token"
        token_data = {
            'grant_type': 'authorization_code',
            'client_id': KAKAO_CLIENT_ID,
            'redirect_uri': KAKAO_REDIRECT_URI,
            'code': code
        }

        token_resp = requests.post(token_url, data=token_data, timeout=10)
        token_resp.raise_for_status()
        token_json = token_resp.json()
        access_token = token_json.get('access_token')

        if not access_token:
            return "토큰 요청 실패", 400

        # 2. 사용자 정보 요청
        headers = {"Authorization": f"Bearer {access_token}"}
        userinfo_resp = requests.get("https://kapi.kakao.com/v2/user/me", headers=headers, timeout=10)
        userinfo_resp.raise_for_status()
        userinfo = userinfo_resp.json()

        kakao_id = f"kakao_{userinfo.get('id')}"
        name = userinfo.get('properties', {}).get('nickname', '')
        email = userinfo.get('kakao_account', {}).get('email', '')
        level = "white"
        password_hash = hashlib.sha256(kakao_id.encode('utf-8')).hexdigest()
        phone = None

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, phone FROM users WHERE id = %s", (kakao_id,))
            existing_user = cursor.fetchone()

            if not existing_user:
                cursor.execute("""
                    SELECT phone
                    FROM users
                    WHERE phone LIKE '010-0000-%%%%'
                    ORDER BY CAST(SUBSTRING_INDEX(phone, '-', -1) AS UNSIGNED) DESC
                    LIMIT 1
                """)
                last_phone_user = cursor.fetchone()

                new_phone_number = "010-0000-0001"
                if last_phone_user and last_phone_user.get('phone'):
                    match = re.search(r'(\d+)$', last_phone_user['phone'])
                    if match:
                        last_num = int(match.group(1))
                        new_num = last_num + 1
                        new_phone_number = f"010-0000-{str(new_num).zfill(4)}"

                phone = new_phone_number

                cursor.execute("""
                    INSERT INTO users (id, email, name, password, phone, join_date, level)
                    VALUES (%s, %s, %s, %s, %s, NOW(), %s)
                """, (kakao_id, email, name, password_hash, phone, level))
            else:
                cursor.execute("""
                    UPDATE users SET email=%s, name=%s WHERE id=%s
                """, (email, name, kakao_id))
                phone = existing_user['phone']

            conn.commit()

        session['id'] = kakao_id
        session['name'] = name
        session['email'] = email
        session['phone'] = phone
        session['level'] = level

        return '''
            <script>
                alert('로그인 되었습니다.');
                location.href = '/';
            </script>
        '''

    except requests.HTTPError as http_err:
        traceback.print_exc()
        return f"HTTP 오류: {str(http_err)}", 500

    except Exception as e:
        traceback.print_exc()
        return f"서버 오류: {str(e)}", 500

    finally:
        if conn:
            try:
                conn.close()
            except:
                pass