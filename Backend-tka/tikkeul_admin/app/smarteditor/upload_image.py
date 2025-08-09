# app/admin/upload_proc.py

from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import paramiko
import os
import datetime

bp_upload = Blueprint('bp_upload', __name__)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'bmp'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
SFTP_DIR = 'smart_editor/image'  # SFTP 서버 내 저장 디렉토리 이름

# SFTP 접속 정보
SFTP_CONFIG = {
    'host': '***REMOVED***',
    'port': 2022,
    'username': '***REMOVED***',
    'password': 'Gkrtod1@',
    'remote_path': f'/kdt_work/{SFTP_DIR}'
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp_upload.route('/upload_image', methods=['POST'])
def upload_image_to_sftp():
    if 'Filedata' not in request.files:
        return jsonify({'result': 'fail', 'message': '파일이 없습니다.'})

    file = request.files['Filedata']
    if file.filename == '':
        return jsonify({'result': 'fail', 'message': '파일명이 비어있습니다.'})
    if not allowed_file(file.filename):
        return jsonify({'result': 'fail', 'message': '허용되지 않는 파일 형식입니다.'})

    filename = secure_filename(file.filename)
    file.seek(0, os.SEEK_END)
    size = file.tell()
    if size > MAX_FILE_SIZE:
        return jsonify({'result': 'fail', 'message': '파일 용량이 10MB를 초과합니다.'})
    file.seek(0)

    try:
        transport = paramiko.Transport((SFTP_CONFIG['host'], SFTP_CONFIG['port']))
        transport.connect(username=SFTP_CONFIG['username'], password=SFTP_CONFIG['password'])
        sftp = paramiko.SFTPClient.from_transport(transport)

        today = datetime.datetime.now().strftime('%Y%m%d')
        remote_dir = f"{SFTP_CONFIG['remote_path']}/{today}"
        try:
            sftp.chdir(remote_dir)
        except IOError:
            sftp.mkdir(remote_dir)
            sftp.chdir(remote_dir)

        remote_filepath = f"{remote_dir}/{filename}"
        sftp.putfo(file.stream, remote_filepath)

        sftp.close()
        transport.close()

        # /image_sftp?dir=notice/20250721&file=filename.jpg 형태로 접근
        image_url = f"/admin/image/image_sftp?dir={SFTP_DIR}/{today}&file={filename}"
        return jsonify({'result': 'success', 'url': image_url})

    except Exception as e:
        print(f"[SFTP ERROR] {e}")
        return jsonify({'result': 'fail', 'message': 'SFTP 업로드 실패'})
