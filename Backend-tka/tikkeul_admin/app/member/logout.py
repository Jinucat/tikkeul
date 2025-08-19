from flask import Blueprint, session, jsonify

logout_bp = Blueprint('logout', __name__)

@logout_bp.route('/logout_proc', methods=['GET'])
def logout_proc():
    session.clear()
    return jsonify({'result': 'ok', 'message': '로그아웃 되었습니다.', 'redirect_url': '/'})