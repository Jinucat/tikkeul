from flask import Blueprint
from .seat_select import reserve_bp


def register_seat_select_blueprints(app):
    app.register_blueprint(reserve_bp, url_prefix='/contents')