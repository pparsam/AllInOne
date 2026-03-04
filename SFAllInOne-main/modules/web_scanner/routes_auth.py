"""
Authentication routes for Web Scanner module
This file contains all authentication-related routes
"""
import os
import dotenv
from datetime import datetime
from flask import request, redirect, url_for, flash, current_app
from modules.web_scanner.models import db, Webpage, Scan, Element
from modules.web_scanner.auth_scanner import AuthenticatedScanner, SalesforceScanner
from modules.web_scanner.auth_manager import StandardWebAuthManager, SalesforceAuthManager
from modules.web_scanner.routes import web_scanner_bp, load_auth_config, save_auth_config
import json

@web_scanner_bp.route('/api/save-standard-auth', methods=['POST'])
def save_standard_auth():
    """Save standard web authentication configuration"""
    if request.method == 'POST':
        config = load_auth_config()
        
        login_url = request.form.get('login_url')
        username_selector = request.form.get('username_selector')
        password_selector = request.form.get('password_selector')
        submit_selector = request.form.get('submit_selector')
        success_selector = request.form.get('success_selector', '')
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Create auth manager and test authentication before saving
        auth_manager = StandardWebAuthManager(
            login_url=login_url,
            username_selector=username_selector,
            password_selector=password_selector,
            submit_selector=submit_selector,
            success_selector=success_selector
        )
        
        # Test authentication
        auth_success = False
        try:
            auth_success = auth_manager.authenticate(username, password)
        except Exception as e:
            flash(f'Authentication test failed: {str(e)}', 'danger')
        finally:
            auth_manager.cleanup()
        
        if auth_success:
            config['standard'] = {
                'login_url': login_url,
                'username_selector': username_selector,
                'password_selector': password_selector,
                'submit_selector': submit_selector,
                'success_selector': success_selector,
                'username': username,
                'password': password,
                'verified': True
            }
            
            if save_auth_config(config):
                flash('Authentication successful and configuration saved', 'success')
            else:
                flash('Authentication successful but error saving configuration', 'warning')
        else:
            config['standard'] = {
                'login_url': login_url,
                'username_selector': username_selector,
                'password_selector': password_selector,
                'submit_selector': submit_selector,
                'success_selector': success_selector,
                'username': username,
                'password': password,
                'verified': False
            }
            
            if save_auth_config(config):
                flash('Configuration saved but authentication test failed. Please check your credentials and selectors.', 'warning')
            else:
                flash('Error saving authentication configuration', 'danger')
            
        return redirect(url_for('web_scanner.auth_config'))

@web_scanner_bp.route('/api/save-salesforce-auth', methods=['POST'])
def save_salesforce_auth():
    """Save Salesforce authentication configuration"""
    if request.method == 'POST':
        config = load_auth_config()
        
        client_id = request.form.get('client_id')
        client_secret = request.form.get('client_secret')
        username = request.form.get('sf_username')
        password = request.form.get('sf_password')
        security_token = request.form.get('security_token', '')
        is_sandbox = 'is_sandbox' in request.form
        
        # Create auth manager and test authentication before saving
        auth_manager = SalesforceAuthManager(
            client_id=client_id,
            client_secret=client_secret,
            is_sandbox=is_sandbox
        )
        
        # Test authentication
        auth_success = False
        try:
            current_app.logger.info(f"Attempting Salesforce authentication for user: {username}")
            auth_success = auth_manager.authenticate(username, password, security_token)
            current_app.logger.info(f"Salesforce authentication result: {auth_success}")
        except Exception as e:
            current_app.logger.error(f"Salesforce authentication exception: {str(e)}")
            flash(f'Salesforce authentication test failed: {str(e)}', 'danger')
        finally:
            if hasattr(auth_manager, 'cleanup'):
                auth_manager.cleanup()
        
        if auth_success:
            config['salesforce'] = {
                'client_id': client_id,
                'client_secret': client_secret,
                'username': username,
                'password': password,
                'security_token': security_token,
                'is_sandbox': is_sandbox,
                'verified': True
            }
            
            if save_auth_config(config):
                flash('Salesforce authentication successful and configuration saved', 'success')
            else:
                flash('Salesforce authentication successful but error saving configuration', 'warning')
        else:
            config['salesforce'] = {
                'client_id': client_id,
                'client_secret': client_secret,
                'username': username,
                'password': password,
                'security_token': security_token,
                'is_sandbox': is_sandbox,
                'verified': False
            }
            
            if save_auth_config(config):
                flash('Configuration saved but Salesforce authentication test failed. Please check your credentials.', 'warning')
            else:
                flash('Error saving authentication configuration', 'danger')
            
        return redirect(url_for('web_scanner.auth_config'))

