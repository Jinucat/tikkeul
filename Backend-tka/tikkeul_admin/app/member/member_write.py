from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash
from app.include.conn import get_db_connection

join_bp = Blueprint('join', __name__)

@join_bp.route('/member_write', methods=['POST'])
def join_proc():
    data = request.form
    tk_mode = data.get("tk_mode", "").strip()
    idx = data.get("idx", "").strip()
    id = data.get("user_id", "").strip()
    email = data.get("email", "").strip()
    name = data.get("name", "").strip()
    password = data.get("password", "")
    phone = data.get("phone", "").strip()
    postcode = data.get("postcode", "").strip()
    address = data.get("address", "").strip()
    address_detail = data.get("address_detail", "").strip()
    level = data.get("level", "").strip()
    hash_pwd = generate_password_hash(password)

    if tk_mode == "insert":
        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = """
                    INSERT INTO users
                    (id, email, name, password, phone, postcode, address, address_detail, join_date, level)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
                """
                cursor.execute(sql, (id, email, name, hash_pwd, phone, postcode, address, address_detail, level))
                conn.commit()

            # 세션 등록 (옵션)
            session['id'] = id
            session['name'] = name
            session['email'] = email

            return jsonify({'result': 'ok', 'message': '정상적으로 가입되었습니다.', 'redirect_url': '/adm_member/adm_member_list.htmlw'})
        
        except Exception as e:
            return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

        finally:
            conn.close()

    elif tk_mode == "modify":
        if not (idx and id and email and name and phone and address and password):
            return jsonify({'result': 'error', 'message': '필수 입력값이 누락되었습니다.'})

        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                sql = """
                    UPDATE users
                    SET id = %s, password = %s, email = %s, name = %s, phone = %s, postcode = %s, address = %s, address_detail = %s, level = %s
                    WHERE idx = %s
                """
                cursor.execute(sql, (id, hash_pwd, email, name, phone, postcode, address, address_detail, level, idx))
                conn.commit()

            session['email'] = email
            session['name'] = name

            return jsonify({'result': 'ok', 'message': '정보가 수정되었습니다.', 'redirect_url': '/adm_member/adm_member_list.html'})

        except Exception as e:
            return jsonify({'result': 'error', 'message': f'DB 오류: {str(e)}'})

        finally:
            conn.close()
    
    else:
        return jsonify({'result': 'error', 'message': '잘못된 접근입니다.'})
