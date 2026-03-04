import os
import json
import time
import uuid
import traceback
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from urllib.parse import urlencode
import requests
from modules.salesforce_uat.salesforce_client import SalesforceClient
from modules.salesforce_uat.permission_tester import PermissionTester
from modules.salesforce_uat.effective_permission_analyzer import EffectivePermissionAnalyzer
from modules.salesforce_uat.nl_to_soql_service_improved import NLToSOQLService
from config import Config

# Create blueprint
salesforce_uat_bp = Blueprint('salesforce_uat', __name__, 
                             template_folder='templates',
                             static_folder='../../static')

# Store active test sessions
active_tests = {}

@salesforce_uat_bp.route('/')
def index():
    """Salesforce UAT home page"""
    # Debug: Check session state
    print("="*60)
    print("SALESFORCE UAT INDEX ROUTE CALLED")
    print(f"Session keys: {list(session.keys())}")
    print(f"Has sf_access_token: {'sf_access_token' in session}")
    
    # Check if user is authenticated
    is_authenticated = 'sf_access_token' in session and session.get('sf_access_token')
    print(f"Is authenticated: {is_authenticated}")
    
    if is_authenticated:
        print("→ Rendering DASHBOARD")
        print("="*60)
        return render_template('salesforce_uat/dashboard.html', features=[
            {'name': 'Permission Testing', 'url': url_for('salesforce_uat.permission_test'), 'description': 'Test user permissions against Salesforce objects'}
        ])
    
    print("→ Redirecting to GLOBAL AUTH")
    print("="*60)
    # Store return URL and redirect to global auth
    session['auth_return_url'] = url_for('salesforce_uat.index')
    return redirect(url_for('global_auth.salesforce_connect_page'))

@salesforce_uat_bp.route('/auth/login')
def login():
    """Redirect to Salesforce OAuth login"""
    print(f"Starting OAuth login with:")
    print(f"  Client ID: {Config.SF_CLIENT_ID[:10] if Config.SF_CLIENT_ID else 'Not set'}...")
    print(f"  Redirect URI: {Config.SF_REDIRECT_URI}")
    print(f"  Login URL: {Config.SF_LOGIN_URL}")
    
    # OAuth flow with scopes matching Connected App configuration
    params = {
        'response_type': 'code',
        'client_id': Config.SF_CLIENT_ID,
        'redirect_uri': Config.SF_REDIRECT_URI,
        'scope': 'full refresh_token offline_access'
    }
    
    # Clear any existing code_verifier
    session.pop('code_verifier', None)
    
    auth_url = f"{Config.SF_LOGIN_URL}/services/oauth2/authorize?{urlencode(params)}"
    print(f"Redirecting to: {auth_url}")
    return redirect(auth_url)

@salesforce_uat_bp.route('/auth/callback')
def callback():
    """Handle Salesforce OAuth callback"""
    print(f"Callback received with args: {dict(request.args)}")
    
    code = request.args.get('code')
    error = request.args.get('error')
    error_description = request.args.get('error_description')
    
    # Check for OAuth errors first
    if error:
        error_msg = f"OAuth Error: {error}"
        if error_description:
            error_msg += f" - {error_description}"
        print(f"OAuth Error: {error_msg}")
        flash(error_msg, 'error')
        return redirect(url_for('salesforce_uat.index'))
    
    if not code:
        print("No authorization code received")
        flash('Authorization failed - no code received', 'error')
        return redirect(url_for('salesforce_uat.index'))
    
    # Exchange code for access token
    token_url = f"{Config.SF_LOGIN_URL}/services/oauth2/token"
    
    # Standard OAuth flow (without PKCE)
    data = {
        'grant_type': 'authorization_code',
        'client_id': Config.SF_CLIENT_ID,
        'client_secret': Config.SF_CLIENT_SECRET,
        'redirect_uri': Config.SF_REDIRECT_URI,
        'code': code
    }
    
    print(f"Requesting token from: {token_url}")
    
    try:
        response = requests.post(token_url, data=data)
        print(f"Token response status: {response.status_code}")
        
        if response.status_code == 200:
            token_data = response.json()
            session['sf_access_token'] = token_data['access_token']
            session['sf_instance_url'] = token_data['instance_url']
            session['sf_refresh_token'] = token_data.get('refresh_token')
            
            flash('Successfully connected to Salesforce!', 'success')
            return redirect(url_for('salesforce_uat.index'))
        else:
            error_data = response.json() if response.content else {}
            error_msg = error_data.get('error_description', f'HTTP {response.status_code}')
            flash(f'Failed to authenticate with Salesforce: {error_msg}', 'error')
            return redirect(url_for('salesforce_uat.index'))
    except Exception as e:
        print(f"Exception during token exchange: {str(e)}")
        flash(f'Authentication error: {str(e)}', 'error')
        return redirect(url_for('salesforce_uat.index'))

