from .routes import grafana_bp

def register_grafana_blueprints(app):
    app.register_blueprint(grafana_bp, url_prefix='/grafana')