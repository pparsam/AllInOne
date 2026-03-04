"""
Improved Natural Language to SOQL Service - Main integration module.
Combines schema service, NLP parser, SOQL builder, and query executor.
Adds support for query history and example queries.
"""

from typing import Dict, List, Any, Optional
from .schema_service_improved import SchemaService
from .nlp_parser_improved import NLPParser
from .soql_builder import SOQLBuilder
from .query_executor import QueryExecutor

class NLToSOQLService:
    """Service for converting natural language queries to SOQL and executing them."""
    
    def __init__(self, sf_client):
        """Initialize the NL to SOQL service with required components."""
        # Initialize components
        self.schema_service = SchemaService(sf_client)
        self.nlp_parser = NLPParser(self.schema_service)
        self.soql_builder = SOQLBuilder(self.schema_service)
        self.query_executor = QueryExecutor(sf_client)
        
        # Load schema on initialization
        self.schema_loaded = False
    
    def clear_cache(self) -> bool:
        """Clear the schema cache and force a refresh on next query."""
        self.schema_loaded = False
        return self.schema_service.clear_cache()
    
    def load_schema(self, force: bool = False) -> bool:
        """Load or refresh the Salesforce schema."""
        if force or not self.schema_loaded:
            self.schema_loaded = self.schema_service.refresh_schema(force)
        return self.schema_loaded
    
    def process_query(self, natural_language_query: str) -> Dict[str, Any]:
        """Process a natural language query and return results."""
        # Ensure schema is loaded
        if not self.schema_loaded:
            schema_loaded = self.load_schema()
            if not schema_loaded:
                return {
                    'success': False,
                    'error': 'Failed to load schema. Your session may have expired. Please refresh the page and log in again.',
                    'requires_login': True
                }
        
        # Check if we have any objects in the schema
        if not hasattr(self.schema_service, 'objects_cache') or not self.schema_service.objects_cache:
            return {
                'success': False,
                'error': 'No schema data available. Please check your connection and try refreshing the schema.',
                'requires_login': True
            }
        
        # Parse the natural language query
        try:
            parsed_components = self.nlp_parser.extract_query_components(natural_language_query)
        except Exception as e:
            return {
                'success': False,
                'error': f'Error parsing query: {str(e)}',
                'requires_login': '401' in str(e)  # Check if it's an auth error
            }
        
        # Debug: Print parsed components
        print("\nDEBUG - Parsed Components:")
        print(parsed_components)
        
        # Build SOQL query
        query_result = self.soql_builder.build_query(parsed_components)
        
        # Debug: Print query result
        print("\nDEBUG - Query Result:")
        print(query_result)
        
        if not query_result.get('success', False):
            return {
                'success': False,
                'error': query_result.get('error', 'Failed to build SOQL query'),
                'nl_query': natural_language_query,
                'parsed_components': parsed_components
            }
        
        # Execute the query
        soql = query_result['soql']
        execution_result = self.query_executor.execute_query(soql)
        
        # Combine results
        result = {
            'success': execution_result.get('success', False),
            'nl_query': natural_language_query,
            'parsed_components': parsed_components,
            'soql': soql,
            'total_size': execution_result.get('total_size', 0),
            'records': execution_result.get('records', []),
            'error': execution_result.get('error')
        }
        
        # Pass through validation errors if they exist
        if execution_result.get('validation_errors'):
            result['validation_errors'] = execution_result['validation_errors']
        
        # Save successful queries to history
        if result.get('success', False):
            self.nlp_parser.save_query_history(natural_language_query, result)
        
        return result
    
    def get_html_results(self, result: Dict[str, Any]) -> Dict[str, str]:
        """Get HTML formatted results for display."""
        html_result = {
            'nl_query': result.get('nl_query', ''),
            'soql': f"<pre>{result.get('soql', '')}</pre>",
            'parsed': self._format_parsed_components(result.get('parsed_components', {})),
            'results': self.query_executor.to_html(result) if result.get('success', False) else f"<div class='error'>Error: {result.get('error', 'Unknown error')}</div>"
        }
        return html_result
    
    def get_example_queries(self):
        """Get example queries including history"""
        return self.nlp_parser.get_example_queries()
    
    def _format_parsed_components(self, components: Dict[str, Any]) -> str:
        """Format parsed components for display."""
        html = "<div class='parsed-components'>"
        
        if components.get('object'):
            html += f"<div><strong>Object:</strong> {components['object']}</div>"
        
        if components.get('fields'):
            html += f"<div><strong>Fields:</strong> {', '.join(components['fields'])}</div>"
        
        if components.get('where_conditions'):
            conditions = []
            for condition in components['where_conditions']:
                conditions.append(f"{condition.get('field', '')} {condition.get('operator', '=')} {condition.get('value', '')}")
            html += f"<div><strong>Conditions:</strong> {', '.join(conditions)}</div>"
        
        if components.get('related_object'):
            html += f"<div><strong>Related Object:</strong> {components['related_object']}</div>"
        
        if components.get('related_fields'):
            html += f"<div><strong>Related Fields:</strong> {', '.join(components['related_fields'])}</div>"
        
        if components.get('order_by'):
            html += f"<div><strong>Order By:</strong> {components['order_by']}</div>"
        
        if components.get('limit'):
            html += f"<div><strong>Limit:</strong> {components['limit']}</div>"
        
        html += "</div>"
        return html
