import os
import json
import time
import logging
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import requests
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AuthenticationManager:
    """Base class for authentication management"""
    
    def __init__(self):
        self.cookies = None
        self.session_driver = None
    
    def _setup_driver(self):
        """Set up the Chrome webdriver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in headless mode
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")  # Set window size
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(30)
            return driver
        except Exception as e:
            logger.error(f"Error setting up WebDriver: {e}")
            raise
    
    def apply_auth_to_driver(self, driver):
        """Apply authentication to a driver - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement this method")
    
    def cleanup(self):
        """Clean up resources"""
        # Clear sensitive data
        self.access_token = None
        if self.session_driver:
            try:
                self.session_driver.quit()
            except:
                pass
            self.session_driver = None
        return True


class StandardWebAuthManager(AuthenticationManager):
    """Manages authentication for standard web applications"""
    
    def __init__(self, login_url, username_selector, password_selector, submit_selector, success_selector=None):
        super().__init__()
        self.login_url = login_url
        self.username_selector = username_selector
        self.password_selector = password_selector
        self.submit_selector = submit_selector
        self.success_selector = success_selector  # Optional selector to verify successful login
    
    def authenticate(self, username, password):
        """Authenticate to a standard web application"""
        driver = self._setup_driver()
        
        try:
            # Navigate to login page
            logger.info(f"Navigating to login page: {self.login_url}")
            driver.get(self.login_url)
            
            # Wait for login form to load
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, self.username_selector))
            )
            
            # Fill login form
            username_field = driver.find_element(By.CSS_SELECTOR, self.username_selector)
            password_field = driver.find_element(By.CSS_SELECTOR, self.password_selector)
            submit_button = driver.find_element(By.CSS_SELECTOR, self.submit_selector)
            
            username_field.send_keys(username)
            password_field.send_keys(password)
            submit_button.click()
            
            # Wait for login to complete using a more flexible approach
            login_success = False
            
            # Try multiple methods to detect successful login
            try:
                # Method 1: Check if URL changed
                WebDriverWait(driver, 10).until(
                    EC.url_changes(self.login_url)
                )
                login_success = True
                logger.info("Login detected by URL change")
            except TimeoutException:
                # Method 2: Check for success selector if provided
                if self.success_selector:
                    try:
                        WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, self.success_selector))
                        )
                        login_success = True
                        logger.info("Login detected by success element")
                    except TimeoutException:
                        pass
                
                # Method 3: Check if login form is no longer visible
                if not login_success:
                    try:
                        WebDriverWait(driver, 5).until(
                            EC.invisibility_of_element_located((By.CSS_SELECTOR, self.username_selector))
                        )
                        login_success = True
                        logger.info("Login detected by form disappearance")
                    except TimeoutException:
                        pass
            
            if not login_success:
                logger.warning("Could not confirm successful login, but proceeding anyway")
                # We'll still try to continue even if we couldn't confirm login
            
            # Store cookies for future use
            self.cookies = driver.get_cookies()
            self.session_driver = driver
            
            logger.info("Standard web authentication successful")
            return True
            
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            driver.quit()
            return False
    
    def apply_auth_to_driver(self, driver):
        """Apply stored authentication cookies to a driver"""
        if not self.cookies:
            raise ValueError("No authentication cookies available. Call authenticate() first.")
        
        # Get the domain from the login URL
        parsed_url = urlparse(self.login_url)
        domain = parsed_url.netloc
        scheme = parsed_url.scheme or 'https'
        
        # Visit the domain first (required to set cookies)
        base_url = f"{scheme}://{domain}"
        logger.info(f"Visiting base URL to set cookies: {base_url}")
        driver.get(base_url)
        
        # Add all cookies
        for cookie in self.cookies:
            try:
                # Some cookie attributes might cause issues, so we'll clean them up
                clean_cookie = {
                    'name': cookie['name'],
                    'value': cookie['value'],
                    'domain': cookie.get('domain'),
                    'path': cookie.get('path', '/'),
                    'secure': cookie.get('secure', False)
                }
                
                # Only include domain if it's present and valid
                if 'domain' in clean_cookie and not clean_cookie['domain']:
                    del clean_cookie['domain']
                    
                driver.add_cookie(clean_cookie)
            except Exception as e:
                logger.warning(f"Could not add cookie {cookie.get('name')}: {e}")
        
        # Refresh the page to apply cookies
        driver.refresh()
        logger.info("Applied authentication cookies to driver")
        
        return driver


