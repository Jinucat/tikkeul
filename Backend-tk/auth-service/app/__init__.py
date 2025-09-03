import os
from flask import Flask
from dotenv import load_dotenv
from flask_socketio import SocketIO

from .social_login import register_social_blueprints
from .member import register_member_blueprints

socketio = SocketIO(cors_allowed_origins="*")

def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')
    
    register_social_blueprints(app)
    register_member_blueprints(app)
    
    return app
