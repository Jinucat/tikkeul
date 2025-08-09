from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

contents_get_bp = Blueprint('contents_get_bp', __name__)

@contents_get_bp.route('/contents_get', methods=['POST'])
def contents_get():
    try:
        event_id = request.form.get('event_id')
        
        if not event_id:
            return jsonify({'result': 'error', 'message': '잘못된 접근입니다.'}), 400

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM events WHERE event_id = %s", (event_id,))
            row = cursor.fetchone()

        if not row:
            return jsonify({'result': 'error', 'message': '찾을 수 없습니다.'})
        
        return jsonify({
            'result': 'ok',
            'data': {
                'event_id': row['event_id'],
                'title': row['title'],
                'description': row['description'],
                'category': row['category'],
                'postcode': row['postcode'],
                'address': row['address'],
                'venue': row['venue'],
                'start_date': row['start_date'],
                'end_date': row['end_date'],
                'IMG_URL': row['IMG_URL']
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