import traceback
from flask import Blueprint, request, redirect, url_for, session, jsonify
from app.include.conn import get_db_connection

notice_write_bp = Blueprint('notice_write_bp', __name__)

@notice_write_bp.route('/notice_write', methods=['POST'])
def notice_write():
    try:
        tk_mode = request.form.get('tk_mode')  # insert 또는 modify
        title = request.form.get('title')
        is_top = int(request.form.get('is_top', 0))
        box = request.form.get('box')
        w_name = request.form.get('w_name')
        bo_idx = request.form.get('bo_idx')  # modify일 경우 사용

        conn = get_db_connection()
        with conn.cursor() as cursor:
            if tk_mode == 'modify' and bo_idx:
                cursor.execute("""
                    UPDATE board SET
                        title=%s,
                        box=%s,
                        w_name=%s,
                        is_top=%s,
                        mod_date=NOW()
                    WHERE idx=%s
                """, (title, box, w_name, is_top, bo_idx))
            else:
                user_id = session.get('id', 'admin')  # 비로그인 상황 고려
                cursor.execute("""
                    INSERT INTO board (id, title, box, w_name, is_top, reg_date)
                    VALUES (%s, %s, %s, %s, %s, NOW())
                """, (user_id, title, box, w_name, is_top))

            conn.commit()

        return redirect('/board/notice_list.html')

    except Exception as e:
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 오류: {str(e)}'}), 500

    finally:
        try:
            conn.close()
        except:
            pass
