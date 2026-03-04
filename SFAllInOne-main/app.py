import os
from flask import Flask, render_template, redirect, url_for, session
from config import Config
import subprocess
import os

# Import database instance
from modules.web_scanner.models import db

def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    # Register blueprints
    from modules.web_scanner import web_scanner_bp
    from modules.salesforce_uat.routes import salesforce_uat_bp
    from modules.salesforce_relationship import bp as relationship_bp
    from modules.salesforce_health_check import bp as health_check_bp
    from modules.smart_queries import bp as smart_queries_bp
    from modules.dynamics_nlp_sql import bp as dynamics_nlp_sql_bp
    from modules.shared.salesforce_global_auth import global_auth_bp
    from modules.docs import bp as docs_bp
    
    # Register blueprints with URL prefixes
    app.register_blueprint(web_scanner_bp, url_prefix='/scanner')
    app.register_blueprint(salesforce_uat_bp, url_prefix='/salesforce')
    app.register_blueprint(relationship_bp)
    app.register_blueprint(health_check_bp)
    app.register_blueprint(smart_queries_bp, url_prefix='/smart-queries')
    app.register_blueprint(dynamics_nlp_sql_bp, url_prefix='/dynamics-nlp')
    app.register_blueprint(global_auth_bp)  # Global auth at root level
    app.register_blueprint(docs_bp)  # Documentation module
    
    # Ensure all routes are registered
    from modules.web_scanner import routes, routes_auth  # This ensures routes are registered
    
    # Create directories BEFORE app context (before database initialization)
    instance_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
    os.makedirs(instance_dir, exist_ok=True)
    os.makedirs(os.path.join(app.static_folder, 'screenshots'), exist_ok=True)
    
    # Debug: Print database URI
    print(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
    print(f"Instance directory: {instance_dir}")
    print(f"Instance directory exists: {os.path.exists(instance_dir)}")
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Main routes
    @app.route('/')
    def index():
        """Main dashboard"""
        return render_template('dashboard.html')
    
    @app.route('/health')
    def health():
        """Health check endpoint"""
        return {'status': 'healthy', 'version': Config.APP_VERSION}, 200
    
    @app.route('/test-api')
    def test_api():
        '''Test Salesforce API connectivity through web interface'''
        
        # Check for correct session keys (sf_access_token, not access_token)
        if 'sf_access_token' not in session or not session.get('sf_access_token'):
            return f'''
            <html>
            <head>
                <title>Authentication Required</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    .error {{ color: red; }}
                    a {{ color: #0066cc; }}
                    .debug {{ background: #f0f0f0; padding: 10px; margin: 10px 0; font-family: monospace; }}
                </style>
            </head>
            <body>
                <h2 class="error">❌ Not authenticated with Salesforce</h2>
                <p>Please <a href="/salesforce">authenticate with Salesforce</a> first.</p>
                <div class="debug">
                    <strong>Debug Info:</strong><br>
                    Session keys: {list(session.keys())}<br>
                    Has sf_access_token: {'sf_access_token' in session}<br>
                    Token value exists: {bool(session.get('sf_access_token'))}
                </div>
                <p><a href="/salesforce">🔐 Go to Salesforce Authentication</a> | <a href="/">🏠 Dashboard</a></p>
            </body>
            </html>
            '''
        
        try:
            # Set environment variables from session (using correct session keys)
            os.environ['SF_ACCESS_TOKEN'] = session['sf_access_token']
            os.environ['SF_INSTANCE_URL'] = session['sf_instance_url']
            
            # Run the test script
            result = subprocess.run(
                ['python', 'test_api_connectivity.py'], 
                capture_output=True, 
                text=True,
                cwd=os.path.dirname(__file__)
            )
            
            # Format the output
            output = result.stdout
            if result.stderr:
                output += f"\n\nERRORS:\n{result.stderr}"
            
            return f'''
            <html>
            <head>
                <title>Salesforce API Connectivity Test</title>
                <style>
                    body {{ font-family: monospace; margin: 20px; }}
                    pre {{ background: #f5f5f5; padding: 15px; border-radius: 5px; overflow-x: auto; }}
                    .success {{ color: green; }}
                    .error {{ color: red; }}
                    .warning {{ color: orange; }}
                    h1 {{ color: #333; }}
                    a {{ color: #0066cc; text-decoration: none; }}
                    a:hover {{ text-decoration: underline; }}
                </style>
            </head>
            <body>
                <h1>🔍 Salesforce API Connectivity Test Results</h1>
                <p><a href="/salesforce">← Back to Salesforce UAT</a> | <a href="/">← Dashboard</a></p>
                <hr>
                <pre>{output}</pre>
            </body>
            </html>
            '''
            
        except Exception as e:
            return f'''
            <html>
            <head>
                <title>API Test Error</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    .error {{ color: red; }}
                    a {{ color: #0066cc; }}
                </style>
            </head>
            <body>
                <h2 class="error">❌ Test Failed</h2>
                <p>Error running API connectivity test: {str(e)}</p>
                <p><a href="/salesforce">← Back to Salesforce UAT</a> | <a href="/">← Dashboard</a></p>
            </body>
            </html>
            '''
    
    @app.route('/debug-campaign')
    def debug_campaign():
        '''Debug Campaign ObjectPermissions to find where the 32 records are'''
        
        # Check for correct session keys
        if 'sf_access_token' not in session or not session.get('sf_access_token'):
            return f'''
            <html>
            <head>
                <title>Authentication Required</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    .error {{ color: red; }}
                    a {{ color: #0066cc; }}
                </style>
            </head>
            <body>
                <h2 class="error">❌ Not authenticated with Salesforce</h2>
                <p>Please <a href="/salesforce">authenticate with Salesforce</a> first.</p>
                <p><a href="/salesforce">🔐 Go to Salesforce Authentication</a> | <a href="/">🏠 Dashboard</a></p>
            </body>
            </html>
            '''
        
        try:
            # Set environment variables from session
            os.environ['SF_ACCESS_TOKEN'] = session['sf_access_token']
            os.environ['SF_INSTANCE_URL'] = session['sf_instance_url']
            
            # Run the debug script
            result = subprocess.run(
                ['python', 'debug_campaign_permissions.py'], 
                capture_output=True, 
                text=True,
                cwd=os.path.dirname(__file__)
            )
            
            # Format the output
            output = result.stdout
            if result.stderr:
                output += f"\n\nERRORS:\n{result.stderr}"
            
            return f'''
            <html>
            <head>
                <title>Campaign Permissions Debug</title>
                <style>
                    body {{ font-family: monospace; margin: 20px; }}
                    pre {{ background: #f5f5f5; padding: 15px; border-radius: 5px; overflow-x: auto; }}
                    .success {{ color: green; }}
                    .error {{ color: red; }}
                    .warning {{ color: orange; }}
                    h1 {{ color: #333; }}
                    a {{ color: #0066cc; text-decoration: none; }}
                    a:hover {{ text-decoration: underline; }}
                </style>
            </head>
            <body>
                <h1>🔍 Campaign ObjectPermissions Debug Results</h1>
                <p><a href="/salesforce">← Back to Salesforce UAT</a> | <a href="/">← Dashboard</a> | <a href="/test-api">🔧 API Test</a></p>
                <hr>
                <pre>{output}</pre>
            </body>
            </html>
            '''
            
        except Exception as e:
            return f'''
            <html>
            <head>
                <title>Debug Error</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    .error {{ color: red; }}
                    a {{ color: #0066cc; }}
                </style>
            </head>
            <body>
                <h2 class="error">❌ Debug Failed</h2>
                <p>Error running Campaign permissions debug: {str(e)}</p>
                <p><a href="/salesforce">← Back to Salesforce UAT</a> | <a href="/">← Dashboard</a></p>
            </body>
            </html>
            '''
    
    return app

if __name__ == '__main__':
    app = create_app()
    print(f"\n{'='*60}")
    print(f"🚀 {Config.APP_NAME} v{Config.APP_VERSION}")
    print(f"{'='*60}")
    print(f"📍 Running on: http://localhost:{Config.PORT}")
    print(f"🔍 Web Scanner: http://localhost:{Config.PORT}/scanner")
    print(f"🔐 Salesforce UAT: http://localhost:{Config.PORT}/salesforce")
    print(f"{'='*60}\n")
    
    app.run(
        host='0.0.0.0',
        port=Config.PORT,
        debug=Config.DEBUG
    )
