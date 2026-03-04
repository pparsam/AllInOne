import os
import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from modules.web_scanner.models import db, Webpage, Scan, Element, ElementDiff
from modules.web_scanner.scanner import WebpageScanner
from modules.web_scanner.auth_scanner import AuthenticatedScanner, SalesforceScanner
from modules.web_scanner.auth_manager import StandardWebAuthManager, SalesforceAuthManager
from modules.web_scanner.comparator import ElementComparator
from collections import defaultdict
import dotenv

# Create blueprint
web_scanner_bp = Blueprint('web_scanner', __name__, 
                          template_folder='templates',
                          static_folder='../../static')

# Helper function to parse webpage name into environment and page name
def parse_webpage_name(name):
    """Extract environment and page name from webpage name using the format '[Environment] - [Page Name]'"""
    if " - " in name:
        parts = name.split(" - ", 1)
        return parts[0], parts[1]
    return "Unknown", name

# Helper function to group webpages by page name (ignoring environment)
def group_webpages_by_page_name(webpages):
    """Group webpages by their page name, ignoring environment prefix"""
    groups = defaultdict(list)
    for webpage in webpages:
        _, page_name = parse_webpage_name(webpage.name)
        groups[page_name].append(webpage)
    return groups

# Authentication configuration functions
def load_auth_config():
    """Load authentication configuration from file"""
    try:
        config_file = os.path.join('instance', 'auth_config.json')
        os.makedirs(os.path.dirname(config_file), exist_ok=True)
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        print(f"Error loading auth config: {e}")
        return {}

def save_auth_config(config):
    """Save authentication configuration to file"""
    try:
        config_file = os.path.join('instance', 'auth_config.json')
        os.makedirs(os.path.dirname(config_file), exist_ok=True)
        with open(config_file, 'w') as f:
            json.dump(config, f)
        return True
    except Exception as e:
        print(f"Error saving auth config: {e}")
        return False

# Main routes
@web_scanner_bp.route('/')
def index():
    """Web scanner home page"""
    webpages = Webpage.query.all()
    return render_template('web_scanner/index.html', webpages=webpages, parse_webpage_name=parse_webpage_name)

@web_scanner_bp.route('/add-webpage', methods=['POST'])
def add_webpage():
    if request.method == 'POST':
        url = request.form.get('url')
        name = request.form.get('name')
        
        if not url or not name:
            flash('URL and name are required', 'danger')
            return redirect(url_for('web_scanner.index'))
        
        # Add http:// if not present
        if not url.startswith('http://') and not url.startswith('https://'):
            url = 'https://' + url
        
        webpage = Webpage(url=url, name=name)
        db.session.add(webpage)
        db.session.commit()
        
        flash(f'Webpage "{name}" added successfully', 'success')
        return redirect(url_for('web_scanner.index'))

@web_scanner_bp.route('/webpage/<int:webpage_id>')
def webpage_detail(webpage_id):
    webpage = Webpage.query.get_or_404(webpage_id)
    scans = Scan.query.filter_by(webpage_id=webpage_id).order_by(Scan.scan_date.desc()).all()
    return render_template('web_scanner/webpage_detail.html', webpage=webpage, scans=scans, parse_webpage_name=parse_webpage_name)

@web_scanner_bp.route('/delete-webpage/<int:webpage_id>', methods=['POST'])
def delete_webpage(webpage_id):
    webpage = Webpage.query.get_or_404(webpage_id)
    db.session.delete(webpage)
    db.session.commit()
    flash(f'Webpage "{webpage.name}" deleted successfully', 'success')
    return redirect(url_for('web_scanner.index'))

@web_scanner_bp.route('/scan/<int:webpage_id>', methods=['POST'])
def scan_page(webpage_id):
    webpage = Webpage.query.get_or_404(webpage_id)
    scan_name = request.form.get('scan_name')
    
    if not scan_name:
        flash('Scan name is required', 'danger')
        return redirect(url_for('web_scanner.webpage_detail', webpage_id=webpage_id))
    
    # Create a new scan record
    scan = Scan(scan_name=scan_name, webpage_id=webpage_id)
    db.session.add(scan)
    db.session.commit()
    
    # Initialize the scanner and perform the scan
    try:
        # Create progress directory if it doesn't exist
        progress_dir = os.path.join(current_app.static_folder, 'progress')
        os.makedirs(progress_dir, exist_ok=True)
        
        # Initialize progress file
        progress_file = os.path.join(progress_dir, f'scan_{scan.id}.json')
        with open(progress_file, 'w') as f:
            json.dump({
                'progress': 0,
                'status': 'initializing',
                'elements_found': 0
            }, f)
        
        # Create scanner without progress tracker
        scanner = WebpageScanner(webpage.url, scan.id, current_app.static_folder)
        
        # Perform the scan
        success, message = scanner.scan()
        
        if not success:
            db.session.delete(scan)
            db.session.commit()
            flash(f'Scan failed: {message}', 'danger')
            return redirect(url_for('web_scanner.webpage_detail', webpage_id=webpage_id))
        
        # Update scan with screenshot path
        if scanner.screenshot_path and scanner.screenshot_path.startswith('screenshots/'):
            scan.screenshot_path = scanner.screenshot_path
        else:
            scan.screenshot_path = scanner.screenshot_path
        
        # Store found elements in the database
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
        flash(f'Scan completed successfully with {len(scanner.elements)} elements found', 'success')
        
    except Exception as e:
        db.session.delete(scan)
        db.session.commit()
        flash(f'Scan error: {str(e)}', 'danger')
    
    return redirect(url_for('web_scanner.webpage_detail', webpage_id=webpage_id))

