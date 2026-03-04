import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Unified configuration for the Salesforce All In One Platform"""
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev_secret_key_change_in_production')
    
    # Web Scanner Configuration
    # Use absolute path for database to avoid path issues
    basedir = os.path.abspath(os.path.dirname(__file__))
    # Always use absolute path, ignore environment variable
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{os.path.join(basedir, "instance", "web_element_scanner.db")}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTH_CONFIG_FILE = 'instance/auth_config.json'
    SCREENSHOTS_FOLDER = 'static/screenshots'
    
    # Salesforce Configuration
    SF_CLIENT_ID = os.getenv('SF_CLIENT_ID')
    SF_CLIENT_SECRET = os.getenv('SF_CLIENT_SECRET')
    SF_REDIRECT_URI = os.getenv('SF_REDIRECT_URI', 'http://localhost:5003/salesforce/auth/callback')
    SF_LOGIN_URL = os.getenv('SF_LOGIN_URL', 'https://login.salesforce.com')
    
    # Application Configuration
    APP_NAME = 'Salesforce All In One Platform'
    APP_VERSION = '3.0.0'
    PORT = int(os.getenv('PORT', 5003))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
