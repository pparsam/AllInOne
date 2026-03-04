"""
Flask routes for Dynamics 365 NLP to SQL module
"""

import json
import time
from datetime import datetime
from flask import render_template, request, jsonify, session, send_file, flash, redirect, url_for
from werkzeug.utils import secure_filename
import io

from . import bp
from .models import DynamicsConnection, QueryHistory, SchemaMapping, db
from .nlp_processor import NLPProcessor
from .sql_generator import SQLGenerator
from .dynamics_connector import DynamicsConnector
from .report_generator import ReportGenerator
from .schema_mapper import DynamicsSchemaMapper


@bp.route('/')
def index():
    """Main NLP query interface"""
    connections = DynamicsConnection.query.filter_by(is_active=True).all()
    return render_template('dynamics_nlp_sql/index.html', connections=connections)


@bp.route('/query', methods=['GET', 'POST'])
def query():
    """Handle natural language queries"""
    if request.method == 'GET':
        connections = DynamicsConnection.query.filter_by(is_active=True).all()
        recent_queries = QueryHistory.query.filter_by(
            user_session=session.get('session_id', 'anonymous')
        ).order_by(QueryHistory.created_at.desc()).limit(10).all()
        
        return render_template('dynamics_nlp_sql/query.html', 
                             connections=connections, 
                             recent_queries=recent_queries)
    
    try:
        # Get form data
        natural_query = request.form.get('natural_query', '').strip()
        connection_id = request.form.get('connection_id')
        
        if not natural_query:
            return jsonify({'error': 'Please enter a query'}), 400
        
        if not connection_id:
            return jsonify({'error': 'Please select a connection'}), 400
        
        # Initialize processors
        nlp_processor = NLPProcessor(int(connection_id))
        sql_generator = SQLGenerator(int(connection_id))
        
        # Parse natural language query
        query_structure = nlp_processor.parse_query(natural_query)
        
        # Validate query structure
        is_valid, errors = nlp_processor.validate_query_structure(query_structure)
        if not is_valid:
            return jsonify({
                'error': 'Query validation failed',
                'details': errors
            }), 400
        
        # Generate SQL
        sql_query = sql_generator.generate_sql(query_structure)
        
        # Get query explanation
        explanation = sql_generator.explain_query(query_structure)
        
        return jsonify({
            'success': True,
            'sql_query': sql_query,
            'query_structure': query_structure.to_dict(),
            'explanation': explanation
        })
        
    except Exception as e:
        return jsonify({'error': f'Query processing failed: {str(e)}'}), 500


@bp.route('/execute', methods=['POST'])
def execute_query():
    """Execute generated SQL query"""
    try:
        data = request.get_json()
        sql_query = data.get('sql_query')
        natural_query = data.get('natural_query', '')
        connection_id = data.get('connection_id')
        
        if not sql_query or not connection_id:
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Initialize connector
        connector = DynamicsConnector(int(connection_id))
        
        # Validate SQL security
        is_safe, security_issues = connector.validate_sql_security(sql_query)
        if not is_safe:
            return jsonify({
                'error': 'SQL security validation failed',
                'details': security_issues
            }), 400
        
        # Execute query
        with connector:
            results, metadata = connector.execute_query(
                sql_query, 
                natural_query, 
                session.get('session_id', 'anonymous')
            )
        
        # Store results in session for export
        session[f'query_results_{metadata["query_id"]}'] = {
            'results': results,
            'metadata': metadata,
            'sql_query': sql_query,
            'natural_query': natural_query
        }
        
        return jsonify({
            'success': True,
            'results': results[:100],  # Limit displayed results
            'metadata': metadata,
            'total_rows': len(results),
            'query_id': metadata['query_id']
        })
        
    except Exception as e:
        return jsonify({'error': f'Query execution failed: {str(e)}'}), 500


