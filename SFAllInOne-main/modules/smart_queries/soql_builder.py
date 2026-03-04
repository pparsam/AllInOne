"""
SOQL Builder for constructing valid SOQL queries from parsed components.
"""

from typing import Dict, List, Any, Optional

class SOQLBuilder:
    """Builder for constructing SOQL queries from parsed components."""
    
    def __init__(self, schema_service):
        """Initialize the SOQL builder with a schema service."""
        self.schema_service = schema_service
    
    def build_query(self, components: Dict[str, Any]) -> Dict[str, Any]:
        """Build a SOQL query from parsed components."""
        if not components.get('object'):
            return {
                'success': False,
                'error': 'No object specified',
                'soql': None,
                'components': components
            }
        
        # Get object name
        object_name = components['object']
        
        # Check if this is a relationship query
        related_object = components.get('related_object')
        query_type = components.get('query_type')
        
        # Special handling for "Show contacts for account named Acme" type queries
        if query_type == 'related' and related_object:
            # Get fields
            fields = components.get('fields', ['Id', 'Name'])
            if not fields:
                fields = ['Id', 'Name']
            
            # Start building the query
            soql = f"SELECT {', '.join(fields)} FROM {object_name}"
            
            # Add where conditions for relationship
            where_conditions = components.get('where_conditions', [])
            if where_conditions:
                where_clauses = []
                for condition in where_conditions:
                    field = condition.get('field')
                    operator = condition.get('operator', '=')
                    value = condition.get('value')
                    
                    try:
                        # Check if this is a relationship field (contains a dot)
                        if '.' in field:
                            # This is a relationship field like 'Account.Name'
                            related_obj = field.split('.')[0]
                            related_field = field.split('.')[1]
                            
                            # Find the relationship field in the current object
                            relationship = self.schema_service.find_relationship(related_obj, object_name)
                            if relationship:
                                # Format value based on operator and field type
                                formatted_value = self._format_value(related_field, operator, value, related_obj)
                                if formatted_value is not None:
                                    where_clauses.append(f"{relationship['field']} IN (SELECT Id FROM {related_obj} WHERE {related_field} {operator} {formatted_value})")
                                else:
                                    print(f"WARNING: Could not format value for {related_field} = {value}")
                        else:
                            # For fields like 'ParentId' that reference another object
                            relationship = self.schema_service.find_relationship(related_object, object_name) if 'related_object' in locals() else None
                            
                            if relationship and field == relationship.get('field'):
                                # If the field is a relationship field and we have a name condition
                                if operator.upper() == 'LIKE':
                                    # Format value based on operator and field type
                                    formatted_value = self._format_value('Name', operator, value, related_object)
                                    if formatted_value is not None:
                                        where_clauses.append(f"{field} IN (SELECT Id FROM {related_object} WHERE Name {operator} {formatted_value})")
                                    else:
                                        print(f"WARNING: Could not format value for Name {operator} {value}")
                                else:
                                    # Regular ID-based condition
                                    formatted_value = self._format_value(field, operator, value, object_name)
                                    if formatted_value is not None:
                                        where_clauses.append(f"{field} {operator} {formatted_value}")
                                    else:
                                        print(f"WARNING: Could not format value for {field} {operator} {value}")
                            else:
                                # Regular field
                                formatted_value = self._format_value(field, operator, value, object_name)
                                if formatted_value is not None:
                                    if operator.upper() == 'LIKE' and not (formatted_value.startswith("'") and formatted_value.endswith("'")):
                                        # Ensure LIKE operators have proper wildcards
                                        where_clauses.append(f"{field} LIKE '%{formatted_value.strip("'")}%'")
                                    else:
                                        where_clauses.append(f"{field} {operator} {formatted_value}")
                                else:
                                    print(f"WARNING: Could not format value for {field} {operator} {value}")
                    except Exception as e:
                        print(f"ERROR processing condition {field} {operator} {value}: {str(e)}")
                        continue
                
                if where_clauses:
                    soql += f" WHERE {' AND '.join(where_clauses)}"
        else:
            # Standard query processing
            # Get fields
            fields = components.get('fields', ['Id', 'Name'])
            if not fields:
                fields = ['Id', 'Name']
            
            # Start building the query
            soql = f"SELECT {', '.join(fields)} FROM {object_name}"
            
            # Add where conditions
            where_conditions = components.get('where_conditions', [])
            if where_conditions:
                where_clauses = []
                field_conditions = {}  # Group conditions by field
                print(f"DEBUG - Processing {len(where_conditions)} where conditions")
                
                for condition in where_conditions:
                    if not isinstance(condition, dict):
                        print(f"WARNING: Invalid condition format: {condition}")
                        continue
                        
                    field = condition.get('field')
                    operator = condition.get('operator', '=')
                    value = condition.get('value')
                    
                    print(f"DEBUG - Processing condition: field={field}, operator={operator}, value={value}")
                    
                    if not field:
                        print("WARNING: Condition missing 'field'")
                        continue
                        
                    if value is None:
                        print(f"WARNING: Condition missing 'value' for field {field}")
                        continue
                    
                    if field and value is not None:
                        # Check if this is a relationship field (contains a dot)
                        if '.' in field and field.split('.')[0] != object_name:
                            # This is a relationship field like 'Account.Name'
                            related_obj = field.split('.')[0]
                            related_field = field.split('.')[1]
                            
                            # Find the relationship field in the current object
                            relationship = self.schema_service.find_relationship(related_obj, object_name)
                            if relationship:
                                # Format value based on operator and field type
                                formatted_value = self._format_value(related_field, operator, value, related_obj)
                                where_clauses.append(f"{relationship['field']} IN (SELECT Id FROM {related_obj} WHERE {related_field} {operator} {formatted_value})")
                        else:
                            # Regular field
                            # Format value based on operator and field type
                            formatted_value = self._format_value(field, operator, value, object_name)
                            clause = f"{field} {operator} {formatted_value}"
                            
                            # Group conditions by field to detect duplicates
                            if field not in field_conditions:
                                field_conditions[field] = []
                            field_conditions[field].append(clause)
                
                # Build WHERE clause, combining multiple conditions on same field with OR
                for field, clauses in field_conditions.items():
                    if len(clauses) > 1:
                        # Multiple conditions on same field - combine with OR
                        combined = f"({' OR '.join(clauses)})"
                        where_clauses.append(combined)
                        print(f"DEBUG - Combined {len(clauses)} conditions for field {field} with OR")
                    else:
                        # Single condition
                        where_clauses.append(clauses[0])
                
                if where_clauses:
                    soql += f" WHERE {' AND '.join(where_clauses)}"
        
        # Add related object query if needed
        related_object = components.get('related_object')
        relationship_name = components.get('relationship_name')
        related_fields = components.get('related_fields', [])
        
        if related_object and relationship_name and related_fields:
            # Check if it's a parent or child relationship
            relationship = self.schema_service.get_relationship(object_name, relationship_name)
            
            if relationship:
                if relationship.get('childRelationship', False):
                    # It's a child relationship (e.g., Account.Contacts)
                    child_query = f"(SELECT {', '.join(related_fields)} FROM {relationship_name})"
                    # Add to fields
                    soql = soql.replace(f"SELECT {', '.join(fields)}", f"SELECT {', '.join(fields)}, {child_query}")
                else:
                    # It's a parent relationship (e.g., Contact.Account)
                    parent_fields = [f"{relationship_name}.{field}" for field in related_fields]
                    # Add to fields
                    soql = soql.replace(f"SELECT {', '.join(fields)}", f"SELECT {', '.join(fields)}, {', '.join(parent_fields)}")
        
        # Add order by
        order_by = components.get('order_by')
        if order_by:
            field = order_by.get('field')
            direction = order_by.get('direction', 'ASC')
            if field:
                soql += f" ORDER BY {field} {direction}"
        
        # Add limit
        limit = components.get('limit')
        if limit:
            soql += f" LIMIT {limit}"
        
        return {
            'success': True,
            'soql': soql,
            'components': components,
            'object': object_name,
            'fields': fields
        }
    
            
        for condition in where_conditions:
            if not isinstance(condition, dict):
                print(f"WARNING: Invalid condition format: {condition}")
                continue
                    
            field = condition.get('field')
            operator = condition.get('operator', '=')
            value = condition.get('value')
                
            print(f"DEBUG - Processing condition: field={field}, operator={operator}, value={value}")
                
            if not field:
                print("WARNING: Condition missing 'field'")
                continue
                    
            if value is None:
                print(f"WARNING: Condition missing 'value' for field {field}")
                continue
                    
            if field and value is not None:
                # Check if this is a relationship field (contains a dot)
                if '.' in field and field.split('.')[0] != object_name:
                    # This is a relationship field like 'Account.Name'
                    related_obj = field.split('.')[0]
                    related_field = field.split('.')[1]
                        
                    # Find the relationship field in the current object
                    relationship = self.schema_service.find_relationship(related_obj, object_name)
                    if relationship:
                        # Format value based on operator and field type
                        formatted_value = self._format_value(related_field, operator, value, related_obj)
                        where_clauses.append(f"{relationship['field']} IN (SELECT Id FROM {related_obj} WHERE {related_field} {operator} {formatted_value})")
                else:
                    # Regular field
                    # Format value based on operator and field type
                    formatted_value = self._format_value(field, operator, value, object_name)
                    clause = f"{field} {operator} {formatted_value}"
                        
                    # Group conditions by field to detect duplicates
                    if field not in field_conditions:
                        field_conditions[field] = []
                    field_conditions[field].append(clause)
        
        # Build WHERE clause, combining multiple conditions on same field with OR
        for field, clauses in field_conditions.items():
            if len(clauses) > 1:
                # Multiple conditions on same field - combine with OR
                combined = f"({' OR '.join(clauses)})"
                where_clauses.append(combined)
                print(f"DEBUG - Combined {len(clauses)} conditions for field {field} with OR")
            else:
                # Single condition
                where_clauses.append(clauses[0])
        
        if where_clauses:
            soql += f" WHERE {' AND '.join(where_clauses)}"
        
        # Add related object query if needed
        related_object = components.get('related_object')
        relationship_name = components.get('relationship_name')
        related_fields = components.get('related_fields', [])

        if related_object and relationship_name and related_fields:
            # Check if it's a parent or child relationship
            relationship = self.schema_service.get_relationship(object_name, relationship_name)
                
            if relationship:
                if relationship.get('childRelationship', False):
                    # It's a child relationship (e.g., Account.Contacts)
                    child_query = f"(SELECT {', '.join(related_fields)} FROM {relationship_name})"
                    # Add to fields
                    soql = soql.replace(f"SELECT {', '.join(fields)}", f"SELECT {', '.join(fields)}, {child_query}")
                else:
                    # It's a parent relationship (e.g., Contact.Account)
                    parent_fields = [f"{relationship_name}.{field}" for field in related_fields]
                    # Add to fields
                    soql = soql.replace(f"SELECT {', '.join(fields)}", f"SELECT {', '.join(fields)}, {', '.join(parent_fields)}")

        # Add order by
        order_by = components.get('order_by')
        if order_by:
            field = order_by.get('field')
            direction = order_by.get('direction', 'ASC')
            if field:
                soql += f" ORDER BY {field} {direction}"

        # Add limit
        limit = components.get('limit')
        if limit:
            soql += f" LIMIT {limit}"

        return {
            'success': True,
            'soql': soql,
            'components': components,
            'object': object_name,
            'fields': fields
        }

    def _format_value(self, field: str, operator: str, value: Any, object_name: str) -> str:
        """Format a value for use in a SOQL query based on field type and operator."""
        print(f"DEBUG - Formatting value - field: {field}, operator: {operator}, value: {value}, object: {object_name}")
        
        # If value is already properly formatted (e.g., from a previous step), return as is
        # Handle SOQL date literals that should not be quoted
        soql_date_literals = [
            'TODAY', 'YESTERDAY', 'TOMORROW',
            'THIS_WEEK', 'LAST_WEEK', 'NEXT_WEEK',
            'THIS_MONTH', 'LAST_MONTH', 'NEXT_MONTH', 
            'THIS_QUARTER', 'LAST_QUARTER', 'NEXT_QUARTER',
            'THIS_YEAR', 'LAST_YEAR', 'NEXT_YEAR',
            'THIS_FISCAL_QUARTER', 'LAST_FISCAL_QUARTER', 'NEXT_FISCAL_QUARTER',
            'THIS_FISCAL_YEAR', 'LAST_FISCAL_YEAR', 'NEXT_FISCAL_YEAR'
        ]
            
        if isinstance(value, str):
            value_upper = value.upper().strip()
            if (value.startswith("'") and value.endswith("'") or 
                value_upper in ['TRUE', 'FALSE', 'NULL'] or
                value_upper in soql_date_literals or
                value_upper.startswith('LAST_N_DAYS') or
                value_upper.startswith('NEXT_N_DAYS')):
                return value_upper if value_upper in soql_date_literals else value
                
        # Clean the value by stripping whitespace and quotes if it's a string
        original_value = value
        if isinstance(value, str):
            value = value.strip().strip("'\"")
        # Get field metadata if field name is provided
        field_type = 'string'  # Default type
        is_numeric_field = False
        
        if field:
            field_meta = self.schema_service.get_field(object_name, field)
            if field_meta and isinstance(field_meta, dict):
                field_type = field_meta.get('type', 'string').lower()
                is_numeric_field = field_type in ['double', 'currency', 'percent', 'int', 'integer', 'number']
        
        print(f"DEBUG - Field type for {field}: {field_type}, is_numeric: {is_numeric_field}")
        
        # Handle numeric fields and operators
        numeric_operators = ['>', '<', '>=', '<=', '=', '!=']
        is_numeric_operator = operator.upper().strip() in [op.upper() for op in numeric_operators]
        
        print(f"DEBUG - is_numeric_field: {is_numeric_field}, is_numeric_operator: {is_numeric_operator}")
        
        # For numeric fields or numeric operators, try to convert to number
        if is_numeric_field or is_numeric_operator:
            try:
                # If it's already a number, return as string
                if isinstance(original_value, (int, float)):
                    return str(original_value)
                    
                # Handle string values
                if isinstance(original_value, str):
                    # Check for special numeric values
                    if original_value.upper() in ['TRUE', 'FALSE', 'NULL']:
                        return original_value.upper()
                        
                    # Remove any non-numeric characters except decimal point and minus
                    clean_value = ''.join(c for c in original_value if c.isdigit() or c in '.-')
                    if clean_value:  # Only convert if we have a valid number
                        # Check if it's an integer or float
                        if '.' in clean_value:
                            num_value = float(clean_value)
                        else:
                            num_value = int(clean_value)
                            
                        print(f"DEBUG - Converted {original_value} to numeric: {num_value}")
                        return str(num_value)
                
                # If we get here, conversion failed
                print(f"WARNING: Could not convert {original_value} to number for field {field}")
                return f"'{value}'"  # Fall back to string
                
            except (ValueError, TypeError) as e:
                print(f"DEBUG - Could not convert {original_value} to number: {e}")
                # If it's a numeric field and we couldn't convert, return as string to avoid breaking the query
                if is_numeric_field:
                    return f"'{value}'"
        
        # Handle date fields
        if field_type in ['date', 'datetime']:
            print(f"DEBUG - Processing {field_type} field")
            # Handle special date keywords
            if isinstance(value, str):
                value_lower = value.lower()
                date_keywords = {
                    'today': 'TODAY',
                    'yesterday': 'YESTERDAY',
                    'tomorrow': 'TOMORROW',
                    'this week': 'THIS_WEEK',
                    'this month': 'THIS_MONTH',
                    'this year': 'THIS_YEAR',
                    'last week': 'LAST_WEEK',
                    'last month': 'LAST_MONTH',
                    'last year': 'LAST_YEAR',
                    'next week': 'NEXT_WEEK',
                    'next month': 'NEXT_MONTH',
                    'next year': 'NEXT_YEAR'
                }
                return date_keywords.get(value_lower, f"'{value}'")
            return f"'{value}'"
        
        # Handle boolean fields
        elif field_type == 'boolean':
            if isinstance(value, str):
                return 'true' if value.lower() in ['true', 'yes', '1'] else 'false'
            return 'true' if value else 'false'
            
        # Handle string fields
        elif field_type in ['string', 'textarea', 'url', 'email', 'phone', 'picklist', 'multipicklist', 'id', 'reference']:
            # Escape single quotes in string values
            if isinstance(value, str):
                value = value.replace("'", "\\'")
                # For LIKE operators, ensure % wildcards are preserved
                if operator.upper() == 'LIKE' and not (value.startswith('%') or value.endswith('%')):
                    return f"'%{value}%'"
                return f"'{value}'"
            return f"'{value}'"
        
        # Default fallback for any other field type
        if isinstance(value, str):
            return f"'{value.replace("'", "\\'")}'"
        return str(value)