@salesforce_uat_bp.route('/auth/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('salesforce_uat.index'))

@salesforce_uat_bp.route('/test-config')
def test_config():
    """Test Connected App configuration"""
    config_info = {
        'client_id': Config.SF_CLIENT_ID[:10] + '...' if Config.SF_CLIENT_ID else 'Not set',
        'client_secret': 'Set' if Config.SF_CLIENT_SECRET else 'Not set',
        'redirect_uri': Config.SF_REDIRECT_URI,
        'login_url': Config.SF_LOGIN_URL
    }
    return f"<pre>{json.dumps(config_info, indent=2)}</pre>"

@salesforce_uat_bp.route('/permission-test')
def permission_test():
    """Permission testing page"""
    if 'sf_access_token' not in session:
        return redirect(url_for('salesforce_uat.index'))
    return render_template('salesforce_uat/permission_test.html')

@salesforce_uat_bp.route('/api/users')
def get_users():
    """Get list of users for testing"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        users = sf_client.get_users()
        return jsonify(users)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/permission-sets')
def get_permission_sets():
    """Get list of permission sets"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        permission_sets = sf_client.get_permission_sets()
        return jsonify(permission_sets)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/objects')
def get_objects():
    """Get list of Salesforce objects"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        objects = sf_client.get_objects()
        return jsonify(objects)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/run-permission-test', methods=['POST'])
def run_permission_test():
    """Run permission testing"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        object_name = data.get('object_name')
        test_type = data.get('test_type', 'read')
        
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        permission_tester = PermissionTester(sf_client)
        
        result = permission_tester.test_user_permission(user_id, object_name, test_type)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/analyze-effective-permissions', methods=['POST'])
def analyze_effective_permissions():
    """Analyze comprehensive effective permissions for a user on an object"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        object_name = data.get('object_name')
        
        if not user_id or not object_name:
            return jsonify({'error': 'user_id and object_name are required'}), 400
        
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        analyzer = EffectivePermissionAnalyzer(sf_client)
        
        analysis = analyzer.analyze_user_permissions(user_id, object_name)
        return jsonify(analysis)
        
    except Exception as e:
        logger.error(f"Error in analyze_effective_permissions: {str(e)}")
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/bulk-permission-test', methods=['POST'])
def bulk_permission_test():
    """Run bulk permission testing"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        user_ids = data.get('user_ids', [])
        object_names = data.get('object_names', [])
        test_types = data.get('test_types', ['read'])
        
        # Validate input data
        if not user_ids:
            return jsonify({'error': 'No users selected'}), 400
        if not object_names:
            return jsonify({'error': 'No objects selected'}), 400
        if not test_types:
            return jsonify({'error': 'No test types selected'}), 400
        
        sf_client = SalesforceClient(session['sf_access_token'], session['sf_instance_url'])
        permission_tester = PermissionTester(sf_client)
        
        # Get user details first
        users = {}
        all_users = sf_client.get_users()  # Fetch all users once
        for user_id in user_ids:
            try:
                # Find the user with the matching ID from the list
                user_detail = next((user for user in all_users if user.get('Id') == user_id), None)
                if user_detail:
                    users[user_id] = user_detail
                else:
                    print(f"User {user_id} not found in active users list")
            except Exception as e:
                print(f"Error processing user {user_id}: {str(e)}")
                continue
        
        # Generate a unique test session ID
        test_session_id = str(uuid.uuid4())
        
        # Store test session info
        active_tests[test_session_id] = {
            'total': len(user_ids) * len(object_names) * len(test_types),
            'completed': 0,
            'status': 'running',
            'message': 'Starting permission tests...',
            'results': None
        }
        
        # Define progress callback function
        def progress_callback(completed, total, message, error=False):
            active_tests[test_session_id]['completed'] = completed
            active_tests[test_session_id]['total'] = total
            active_tests[test_session_id]['message'] = message
            
            if error:
                active_tests[test_session_id]['status'] = 'error'
            elif completed >= total:
                active_tests[test_session_id]['status'] = 'completed'
            else:
                active_tests[test_session_id]['status'] = 'running'
        
        # First progress update
        progress_callback(0, len(user_ids) * len(object_names) * len(test_types), "Starting permission tests...")
        time.sleep(0.5)
        
        results = permission_tester.bulk_test_permissions(
            user_ids, 
            object_names, 
            test_types, 
            progress_callback=progress_callback
        )
        
        # Store results
        active_tests[test_session_id]['results'] = results
        
        # Ensure all test results have proper user information
        for test_result in results.get('detailed_results', []):
            user_id = test_result.get('user', {}).get('id')
            if user_id in users and 'name' in test_result.get('user', {}) and test_result['user']['name'] == 'Unknown User':
                test_result['user']['name'] = users[user_id].get('Name', 'Unknown User')
                test_result['user']['username'] = users[user_id].get('Username', 'unknown@example.com')
                test_result['user']['profile'] = users[user_id].get('Profile', {}).get('Name', 'Unknown Profile')
        
        # Include test session ID in response
        response = {
            'test_session_id': test_session_id,
            'results': results
        }
        
        return jsonify(response)
    except Exception as e:
        print(f"Error in bulk permission test: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@salesforce_uat_bp.route('/api/test-progress/<test_session_id>')
def test_progress(test_session_id):
    """Get progress of a running test"""
    if test_session_id not in active_tests:
        return jsonify({'error': 'Test session not found'}), 404
    
    test_info = active_tests[test_session_id]
    return jsonify({
        'completed': test_info['completed'],
        'total': test_info['total'],
        'status': test_info['status'],
        'message': test_info['message']
    })

@salesforce_uat_bp.route('/nl-query')
def nl_query():
    """Natural Language Query page"""
    if 'sf_access_token' not in session:
        flash('Please log in first', 'error')
        return redirect(url_for('salesforce_uat.index'))
    
    # Initialize Salesforce client
    sf_client = SalesforceClient(
        instance_url=session.get('sf_instance_url', ''),
        access_token=session.get('sf_access_token', '')
    )
    
    # Initialize NL to SOQL service
    nl_service = NLToSOQLService(sf_client)
    
    # Get example queries
    example_queries = nl_service.get_example_queries()
    
    return render_template('salesforce_uat/nl_query.html', example_queries=example_queries)

@salesforce_uat_bp.route('/api/nl-query', methods=['POST'])
def process_nl_query():
    """Process a natural language query"""
    if 'sf_access_token' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    # Get query from request
    data = request.get_json()
    if not data or 'query' not in data:
        return jsonify({'success': False, 'error': 'No query provided'}), 400
    
    natural_language_query = data['query']
    
    # Initialize Salesforce client
    sf_client = SalesforceClient(
        instance_url=session['sf_instance_url'],
        access_token=session['sf_access_token']
    )
    
    # Initialize NL to SOQL service
    nl_service = NLToSOQLService(sf_client)
    
    # Load schema if needed
    if not nl_service.schema_loaded:
        nl_service.load_schema()
    
    # Process the query
    result = nl_service.process_query(natural_language_query)
    
    # Get HTML formatted results
    html_result = nl_service.get_html_results(result)
    
    # Get updated example queries after processing
    example_queries = nl_service.get_example_queries()
    
    return jsonify({
        'success': result.get('success', False),
        'html': html_result,
        'error': result.get('error'),
        'soql': result.get('soql'),
        'total_size': result.get('total_size', 0),
        'example_queries': example_queries
    })

@salesforce_uat_bp.route('/api/clear-cache', methods=['POST'])
def clear_cache():
    """Clear the schema cache and force a refresh"""
    if 'sf_access_token' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    try:
        # Initialize Salesforce client
        sf_client = SalesforceClient(
            instance_url=session['sf_instance_url'],
            access_token=session['sf_access_token']
        )
        
        # Initialize NL to SOQL service
        nl_service = NLToSOQLService(sf_client)
        
        # Clear cache
        nl_service.clear_cache()
        
        return jsonify({'success': True, 'message': 'Cache cleared successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
