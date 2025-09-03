from .chk_proc import chk_bp
from .join_proc import join_bp
from .login_proc import login_bp
from .logout_proc import logout_bp
from .mypage import mypage_bp
from .user_info import user_info_bp
from .booking import booking_bp
from .cancel_seats import cancel_seats_bp

def register_member_blueprints(app):
    app.register_blueprint(chk_bp, url_prefix='/member')
    app.register_blueprint(join_bp, url_prefix='/member')
    app.register_blueprint(login_bp, url_prefix='/member')
    app.register_blueprint(logout_bp, url_prefix='/member')
    app.register_blueprint(mypage_bp, url_prefix='/member')
    app.register_blueprint(user_info_bp, url_prefix='/member')
    app.register_blueprint(booking_bp, url_prefix='/member')
    app.register_blueprint(cancel_seats_bp, url_prefix='/member')