@web_scanner_bp.route('/scan/progress/<int:scan_id>')
def scan_progress(scan_id):
    """Return scan progress information"""
    scan = Scan.query.get_or_404(scan_id)
    
    # Check if scan is already completed
    elements_count = Element.query.filter_by(scan_id=scan_id).count()
    
    # Check if progress file exists
    progress_file = os.path.join('static', 'progress', f'scan_{scan_id}.json')
    
    if elements_count > 0:
        # Scan is completed, all elements are in the database
        response = jsonify({
            'progress': 100,
            'status': 'completed',
            'elements_found': elements_count
        })
    elif os.path.exists(progress_file):
        # Read progress from file
        try:
            with open(progress_file, 'r') as f:
                progress_data = json.load(f)
            
            # Return progress data
            response = jsonify({
                'progress': progress_data.get('progress', 0),
                'status': progress_data.get('status', 'in_progress'),
                'elements_found': progress_data.get('elements_found', 0)
            })
        except Exception as e:
            # If there's an error reading the file, return default values
            response = jsonify({
                'progress': 0,
                'status': 'in_progress',
                'elements_found': 0
            })
    else:
        # No progress file found, return default values
        response = jsonify({
            'progress': 0,
            'status': 'starting',
            'elements_found': 0
        })
    
    # Add cache control headers to prevent caching
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    
    return response

@web_scanner_bp.route('/api/latest-scan/<int:webpage_id>')
def latest_scan(webpage_id):
    """Return the latest scan for a webpage"""
    webpage = Webpage.query.get_or_404(webpage_id)
    
    # Get the latest scan for this webpage
    latest = Scan.query.filter_by(webpage_id=webpage_id).order_by(Scan.scan_date.desc()).first()
    
    if latest:
        return jsonify({
            'scan_id': latest.id,
            'scan_name': latest.scan_name,
            'scan_date': latest.scan_date.strftime('%Y-%m-%d %H:%M:%S')
        })
    else:
        return jsonify({'error': 'No scans found for this webpage'}), 404

@web_scanner_bp.route('/scan/<int:scan_id>')
def scan_detail(scan_id):
    scan = Scan.query.get_or_404(scan_id)
    elements = Element.query.filter_by(scan_id=scan_id).all()
    
    # Separate interactive and non-interactive elements
    interactive_elements = [e for e in elements if e.is_interactive()]
    non_interactive_elements = [e for e in elements if not e.is_interactive()]
    
    # Get element type counts for charts
    element_types = {}
    for element in elements:
        if element.element_type in element_types:
            element_types[element.element_type] += 1
        else:
            element_types[element.element_type] = 1
    
    # Get counts by interactivity for additional chart
    interactivity_counts = {
        'Interactive': len(interactive_elements),
        'Non-Interactive': len(non_interactive_elements)
    }
    
    return render_template('web_scanner/scan_detail.html', 
                          scan=scan, 
                          elements=elements, 
                          interactive_elements=interactive_elements,
                          non_interactive_elements=non_interactive_elements,
                          element_types=element_types,
                          interactivity_counts=interactivity_counts,
                          parse_webpage_name=parse_webpage_name)

@web_scanner_bp.route('/delete-scan/<int:scan_id>', methods=['POST'])
def delete_scan(scan_id):
    scan = Scan.query.get_or_404(scan_id)
    webpage_id = scan.webpage_id
    
    # Delete screenshot if exists
    if scan.screenshot_path:
        screenshot_file = os.path.join(current_app.static_folder, scan.screenshot_path)
        if os.path.exists(screenshot_file):
            os.remove(screenshot_file)
    
    db.session.delete(scan)
    db.session.commit()
    flash(f'Scan "{scan.scan_name}" deleted successfully', 'success')
    return redirect(url_for('web_scanner.webpage_detail', webpage_id=webpage_id))

