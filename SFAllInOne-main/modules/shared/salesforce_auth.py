"""
Shared Salesforce Authentication Helper

Provides common authentication utilities for all Salesforce modules.
"""

from flask import session
from modules.salesforce_uat.salesforce_client import SalesforceClient

class SalesforceAuthHelper:
    """Helper class for Salesforce authentication across modules."""
    
    @staticmethod
    def is_authenticated():
        """Check if user is authenticated with Salesforce."""
        return 'sf_access_token' in session and session.get('sf_access_token')
    
    @staticmethod
    def get_client():
        """Get authenticated Salesforce client or None if not authenticated."""
        if not SalesforceAuthHelper.is_authenticated():
            return None
        
        return SalesforceClient(
            instance_url=session.get('sf_instance_url', ''),
            access_token=session.get('sf_access_token', '')
        )
    
    @staticmethod
    def get_auth_info():
        """Get authentication information for templates."""
        return {
            'is_authenticated': SalesforceAuthHelper.is_authenticated(),
            'instance_url': session.get('sf_instance_url', ''),
            'user_info': session.get('sf_user_info', {})
        }
    
    @staticmethod
    def require_auth():
        """Decorator to require Salesforce authentication."""
        def decorator(f):
            from functools import wraps
            from flask import redirect, url_for, flash
            
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not SalesforceAuthHelper.is_authenticated():
                    flash('Please log in to Salesforce first', 'error')
                    return redirect(url_for('salesforce_uat.index'))
                return f(*args, **kwargs)
            return decorated_function
        return decorator
