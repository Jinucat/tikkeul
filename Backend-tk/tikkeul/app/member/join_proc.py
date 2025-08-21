from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash
from app.include.conn import get_db_connection

join_bp = Blueprint('join', __name__)

@join_bp.route('/join_proc', methods=['POST'])
def join_proc():
    data = request.form
    tk_mode = data.get("tk_mode", "").strip()
    
    id = data.get("id", "").strip()
    email = data.get("email", "").strip()
    name = data.get("name", "").strip()
    password = data.get("password", "")
    phone = data.get("phone", "").strip()
    postcode = data.get("postcode", "").strip()
    address = data.get("address", "").strip()
    address_detail = data.get("address_detail", "").strip()
    level = "white"

    if tk_mode == "insert":
        if not (id and email and name and password and phone and address):
            return jsonify({'result': 'error', 'message': '필수 입력값이 누락되었습니다.'})

        try:
            hash_pwd = generate_password_hash(password)
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = """
                    INSERT INTO users
                    (id, email, name, password, phone, postcode, address, address_detail, join_date, level)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
                """
                cursor.execute(sql, (id, email, name, hash_pwd, phone, postcode, address, address_detail, level))
                conn.commit()

            session['id'] = id
            session['name'] = name
            session['email'] = email
            session['level'] = level
            session['phone'] = phone

            return jsonify({'result': 'ok', 'message': '정상적으로 가입되었습니다.', 'redirect_url': '/'})
        
        except Exception as e:
            return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

        finally:
            conn.close()

    elif tk_mode == "modify":
        if not (id and email and name and phone):
            return jsonify({'result': 'error', 'message': '필수 입력값이 누락되었습니다.'})

        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = """
                    UPDATE users
                    SET email = %s, name = %s, phone = %s, postcode = %s, address = %s, address_detail = %s
                    WHERE id = %s
                """
                cursor.execute(sql, (email, name, phone, postcode, address, address_detail, id))
                conn.commit()

            # 세션 갱신 (옵션)
            session['id'] = id
            session['email'] = email
            session['name'] = name
            session['level'] = level
            session['phone'] = phone

            return jsonify({'result': 'ok', 'message': '정보가 수정되었습니다.', 'redirect_url': 'myinfo.html'})

        except Exception as e:
            return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

        finally:
            conn.close()
    
    else:
        return jsonify({'result': 'error', 'message': '잘못된 접근입니다.'})
