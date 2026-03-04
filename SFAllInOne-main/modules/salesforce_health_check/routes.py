"""
Routes for Salesforce Health Check Module

Provides web interface and API endpoints for:
- Object metadata analysis
- Change detection
- Risk assessment
- Health check dashboard
"""

import json
import logging
from datetime import datetime, timedelta
from flask import render_template, request, jsonify, session, redirect, url_for
from . import bp
from .metadata_service import MetadataRetrievalService
from .risk_assessment import RiskAssessmentEngine
from modules.salesforce_uat.salesforce_client import SalesforceClient

logger = logging.getLogger(__name__)

# In-memory storage for snapshots (Phase 1 - would use database in production)
metadata_snapshots = {}

@bp.route('/')
def index():
    """Health Check dashboard"""
    # Check authentication
    if 'sf_access_token' not in session:
        return redirect(url_for('salesforce_uat.index'))
    
    return render_template('salesforce_health_check/dashboard.html')

@bp.route('/guide')
def user_guide():
    """User guide and documentation"""
    return render_template('salesforce_health_check/user_guide.html')

@bp.route('/api/status')
def get_status():
    """Get current status of snapshots and health checks"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Count snapshots by object
        object_counts = {}
        total_snapshots = len(metadata_snapshots)
        
        for snapshot_id, snapshot in metadata_snapshots.items():
            object_name = snapshot['object_name']
            if object_name not in object_counts:
                object_counts[object_name] = 0
            object_counts[object_name] += 1
        
        return jsonify({
            'success': True,
            'status': {
                'total_snapshots': total_snapshots,
                'objects_monitored': len(object_counts),
                'object_counts': object_counts,
                'storage_type': 'memory',
                'last_activity': max([s['timestamp'] for s in metadata_snapshots.values()]) if metadata_snapshots else None
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/objects')
def get_objects():
    """Get list of available Salesforce objects for health checking"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Import simple_salesforce for comprehensive object retrieval
        from simple_salesforce import Salesforce
        
        # Create Salesforce connection
        sf = Salesforce(
            instance_url=session['sf_instance_url'],
            session_id=session['sf_access_token']
        )
        
        # Get all queryable objects from Salesforce
        objects_response = sf.restful('sobjects/')['sobjects']
        
        # Filter and format objects for health check dropdown
        formatted_objects = []
        
        # Priority objects (shown first)
        priority_objects = [
            'Account', 'Contact', 'Opportunity', 'Lead', 'Case', 'Campaign',
            'Task', 'Event', 'User', 'Product2', 'Asset', 'Contract'
        ]
        
        # Separate priority and other objects
        priority_list = []
        other_objects = []
        
        for obj in objects_response:
            # Include objects that are queryable and not deprecated
            if obj.get('queryable', False) and not obj.get('deprecatedAndHidden', False):
                # Skip problematic objects
                skip_objects = [
                    'ContentDocument', 'ContentVersion', 'FeedItem', 'FeedComment',
                    'AuthSession', 'LoginHistory', 'SetupAuditTrail'
                ]
                
                if obj['name'] in skip_objects:
                    continue
                
                formatted_obj = {
                    'name': obj['name'],
                    'label': obj.get('label', obj['name']),
                    'description': obj.get('label', obj['name']) + ' object',
                    'custom': obj.get('custom', False)
                }
                
                if obj['name'] in priority_objects:
                    priority_list.append(formatted_obj)
                else:
                    other_objects.append(formatted_obj)
        
        # Sort priority objects by their position in priority_objects list
        priority_list.sort(key=lambda x: priority_objects.index(x['name']) if x['name'] in priority_objects else 999)
        
        # Sort other objects alphabetically
        other_objects.sort(key=lambda x: x['label'])
        
        # Combine priority objects first, then others
        all_formatted_objects = priority_list + other_objects
        
        logger.info(f"Found {len(all_formatted_objects)} queryable objects for health check")
        
        return jsonify({
            'success': True,
            'objects': all_formatted_objects
        })
        
    except Exception as e:
        logger.error(f"Error getting objects: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/object-health-overview')
def get_object_health_overview():
    """Get health status overview for all objects"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # In a real implementation, this would analyze actual snapshots and changes
        # For now, we'll return simulated health data
        
        # Get objects first
        from simple_salesforce import Salesforce
        
        sf = Salesforce(
            instance_url=session['sf_instance_url'],
            session_id=session['sf_access_token']
        )
        
        objects_response = sf.restful('sobjects/')['sobjects']
        
        # Filter queryable objects
        queryable_objects = []
        for obj in objects_response:
            if obj.get('queryable', False) and not obj.get('deprecatedAndHidden', False):
                # Skip problematic objects
                skip_objects = [
                    'ContentDocument', 'ContentVersion', 'FeedItem', 'FeedComment',
                    'AuthSession', 'LoginHistory', 'SetupAuditTrail'
                ]
                
                if obj['name'] not in skip_objects:
                    queryable_objects.append({
                        'name': obj['name'],
                        'label': obj.get('label', obj['name']),
                        'custom': obj.get('custom', False)
                    })
        
        # Simulate health status (in real implementation, this would come from analysis)
        health_overview = {
            'total_objects': len(queryable_objects),
            'healthy_count': 0,
            'warning_count': 0,
            'critical_count': 0,
            'objects': []
        }
        
        # Predefined health patterns for demo
        health_patterns = {
            'Account': 'healthy',
            'Contact': 'healthy', 
            'Opportunity': 'warning',
            'Lead': 'healthy',
            'Case': 'critical',
            'Campaign': 'warning',
            'Task': 'healthy',
            'Event': 'healthy',
            'User': 'critical',
            'Product2': 'warning'
        }
        
        for obj in queryable_objects:
            # Assign health status
            if obj['name'] in health_patterns:
                health_status = health_patterns[obj['name']]
            else:
                # Random assignment for other objects (weighted toward healthy)
                import random
                health_status = random.choices(
                    ['healthy', 'warning', 'critical'],
                    weights=[70, 25, 5],  # 70% healthy, 25% warning, 5% critical
                    k=1
                )[0]
            
            # Count by status
            if health_status == 'healthy':
                health_overview['healthy_count'] += 1
            elif health_status == 'warning':
                health_overview['warning_count'] += 1
            else:
                health_overview['critical_count'] += 1
            
            # Add to objects list
            health_overview['objects'].append({
                'name': obj['name'],
                'label': obj['label'],
                'custom': obj['custom'],
                'health_status': health_status,
                'last_checked': '2024-01-15T10:30:00Z',  # Simulated
                'risk_factors': get_risk_factors(obj['name'], health_status)
            })
        
        return jsonify({
            'success': True,
            'data': health_overview
        })
        
    except Exception as e:
        logger.error(f"Error getting object health overview: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def get_risk_factors(object_name, health_status):
    """Get simulated risk factors for an object based on its health status"""
    if health_status == 'healthy':
        return []
    elif health_status == 'warning':
        warning_factors = {
            'Opportunity': ['Recent field changes', 'Validation rule updates'],
            'Campaign': ['New custom fields added'],
            'Product2': ['Price book updates']
        }
        return warning_factors.get(object_name, ['Minor configuration changes'])
    else:  # critical
        critical_factors = {
            'Case': ['Permission changes detected', 'Field deletions', 'Workflow modifications'],
            'User': ['Profile changes', 'Permission set modifications']
        }
        return critical_factors.get(object_name, ['Significant schema changes', 'Permission modifications'])

@bp.route('/api/snapshot/<object_name>', methods=['POST'])
def create_snapshot(object_name):
    """Create a metadata snapshot for an object"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        sf_client = SalesforceClient(
            instance_url=session['sf_instance_url'],
            access_token=session['sf_access_token']
        )
        
        metadata_service = MetadataRetrievalService(sf_client)
        snapshot = metadata_service.get_object_metadata_snapshot(object_name)
        
        # Store snapshot with better naming convention
        timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        snapshot_id = f"{object_name}_{timestamp_str}"
        metadata_snapshots[snapshot_id] = snapshot
        
        logger.info(f"Created snapshot {snapshot_id} for {object_name}")
        
        return jsonify({
            'success': True,
            'snapshot_id': snapshot_id,
            'message': f'Snapshot created: {snapshot_id}',
            'snapshot': {
                'object_name': snapshot['object_name'],
                'timestamp': snapshot['timestamp'],
                'flexipages_count': len(snapshot['flexipages']),
                'layouts_count': len(snapshot['layouts']),
                'fields_count': len(snapshot['fields']),
                'snapshot_name': snapshot_id
            }
        })
        
    except Exception as e:
        logger.error(f"Error creating snapshot for {object_name}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/snapshots/<object_name>')
def get_snapshots(object_name):
    """Get list of snapshots for an object with last 3 snapshots highlighted"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Filter snapshots for the specified object
        object_snapshots = []
        for snapshot_id, snapshot in metadata_snapshots.items():
            if snapshot['object_name'] == object_name:
                # Parse timestamp for better display
                timestamp_str = snapshot['timestamp']
                try:
                    timestamp_obj = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    formatted_time = timestamp_obj.strftime('%Y-%m-%d %H:%M:%S')
                except:
                    formatted_time = timestamp_str
                
                object_snapshots.append({
                    'snapshot_id': snapshot_id,
                    'snapshot_name': snapshot_id,  # This shows objectname_timestamp format
                    'object_name': snapshot['object_name'],
                    'timestamp': snapshot['timestamp'],
                    'formatted_timestamp': formatted_time,
                    'flexipages_count': len(snapshot['flexipages']),
                    'layouts_count': len(snapshot['layouts']),
                    'fields_count': len(snapshot['fields']),
                    'total_items': len(snapshot['flexipages']) + len(snapshot['layouts']) + len(snapshot['fields'])
                })
        
        # Sort by timestamp (newest first) and take last 3
        object_snapshots.sort(key=lambda x: x['timestamp'], reverse=True)
        recent_snapshots = object_snapshots[:3]  # Last 3 snapshots
        
        return jsonify({
            'success': True,
            'object_name': object_name,
            'total_snapshots': len(object_snapshots),
            'snapshots': recent_snapshots,
            'message': f'Showing last {len(recent_snapshots)} snapshots for {object_name}'
        })
        
    except Exception as e:
        logger.error(f"Error getting snapshots for {object_name}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/compare', methods=['POST'])
def compare_snapshots():
    """Compare two metadata snapshots"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        snapshot1_id = data.get('snapshot1_id')
        snapshot2_id = data.get('snapshot2_id')
        
        if not snapshot1_id or not snapshot2_id:
            return jsonify({'error': 'Both snapshot IDs are required'}), 400
        
        if snapshot1_id not in metadata_snapshots or snapshot2_id not in metadata_snapshots:
            return jsonify({'error': 'One or both snapshots not found'}), 404
        
        snapshot1 = metadata_snapshots[snapshot1_id]
        snapshot2 = metadata_snapshots[snapshot2_id]
        
        # Ensure snapshots are for the same object
        if snapshot1['object_name'] != snapshot2['object_name']:
            return jsonify({'error': 'Snapshots must be for the same object'}), 400
        
        # Compare snapshots
        metadata_service = MetadataRetrievalService(None)  # No SF client needed for comparison
        changes = metadata_service.compare_snapshots(snapshot1, snapshot2)
        
        # Assess risks
        risk_engine = RiskAssessmentEngine()
        assessed_changes = risk_engine.assess_changes(changes)
        
        return jsonify({
            'success': True,
            'comparison': assessed_changes
        })
        
    except Exception as e:
        logger.error(f"Error comparing snapshots: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/health-check/<object_name>')
def quick_health_check(object_name):
    """Perform a quick health check by comparing current state with recent snapshot"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        sf_client = SalesforceClient(
            instance_url=session['sf_instance_url'],
            access_token=session['sf_access_token']
        )
        
        # Get current snapshot
        metadata_service = MetadataRetrievalService(sf_client)
        current_snapshot = metadata_service.get_object_metadata_snapshot(object_name)
        
        # Find most recent stored snapshot for comparison
        recent_snapshot = None
        recent_timestamp = None
        
        for snapshot_id, snapshot in metadata_snapshots.items():
            if snapshot['object_name'] == object_name:
                snapshot_time = datetime.fromisoformat(snapshot['timestamp'])
                if recent_timestamp is None or snapshot_time > recent_timestamp:
                    recent_timestamp = snapshot_time
                    recent_snapshot = snapshot
        
        if recent_snapshot is None:
            # No previous snapshot - return message asking user to create one
            return jsonify({
                'success': True,
                'message': 'No baseline snapshot found. Please create a snapshot first.',
                'baseline_needed': True,
                'object_name': object_name
            })
        
        # Compare with recent snapshot
        changes = metadata_service.compare_snapshots(recent_snapshot, current_snapshot)
        
        # Assess risks
        risk_engine = RiskAssessmentEngine()
        assessed_changes = risk_engine.assess_changes(changes)
        
        # Get risk summary
        risk_summary = risk_engine.get_risk_summary(assessed_changes)
        
        return jsonify({
            'success': True,
            'health_check': {
                'object_name': object_name,
                'comparison_period': {
                    'from': recent_snapshot['timestamp'],
                    'to': current_snapshot['timestamp']
                },
                'risk_summary': risk_summary,
                'changes_detected': len(assessed_changes['changes_detected']),
                'overall_risk': assessed_changes['risk_assessment']['overall_risk'],
                'recommendations': assessed_changes['risk_assessment']['recommendations'][:3],  # Top 3
                'test_scenarios': assessed_changes['risk_assessment']['test_scenarios'][:5],  # Top 5
                'demo_mode': assessed_changes.get('demo_mode', False),
                'changes_list': assessed_changes['changes_detected'][:10]  # Top 10 changes for display
            }
        })
        
    except Exception as e:
        logger.error(f"Error performing health check for {object_name}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/analysis/<object_name>')
def get_detailed_analysis(object_name):
    """Get detailed analysis for an object including trends and patterns"""
    if 'sf_access_token' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Get all snapshots for this object
        object_snapshots = []
        for snapshot_id, snapshot in metadata_snapshots.items():
            if snapshot['object_name'] == object_name:
                object_snapshots.append({
                    'snapshot_id': snapshot_id,
                    'timestamp': snapshot['timestamp'],
                    'flexipages_count': len(snapshot['flexipages']),
                    'layouts_count': len(snapshot['layouts']),
                    'fields_count': len(snapshot['fields'])
                })
        
        # Sort by timestamp
        object_snapshots.sort(key=lambda x: x['timestamp'])
        
        # Calculate trends
        trends = {
            'flexipages': [],
            'layouts': [],
            'fields': []
        }
        
        for snapshot in object_snapshots:
            timestamp = snapshot['timestamp']
            trends['flexipages'].append({'timestamp': timestamp, 'count': snapshot['flexipages_count']})
            trends['layouts'].append({'timestamp': timestamp, 'count': snapshot['layouts_count']})
            trends['fields'].append({'timestamp': timestamp, 'count': snapshot['fields_count']})
        
        # Calculate change frequency
        change_frequency = len(object_snapshots)
        days_span = 1
        if len(object_snapshots) > 1:
            first_time = datetime.fromisoformat(object_snapshots[0]['timestamp'])
            last_time = datetime.fromisoformat(object_snapshots[-1]['timestamp'])
            days_span = max(1, (last_time - first_time).days)
        
        return jsonify({
            'success': True,
            'analysis': {
                'object_name': object_name,
                'snapshot_count': len(object_snapshots),
                'analysis_period_days': days_span,
                'change_frequency': round(change_frequency / days_span, 2),
                'trends': trends,
                'latest_snapshot': object_snapshots[-1] if object_snapshots else None,
                'recommendations': [
                    {
                        'title': 'Regular Monitoring',
                        'description': f'Monitor {object_name} changes weekly to catch issues early',
                        'priority': 'moderate'
                    },
                    {
                        'title': 'Baseline Maintenance',
                        'description': 'Update baseline snapshots after major releases',
                        'priority': 'low'
                    }
                ]
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting analysis for {object_name}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/object/<object_name>')
def object_detail(object_name):
    """Object detail page with health check results"""
    if 'sf_access_token' not in session:
        return redirect(url_for('salesforce_uat.index'))
    
    return render_template('salesforce_health_check/object_detail.html', object_name=object_name)
