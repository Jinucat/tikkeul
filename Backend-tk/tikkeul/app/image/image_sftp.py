from flask import Blueprint, Response, request, abort
import paramiko
import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

bp_image = Blueprint('bp_image', __name__)

@bp_image.route('/image_sftp')
def image_sftp():
    directory = request.args.get('dir')
    filename = request.args.get('file')

    if not filename or '/' in filename or '..' in filename:
        return abort(400, "Invalid file name")
    if not directory or '/' in directory or '..' in directory:
        return abort(400, "Invalid directory name")

    hostname = '***REMOVED***'
    port = 2022
    username = '***REMOVED***'
    password = 'Gkrtod1@'
    remote_path = f'/kdt_work/{directory}/{filename}'

    try:
        transport = paramiko.Transport((hostname, port))
        transport.connect(username=username, password=password)
        sftp = paramiko.SFTPClient.from_transport(transport)

        with sftp.open(remote_path, 'rb') as f:
            image_data = f.read()

        sftp.close()
        transport.close()

        ext = os.path.splitext(filename)[1].lower()

        if ext == '.gif':
            mimetype = 'image/gif'
        elif ext in ['.jpg', '.jpeg']:
            mimetype = 'image/jpeg'
        elif ext == '.png':
            mimetype = 'image/png'
        else:
            mimetype = 'application/octet-stream'

        response = Response(image_data, mimetype=mimetype)
        response.headers['Content-Disposition'] = f'inline; filename="{filename}"'

        return response

    except Exception as e:
        print(f"[ERROR] 이미지 읽기 실패: {e}")
        return abort(500, str(e))