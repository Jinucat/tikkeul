from flask import Blueprint, jsonify, session, redirect, url_for

session_chk_bp = Blueprint('session_chk', __name__)

#Git Update 테스트용 (0826)

@session_chk_bp.route('/check_session')
def check_session():
    if 'id' in session and 'name' in session:
        return jsonify({
            'logged_in': True,
            'user': {
                'id': session.get('id'),
                'name': session.get('name'),
                'email': session.get('email'),
                'level': session.get('level')
            }
        })
    else:
        return jsonify({'logged_in': False})


@session_chk_bp.route('/logout')
def logout():
    session.clear()
    return jsonify({'result': 'ok', 'message': '로그아웃 되었습니다.'})