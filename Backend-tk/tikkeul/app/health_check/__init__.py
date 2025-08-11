from .health_check import health_check_bp

# 블루프린트 등록 함수
def register_health_check_blueprints(app):
    app.register_blueprint(health_check_bp,url_prefix='/health_check')