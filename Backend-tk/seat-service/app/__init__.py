import os
from flask import Flask
from dotenv import load_dotenv
from flask_socketio import SocketIO

from .seat_select import register_seat_select_blueprints

socketio = SocketIO(cors_allowed_origins="*")

def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')
    
    register_seat_select_blueprints(app)
    
    socketio.init_app(app)
    from app.seat_select.seat_select import register_socketio_handlers
    register_socketio_handlers(socketio)
    
    return app
