import traceback
from flask import Blueprint, request, redirect, url_for, session, jsonify
from app.include.conn import get_db_connection

notice_view_bp = Blueprint('notice_view_bp', __name__)

@notice_view_bp.route('/notice_view', methods=['POST'])
def notice_view():
    try:
        idx = request.form.get('id')

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT idx, is_top, title, w_name, box, reg_date
                FROM board
                WHERE idx = %s
            """, (idx,))

            notice_data = cursor.fetchone()

        if notice_data:
            return jsonify({'result': 'ok', 'data': notice_data})
        else:
            return jsonify({'result': 'error', 'message': '해당하는 게시글을 찾을 수 없습니다.'}), 404

    except Exception as e:
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 오류: {str(e)}'}), 500

    finally:
        try:
            conn.close()
        except:
            pass
