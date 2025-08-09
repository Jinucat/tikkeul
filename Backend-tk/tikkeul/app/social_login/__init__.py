from .naver_login import naver_bp
from .google_login import google_bp
from .kakao_login import kakao_bp

def register_social_blueprints(app):
    app.register_blueprint(naver_bp, url_prefix="/social_login")
    app.register_blueprint(google_bp, url_prefix="/social_login")
    app.register_blueprint(kakao_bp, url_prefix="/social_login")