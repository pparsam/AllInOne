"""
Global Salesforce Authentication Routes

Provides centralized Salesforce OAuth authentication for all modules.
"""

import os
import json
import traceback
from urllib.parse import urlencode
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import requests
from config import Config

# Create blueprint for global auth
global_auth_bp = Blueprint('global_auth', __name__, 
                          template_folder='../../templates',
                          static_folder='../../static')

@global_auth_bp.route('/salesforce/connect')
def salesforce_connect_page():
    """Show Salesforce connection page"""
    return render_template('salesforce_login.html')

@global_auth_bp.route('/salesforce/login')
def salesforce_login():
    """Initiate Salesforce OAuth flow"""
    # Check if OAuth credentials are configured
    if not Config.SF_CLIENT_ID or not Config.SF_CLIENT_SECRET:
        flash('Salesforce OAuth credentials are not configured. Please contact your administrator.', 'error')
        return render_template('salesforce_oauth_setup.html')
    
    # Build OAuth URL
    oauth_params = {
        'response_type': 'code',
        'client_id': Config.SF_CLIENT_ID,
        'redirect_uri': Config.SF_REDIRECT_URI,
        'scope': 'full refresh_token',
        'state': 'global_auth'  # Identify this as global auth
    }
    
    oauth_url = f"{Config.SF_LOGIN_URL}/services/oauth2/authorize?{urlencode(oauth_params)}"
    return redirect(oauth_url)

@global_auth_bp.route('/salesforce/auth/callback')
def salesforce_callback():
    """Handle Salesforce OAuth callback"""
    code = request.args.get('code')
    error = request.args.get('error')
    
    if error:
        flash(f'Salesforce authentication failed: {error}', 'error')
        return redirect(url_for('index'))
    
    if not code:
        flash('No authorization code received from Salesforce', 'error')
        return redirect(url_for('index'))
    
    try:
        # Exchange code for access token
        token_data = {
            'grant_type': 'authorization_code',
            'client_id': Config.SF_CLIENT_ID,
            'client_secret': Config.SF_CLIENT_SECRET,
            'redirect_uri': Config.SF_REDIRECT_URI,
            'code': code
        }
        
        token_response = requests.post(f"{Config.SF_LOGIN_URL}/services/oauth2/token", data=token_data)
        token_response.raise_for_status()
        token_info = token_response.json()
        
        # Get user info
        user_info_response = requests.get(
            token_info['id'],
            headers={'Authorization': f"Bearer {token_info['access_token']}"}
        )
        user_info_response.raise_for_status()
        user_info = user_info_response.json()
        
        # Store in session
        session['sf_access_token'] = token_info['access_token']
        session['sf_refresh_token'] = token_info.get('refresh_token')
        session['sf_instance_url'] = token_info['instance_url']
        session['sf_user_info'] = {
            'user_id': user_info.get('user_id'),
            'organization_id': user_info.get('organization_id'),
            'username': user_info.get('username'),
            'display_name': user_info.get('display_name'),
            'email': user_info.get('email'),
            'organization_name': user_info.get('organization_name')
        }
        
        flash('Successfully connected to Salesforce!', 'success')
        
        # Redirect to the page that initiated the auth, or dashboard
        return_url = session.pop('auth_return_url', url_for('index'))
        return redirect(return_url)
        
    except Exception as e:
        print(f"Error in Salesforce callback: {e}")
        print(traceback.format_exc())
        flash(f'Error connecting to Salesforce: {str(e)}', 'error')
        return redirect(url_for('index'))

@global_auth_bp.route('/salesforce/logout')
def salesforce_logout():
    """Logout from Salesforce"""
    # Clear Salesforce session data
    session.pop('sf_access_token', None)
    session.pop('sf_refresh_token', None)
    session.pop('sf_instance_url', None)
    session.pop('sf_user_info', None)
    
    flash('Disconnected from Salesforce', 'info')
    return redirect(url_for('index'))

@global_auth_bp.route('/salesforce/status')
def salesforce_status():
    """Check Salesforce authentication status (API endpoint)"""
    from modules.shared.salesforce_auth import SalesforceAuthHelper
    
    auth_info = SalesforceAuthHelper.get_auth_info()
    
    return {
        'authenticated': auth_info['is_authenticated'],
        'user_info': auth_info.get('user_info', {}),
        'instance_url': auth_info.get('instance_url', '')
    }
