"""
Smart Queries Routes - Natural Language to SOQL Query Processing

Provides routes for natural language query processing and SOQL generation.
"""

import os
import json
import traceback
from typing import List
from flask import render_template, request, redirect, url_for, flash, jsonify, session
from . import bp
from modules.shared.salesforce_auth import SalesforceAuthHelper
from .nl_to_soql_service_improved import NLToSOQLService
import re

@bp.route('/')
def index():
    """Smart Queries home page"""
    # Check if user is authenticated with Salesforce
    auth_info = SalesforceAuthHelper.get_auth_info()
    
    if not auth_info['is_authenticated']:
        # Store return URL and redirect to global auth
        session['auth_return_url'] = url_for('smart_queries.index')
        return redirect(url_for('global_auth.salesforce_connect_page'))
    
    # Get Salesforce client
    sf_client = SalesforceAuthHelper.get_client()
    if not sf_client:
        flash('Unable to connect to Salesforce. Please try logging in again.', 'error')
        return render_template('smart_queries/login_required.html')
    
    # Initialize NL to SOQL service
    nl_service = NLToSOQLService(sf_client)
    
    # Get example queries
    example_queries = nl_service.get_example_queries()
    
    return render_template('smart_queries/index.html', 
                         example_queries=example_queries,
                         auth_info=auth_info)

@bp.route('/api/query', methods=['POST'])
def process_query():
    """Process a natural language query"""
    # Check authentication
    if not SalesforceAuthHelper.is_authenticated():
        return jsonify({'success': False, 'error': 'Not authenticated with Salesforce'}), 401
    
    # Get query from request
    data = request.get_json()
    if not data or 'query' not in data:
        return jsonify({'success': False, 'error': 'No query provided'}), 400
    
    natural_language_query = data['query']
    
    try:
        # Get Salesforce client
        sf_client = SalesforceAuthHelper.get_client()
        if not sf_client:
            return jsonify({'success': False, 'error': 'Unable to connect to Salesforce'}), 401
        
        # Initialize NL to SOQL service
        nl_service = NLToSOQLService(sf_client)
        
        # Load schema if needed
        if not nl_service.schema_loaded:
            schema_loaded = nl_service.load_schema()
            if not schema_loaded:
                return jsonify({
                    'success': False, 
                    'error': 'Failed to load Salesforce schema. Please try refreshing the page.',
                    'requires_login': True
                }), 500
        
        # Process the query
        result = nl_service.process_query(natural_language_query)
        
        # Validate and potentially correct the generated SOQL if query was successful
        validation_result = None
        if result.get('success') and result.get('soql'):
            from .soql_validator import SOQLValidator
            validator = SOQLValidator()
            validation_result = validator.validate_and_correct(result['soql'])
            
            # If corrections were made, update the SOQL in the result
            if validation_result['corrections_made']:
                result['soql'] = validation_result['corrected_soql']
                print(f"NL Query - Original SOQL: {result.get('soql')}")
                print(f"NL Query - Corrected SOQL: {validation_result['corrected_soql']}")
                print(f"NL Query - Corrections: {validation_result['corrections_made']}")
        
        # Get HTML formatted results
        html_result = nl_service.get_html_results(result)
        
        # Get updated example queries after processing
        example_queries = nl_service.get_example_queries()
        
        response_data = {
            'success': result.get('success', False),
            'html': html_result,
            'error': result.get('error'),
            'soql': result.get('soql'),
            'total_size': result.get('total_size', 0),
            'example_queries': example_queries,
            'requires_login': result.get('requires_login', False)
        }
        
        # Include validation errors if they exist
        if result.get('validation_errors'):
            response_data['validation_errors'] = result['validation_errors']
        
        # Include corrections made if any
        if validation_result and validation_result.get('corrections_made'):
            response_data['corrections_made'] = validation_result['corrections_made']
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error processing query: {e}")
        print(traceback.format_exc())
        
        # Check if it's an authentication error
        is_auth_error = '401' in str(e) or 'unauthorized' in str(e).lower()
        
        return jsonify({
            'success': False,
            'error': f'Error processing query: {str(e)}',
            'requires_login': is_auth_error
        }), 500

