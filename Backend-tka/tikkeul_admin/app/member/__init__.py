from .member_list import member_list_bp
from .member_write import join_bp
from .chk_proc import chk_bp
from .user_info import user_info_bp
from .login_proc import login_bp
from .logout import logout_bp

def register_member_blueprints(app):
    app.register_blueprint(member_list_bp, url_prefix='/member')
    app.register_blueprint(chk_bp, url_prefix='/member')
    app.register_blueprint(join_bp, url_prefix='/member')
    app.register_blueprint(user_info_bp, url_prefix='/member')
    app.register_blueprint(login_bp, url_prefix='/member')
    app.register_blueprint(logout_bp, url_prefix='/member')