from .concert import concert_bp
from .exhibit import exhibit_bp
from .musical import musical_bp
from .popup_store import popup_store_bp
from .detail import detail_bp
#from .seat_select import seat_select_bp
    
def register_contents_blueprints(app):
    app.register_blueprint(concert_bp, url_prefix='/contents')
    app.register_blueprint(exhibit_bp, url_prefix='/contents')
    app.register_blueprint(musical_bp, url_prefix='/contents')
    app.register_blueprint(popup_store_bp, url_prefix='/contents')
    app.register_blueprint(detail_bp, url_prefix='/contents')
    #app.register_blueprint(seat_select_bp, url_prefix='/contents')