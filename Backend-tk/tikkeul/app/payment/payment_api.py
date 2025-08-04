import base64
import os
import uuid
import requests
from flask import Blueprint, request, jsonify, render_template

payment_bp = Blueprint('payment_bp', __name__)

# 테스트 시크릿 키
TOSS_SECRET_KEY = os.getenv("TOSS_SECRET_KEY", "test_sk_Z61JOxRQVEBOqMmEmMqyrW0X9bAq")
TOSS_API_URL = "https://api.tosspayments.com/v1/payments/confirm"

@payment_bp.route('/payment_api', methods=['POST'])
def create_payment():
    data = request.get_json()
    if data is None:
        return jsonify({"error": "Invalid or missing JSON in request"}), 400

    order_id = str(uuid.uuid4())
    order_name = data.get('orderName', '토스페이먼츠 테스트')
    amount = 500000

    print(f"[주문 생성] orderId={order_id}, amount={amount}")

    return jsonify({
        'orderId': order_id,
        'orderName': order_name,
        'amount': amount,
        'customerName': data.get('customerName', '김테스트')
    })

@payment_bp.route('/success')
def success():
    payment_key = request.args.get("paymentKey")
    order_id = request.args.get("orderId")
    amount = request.args.get("amount")

    try:
        encoded_secret_key = base64.b64encode((TOSS_SECRET_KEY + ":").encode("utf-8")).decode("utf-8")
        headers = { "Authorization": f"Basic {encoded_secret_key}", "Content-Type": "application/json" }
        response = requests.post(TOSS_API_URL, json={"paymentKey": payment_key, "orderId": order_id, "amount": amount}, headers=headers)
        response.raise_for_status()
        payment_data = response.json()
        print(f"✅ 결제 승인 완료: {payment_data}")
        return render_template("/payments/success.html", payment_data=payment_data)

    except requests.exceptions.RequestException as e:
        print(f"❌ 결제 승인 실패: {e}")
        error_data = e.response.json()
        return render_template("/payments/fail.html", message=error_data.get("message"), code=error_data.get("code"))

@payment_bp.route('/fail')
def fail():
    code = request.args.get("code")
    message = request.args.get("message")
    return render_template("fail.html", message=message, code=code)
