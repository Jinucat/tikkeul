import os
from flask import Flask
from dotenv import load_dotenv

from .payment import register_payment_callback_blueprints


def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-0768')

    register_payment_callback_blueprints(app)

    return app
