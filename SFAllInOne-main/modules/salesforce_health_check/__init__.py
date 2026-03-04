"""
Salesforce Health Check Module

Analyzes Salesforce object changes over time to assess risk levels 
and predict potential issues for proactive testing.

Features:
- Object change detection
- Risk assessment (Low/Moderate/High)
- Issue prediction
- Visual analytics dashboard
"""

from flask import Blueprint

# Create the blueprint
bp = Blueprint('salesforce_health_check', __name__, 
               template_folder='templates',
               static_folder='../../static',
               url_prefix='/health-check')

# Import routes after blueprint creation to avoid circular imports
from . import routes
