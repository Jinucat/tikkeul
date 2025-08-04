from .check_session import session_chk_bp

def register_session_blueprints(app):
    app.register_blueprint(session_chk_bp, url_prefix='/main')