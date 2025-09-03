from flask import Blueprint, request, jsonify

payment_success_bp = Blueprint('payment_success_bp', __name__)

@payment_success_bp.route('/payment/success', methods=['GET'])
def payment_success():
    payment_key = request.args.get('paymentKey')
    order_id = request.args.get('orderId')
    amount = request.args.get('amount')

    return f"결제 성공! 주문ID: {order_id}, 결제키: {payment_key}, 금액: {amount}"