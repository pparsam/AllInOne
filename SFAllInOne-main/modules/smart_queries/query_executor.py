"""
Query Executor for running SOQL queries against Salesforce and formatting results.
"""

from typing import Dict, List, Any, Optional
import pandas as pd
import json
import requests

class QueryExecutor:
    """Executor for running SOQL queries against Salesforce."""
    
    def __init__(self, sf_client):
        """Initialize the query executor with a Salesforce client."""
        self.sf_client = sf_client
    
    def execute_query(self, soql: str) -> Dict[str, Any]:
        """Execute a SOQL query and return the results."""
        try:
            # Execute the query using the available methods in SalesforceClient
            endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(soql)}"
            result = self.sf_client._make_request(endpoint)
            
            # Process the result
            records = result.get('records', [])
            total_size = result.get('totalSize', 0)
            done = result.get('done', True)
            
            # Handle pagination if needed (not implemented in Phase 1)
            
            # Format the result
            formatted_records = self._format_records(records)
            
            return {
                'success': True,
                'total_size': total_size,
                'records': formatted_records,
                'done': done,
                'soql': soql
            }
        except Exception as e:
            error_message = str(e)
            validation_errors = []
            
            # Try to parse Salesforce validation errors from the exception
            if 'Salesforce API error' in error_message and '400 Client Error' in error_message:
                # Extract validation errors from Salesforce API response
                if 'must include FROM clause' in error_message:
                    validation_errors.append('Query must include FROM clause')
                elif 'unexpected token' in error_message.lower():
                    validation_errors.append('Unexpected token in SOQL query - check syntax')
                elif 'invalid field' in error_message.lower():
                    validation_errors.append('Invalid field name in query')
                elif 'malformed query' in error_message.lower():
                    validation_errors.append('Malformed SOQL query syntax')
                else:
                    # Generic validation error
                    validation_errors.append('SOQL syntax error - please check your query')
            
            result = {
                'success': False,
                'error': error_message,
                'soql': soql
            }
            
            # Add validation errors if we found any
            if validation_errors:
                result['validation_errors'] = validation_errors
            
            return result
    
    def _format_records(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format records by removing Salesforce metadata attributes."""
        formatted_records = []
        
        for record in records:
            # Create a new record without Salesforce metadata
            formatted_record = {}
            
            for key, value in record.items():
                # Skip Salesforce metadata attributes
                if key in ['attributes']:
                    continue
                
                # Handle nested objects
                if isinstance(value, dict) and 'attributes' in value:
                    # Recursively format nested object
                    nested_record = self._format_records([value])[0]
                    formatted_record[key] = nested_record
                else:
                    formatted_record[key] = value
            
            formatted_records.append(formatted_record)
        
        return formatted_records
    
    def to_dataframe(self, result: Dict[str, Any]) -> Optional[pd.DataFrame]:
        """Convert query results to a pandas DataFrame."""
        if not result.get('success', False) or not result.get('records'):
            return None
        
        # Convert records to DataFrame
        df = pd.DataFrame(result['records'])
        
        # Handle nested objects (flatten one level)
        for col in df.columns:
            if df[col].apply(lambda x: isinstance(x, dict)).any():
                # Extract nested fields
                nested_cols = df[col].dropna().iloc[0].keys()
                
                for nested_col in nested_cols:
                    df[f"{col}.{nested_col}"] = df[col].apply(
                        lambda x: x.get(nested_col) if isinstance(x, dict) else None
                    )
                
                # Drop the original nested column
                df.drop(columns=[col], inplace=True)
        
        return df
    
    def to_html(self, result: Dict[str, Any]) -> str:
        """Convert query results to HTML table."""
        df = self.to_dataframe(result)
        if df is None:
            if result.get('error'):
                return f"<div class='error'>Error: {result['error']}</div>"
            else:
                return "<div class='info'>No results found</div>"
        
        # Truncate long string values for better display
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).apply(lambda x: (x[:35] + '...') if len(x) > 35 else x)
        
        # Convert DataFrame to HTML table with clean, compact styling
        html = df.to_html(classes='table table-striped table-hover table-sm', 
                         index=False, escape=False, table_id='query-results-table')
        
        # Add result summary
        summary = f"<div class='mb-2'><small class='text-muted'>Found {result['total_size']} record(s)</small></div>"
        
        # Clean responsive wrapper with inline styles
        responsive_html = f"""
        <div class='table-responsive' style='max-height: 450px; overflow: auto;'>
            <style>
                #query-results-table {{
                    font-size: 0.8rem;
                    margin-bottom: 0;
                }}
                #query-results-table th {{
                    font-size: 0.75rem;
                    font-weight: 600;
                    background-color: #f8f9fa;
                    position: sticky;
                    top: 0;
                    z-index: 10;
                    padding: 0.5rem 0.75rem;
                    border-bottom: 2px solid #dee2e6;
                }}
                #query-results-table td {{
                    font-size: 0.8rem;
                    padding: 0.5rem 0.75rem;
                    vertical-align: top;
                    max-width: 250px;
                    word-wrap: break-word;
                }}
                #query-results-table tbody tr:hover {{
                    background-color: #f5f5f5;
                }}
                @media (max-width: 768px) {{
                    #query-results-table {{
                        font-size: 0.7rem;
                    }}
                    #query-results-table th, #query-results-table td {{
                        font-size: 0.7rem;
                        padding: 0.4rem 0.6rem;
                    }}
                }}
            </style>
            {html}
        </div>
        """
        
        return f"{summary}\n{responsive_html}"
    
    def to_json(self, result: Dict[str, Any]) -> str:
        """Convert query results to JSON string."""
        return json.dumps(result, indent=2)