@web_scanner_bp.route('/compare-scans', methods=['POST'])
def compare_scans_route():
    scan1_id = request.form.get('scan1_id')
    scan2_id = request.form.get('scan2_id')
    
    if not scan1_id or not scan2_id:
        flash('Please select two scans to compare', 'danger')
        return redirect(url_for('web_scanner.index'))
    
    scan1 = Scan.query.get_or_404(scan1_id)
    scan2 = Scan.query.get_or_404(scan2_id)
    
    # Check if they belong to the same webpage
    if scan1.webpage_id != scan2.webpage_id:
        flash('Cannot compare scans from different webpages', 'danger')
        return redirect(url_for('web_scanner.webpage_detail', webpage_id=scan1.webpage_id))
    
    # Check if comparison already exists
    existing_diff = ElementDiff.query.filter_by(scan1_id=scan1_id, scan2_id=scan2_id).first()
    
    if not existing_diff:
        # Perform comparison
        comparator = ElementComparator(scan1, scan2)
        diff_result = comparator.compare()
        
        # Save the comparison results
        element_diff = ElementDiff(
            scan1_id=scan1_id,
            scan2_id=scan2_id,
            added_elements=diff_result['added'],
            removed_elements=diff_result['removed'],
            modified_elements=diff_result['modified'],
            unchanged_elements=diff_result['unchanged'],
            diff_data=json.dumps(diff_result['detailed_diff'])
        )
        db.session.add(element_diff)
        db.session.commit()
        
        diff_id = element_diff.id
    else:
        diff_id = existing_diff.id
    
    return redirect(url_for('web_scanner.comparison_result', diff_id=diff_id))

@web_scanner_bp.route('/comparison-result/<int:diff_id>')
def comparison_result(diff_id):
    diff = ElementDiff.query.get_or_404(diff_id)
    scan1 = Scan.query.get(diff.scan1_id)
    scan2 = Scan.query.get(diff.scan2_id)
    
    diff_data = diff.get_diff_data()
    
    # Prepare differences list for the template
    differences = []
    
    # Add 'added' elements to differences list
    if 'added' in diff_data and diff_data['added']:
        for item in diff_data['added']:
            differences.append({
                'type': 'added',
                'element': item['element'],
                'xpath': item.get('xpath', '')
            })
    
    # Add 'removed' elements to differences list
    if 'removed' in diff_data and diff_data['removed']:
        for item in diff_data['removed']:
            differences.append({
                'type': 'removed',
                'element': item['element'],
                'xpath': item.get('xpath', '')
            })
    
    # Add 'modified' elements to differences list
    if 'modified' in diff_data and diff_data['modified']:
        for item in diff_data['modified']:
            differences.append({
                'type': 'modified',
                'element': item['element'],
                'xpath': item.get('xpath', ''),
                'changes': item.get('differences', {})
            })
    
    # Prepare chart data
    chart_data = {
        'labels': ['Added', 'Removed', 'Modified', 'Unchanged'],
        'values': [diff.added_elements, diff.removed_elements, diff.modified_elements, diff.unchanged_elements]
    }
    
    # Prepare JSON for Plotly charts
    chart1_json = {
        'data': [{
            'type': 'bar',
            'x': ['Added', 'Removed', 'Modified', 'Unchanged'],
            'y': [diff.added_elements, diff.removed_elements, diff.modified_elements, diff.unchanged_elements],
            'marker': {
                'color': ['#28a745', '#dc3545', '#ffc107', '#6c757d']
            }
        }],
        'layout': {
            'title': 'Changes by Type',
            'height': 300,
            'margin': {'t': 30, 'b': 40, 'l': 30, 'r': 10}
        }
    }
    
    # Prepare element types chart data
    element_types = {}
    if 'element_types' in diff_data:
        element_types = diff_data['element_types']
    
    # Extract data for element types chart
    element_type_names = list(element_types.keys())
    added_by_type = [element_types[t]['added'] for t in element_type_names] if element_type_names else []
    removed_by_type = [element_types[t]['removed'] for t in element_type_names] if element_type_names else []
    modified_by_type = [element_types[t]['modified'] for t in element_type_names] if element_type_names else []
    
    chart2_json = {
        'data': [
            {
                'type': 'bar',
                'name': 'Added',
                'x': element_type_names,
                'y': added_by_type,
                'marker': {'color': '#28a745'}
            },
            {
                'type': 'bar',
                'name': 'Removed',
                'x': element_type_names,
                'y': removed_by_type,
                'marker': {'color': '#dc3545'}
            },
            {
                'type': 'bar',
                'name': 'Modified',
                'x': element_type_names,
                'y': modified_by_type,
                'marker': {'color': '#ffc107'}
            }
        ],
        'layout': {
            'title': 'Changes by Element Type',
            'barmode': 'group',
            'height': 300,
            'margin': {'t': 30, 'b': 40, 'l': 30, 'r': 10}
        }
    }
    
    # Convert to JSON strings
    chart1_json = json.dumps(chart1_json)
    chart2_json = json.dumps(chart2_json)
    
    return render_template(
        'web_scanner/comparison_result.html',
        diff=diff,
        scan1=scan1,
        scan2=scan2,
        diff_data=diff_data,
        chart_data=chart_data,
        differences=differences,
        chart1_json=chart1_json,
        chart2_json=chart2_json,
        parse_webpage_name=parse_webpage_name
    )

