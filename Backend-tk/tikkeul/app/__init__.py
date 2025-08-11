import os
from flask import Flask
from dotenv import load_dotenv
from flask_socketio import SocketIO

# 블루 프린트 등록 
from .social_login import register_social_blueprints
from .member import register_member_blueprints
from .board import register_board_blueprints
from .search import register_search_blueprints
from .image import register_image_blueprints
from .main import register_session_blueprints
from .contents import register_contents_blueprints
from .payment import register_payment_callback_blueprints
from .health_check import register_health_check_blueprints

socketio = SocketIO(cors_allowed_origins="*")

def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')
    
    register_social_blueprints(app)
    register_member_blueprints(app)
    register_board_blueprints(app)
    register_search_blueprints(app)
    register_image_blueprints(app)
    register_session_blueprints(app)
    register_contents_blueprints(app)
    register_payment_callback_blueprints(app)
    register_health_check_blueprints(app)
    
    socketio.init_app(app)
    from app.contents.seat_select import register_socketio_handlers
    register_socketio_handlers(socketio)
    
    return app
