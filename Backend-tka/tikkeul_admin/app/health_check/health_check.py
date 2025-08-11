from flask import Blueprint, jsonify
from app.include.conn import get_db_connection

# 'health_check_bp' 라는 이름으로 새로운 블루프린트 생성
health_check_bp = Blueprint('health_check_bp', __name__)

@health_check_bp.route('/healthz')
def liveness_check():
    """Liveness Probe: 애플리케이션이 살아있는지 기본적인 응답만 확인"""
    return "OK", 200

@health_check_bp.route('/readyz')
def readiness_check():
    """Readiness Probe: DB 등 외부 서비스 연결을 확인하여 요청 처리 준비 상태인지 검사"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        print(f"X Readiness Check Failed: {str(e)}")
        return jsonify({'status': 'unhealthy', 'reason': str(e)}), 503
    finally:
        if conn:
            conn.close()

# 블루프린트 등록 함수
def register_health_check_blueprints(app):
    app.register_blueprint(health_check_bp)