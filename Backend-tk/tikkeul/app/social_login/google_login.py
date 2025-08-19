import traceback
import hashlib
import requests
import re
from flask import Blueprint, request, session
from urllib.parse import urlencode
from app.include.conn import get_db_connection

google_bp = Blueprint('google_bp', __name__)

@google_bp.route('/google_login')
def google_login():
    import secrets

    state = secrets.token_hex(16)
    session['google_state'] = state

    CLIENT_ID = "***REMOVED***"
    REDIRECT_URI = "http://origin.tikkeul.store/api/social_login/google_callback"

    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline"
    }
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
    return f'<script>location.href="{auth_url}"</script>'


@google_bp.route('/google_callback')
def google_callback():
    conn = None  # finally 블록에서 사용하기 위해 미리 선언
    try:
        # --- 1. 구글 인증 및 사용자 정보 요청 ---
        saved_state = session.get('google_state')
        received_state = request.args.get('state')
        if saved_state != received_state:
            return "잘못된 접근입니다.", 400

        code = request.args.get('code')
        if not code:
            return "코드가 없습니다.", 400

        CLIENT_ID = "***REMOVED***"
        CLIENT_SECRET = "***REMOVED***"
        REDIRECT_URI = "http://origin.tikkeul.store/api/social_login/google_callback"

        token_data = {
            'code': code,
            'client_id': CLIENT_ID,
            'client_secret': CLIENT_SECRET,
            'redirect_uri': REDIRECT_URI,
            'grant_type': 'authorization_code'
        }
        token_resp = requests.post('https://oauth2.googleapis.com/token', data=token_data)
        token_resp.raise_for_status()
        token_json = token_resp.json()
        access_token = token_json.get('access_token')

        if not access_token:
            return "토큰 요청 실패", 400

        userinfo_resp = requests.get(
            'https://www.googleapis.com/oauth2/v2/userinfo',
            headers={'Authorization': f'Bearer {access_token}'}
        )
        userinfo_resp.raise_for_status()
        user = userinfo_resp.json()

        google_id = f"google_{user.get('id')}"
        email = user.get('email')
        name = user.get('name')
        level = "white"
        password_hash = hashlib.sha256(google_id.encode('utf-8')).hexdigest()
        phone = None

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, phone FROM users WHERE id = %s", (google_id,))
            existing_user = cursor.fetchone()

            if not existing_user:
                cursor.execute("SELECT phone FROM users WHERE phone LIKE '010-0000-%%%%' ORDER BY CAST(SUBSTRING_INDEX(phone, '-', -1) AS UNSIGNED) DESC LIMIT 1")
                last_phone_user = cursor.fetchone()
                
                new_phone_number = "010-0000-0001"
                if last_phone_user and last_phone_user['phone']:
                    last_phone = last_phone_user['phone']
                    match = re.search(r'(\d+)$', last_phone)
                    if match:
                        last_num = int(match.group(1))
                        new_num = last_num + 1
                        new_phone_number = f"010-0000-{str(new_num).zfill(4)}"
                
                phone = new_phone_number

                cursor.execute("""
                    INSERT INTO users (id, email, name, password, phone, join_date, level)
                    VALUES (%s, %s, %s, %s, %s, NOW(), %s)
                """, (google_id, email, name, password_hash, phone, level))
            else:
                cursor.execute("""
                    UPDATE users SET email=%s, name=%s WHERE id=%s
                """, (email, name, google_id))
                
                phone = existing_user['phone']

            conn.commit()

        session['id'] = google_id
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
        # --- 4. 데이터베이스 연결 종료 ---
        if conn:
            try:
                conn.close()
            except Exception:
                pass
