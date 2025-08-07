from flask import Blueprint
from .concert import concert_bp
from .exhibit import exhibit_bp
from .musical import musical_bp
from .popup_store import popup_store_bp
from .detail import detail_bp
from .seat_select import reserve_bp
from .seat_pay import seat_pay_bp
from .seat_payment import seat_summary_bp


def register_contents_blueprints(app):
    app.register_blueprint(concert_bp, url_prefix='/contents')
    app.register_blueprint(exhibit_bp, url_prefix='/contents')
    app.register_blueprint(musical_bp, url_prefix='/contents')
    app.register_blueprint(popup_store_bp, url_prefix='/contents')
    app.register_blueprint(detail_bp, url_prefix='/contents')
    app.register_blueprint(reserve_bp, url_prefix='/contents')
    app.register_blueprint(seat_pay_bp, url_prefix='/contents')
    app.register_blueprint(seat_summary_bp, url_prefix='/contents')