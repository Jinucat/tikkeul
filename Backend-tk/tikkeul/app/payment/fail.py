from flask import Blueprint, request, jsonify

payment_fail_bp = Blueprint('payment_fail_bp', __name__)

@payment_fail_bp.route('/payment/fail', methods=['GET'])
def payment_fail():
    # 결제 실패 시 Tosspayments가 redirect 시 전달하는 쿼리 파라미터 처리 가능
    code = request.args.get('code')
    message = request.args.get('message')

    # 실패 처리 로직 추가 가능 (로그 저장 등)

    return f"결제 실패! 오류 코드: {code}, 메시지: {message}"