import os
import json
import time
import logging
from datetime import datetime
from .scanner import WebpageScanner
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AuthenticatedScanner(WebpageScanner):
    """Extended scanner that supports authentication"""
    
    def __init__(self, url, scan_id, static_folder, auth_manager=None):
        super().__init__(url, scan_id, static_folder)
        self.auth_manager = auth_manager
        
        # Make sure progress file is created
        self._update_progress(0, 'initializing authentication')
    
    def scan(self):
        """Scan the webpage with authentication if needed"""
        try:
            # Setup driver (0-10% progress)
            self._update_progress(1, 'initializing scanner')
            time.sleep(0.2)  # Small delay to ensure progress is visible
            self._update_progress(3, 'setting up browser')
            time.sleep(0.2)
            self.driver = self._setup_driver()
            self._update_progress(10, 'browser ready')
            time.sleep(0.2)
            
            # Apply authentication if auth_manager is provided
            if self.auth_manager:
                self._update_progress(15, 'applying authentication')
                self.auth_manager.apply_auth_to_driver(self.driver)
                self._update_progress(20, 'authentication applied')
                time.sleep(0.2)
            
            # Navigate to URL (20-40% progress)
            # If we're already on the page (due to auth), don't navigate again
            current_url = self.driver.current_url
            if not current_url.startswith(self.url):
                self._update_progress(25, 'loading webpage')
                time.sleep(0.2)
                self.driver.get(self.url)
                self._update_progress(30, 'webpage loading')
                time.sleep(0.2)
            
            # Wait for page to load
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            self._update_progress(35, 'page loaded')
            time.sleep(0.2)
            
            # Let JavaScript load
            self._update_progress(40, 'waiting for javascript')
            time.sleep(1)
            self._update_progress(45, 'javascript loaded')
            time.sleep(0.2)
            
            # Take screenshot (45-50% progress)
            self._update_progress(45, 'taking screenshot')
            self._take_screenshot()
            self._update_progress(50, 'screenshot taken')
            time.sleep(0.2)
            
            # Extract elements (50-95% progress)
            self._update_progress(50, 'extracting elements')
            self._extract_elements()
            
            # Finalize (95-100% progress)
            self._update_progress(95, 'finalizing')
            time.sleep(0.2)
            self._update_progress(100, 'scan complete')
            
            return True
        except Exception as e:
            logger.error(f"Error during authenticated scan: {e}")
            self._update_progress(100, f'scan failed: {str(e)}')
            return False
        finally:
            if self.driver:
                self.driver.quit()


class SalesforceScanner(AuthenticatedScanner):
    """Scanner specifically for Salesforce pages"""
    
    def __init__(self, url, scan_id, static_folder, sf_auth_manager):
        super().__init__(url, scan_id, static_folder, sf_auth_manager)
        self.sf_auth_manager = sf_auth_manager
        
        # Initialize with Salesforce-specific progress message
        self._update_progress(0, 'initializing Salesforce authentication')
    
    def scan(self):
        """Scan Salesforce pages with proper authentication"""
        try:
            # Setup driver (0-10% progress)
            self._update_progress(1, 'initializing scanner')
            time.sleep(0.2)
            self._update_progress(3, 'setting up browser')
            time.sleep(0.2)
            self.driver = self._setup_driver()
            self._update_progress(10, 'browser ready')
            time.sleep(0.2)
            
            # Apply Salesforce authentication (10-25% progress)
            self._update_progress(15, 'applying Salesforce authentication')
            self.sf_auth_manager.apply_auth_to_driver(self.driver)
            self._update_progress(25, 'authentication applied')
            time.sleep(0.2)
            
            # Navigate to specific Salesforce page if needed (25-40% progress)
            current_url = self.driver.current_url
            if not current_url.startswith(self.url):
                self._update_progress(30, 'navigating to target page')
                self.driver.get(self.url)
                self._update_progress(35, 'page loading')
                time.sleep(0.2)
            
            # Wait for Salesforce page to load (they can be slow)
            self._update_progress(40, 'waiting for Salesforce page to load')
            self.sf_auth_manager.wait_for_page_load(self.driver)
            self._update_progress(45, 'page loaded')
            time.sleep(0.2)
            
            # Take screenshot (45-50% progress)
            self._update_progress(45, 'taking screenshot')
            self._take_screenshot()
            self._update_progress(50, 'screenshot taken')
            time.sleep(0.2)
            
            # Extract elements (50-95% progress)
            self._update_progress(50, 'extracting elements')
            self._extract_elements()
            
            # Finalize (95-100% progress)
            self._update_progress(95, 'finalizing')
            time.sleep(0.2)
            self._update_progress(100, 'scan complete')
            
            return True
        except Exception as e:
            logger.error(f"Error during Salesforce scan: {e}")
            self._update_progress(100, f'scan failed: {str(e)}')
            return False
        finally:
            if self.driver:
                self.driver.quit()
