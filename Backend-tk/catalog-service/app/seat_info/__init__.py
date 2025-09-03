from flask import Blueprint
from .seat_pay import seat_pay_bp
from .seat_payment import seat_summary_bp


def register_seat_info_blueprints(app):
    app.register_blueprint(seat_pay_bp, url_prefix='/contents')
    app.register_blueprint(seat_summary_bp, url_prefix='/contents')