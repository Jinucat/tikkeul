import traceback
import hashlib
import requests
import re
from flask import Blueprint, request, session
from urllib.parse import urlencode
from app.include.conn import get_db_connection

naver_bp = Blueprint('naver_bp', __name__)

@naver_bp.route('/naver_login')
def naver_login():
    import secrets

    state = secrets.token_hex(16)
    session['naver_state'] = state

    CLIENT_ID = "***REMOVED***"
    REDIRECT_URI = "http://origin.tikkeul.store/api/social_login/naver_callback"  # 프록시 포함된 콜백 주소

    params = {
        'response_type': 'code',
        'client_id': CLIENT_ID,
        'redirect_uri': REDIRECT_URI,
        'state': state,
    }
    auth_url = f"https://nid.naver.com/oauth2.0/authorize?{urlencode(params)}"
    return f'<script>location.href="{auth_url}"</script>'


@naver_bp.route('/naver_callback')
def naver_callback():
    try:
        saved_state = session.get('naver_state')
        received_state = request.args.get('state')
        if saved_state != received_state:
            return "잘못된 접근입니다.", 400

        code = request.args.get('code')
        if not code:
            return "코드가 없습니다.", 400

        CLIENT_ID = "***REMOVED***"
        CLIENT_SECRET = "***REMOVED***"
        REDIRECT_URI = "http://origin.tikkeul.store/api/social_login/naver_callback"

        token_url = (
            "https://nid.naver.com/oauth2.0/token?"
            f"grant_type=authorization_code&client_id={CLIENT_ID}"
            f"&client_secret={CLIENT_SECRET}&redirect_uri={REDIRECT_URI}"
            f"&code={code}&state={received_state}"
        )
        token_resp = requests.get(token_url)
        token_resp.raise_for_status()
        token_json = token_resp.json()
        access_token = token_json.get('access_token')

        if not access_token:
            return "토큰 요청 실패", 400

        headers = {'Authorization': f'Bearer {access_token}'}
        userinfo_resp = requests.get("https://openapi.naver.com/v1/nid/me", headers=headers)
        userinfo_resp.raise_for_status()
        userinfo_json = userinfo_resp.json()
        user = userinfo_json.get('response', {})

        naver_id = f"naver_{user.get('id')}"
        email = user.get('email')
        name = user.get('name')
        level = "white"
        password_hash = hashlib.sha256(naver_id.encode('utf-8')).hexdigest()
        phone = None

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, phone FROM users WHERE id = %s", (naver_id,))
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
                """, (naver_id, email, name, password_hash, phone, level))
            else:
                cursor.execute("""
                    UPDATE users SET email=%s, name=%s WHERE id=%s
                """, (email, name, naver_id))
                
                phone = existing_user['phone']
                
            conn.commit()

        session['id'] = naver_id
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
        try:
            conn.close()
        except Exception:
            pass
