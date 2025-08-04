from .all_info import contents_info_bp

def register_dashboard_blueprints(app):
    app.register_blueprint(contents_info_bp, url_prefix='/dashboard')