@web_scanner_bp.route('/cross-environment-compare', methods=['GET', 'POST'])
def cross_environment_compare():
    """Compare webpages across different environments"""
    if request.method == 'POST':
        webpage1_id = request.form.get('webpage1_id')
        webpage2_id = request.form.get('webpage2_id')
        
        if not webpage1_id or not webpage2_id:
            flash('Please select two webpages to compare', 'danger')
            return redirect(url_for('web_scanner.index'))
        
        webpage1 = Webpage.query.get_or_404(webpage1_id)
        webpage2 = Webpage.query.get_or_404(webpage2_id)
        
        # Get latest scan for each webpage
        scan1 = Scan.query.filter_by(webpage_id=webpage1_id).order_by(Scan.scan_date.desc()).first()
        scan2 = Scan.query.filter_by(webpage_id=webpage2_id).order_by(Scan.scan_date.desc()).first()
        
        if not scan1 or not scan2:
            flash('Both webpages must have at least one scan', 'danger')
            return redirect(url_for('web_scanner.index'))
        
        # Check if comparison already exists
        existing_diff = ElementDiff.query.filter_by(scan1_id=scan1.id, scan2_id=scan2.id).first()
        
        if not existing_diff:
            # Perform comparison
            comparator = ElementComparator(scan1, scan2)
            diff_result = comparator.compare()
            
            # Save the comparison results
            element_diff = ElementDiff(
                scan1_id=scan1.id,
                scan2_id=scan2.id,
                added_elements=diff_result['added'],
                removed_elements=diff_result['removed'],
                modified_elements=diff_result['modified'],
                unchanged_elements=diff_result['unchanged'],
                diff_data=json.dumps(diff_result['detailed_diff'])
            )
            db.session.add(element_diff)
            db.session.commit()
            
            diff_id = element_diff.id
        else:
            diff_id = existing_diff.id
        
        return redirect(url_for('web_scanner.comparison_result', diff_id=diff_id))
    
    # GET request - show form with all webpages
    webpages = Webpage.query.all()
    
    # Group webpages by page name (ignoring environment)
    grouped_webpages = group_webpages_by_page_name(webpages)
    
    return render_template('web_scanner/cross_environment_compare.html', 
                          webpages=webpages, 
                          grouped_webpages=grouped_webpages,
                          parse_webpage_name=parse_webpage_name)

@web_scanner_bp.route('/comparison/<int:diff_id>/details')
def comparison_details(diff_id):
    diff = ElementDiff.query.get_or_404(diff_id)
    
    # Get the detailed comparison data
    diff_data = diff.get_diff_data()
    
    return jsonify(diff_data)

# Authentication routes
@web_scanner_bp.route('/auth-config')
def auth_config():
    """Authentication configuration page"""
    # Get environment variables for Salesforce
    salesforce_env = {
        'client_id': os.environ.get('SALESFORCE_CLIENT_ID'),
        'client_secret': os.environ.get('SALESFORCE_CLIENT_SECRET'),
        'username': os.environ.get('SALESFORCE_USERNAME'),
        'password': os.environ.get('SALESFORCE_PASSWORD'),
        'security_token': os.environ.get('SALESFORCE_SECURITY_TOKEN'),
        'is_sandbox': os.environ.get('SALESFORCE_IS_SANDBOX', 'false').lower() == 'true'
    }
    
    # Check if Salesforce environment variables are configured
    salesforce_configured = all([salesforce_env['client_id'], salesforce_env['client_secret'], 
                               salesforce_env['username'], salesforce_env['password']])
    
    return render_template('web_scanner/auth_config.html', salesforce_env=salesforce_configured)

@web_scanner_bp.route('/api/auth-configs')
def get_auth_configs():
    """Get saved authentication configurations"""
    config = load_auth_config()
    
    # Remove sensitive information
    if 'standard' in config and 'password' in config['standard']:
        config['standard']['password'] = ''
    
    if 'salesforce' in config and 'password' in config['salesforce']:
        config['salesforce']['password'] = ''
        
    if 'salesforce' in config and 'client_secret' in config['salesforce']:
        config['salesforce']['client_secret'] = ''
    
    return jsonify(config)

# Continue in next part due to length...
