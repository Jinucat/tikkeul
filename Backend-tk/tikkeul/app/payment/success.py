from flask import Blueprint, request, jsonify

payment_success_bp = Blueprint('payment_success_bp', __name__)

@payment_success_bp.route('/payment/success', methods=['GET'])
def payment_success():
    # 결제 성공 후 Tosspayments가 redirect 시 전달하는 쿼리 파라미터 처리 가능
    # 예: paymentKey, orderId, amount 등
    payment_key = request.args.get('paymentKey')
    order_id = request.args.get('orderId')
    amount = request.args.get('amount')

    # 여기에 결제 성공 처리 로직 추가 가능 (DB 저장 등)

    return f"결제 성공! 주문ID: {order_id}, 결제키: {payment_key}, 금액: {amount}"