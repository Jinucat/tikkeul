from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

notice_get_bp = Blueprint('notice_get_bp', __name__)

@notice_get_bp.route('/notice_get', methods=['POST'])
def notice_get():
    try:
        idx = request.form.get('idx')
        if not idx:
            return jsonify({'result': 'error', 'message': '잘못된 접근입니다.'}), 400

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT title, box, w_name, is_top FROM board WHERE idx = %s", (idx,))
            row = cursor.fetchone()

        if not row:
            return jsonify({'result': 'error', 'message': '게시글을 찾을 수 없습니다.'})

        return jsonify({
            'result': 'ok',
            'data': {
                'title': row['title'],
                'box': row['box'],
                'w_name': row['w_name'],
                'is_top': row['is_top']
            }
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 오류: {str(e)}'}), 500

    finally:
        try:
            conn.close()
        except:
            pass