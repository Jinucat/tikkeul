import os
import time
import traceback
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
from app.include.conn import get_db_connection

contents_write_bp = Blueprint('contents_write_bp', __name__)

UPLOAD_FOLDER = 'app/uploads/'
UPLOAD_URL_PATH = '/uploads/'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@contents_write_bp.route('/contents_write', methods=['POST'])
def write_content():
    conn = None
    try:
        tk_mode = request.form.get('tk_mode')
        event_id = request.form.get('event_id')
        title = request.form.get('title')
        description = request.form.get('box') 
        category = request.form.get('category')
        postcode = request.form.get('postcode')
        address = request.form.get('address')
        venue = request.form.get('address_detail') 
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')

        image_file = request.files.get('img_file')
        
        img_url = None

        if image_file:
            filename = f"{int(time.time())}_{secure_filename(image_file.filename)}"
            image_file.save(os.path.join(UPLOAD_FOLDER, filename))
            img_url = os.path.join(UPLOAD_URL_PATH, filename).replace("\\", "/")


        conn = get_db_connection()
        cursor = conn.cursor()

        if tk_mode == 'modify' and event_id:
            if img_url:
                sql = """
                    UPDATE events SET
                        title=%s, description=%s, category=%s, venue=%s, address=%s, postcode=%s,
                        start_date=%s, end_date=%s, img_url=%s
                    WHERE event_id=%s
                """
                params = (title, description, category, venue, address, postcode, start_date, end_date, img_url, event_id)
            else:
                sql = """
                    UPDATE events SET
                        title=%s, description=%s, category=%s, venue=%s, address=%s, postcode=%s,
                        start_date=%s, end_date=%s
                    WHERE event_id=%s
                """
                params = (title, description, category, venue, address, postcode, start_date, end_date, event_id)
            
            cursor.execute(sql, params)
        else:
            if not img_url:
                return jsonify({'result': 'error', 'message': '배너 이미지를 등록해주세요.'})

            sql = """
                INSERT INTO events 
                (title, description, category, venue, address, postcode, start_date, end_date, img_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            params = (title, description, category, venue, address, postcode, start_date, end_date, img_url)
            cursor.execute(sql, params)

        conn.commit()
        cursor.close()

        return jsonify({'result': 'ok'})

    except Exception as e:
        traceback.print_exc()
        return jsonify({'result': 'error', 'message': f'서버 처리 중 오류가 발생했습니다: {str(e)}'}), 500

    finally:
        if conn and conn.open:
            conn.close()

