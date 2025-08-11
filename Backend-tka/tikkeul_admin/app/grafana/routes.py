from flask import Blueprint, jsonify, request
import requests
import os
from app.include.grafana_api import get_grafana_dashboard

grafana_bp = Blueprint('grafana_bp', __name__, url_prefix='/grafana')

@grafana_bp.route('/dashboard/<path:uid>', methods=['GET'])
def dashboard(uid):
    """Grafana 대시보드 정보 가져오기"""
    data = get_grafana_dashboard(uid)
    return jsonify(data)

@grafana_bp.route('/query_range', methods=['GET'])
def prometheus_query_range():
    PROMETHEUS_URL = os.getenv("PROMETHEUS_URL","http://127.0.0.1:9090/api/v1/query_range")
    expr = request.args.get('query')
    start = request.args.get('start')
    end = request.args.get('end')
    step = request.args.get('step')

    if not expr or not start or not end or not step:
        return jsonify({"status": "error", "message": "Missing required parameters"}), 400

    try:
        res = requests.get(PROMETHEUS_URL, params={
            "query": expr,
            "start": start,
            "end": end,
            "step": step
        }, timeout=5)

        res.raise_for_status()
        return jsonify(res.json())
    except requests.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def register_grafana_blueprints(app):
    app.register_blueprint(grafana_bp)