@web_scanner_bp.route('/one-click-salesforce-auth', methods=['POST'])
def one_click_salesforce_auth():
    """One-click Salesforce authentication using environment variables"""
    dotenv.load_dotenv(override=True)
    
    config = load_auth_config()
    
    # Get credentials from environment variables
    client_id = os.environ.get('SALESFORCE_CLIENT_ID', '').strip('"')
    client_secret = os.environ.get('SALESFORCE_CLIENT_SECRET', '').strip('"')
    username = os.environ.get('SALESFORCE_USERNAME', '').strip('"')
    password = os.environ.get('SALESFORCE_PASSWORD', '').strip('"')
    security_token = os.environ.get('SALESFORCE_SECURITY_TOKEN', '').strip('"')
    is_sandbox_str = os.environ.get('SALESFORCE_IS_SANDBOX', 'false').strip('"')
    is_sandbox = is_sandbox_str.lower() == 'true'
    
    # Check if all required variables are set
    if not all([client_id, client_secret, username, password]):
        flash('Salesforce environment variables not fully configured. Please check your .env file.', 'danger')
        return redirect(url_for('web_scanner.auth_config'))
    
    # Create auth manager and test authentication
    auth_manager = SalesforceAuthManager(
        client_id=client_id,
        client_secret=client_secret,
        is_sandbox=is_sandbox
    )
    
    # Test authentication
    auth_success = False
    try:
        auth_success = auth_manager.authenticate(username, password, security_token)
    except Exception as e:
        current_app.logger.error(f"One-click Salesforce authentication exception: {str(e)}")
        flash(f'Salesforce authentication failed: {str(e)}', 'danger')
    finally:
        if hasattr(auth_manager, 'cleanup'):
            auth_manager.cleanup()
    
    if auth_success:
        config['salesforce'] = {
            'client_id': client_id,
            'client_secret': client_secret,
            'username': username,
            'password': password,
            'security_token': security_token,
            'is_sandbox': is_sandbox,
            'verified': True,
            'env_managed': True
        }
        
        if save_auth_config(config):
            flash('Salesforce authentication successful!', 'success')
        else:
            flash('Salesforce authentication successful but error saving configuration', 'warning')
    else:
        flash('Salesforce authentication failed. Please check your environment variables.', 'danger')
    
    return redirect(url_for('web_scanner.auth_config'))

@web_scanner_bp.route('/scan-authenticated-page', methods=['POST'])
def scan_authenticated_page():
    """Scan a page with authentication"""
    if request.method == 'POST':
        auth_type = request.form.get('auth_type')
        page_url = request.form.get('page_url')
        page_name = request.form.get('page_name')
        
        # Check if webpage already exists
        webpage = Webpage.query.filter_by(url=page_url).first()
        if not webpage:
            webpage = Webpage(url=page_url, name=page_name)
            db.session.add(webpage)
            db.session.commit()
        
        # Create new scan
        scan = Scan(webpage_id=webpage.id, scan_name=f"Authenticated scan - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        db.session.add(scan)
        db.session.commit()
        
        try:
            config = load_auth_config()
            
            if auth_type == 'standard':
                if 'standard' not in config:
                    flash('Standard authentication not configured', 'danger')
                    return redirect(url_for('web_scanner.auth_config'))
                
                auth_config = config['standard']
                scanner = AuthenticatedScanner(
                    target_url=page_url,
                    scan_id=scan.id,
                    static_folder=current_app.static_folder,
                    auth_manager=StandardWebAuthManager(
                        login_url=auth_config['login_url'],
                        username_selector=auth_config['username_selector'],
                        password_selector=auth_config['password_selector'],
                        submit_selector=auth_config['submit_selector'],
                        success_selector=auth_config.get('success_selector', '')
                    ),
                    username=auth_config['username'],
                    password=auth_config['password']
                )
                
            elif auth_type == 'salesforce':
                if 'salesforce' not in config:
                    flash('Salesforce authentication not configured', 'danger')
                    return redirect(url_for('web_scanner.auth_config'))
                
                auth_config = config['salesforce']
                scanner = SalesforceScanner(
                    target_url=page_url,
                    scan_id=scan.id,
                    static_folder=current_app.static_folder,
                    auth_manager=SalesforceAuthManager(
                        client_id=auth_config['client_id'],
                        client_secret=auth_config['client_secret'],
                        is_sandbox=auth_config.get('is_sandbox', False)
                    ),
                    username=auth_config['username'],
                    password=auth_config['password'],
                    security_token=auth_config.get('security_token', '')
                )
            else:
                flash('Invalid authentication type', 'danger')
                return redirect(url_for('web_scanner.auth_config'))
            
            # Perform the scan
            success, message = scanner.scan()
            
            if not success:
                db.session.delete(scan)
                db.session.commit()
                flash(f'Authenticated scan failed: {message}', 'danger')
                return redirect(url_for('web_scanner.auth_config'))
            
            # Update scan with screenshot path
            scan.screenshot_path = scanner.screenshot_path
            
            # Store found elements
            for element_data in scanner.elements:
                element = Element(
                    scan_id=scan.id,
                    element_type=element_data['element_type'],
                    element_id=element_data.get('element_id'),
                    element_class=element_data.get('element_class'),
                    element_name=element_data.get('element_name'),
                    element_text=element_data.get('element_text'),
                    xpath=element_data['xpath'],
                    css_selector=element_data['css_selector'],
                    attributes=json.dumps(element_data.get('attributes', {})),
                    styles=json.dumps(element_data.get('styles', {})),
                    coordinates=json.dumps(element_data.get('coordinates', {})),
                    visibility=element_data.get('visibility', True)
                )
                db.session.add(element)
            
            db.session.commit()
            flash(f'Authenticated scan completed successfully with {len(scanner.elements)} elements found', 'success')
            
        except Exception as e:
            db.session.delete(scan)
            db.session.commit()
            flash(f'Authenticated scan error: {str(e)}', 'danger')
            return redirect(url_for('web_scanner.auth_config'))
        
        return redirect(url_for('web_scanner.webpage_detail', webpage_id=webpage.id))
