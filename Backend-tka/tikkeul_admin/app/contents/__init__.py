from .contents_list import contents_list_bp
from .contents_write import contents_write_bp
from .contents_get import contents_get_bp

def register_contents_blueprints(app):
    app.register_blueprint(contents_list_bp, url_prefix='/contents')
    app.register_blueprint(contents_write_bp, url_prefix='/contents')
    app.register_blueprint(contents_get_bp, url_prefix='/contents')