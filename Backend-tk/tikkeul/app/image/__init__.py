from .image_sftp import bp_image

def register_image_blueprints(app):
    app.register_blueprint(bp_image, url_prefix='/image')