@bp.route('/api/refresh-schema', methods=['POST'])
def refresh_schema():
    """Refresh the Salesforce schema cache"""
    # Check authentication
    if not SalesforceAuthHelper.is_authenticated():
        return jsonify({'success': False, 'error': 'Not authenticated with Salesforce'}), 401
    
    try:
        # Get Salesforce client
        sf_client = SalesforceAuthHelper.get_client()
        if not sf_client:
            return jsonify({'success': False, 'error': 'Unable to connect to Salesforce'}), 401
        
        # Initialize NL to SOQL service
        nl_service = NLToSOQLService(sf_client)
        
        # Clear cache and force refresh
        cache_cleared = nl_service.clear_cache()
        schema_loaded = nl_service.load_schema(force=True)
        
        if schema_loaded:
            return jsonify({
                'success': True,
                'message': 'Schema refreshed successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to refresh schema. Please check your connection.',
                'requires_login': True
            }), 500
            
    except Exception as e:
        print(f"Error refreshing schema: {e}")
        print(traceback.format_exc())
        
        # Check if it's an authentication error
        is_auth_error = '401' in str(e) or 'unauthorized' in str(e).lower()
        
        return jsonify({
            'success': False,
            'error': f'Error refreshing schema: {str(e)}',
            'requires_login': is_auth_error
        }), 500

