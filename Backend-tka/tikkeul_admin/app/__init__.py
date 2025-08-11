import os
from flask import Flask
from dotenv import load_dotenv

from .board import register_board_blueprints
from .member import register_member_blueprints
from .image import register_image_blueprints
from .smarteditor import register_smarteditor_blueprints
from .contents import register_contents_blueprints
from .dashboard import register_dashboard_blueprints
from .grafana import register_grafana_blueprints
from .health_check import register_health_check_blueprints


def create_app():
    app = Flask(__name__)
    
    if os.getenv('FLASK_ENV') != 'production':
        print("Development environment detected. Loading .env file.")
        load_dotenv()
    
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'test-secret-key-8670')

    register_board_blueprints(app)
    register_member_blueprints(app)
    register_image_blueprints(app)
    register_smarteditor_blueprints(app)
    register_contents_blueprints(app)
    register_dashboard_blueprints(app)
    register_grafana_blueprints(app)
    register_health_check_blueprints(app)
    
    return app
