from .main_search import main_search_bp
from .suggest import suggest_bp

def register_search_blueprints(app):
    app.register_blueprint(main_search_bp, url_prefix='/search')
    app.register_blueprint(suggest_bp, url_prefix='/search')