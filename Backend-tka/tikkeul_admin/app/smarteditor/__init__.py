from .upload_image import bp_upload

def register_smarteditor_blueprints(app):
    app.register_blueprint(bp_upload, url_prefix='/smarteditor')