"""
Microsoft Dynamics 365 NLP to SQL Module

This module provides natural language processing capabilities to convert
user queries into SQL statements for Microsoft Dynamics 365, execute them,
and generate reports in various formats (CSV, XLSX, PDF).
"""

from flask import Blueprint

# Create the blueprint for this module
bp = Blueprint('dynamics_nlp_sql', __name__, 
               template_folder='templates',
               static_folder='static',
               url_prefix='/dynamics-nlp')

# Import routes to register them with the blueprint
from . import routes

__version__ = '1.0.0'
__author__ = 'SFAllInOne Team'
