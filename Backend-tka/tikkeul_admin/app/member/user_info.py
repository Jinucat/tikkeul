from flask import Blueprint, jsonify, session

user_info_bp = Blueprint('user_info', __name__)

@user_info_bp.route('/user_info', methods=['GET'])
def user_info():
    if 'id' in session:
        return jsonify({
            'result': 'ok',
            'id': session.get('id'),
            'name': session.get('name'),
            'email': session.get('email'),
            'phone': session.get('phone'),
            'level': session.get('level')
        })
    else:
        return jsonify({'result': 'error', 'message': '로그인이 필요합니다.'})
