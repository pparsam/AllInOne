from flask import render_template, jsonify, request, current_app, session
from . import bp
from .relationship_service import SalesforceRelationshipService
import logging

logger = logging.getLogger(__name__)

def get_sf_connection():
    """Get the current Salesforce connection from session or app context"""
    # Try to get from session first (from UAT module)
    if 'sf_instance_url' in session and 'sf_access_token' in session:
        try:
            from simple_salesforce import Salesforce
            sf = Salesforce(
                instance_url=session['sf_instance_url'],
                session_id=session['sf_access_token']
            )
            # Test the connection
            sf.restful('sobjects/')
            return sf
        except Exception as e:
            logger.error(f"Error creating SF connection from session: {str(e)}")
            # Clear invalid session data
            session.pop('sf_instance_url', None)
            session.pop('sf_access_token', None)
    
    # Try to get from app context
    if hasattr(current_app, 'sf'):
        try:
            current_app.sf.restful('sobjects/')
            return current_app.sf
        except Exception as e:
            logger.error(f"Error with app SF connection: {str(e)}")
    
    return None

@bp.route('/')
def index():
    """Main relationship visualizer page"""
    return render_template('salesforce_relationship/index.html')

@bp.route('/api/auth-status')
def auth_status():
    """Check authentication status"""
    has_token = 'sf_access_token' in session
    has_instance = 'sf_instance_url' in session
    
    return jsonify({
        'authenticated': has_token and has_instance,
        'session_keys': list(session.keys()),
        'has_token': has_token,
        'has_instance': has_instance,
        'instance_url': session.get('sf_instance_url', 'Not set')
    })

@bp.route('/api/objects')
def api_objects():
    """Get all available Salesforce objects"""
    try:
        # Debug session info
        logger.info(f"Session keys: {list(session.keys())}")
        logger.info(f"Has sf_access_token: {'sf_access_token' in session}")
        
        sf = get_sf_connection()
        if not sf:
            logger.warning("No Salesforce connection available")
            return jsonify({
                'error': 'Not authenticated with Salesforce',
                'session_keys': list(session.keys()),
                'has_token': 'sf_access_token' in session
            }), 401
        
        service = SalesforceRelationshipService(sf)
        objects = service.get_objects()
        
        logger.info(f"Successfully loaded {len(objects)} objects")
        return jsonify({
            'objects': objects,
            'count': len(objects)
        })
        
    except Exception as e:
        logger.error(f"Error in api_objects: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/graph')
def api_graph():
    """Get relationship graph for an object"""
    try:
        sf = get_sf_connection()
        if not sf:
            return jsonify({'error': 'Not authenticated with Salesforce'}), 401
        
        object_name = request.args.get('object')
        depth = int(request.args.get('depth', 2))
        
        if not object_name:
            return jsonify({'error': 'Object name is required'}), 400
        
        service = SalesforceRelationshipService(sf)
        graph_data = service.get_relationships(object_name, depth)
        
        return jsonify(graph_data)
        
    except Exception as e:
        logger.error(f"Error in api_graph: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/object/<object_name>')
def api_object_details(object_name):
    """Get detailed information about a specific object"""
    try:
        sf = get_sf_connection()
        if not sf:
            return jsonify({'error': 'Not authenticated with Salesforce'}), 401
        
        service = SalesforceRelationshipService(sf)
        details = service.get_object_details(object_name)
        
        return jsonify(details)
        
    except Exception as e:
        logger.error(f"Error in api_object_details: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/permissions/<object_name>')
def api_object_permissions(object_name):
    """Get permission matrix for a specific object"""
    try:
        sf = get_sf_connection()
        if not sf:
            return jsonify({'error': 'Not authenticated with Salesforce'}), 401
        
        service = SalesforceRelationshipService(sf)
        permissions = service.get_object_permissions(object_name)
        
        return jsonify(permissions)
        
    except Exception as e:
        logger.error(f"Error in api_object_permissions: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/object-details/<object_name>')
def api_detailed_object_info(object_name):
    """Get detailed object information for enhanced text view"""
    try:
        sf = get_sf_connection()
        if not sf:
            return jsonify({'error': 'Not authenticated with Salesforce'}), 401
        
        service = SalesforceRelationshipService(sf)
        details = service.get_detailed_object_info(object_name)
        
        if 'error' in details:
            return jsonify(details), 400
        
        return jsonify(details)
        
    except Exception as e:
        logger.error(f"Error getting detailed object info for {object_name}: {str(e)}")
        return jsonify({
            'error': 'Failed to get detailed object information',
            'details': str(e)
        }), 500