@bp.route('/api/run-soql', methods=['POST'])
def run_soql():
    """Execute a custom SOQL query with validation and correction suggestions"""
    # Check authentication
    if not SalesforceAuthHelper.is_authenticated():
        return jsonify({'success': False, 'error': 'Not authenticated with Salesforce'}), 401
    
    # Get SOQL from request
    data = request.get_json()
    if not data or 'soql' not in data:
        return jsonify({'success': False, 'error': 'No SOQL query provided'}), 400
    
    original_soql = data['soql'].strip()
    
    # Validate and potentially correct the SOQL
    from .soql_validator import SOQLValidator
    validator = SOQLValidator()
    validation_result = validator.validate_and_correct(original_soql)
    
    soql_query = validation_result['corrected_soql']
    
    # Debug logging
    print(f"Original SOQL: {original_soql}")
    print(f"Corrected SOQL: {soql_query}")
    print(f"Validation errors: {validation_result['errors']}")
    print(f"Corrections made: {validation_result['corrections_made']}")
    
    try:
        # Get Salesforce client
        sf_client = SalesforceAuthHelper.get_client()
        if not sf_client:
            return jsonify({'success': False, 'error': 'Unable to connect to Salesforce'}), 401
        
        # Initialize NL to SOQL service for result formatting
        nl_service = NLToSOQLService(sf_client)
        
        # Execute the SOQL query directly
        print(f"Executing custom SOQL: {soql_query}")
        
        # Use the query executor from the NL service
        from .query_executor import QueryExecutor
        query_executor = QueryExecutor(sf_client)
        
        result = query_executor.execute_query(soql_query)
        
        if result.get('success'):
            # Format results using the NL service
            formatted_result = {
                'success': True,
                'records': result.get('records', []),
                'total_size': result.get('total_size', 0),
                'soql': soql_query
            }
            
            # Get HTML formatted results
            html_result = nl_service.get_html_results(formatted_result)
            
            response_data = {
                'success': True,
                'html': {'results': html_result.get('results', '')},
                'total_size': result.get('total_size', 0),
                'soql': soql_query
            }
            
            # Include validation info if corrections were made
            if validation_result['corrections_made']:
                response_data['corrections_made'] = validation_result['corrections_made']
                response_data['original_soql'] = original_soql
            
            if validation_result['suggestions']:
                response_data['suggestions'] = validation_result['suggestions']
            
            # Add smart suggestions for empty results
            if result.get('total_size', 0) == 0:
                smart_suggestions = _generate_smart_suggestions(soql_query, original_soql)
                if smart_suggestions:
                    if 'suggestions' not in response_data:
                        response_data['suggestions'] = []
                    response_data['suggestions'].extend(smart_suggestions)
            
            return jsonify(response_data)
        else:
            # Query failed - provide validation suggestions
            error_response = {
                'success': False,
                'error': result.get('error', 'Query execution failed')
            }
            
            # Debug: Print validation result details
            print(f"DEBUG - Validation result is_valid: {validation_result['is_valid']}")
            print(f"DEBUG - Validation result errors: {validation_result['errors']}")
            print(f"DEBUG - Query execution result: {result}")
            
            # If we have validation errors or suggestions, include them
            if not validation_result['is_valid']:
                print(f"DEBUG - Adding validation errors to response: {validation_result['errors']}")
                error_response['validation_errors'] = validation_result['errors']
            else:
                print(f"DEBUG - Validation result is_valid=True, not adding validation errors")
            
            if validation_result['corrections_made'] or original_soql != soql_query:
                error_response['suggested_soql'] = soql_query
                error_response['corrections_made'] = validation_result['corrections_made']
                error_response['original_soql'] = original_soql
            
            if validation_result['suggestions']:
                error_response['suggestions'] = validation_result['suggestions']
            
            print(f"DEBUG - Final error response: {error_response}")
            return jsonify(error_response)
        
    except Exception as e:
        print(f"Error executing custom SOQL: {e}")
        print(traceback.format_exc())
        
        # Check if it's an authentication error
        is_auth_error = '401' in str(e) or 'unauthorized' in str(e).lower()
        
        error_response = {
            'success': False,
            'error': f'Error executing SOQL: {str(e)}',
            'requires_login': is_auth_error
        }
        
        # Include validation suggestions even on exception
        if not validation_result['is_valid']:
            error_response['validation_errors'] = validation_result['errors']
        
        if validation_result['corrections_made'] or original_soql != soql_query:
            error_response['suggested_soql'] = soql_query
            error_response['corrections_made'] = validation_result['corrections_made']
            error_response['original_soql'] = original_soql
        
        if validation_result['suggestions']:
            error_response['suggestions'] = validation_result['suggestions']
        
        return jsonify(error_response), 500

def _generate_smart_suggestions(soql_query: str, original_soql: str) -> List[str]:
    """Generate smart suggestions for queries that return no results"""
    suggestions = []
    
    # Check for exact string matches that might benefit from LIKE patterns
    # Look for WHERE clauses with = 'value'
    exact_match_pattern = r"WHERE\s+(\w+)\s*=\s*'([^']+)'"
    matches = re.findall(exact_match_pattern, soql_query, re.IGNORECASE)
    
    for field, value in matches:
        # Suggest LIKE patterns for name fields
        if 'name' in field.lower():
            suggestions.append(f"Try partial match: WHERE {field} LIKE '%{value}%'")
            suggestions.append(f"Try starts with: WHERE {field} LIKE '{value}%'")
        
        # For other text fields, suggest case-insensitive search
        if len(value) > 2:  # Only for meaningful search terms
            suggestions.append(f"Try case-insensitive: WHERE LOWER({field}) = LOWER('{value}')")
    
    # Suggest adding LIMIT if not present
    if 'LIMIT' not in soql_query.upper():
        suggestions.append("Consider adding LIMIT clause to prevent large result sets")
    
    return suggestions

@bp.route('/help')
def help_page():
    """Smart Queries help and documentation"""
    auth_info = SalesforceAuthHelper.get_auth_info()
    return render_template('smart_queries/help.html', auth_info=auth_info)