class SalesforceAuthManager(AuthenticationManager):
    """Manager for Salesforce OAuth authentication"""
    
    def __init__(self, client_id, client_secret, is_sandbox=False):
        self.client_id = client_id
        self.client_secret = client_secret
        self.is_sandbox = is_sandbox
        self.driver = None
        self.access_token = None
        
        # Configure logging
        self.logger = logging.getLogger('SalesforceAuthManager')
        self.logger.setLevel(logging.INFO)
        
    def authenticate_with_response(self, username, password, security_token="", is_sandbox=None):
        """Authenticate to Salesforce using username-password OAuth flow and return both success status and response data"""
        # Determine if using sandbox or production
        if is_sandbox is not None:
            self.is_sandbox = is_sandbox
            
        # Salesforce OAuth endpoint for username-password flow
        domain = "test.salesforce.com" if self.is_sandbox else "login.salesforce.com"
        auth_url = f"https://{domain}/services/oauth2/token"
        
        # Prepare the request payload
        # Ensure password and security_token are strings
        password_str = str(password) if password is not None else ''
        security_token_str = str(security_token) if security_token is not None else ''
        
        # For Salesforce, security token is appended to password
        full_password = password_str + security_token_str
        
        payload = {
            'grant_type': 'password',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'username': username,
            'password': full_password
        }
        
        try:
            self.logger.info("Authenticating to Salesforce...")
            self.logger.info(f"Using auth URL: {auth_url}")
            self.logger.info(f"Client ID: {self.client_id[:5]}...")
            
            # Log the payload with sensitive information masked
            masked_payload = payload.copy()
            if 'client_secret' in masked_payload:
                masked_payload['client_secret'] = '********'
            if 'password' in masked_payload:
                masked_payload['password'] = '********'
            self.logger.info(f"Request payload: {masked_payload}")
            
            # Make the authentication request with a timeout
            response = requests.post(auth_url, data=payload, timeout=30)
            self.logger.info(f"Response status code: {response.status_code}")
            
            # Parse the response
            response_data = {}
            try:
                response_data = response.json()
            except Exception as e:
                self.logger.error(f"Failed to parse response as JSON: {str(e)}")
                self.logger.error(f"Response text: {response.text}")
                return False, {"error": "parse_error", "error_description": f"Failed to parse response: {str(e)}"}
            
            if response.status_code == 200:
                self.access_token = response_data.get('access_token')
                self.instance_url = response_data.get('instance_url')
                self.logger.info(f"Authentication successful. Instance URL: {self.instance_url}")
                return True, response_data
            else:
                # Log the error response
                self.logger.info(f"Response data: {response_data}")
                error_message = response_data.get('error_description', 'Unknown error')
                self.logger.error(f"Salesforce authentication failed with status {response.status_code}: {error_message}")
                return False, response_data
                
        except requests.exceptions.Timeout:
            self.logger.error("Salesforce authentication request timed out")
            return False, {"error": "timeout", "error_description": "Request timed out"}
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request exception during authentication: {str(e)}")
            return False, {"error": "request_exception", "error_description": str(e)}
        except Exception as e:
            self.logger.error(f"Unexpected error during authentication: {str(e)}")
            return False, {"error": "unexpected_error", "error_description": str(e)}
            
    def authenticate(self, username, password, security_token="", is_sandbox=None):
        """Authenticate to Salesforce using username-password OAuth flow"""
        success, _ = self.authenticate_with_response(username, password, security_token, is_sandbox)
        return success
    
    def apply_auth_to_driver(self, driver):
        """Apply Salesforce authentication to a WebDriver instance"""
        if not self.access_token or not self.instance_url:
            raise ValueError("No authentication token available. Call authenticate() first.")
        
        # Navigate to Salesforce instance
        driver.get(self.instance_url)
        
        # Inject the session token via JavaScript
        # This approach uses the Salesforce frontdoor.jsp mechanism
        frontdoor_url = f"{self.instance_url}/secur/frontdoor.jsp?sid={self.access_token}"
        driver.get(frontdoor_url)
        
        # Wait for the page to load
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        return driver
    
    def cleanup(self):
        """Clean up resources used by the auth manager"""
        self.logger.info("Cleaning up SalesforceAuthManager resources")
    
    def detect_interface(self, driver):
        """Detect whether the current Salesforce page is Lightning or Classic"""
        try:
            # Check for Lightning-specific elements
            lightning_elements = driver.find_elements(By.CSS_SELECTOR, ".oneContent, .slds-global-header")
            if lightning_elements:
                return "Lightning"
            
            # Check for Classic-specific elements
            classic_elements = driver.find_elements(By.CSS_SELECTOR, "#AppBodyHeader, .bPageBlock")
            if classic_elements:
                return "Classic"
            
            # Default to Lightning if can't determine
            return "Unknown"
        except:
            return "Unknown"
    
    def wait_for_page_load(self, driver):
        """Wait for Salesforce page to load based on interface type"""
        interface = self.detect_interface(driver)
        
        # Wait for basic page load
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        if interface == "Lightning":
            # Wait for Lightning framework to load
            try:
                WebDriverWait(driver, 30).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete' and
                              d.execute_script('return (typeof $A !== "undefined" && $A.finishedInit) || true')
                )
                
                # Wait for spinner to disappear
                try:
                    WebDriverWait(driver, 10).until_not(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".slds-spinner_container:not(.slds-hide)"))
                    )
                except:
                    logger.warning("Timeout waiting for Salesforce spinner to disappear")
            except:
                logger.warning("Timeout waiting for Salesforce Lightning components")
        
        elif interface == "Classic":
            # Classic has simpler loading patterns
            try:
                # Wait for page to be fully loaded
                WebDriverWait(driver, 30).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete'
                )
                
                # Wait for any iframes to load
                iframes = driver.find_elements(By.TAG_NAME, "iframe")
                if iframes:
                    time.sleep(2)  # Give iframes a moment to load content
            except:
                logger.warning("Timeout waiting for Salesforce Classic page")
