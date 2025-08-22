# app/features/member/join.py
import os
import requests
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash
from app.include.conn import get_db_connection

join_bp = Blueprint("join", __name__)

# 개발/테스트 Turnstile 비밀키 (운영은 환경변수로 관리 권장)
TURNSTILE_SECRET = os.getenv(
    "TURNSTILE_SECRET",
    "0x4AAAAAABuDqyJhD8f5aVYmYDQ3x51E80I"  # <- 네가 준 테스트 키
)
TURNSTILE_VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def _client_ip():
    """프록시/Ingress 뒤에 있을 수 있으므로 XFF 우선"""
    xff = request.headers.get("X-Forwarded-For", "")
    return xff.split(",")[0].strip() if xff else request.remote_addr


def _verify_turnstile(token: str) -> (bool, dict):
    """Cloudflare Turnstile 토큰 서버 검증"""
    if not token:
        return False, {"reason": "empty_token"}

    try:
        resp = requests.post(
            TURNSTILE_VERIFY_URL,
            data={
                "secret": TURNSTILE_SECRET,
                "response": token,
                "remoteip": _client_ip(),
            },
            timeout=4,
        )
        data = resp.json()
        return bool(data.get("success")), data
    except Exception as e:
        return False, {"reason": f"verify_error:{e}"}


@join_bp.route("/join_proc", methods=["POST"])
def join_proc():
    """
    회원가입/정보수정 처리
    - tk_mode=insert: 신규 가입 (Turnstile 검증 필수)
    - tk_mode=modify: 정보 수정 (Turnstile 옵션; 여기서는 요구하지 않음)
    """
    f = request.form
    tk_mode = (f.get("tk_mode") or "").strip()

    user_id = (f.get("id") or "").strip()
    email = (f.get("email") or "").strip()
    name = (f.get("name") or "").strip()
    password = f.get("password") or ""
    phone = (f.get("phone") or "").strip()
    postcode = (f.get("postcode") or "").strip()
    address = (f.get("address") or "").strip()
    address_detail = (f.get("address_detail") or "").strip()
    level = "white"

    # 신규 가입일 때만 캡챠 필수
    if tk_mode == "insert":
        token = (f.get("cf-turnstile-response") or "").strip()
        ok, info = _verify_turnstile(token)
        if not ok:
            # 필요하면 info(error-codes 등)를 로깅
            return jsonify({"result": "error", "message": "캡챠 인증 실패"}), 403

        if not (user_id and email and name and password and phone):
            return jsonify({"result": "error", "message": "필수 입력값이 누락되었습니다."}), 400

        conn = None
        try:
            conn = get_db_connection()
            with conn.cursor() as cur:
                # 서버측 중복 확인 (프론트에서 해도 서버에서 반드시 재검증)
                cur.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
                if cur.fetchone():
                    return jsonify({"result": "error", "message": "이미 사용중인 아이디입니다."}), 409

                cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
                if cur.fetchone():
                    return jsonify({"result": "error", "message": "이미 사용중인 이메일입니다."}), 409

                hash_pwd = generate_password_hash(password)
                sql = """
                    INSERT INTO users
                    (id, email, name, password, phone, postcode, address, address_detail, join_date, level)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
                """
                cur.execute(sql, (user_id, email, name, hash_pwd, phone, postcode, address, address_detail, level))
                conn.commit()

            # 세션 설정
            session["id"] = user_id
            session["name"] = name
            session["email"] = email
            session["level"] = level
            session["phone"] = phone

            return jsonify({"result": "ok", "message": "정상적으로 가입되었습니다.", "redirect_url": "/"})

        except Exception as e:
            if conn:
                conn.rollback()
            return jsonify({"result": "error", "message": f"DB 오류: {str(e)}"}), 500

        finally:
            if conn:
                conn.close()

    elif tk_mode == "modify":
        # 정보 수정: 로그인 상태여야 정상 (세션 기준)
        # (프론트에서 세션 없으면 /login.html로 이동 처리 있음)
        if not (user_id and email and name and phone):
            return jsonify({"result": "error", "message": "필수 입력값이 누락되었습니다."}), 400

        conn = None
        try:
            conn = get_db_connection()
            with conn.cursor() as cur:
                # 이메일 중복 (본인 제외)
                cur.execute("SELECT 1 FROM users WHERE email = %s AND id <> %s", (email, user_id))
                if cur.fetchone():
                    return jsonify({"result": "error", "message": "이미 사용중인 이메일입니다."}), 409

                sql = """
                    UPDATE users
                       SET email=%s, name=%s, phone=%s, postcode=%s, address=%s, address_detail=%s
                     WHERE id=%s
                """
                cur.execute(sql, (email, name, phone, postcode, address, address_detail, user_id))
                conn.commit()

            # 세션 갱신
            session["id"] = user_id
            session["email"] = email
            session["name"] = name
            session["level"] = level
            session["phone"] = phone

            return jsonify({"result": "ok", "message": "정보가 수정되었습니다.", "redirect_url": "myinfo.html"})

        except Exception as e:
            if conn:
                conn.rollback()
            return jsonify({"result": "error", "message": f"DB 오류: {str(e)}"}), 500

        finally:
            if conn:
                conn.close()

    else:
        return jsonify({"result": "error", "message": "잘못된 접근입니다."}), 400


@join_bp.route("/chk_proc", methods=["POST"])
def chk_proc():
    """
    중복 검사 API
    - chk_mode = id_chk  : id 중복 여부
    - chk_mode = email_chk: email 중복 여부
      - tk_mode=modify 인 경우, 현재 로그인 사용자는 제외 처리
    """
    f = request.form
    chk_mode = (f.get("chk_mode") or "").strip()
    user_id = (f.get("id") or "").strip()
    email = (f.get("email") or "").strip()
    tk_mode = (f.get("tk_mode") or "").strip()

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            if chk_mode == "id_chk":
                if not user_id:
                    return jsonify({"result": "error", "message": "아이디가 없습니다."}), 400
                cur.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
                exists = cur.fetchone() is not None
                return jsonify({"result": "ok" if not exists else "error"})

            elif chk_mode == "email_chk":
                if not email:
                    return jsonify({"result": "error", "message": "이메일이 없습니다."}), 400

                if tk_mode == "modify":
                    # 본인 제외 (세션의 id 기준)
                    current_id = session.get("id")
                    if current_id:
                        cur.execute("SELECT 1 FROM users WHERE email = %s AND id <> %s", (email, current_id))
                    else:
                        cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
                else:
                    cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))

                exists = cur.fetchone() is not None
                return jsonify({"result": "ok" if not exists else "error"})

            else:
                return jsonify({"result": "error", "message": "잘못된 요청입니다."}), 400

    except Exception as e:
        return jsonify({"result": "error", "message": f"DB 오류: {str(e)}"}), 500

    finally:
        if conn:
            conn.close()


@join_bp.route("/user_info", methods=["GET"])
def user_info():
    """내 정보 조회(수정 화면에서 사용)"""
    uid = session.get("id")
    if not uid:
        return jsonify({"result": "error", "message": "로그인이 필요합니다."}), 401

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, email, name, phone, postcode, address, address_detail, level
                  FROM users
                 WHERE id = %s
                """,
                (uid,),
            )
            row = cur.fetchone()
            if not row:
                return jsonify({"result": "error", "message": "사용자 정보를 찾을 수 없습니다."}), 404

            return jsonify({"result": "ok", "data": row})

    except Exception as e:
        return jsonify({"result": "error", "message": f"DB 오류: {str(e)}"}), 500

    finally:
        if conn:
            conn.close()
