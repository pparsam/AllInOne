from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import json

db = SQLAlchemy()

class Webpage(db.Model):
    """Model for webpages to be scanned"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    scans = db.relationship('Scan', backref='webpage', lazy=True, cascade='all, delete-orphan')

    @property
    def latest_scan(self):
        if not self.scans:
            return None
        return max(self.scans, key=lambda scan: scan.scan_date)

class Scan(db.Model):
    """Model for individual scans of a webpage"""
    id = db.Column(db.Integer, primary_key=True)
    scan_name = db.Column(db.String(100), nullable=False)
    scan_date = db.Column(db.DateTime, default=datetime.utcnow)
    webpage_id = db.Column(db.Integer, db.ForeignKey('webpage.id'), nullable=False)
    screenshot_path = db.Column(db.String(255), nullable=True)
    elements = db.relationship('Element', backref='scan', lazy=True, cascade='all, delete-orphan')

    @property
    def elements_count(self):
        return len(self.elements)

class Element(db.Model):
    """Model for HTML elements found during a scan"""
    id = db.Column(db.Integer, primary_key=True)
    scan_id = db.Column(db.Integer, db.ForeignKey('scan.id'), nullable=False)
    element_type = db.Column(db.String(50), nullable=False)  # e.g., button, input, div
    element_id = db.Column(db.String(255), nullable=True)
    element_class = db.Column(db.String(255), nullable=True)
    element_name = db.Column(db.String(255), nullable=True)
    element_text = db.Column(db.Text, nullable=True)
    xpath = db.Column(db.String(500), nullable=False)
    css_selector = db.Column(db.String(500), nullable=False)
    attributes = db.Column(db.Text, nullable=True)  # JSON string of attributes
    styles = db.Column(db.Text, nullable=True)  # JSON string of computed styles
    coordinates = db.Column(db.Text, nullable=True)  # JSON string of {x, y, width, height}
    visibility = db.Column(db.Boolean, default=True)
    
    def get_attributes(self):
        """Return attributes as dictionary"""
        if self.attributes:
            return json.loads(self.attributes)
        return {}
    
    def get_styles(self):
        """Return styles as dictionary"""
        if self.styles:
            return json.loads(self.styles)
        return {}
    
    def get_coordinates(self):
        """Return coordinates as dictionary"""
        if self.coordinates:
            return json.loads(self.coordinates)
        return {}
    
    def to_dict(self):
        """Convert element to dictionary for comparison"""
        return {
            'element_type': self.element_type,
            'element_id': self.element_id,
            'element_class': self.element_class,
            'element_name': self.element_name,
            'element_text': self.element_text,
            'xpath': self.xpath,
            'css_selector': self.css_selector,
            'attributes': self.get_attributes(),
            'styles': self.get_styles(),
            'coordinates': self.get_coordinates(),
            'visibility': self.visibility
        }
        
    def is_interactive(self):
        """Determine if this element is interactive based on its properties"""
        # Common interactive element types
        interactive_types = ['a', 'button', 'select', 'textarea']
        interactive_input_types = ['text', 'button', 'submit', 'radio', 'checkbox', 
                                  'date', 'file', 'password', 'email', 'tel', 'number', 'search']
        
        # Check element type
        if self.element_type.lower() in interactive_types:
            return True
        
        # Special case for input elements
        if self.element_type.lower() == 'input':
            attributes = self.get_attributes()
            if 'type' in attributes:
                return attributes['type'].lower() in interactive_input_types
            return True  # Default input is text which is interactive
        
        # Check for event handlers in attributes
        attributes = self.get_attributes()
        for attr in attributes:
            if attr.startswith('on') or attr == 'tabindex':
                return True
                
        # Check for role attributes that indicate interactivity
        if 'role' in attributes:
            interactive_roles = ['button', 'link', 'checkbox', 'menuitem', 'menuitemcheckbox',
                                'menuitemradio', 'option', 'radio', 'slider', 'switch', 'tab']
            if attributes['role'].lower() in interactive_roles:
                return True
                
        return False

class ElementDiff(db.Model):
    """Model to store comparison results between two scans"""
    id = db.Column(db.Integer, primary_key=True)
    scan1_id = db.Column(db.Integer, db.ForeignKey('scan.id', ondelete='CASCADE'), nullable=False)
    scan2_id = db.Column(db.Integer, db.ForeignKey('scan.id', ondelete='CASCADE'), nullable=False)
    comparison_date = db.Column(db.DateTime, default=datetime.utcnow)
    added_elements = db.Column(db.Integer, default=0)  # Count of elements added
    removed_elements = db.Column(db.Integer, default=0)  # Count of elements removed
    modified_elements = db.Column(db.Integer, default=0)  # Count of elements modified
    unchanged_elements = db.Column(db.Integer, default=0)  # Count of unchanged elements
    diff_data = db.Column(db.Text, nullable=True)  # JSON string with detailed differences
    
    # Define relationships with cascade delete
    scan1 = db.relationship('Scan', foreign_keys=[scan1_id], backref='comparisons_as_base', passive_deletes=True)
    scan2 = db.relationship('Scan', foreign_keys=[scan2_id], backref='comparisons_as_target', passive_deletes=True)
    
    def get_diff_data(self):
        """Return diff data as dictionary"""
        if self.diff_data:
            return json.loads(self.diff_data)
        return {}
