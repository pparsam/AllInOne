"""
Smart Queries Module - Natural Language to SOQL Query Processing

This module provides natural language to SOQL conversion capabilities,
allowing users to query Salesforce data using plain English.
"""

from flask import Blueprint

# Create the blueprint
bp = Blueprint('smart_queries', __name__, 
               template_folder='templates',
               static_folder='../../static')

# Import routes to register them
from . import routes
