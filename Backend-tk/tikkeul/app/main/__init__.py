from .check_session import session_chk_bp
from .popular import popular_bp

def register_session_blueprints(app):
    app.register_blueprint(session_chk_bp, url_prefix='/main')
    app.register_blueprint(popular_bp, url_prefix='/main')