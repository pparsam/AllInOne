from flask import Blueprint

# Create the blueprint
bp = Blueprint('relationship', __name__,
              template_folder='templates',
              static_folder='static',
              url_prefix='/relationship')

# Import routes to register them
from . import routes

def init_app(app):
    """Initialize the relationship module with the Flask app"""
    app.register_blueprint(bp)
