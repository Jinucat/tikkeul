from flask import Blueprint, jsonify
from app.include.grafana_api import get_grafana_dashboard

grafana_bp = Blueprint('grafana_bp', __name__, url_prefix='/grafana')

@grafana_bp.route('/dashboard/<path:uid>', methods=['GET'])
def dashboard(uid):
    """
    Grafana 대시보드 UID로 API 호출 후 JSON 반환
    """
    data = get_grafana_dashboard(uid)
    return jsonify(data)


def register_grafana_blueprints(app):
    app.register_blueprint(grafana_bp)