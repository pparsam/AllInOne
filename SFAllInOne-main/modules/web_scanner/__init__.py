"""
Web Scanner Module

This module provides functionality for scanning and comparing web pages.
"""

# Import routes to ensure they are registered with the blueprint
from . import routes
from . import routes_auth

# Make routes available at package level
from .routes import web_scanner_bp

__all__ = ['web_scanner_bp']
