from .notice_list import notice_list_bp
from .notice_write import notice_write_bp
from .notice_view import notice_view_bp

#Git Update 테스트용 (0826)

def register_board_blueprints(app):
    app.register_blueprint(notice_list_bp, url_prefix='/board')
    app.register_blueprint(notice_write_bp, url_prefix='/board')
    app.register_blueprint(notice_view_bp, url_prefix='/board')