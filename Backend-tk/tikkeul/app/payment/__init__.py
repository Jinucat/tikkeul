from .success import payment_success_bp
from .fail import payment_fail_bp
from .payment_api import payment_bp
    
def register_payment_callback_blueprints(app):
    app.register_blueprint(payment_success_bp, url_prefix='/payment')
    app.register_blueprint(payment_fail_bp, url_prefix='/payment')
    app.register_blueprint(payment_bp, url_prefix='/payment')