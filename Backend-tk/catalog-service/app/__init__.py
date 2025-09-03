import os
from flask import Flask
from dotenv import load_dotenv

from .contents import register_contents_blueprints
from .seat_info import register_seat_info_blueprints

def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')
    
    register_contents_blueprints(app)
    register_seat_info_blueprints(app)
    
    return app
