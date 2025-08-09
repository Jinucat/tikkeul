from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection
from datetime import date, datetime

contents_info_bp = Blueprint('contents_info_bp', __name__)

@contents_info_bp.route('/contents_info', methods=['POST'])
def contents_info():
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT count(*) as cnt FROM events WHERE NOW() BETWEEN start_date AND end_date")
            events_row = cursor.fetchone()
            
            cursor.execute("SELECT event_id, title, category, created_at ,start_date, end_date FROM events order by created_at DESC LIMIT 0, 5")
            events_list = cursor.fetchall()

            cursor.execute("SELECT count(*) as cnt FROM board WHERE DATE(reg_date) = CURDATE()")
            notice_row = cursor.fetchone()

            cursor.execute("SELECT count(*) as cnt FROM users")
            users_row = cursor.fetchone()
            
            cursor.execute("SELECT COUNT(*) AS cnt FROM payments WHERE paid_at >= NOW() - INTERVAL 7 DAY")
            request_row = cursor.fetchone()

        if not events_row or not notice_row or not users_row:
            return jsonify({'result': 'error', 'message': '데이터를 조회하는 중 오류가 발생했습니다.'})
        
        events_list_data = []
        for events_list_row in events_list:
            for key, value in events_list_row.items():
                if isinstance(value, (datetime, date)):
                    events_list_row[key] = value.isoformat()
            events_list_data.append(events_list_row)
        
        return jsonify({
            'result': 'ok',
            'data': {
                'events_cnt': events_row['cnt'],
                'notice_cnt': notice_row['cnt'],
                'users_cnt': users_row['cnt'],
                'request_ctn': request_row['cnt'],
                'events_list': events_list_data
            }
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 오류: {str(e)}'}), 500

    finally:
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"데이터베이스 연결 종료 중 오류 발생: {e}")
                pass
