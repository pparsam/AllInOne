from flask import Blueprint

bp = Blueprint('docs', __name__, url_prefix='/docs', template_folder='templates')

from . import routes
