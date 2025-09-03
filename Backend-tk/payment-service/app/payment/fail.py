from flask import Blueprint, request, jsonify

payment_fail_bp = Blueprint('payment_fail_bp', __name__)

@payment_fail_bp.route('/payment/fail', methods=['GET'])
def payment_fail():
    code = request.args.get('code')
    message = request.args.get('message')

    return f"결제 실패! 오류 코드: {code}, 메시지: {message}"