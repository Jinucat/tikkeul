from .notice_list import notice_list_bp
from .notice_write import notice_write_bp
from .notice_get import notice_get_bp

def register_board_blueprints(app):
    app.register_blueprint(notice_list_bp, url_prefix='/board')
    app.register_blueprint(notice_write_bp, url_prefix='/board')
    app.register_blueprint(notice_get_bp, url_prefix='/board')