import os
from flask import Flask
from dotenv import load_dotenv

from .board import register_board_blueprints
from .search import register_search_blueprints
from .main import register_session_blueprints
from .health_check import register_health_check_blueprints

def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')
    
    register_board_blueprints(app)
    register_search_blueprints(app)
    register_session_blueprints(app)
    register_health_check_blueprints(app)
    
    return app