import os
import json
import time
import traceback
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebpageScanner:
    """Class to scan web pages and extract elements for test automation purposes"""
    
    def __init__(self, url, scan_id, static_folder):
        self.url = url
        self.scan_id = scan_id
        self.static_folder = static_folder
        self.elements = []
        self.screenshot_path = None
        self.driver = None
        self.progress = 0
        self.status = 'initializing'
        self.elements_found = 0
        self.progress_file = os.path.join(self.static_folder, 'progress', f'scan_{scan_id}.json')
        
        # Create progress directory if it doesn't exist
        progress_dir = os.path.join(self.static_folder, 'progress')
        os.makedirs(progress_dir, exist_ok=True)
        
        # Ensure screenshots directory exists
        self.screenshot_dir = os.path.join(self.static_folder, 'screenshots')
        os.makedirs(self.screenshot_dir, exist_ok=True)
        
        # Create a progress file to track scan progress
        self._update_progress(0, 'initializing')
        
    def _update_progress(self, progress, status, elements_found=None):
        """Update the progress file with current scan status"""
        if elements_found is None:
            elements_found = self.elements_found
        else:
            self.elements_found = elements_found
            
        self.progress = progress
        self.status = status
        
        # Save progress to file
        try:
            with open(self.progress_file, 'w') as f:
                json.dump({
                    'progress': progress,
                    'status': status,
                    'elements_found': elements_found
                }, f)
        except Exception as e:
            logger.error(f"Error updating progress file: {e}")
    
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
    
    def _take_screenshot(self):
        """Take a screenshot of the page"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"scan_{self.scan_id}_{timestamp}.png"
        # Store path in a format that url_for('static', filename=...) can use
        screenshot_path = f"screenshots/{filename}"
        full_path = os.path.join(self.static_folder, "screenshots", filename)
        
        try:
            self.driver.save_screenshot(full_path)
            self.screenshot_path = screenshot_path
            logger.info(f"Screenshot saved to {full_path}")
        except Exception as e:
            logger.error(f"Error taking screenshot: {e}")
    
    def _get_element_properties(self, element):
        """Extract all properties of an element"""
        try:
            # Basic element info
            element_type = element.tag_name
            element_id = element.get_attribute("id") or ""
            element_class = element.get_attribute("class") or ""
            element_name = element.get_attribute("name") or ""
            
            # Try to get text, handle exceptions for stale elements
            try:
                element_text = element.text or ""
            except:
                element_text = ""
            
            # Get locator strategies
            try:
                xpath = self.driver.execute_script("""
                    function getPathTo(element) {
                        if (element === document.body)
                            return '/html/body';
                        
                        var ix = 0;
                        var siblings = element.parentNode.childNodes;
                        for (var i = 0; i < siblings.length; i++) {
                            var sibling = siblings[i];
                            if (sibling === element)
                                return getPathTo(element.parentNode) + '/' + element.tagName.toLowerCase() + '[' + (ix + 1) + ']';
                            if (sibling.nodeType === 1 && sibling.tagName === element.tagName)
                                ix++;
                        }
                    }
                    return getPathTo(arguments[0]);
                """, element)
            except:
                xpath = ""
            
            try:
                css_selector = self.driver.execute_script("""
                    function getCssSelector(el) {
                        if (!(el instanceof Element)) 
                            return;
                        var path = [];
                        while (el.nodeType === Node.ELEMENT_NODE) {
                            var selector = el.nodeName.toLowerCase();
                            if (el.id) {
                                selector += '#' + el.id;
                                path.unshift(selector);
                                break;
                            } else {
                                var sib = el, nth = 1;
                                while (sib = sib.previousElementSibling) {
                                    if (sib.nodeName.toLowerCase() == selector)
                                       nth++;
                                }
                                if (nth != 1)
                                    selector += ":nth-of-type("+nth+")";
                            }
                            path.unshift(selector);
                            el = el.parentNode;
                        }
                        return path.join(" > ");
                    }
                    return getCssSelector(arguments[0]);
                """, element)
            except:
                css_selector = ""
            
            # Get all attributes
            try:
                attributes = self.driver.execute_script("""
                    var items = {};
                    for (var i = 0; i < arguments[0].attributes.length; i++) {
                        items[arguments[0].attributes[i].name] = arguments[0].attributes[i].value;
                    }
                    return items;
                """, element)
            except:
                attributes = {}
            
            # Get computed styles
            try:
                styles = self.driver.execute_script("""
                    var computedStyle = window.getComputedStyle(arguments[0]);
                    var styles = {};
                    var relevantStyles = [
                        'display', 'visibility', 'opacity', 'color', 'backgroundColor',
                        'fontSize', 'fontWeight', 'width', 'height', 'position',
                        'border', 'margin', 'padding', 'zIndex', 'overflow'
                    ];
                    for (var i = 0; i < relevantStyles.length; i++) {
                        var property = relevantStyles[i];
                        styles[property] = computedStyle.getPropertyValue(property);
                    }
                    return styles;
                """, element)
            except:
                styles = {}
            
            # Get element coordinates
            try:
                rect = self.driver.execute_script("return arguments[0].getBoundingClientRect();", element)
                coordinates = {
                    'x': rect['x'],
                    'y': rect['y'],
                    'width': rect['width'],
                    'height': rect['height']
                }
            except:
                coordinates = {'x': 0, 'y': 0, 'width': 0, 'height': 0}
            
            # Check visibility
            try:
                visibility = element.is_displayed()
            except:
                visibility = False
            
            return {
                'element_type': element_type,
                'element_id': element_id,
                'element_class': element_class,
                'element_name': element_name,
                'element_text': element_text,
                'xpath': xpath,
                'css_selector': css_selector,
                'attributes': attributes,
                'styles': styles,
                'coordinates': coordinates,
                'visibility': visibility
            }
        except Exception as e:
            logger.error(f"Error getting element properties: {e}")
            return None
    
    def _generate_better_xpath(self, element, element_type, element_id, element_class):
        """Generate a more specific XPath for the element"""
        # If element has ID, use it (most specific)
        if element_id:
            # Always include the ID in the XPath for most specific element selection
            return f'//{element_type}[@id="{element_id}"]'
        
        # If element has class, include it
        if element_class:
            # Handle multiple classes
            classes = element_class.split()
            class_conditions = [f'contains(@class, "{cls}")' for cls in classes]
            class_xpath = ' and '.join(class_conditions)
            return f'//{element_type}[{class_xpath}]'
        
        # Try to get parent element with ID
        try:
            parent = self.driver.execute_script("return arguments[0].parentNode;", element)
            parent_id = parent.get_attribute('id')
            if parent_id:
                return f'//*[@id="{parent_id}"]/{element_type}'
        except:
            pass
            
        # If all else fails, use basic element type with position
        try:
            # Get all elements of this type
            elements = self.driver.find_elements(By.TAG_NAME, element_type)
            # Find the index of our element
            for i, e in enumerate(elements):
                if e == element:
                    return f'({element_type})[{i+1}]'
        except:
            pass
            
        # Absolute fallback
        return f'//{element_type}'
    
    def _extract_elements(self):
        """Extract elements from the webpage"""
        try:
            # Update progress at the start of extraction
            self._update_progress(65, 'identifying elements')
            time.sleep(0.2)
            
            # Get all elements we're interested in
            elements_dict = {
                'button': self.driver.find_elements(By.TAG_NAME, 'button'),
                'input': self.driver.find_elements(By.TAG_NAME, 'input'),
                'select': self.driver.find_elements(By.TAG_NAME, 'select'),
                'a': self.driver.find_elements(By.TAG_NAME, 'a'),
                'form': self.driver.find_elements(By.TAG_NAME, 'form'),
                'img': self.driver.find_elements(By.TAG_NAME, 'img'),
                'table': self.driver.find_elements(By.TAG_NAME, 'table'),
                'div': self.driver.find_elements(By.TAG_NAME, 'div'),
                'span': self.driver.find_elements(By.TAG_NAME, 'span'),
                'p': self.driver.find_elements(By.TAG_NAME, 'p'),
                'h1': self.driver.find_elements(By.TAG_NAME, 'h1'),
                'h2': self.driver.find_elements(By.TAG_NAME, 'h2'),
                'h3': self.driver.find_elements(By.TAG_NAME, 'h3'),
                'h4': self.driver.find_elements(By.TAG_NAME, 'h4'),
                'h5': self.driver.find_elements(By.TAG_NAME, 'h5'),
                'h6': self.driver.find_elements(By.TAG_NAME, 'h6'),
                'ul': self.driver.find_elements(By.TAG_NAME, 'ul'),
                'li': self.driver.find_elements(By.TAG_NAME, 'li')
            }
            
            # Calculate total elements for progress tracking
            total_elements = sum(len(elements) for elements in elements_dict.values())
            found_elements = 0
            
            # Update progress after counting elements
            self._update_progress(70, f'found {total_elements} elements to scan')
            time.sleep(0.2)
            
            # Process each element type
            element_types = list(elements_dict.keys())
            for i, element_type in enumerate(element_types):
                elements = elements_dict[element_type]
                
                # Update progress for each element type
                type_progress = 70 + int((i / len(element_types)) * 10)
                self._update_progress(type_progress, f'scanning {element_type} elements')
                time.sleep(0.1)
                
                for j, element in enumerate(elements):
                    try:
                        # Extract element attributes
                        element_id = element.get_attribute('id')
                        element_name = element.get_attribute('name')
                        element_class = element.get_attribute('class')
                        element_text = element.text
                        
                        # Get element location and size
                        location = element.location
                        size = element.size
                        
                        # Create element data dictionary with all required fields
                        element_data = {
                            'element_type': element_type,
                            'element_id': element_id if element_id else '',
                            'element_name': element_name if element_name else '',
                            'element_class': element_class if element_class else '',
                            'element_text': element_text if element_text else '',
                            'xpath': self._generate_better_xpath(element, element_type, element_id, element_class),
                            'css_selector': f'{element_type}#{element_id}' if element_id else element_type,
                            'attributes': {},
                            'styles': {},
                            'coordinates': {
                                'x': location['x'],
                                'y': location['y'],
                                'width': size['width'],
                                'height': size['height']
                            },
                            'visibility': True
                        }
                        
                        # Add element to list
                        self.elements.append(element_data)
                        found_elements += 1
                        
                        # Update progress every 5 elements or for the last element
                        if found_elements % 5 == 0 or found_elements == total_elements:
                            progress = 80 + int((found_elements / total_elements) * 15) if total_elements > 0 else 90
                            self._update_progress(progress, f'scanning elements ({found_elements}/{total_elements})', found_elements)
                    except Exception as e:
                        logger.debug(f"Error processing element: {e}")
                        pass  # Skip problematic elements
            
            self._update_progress(95, f'extracted {len(self.elements)} elements')
            logger.info(f"Extracted {len(self.elements)} elements from {self.url}")
            return True
        except Exception as e:
            logger.error(f"Error extracting elements: {e}")
            return False
    
    # The _update_progress method is already defined above
    
    def scan(self):
        """Scan the webpage and extract elements"""
        try:
            # Setup driver (0-10% progress)
            self._update_progress(1, 'initializing scanner')
            time.sleep(0.2)  # Small delay to ensure progress is visible
            self._update_progress(3, 'setting up browser')
            time.sleep(0.2)
            self.driver = self._setup_driver()
            self._update_progress(10, 'browser ready')
            time.sleep(0.2)
            
            # Navigate to URL (10-40% progress)
            self._update_progress(15, 'loading webpage')
            time.sleep(0.2)
            self.driver.get(self.url)
            self._update_progress(25, 'webpage loading')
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
            
            # Take screenshot (45-60% progress)
            self._update_progress(50, 'preparing screenshot')
            time.sleep(0.2)
            self._update_progress(55, 'taking screenshot')
            self._take_screenshot()
            self._update_progress(60, 'screenshot taken')
            time.sleep(0.2)
            
            # Extract elements (60-95% progress)
            self._update_progress(65, 'starting element scan')
            time.sleep(0.2)
            self._extract_elements()
            
            # Cleanup (95-100% progress)
            self._update_progress(95, 'finalizing scan')
            time.sleep(0.2)
            self.driver.quit()
            self.driver = None
            self._update_progress(100, 'completed', len(self.elements))
            time.sleep(0.2)
            
            return True, "Scan completed successfully"
        except TimeoutException:
            if self.driver:
                self.driver.quit()
            return False, "Page loading timed out"
        except WebDriverException as e:
            if self.driver:
                self.driver.quit()
            return False, f"WebDriver error: {str(e)}"
        except Exception as e:
            if self.driver:
                self.driver.quit()
            logger.error(f"Scan error: {traceback.format_exc()}")
            return False, f"Scan error: {str(e)}"
    
    def get_progress(self):
        """Return current scan progress (0-100)"""
        return self.progress