@bp.route('/export/<int:query_id>')
def export_results(query_id):
    """Export query results"""
    try:
        # Get export parameters
        format_type = request.args.get('format', 'csv').lower()
        
        # Retrieve results from session
        session_key = f'query_results_{query_id}'
        if session_key not in session:
            # Try to get from database
            query_history = QueryHistory.query.get(query_id)
            if not query_history:
                return jsonify({'error': 'Query results not found'}), 404
            
            # Re-execute query if needed
            connector = DynamicsConnector(query_history.connection_id)
            with connector:
                results, metadata = connector.execute_query(
                    query_history.generated_sql,
                    query_history.natural_query,
                    session.get('session_id', 'anonymous')
                )
        else:
            query_data = session[session_key]
            results = query_data['results']
            metadata = query_data['metadata']
        
        # Generate report
        report_generator = ReportGenerator()
        
        # Get format options from request
        options = {}
        if format_type == 'csv':
            options['include_headers'] = request.args.get('headers', 'true').lower() == 'true'
            options['delimiter'] = request.args.get('delimiter', ',')
        elif format_type == 'xlsx':
            options['include_metadata'] = request.args.get('metadata', 'true').lower() == 'true'
        elif format_type == 'pdf':
            options['title'] = request.args.get('title', 'Dynamics 365 Query Results')
            options['page_size'] = request.args.get('page_size', 'letter')
        
        report_data = report_generator.generate_report(results, metadata, format_type, options)
        
        # Create filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"dynamics_query_{query_id}_{timestamp}.{format_type}"
        
        # Determine MIME type
        mime_types = {
            'csv': 'text/csv',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'pdf': 'application/pdf'
        }
        
        return send_file(
            io.BytesIO(report_data),
            mimetype=mime_types.get(format_type, 'application/octet-stream'),
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        return jsonify({'error': f'Export failed: {str(e)}'}), 500


@bp.route('/connections')
def manage_connections():
    """Manage database connections"""
    connections = DynamicsConnection.query.all()
    return render_template('dynamics_nlp_sql/connections.html', connections=connections)


@bp.route('/connections/new', methods=['GET', 'POST'])
def new_connection():
    """Create new database connection"""
    if request.method == 'GET':
        return render_template('dynamics_nlp_sql/connection_form.html')
    
    try:
        name = request.form.get('name')
        server = request.form.get('server')
        database = request.form.get('database')
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not all([name, server, database]):
            flash('Name, server, and database are required', 'error')
            return redirect(url_for('dynamics_nlp_sql.new_connection'))
        
        # Create connection configuration
        connection_config = DynamicsConnector.create_connection_config(
            name=name,
            server=server,
            database=database,
            username=username,
            password=password
        )
        
        flash(f'Connection "{name}" created successfully', 'success')
        return redirect(url_for('dynamics_nlp_sql.manage_connections'))
        
    except Exception as e:
        flash(f'Failed to create connection: {str(e)}', 'error')
        return redirect(url_for('dynamics_nlp_sql.new_connection'))


@bp.route('/connections/<int:connection_id>/test')
def test_connection(connection_id):
    """Test database connection"""
    try:
        connector = DynamicsConnector(connection_id)
        success, message = connector.test_connection()
        
        return jsonify({
            'success': success,
            'message': message
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Connection test failed: {str(e)}'
        }), 500


@bp.route('/connections/<int:connection_id>/schema')
def get_schema(connection_id):
    """Get database schema information"""
    try:
        connector = DynamicsConnector(connection_id)
        entity_name = request.args.get('entity')
        
        with connector:
            schema_info = connector.get_schema_info(entity_name)
        
        return jsonify(schema_info)
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve schema: {str(e)}'}), 500


@bp.route('/history')
def query_history():
    """View query history"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    user_session = session.get('session_id', 'anonymous')
    
    queries = QueryHistory.query.filter_by(user_session=user_session)\
        .order_by(QueryHistory.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('dynamics_nlp_sql/history.html', queries=queries)


@bp.route('/history/<int:query_id>')
def view_query(query_id):
    """View specific query details"""
    query = QueryHistory.query.get_or_404(query_id)
    return render_template('dynamics_nlp_sql/query_detail.html', query=query)


@bp.route('/suggestions')
def get_suggestions():
    """Get entity and field suggestions for autocomplete"""
    try:
        connection_id = request.args.get('connection_id')
        query_type = request.args.get('type', 'entity')  # 'entity' or 'field'
        partial_text = request.args.get('q', '').lower()
        
        if not connection_id:
            return jsonify({'suggestions': []})
        
        schema_mapper = DynamicsSchemaMapper(int(connection_id))
        
        if query_type == 'entity':
            suggestions = schema_mapper.get_entity_suggestions(partial_text)
        else:
            entity_context = request.args.get('entity')
            suggestions = schema_mapper.get_field_suggestions(partial_text, entity_context)
        
        return jsonify({'suggestions': suggestions[:10]})  # Limit to 10 suggestions
        
    except Exception as e:
        return jsonify({'error': f'Failed to get suggestions: {str(e)}'}), 500


@bp.route('/schema-mappings/<int:connection_id>')
def manage_schema_mappings(connection_id):
    """Manage custom schema mappings"""
    connection = DynamicsConnection.query.get_or_404(connection_id)
    mappings = SchemaMapping.query.filter_by(connection_id=connection_id, is_active=True).all()
    
    return render_template('dynamics_nlp_sql/schema_mappings.html', 
                         connection=connection, mappings=mappings)


@bp.route('/schema-mappings/<int:connection_id>/add', methods=['POST'])
def add_schema_mapping(connection_id):
    """Add custom schema mapping"""
    try:
        natural_name = request.form.get('natural_name')
        dynamics_name = request.form.get('dynamics_name')
        entity_type = request.form.get('entity_type')
        data_type = request.form.get('data_type')
        
        if not all([natural_name, dynamics_name, entity_type]):
            flash('All fields are required', 'error')
            return redirect(url_for('dynamics_nlp_sql.manage_schema_mappings', 
                                  connection_id=connection_id))
        
        # Create mapping
        mapping = SchemaMapping(
            connection_id=connection_id,
            entity_type=entity_type,
            natural_name=natural_name.lower(),
            dynamics_name=dynamics_name,
            data_type=data_type
        )
        
        db.session.add(mapping)
        db.session.commit()
        
        flash('Schema mapping added successfully', 'success')
        
    except Exception as e:
        flash(f'Failed to add mapping: {str(e)}', 'error')
    
    return redirect(url_for('dynamics_nlp_sql.manage_schema_mappings', 
                          connection_id=connection_id))


@bp.route('/api/format-options/<format_type>')
def get_format_options(format_type):
    """Get available options for export format"""
    try:
        report_generator = ReportGenerator()
        options = report_generator.get_format_options(format_type)
        return jsonify(options)
        
    except Exception as e:
        return jsonify({'error': f'Failed to get format options: {str(e)}'}), 500


@bp.route('/api/estimate-size')
def estimate_file_size():
    """Estimate file size for export"""
    try:
        query_id = request.args.get('query_id', type=int)
        format_type = request.args.get('format', 'csv')
        
        if not query_id:
            return jsonify({'error': 'Query ID required'}), 400
        
        # Get results from session
        session_key = f'query_results_{query_id}'
        if session_key not in session:
            return jsonify({'error': 'Query results not found'}), 404
        
        results = session[session_key]['results']
        
        report_generator = ReportGenerator()
        size_info = report_generator.estimate_file_size(results, format_type)
        
        return jsonify(size_info)
        
    except Exception as e:
        return jsonify({'error': f'Size estimation failed: {str(e)}'}), 500


# Error handlers
@bp.errorhandler(404)
def not_found_error(error):
    return render_template('dynamics_nlp_sql/error.html', 
                         error_code=404, 
                         error_message="Page not found"), 404


@bp.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('dynamics_nlp_sql/error.html', 
                         error_code=500, 
                         error_message="Internal server error"), 500
