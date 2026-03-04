"""
SQL Generation engine for Microsoft Dynamics 365
Converts structured query objects into optimized SQL statements
"""

import re
import sqlparse
from typing import Dict, List, Optional, Any
from .nlp_processor import QueryStructure
from .schema_mapper import DynamicsSchemaMapper


class SQLGenerator:
    """Generates SQL queries from structured query objects"""
    
    def __init__(self, connection_id: Optional[int] = None):
        self.schema_mapper = DynamicsSchemaMapper(connection_id)
        self.connection_id = connection_id
    
    def generate_sql(self, query_structure: QueryStructure) -> str:
        """Generate SQL query from structured query object"""
        
        if not query_structure.entities:
            raise ValueError("No entities specified in query structure")
        
        # Build SQL components
        select_clause = self._build_select_clause(query_structure)
        from_clause = self._build_from_clause(query_structure)
        join_clause = self._build_join_clause(query_structure)
        where_clause = self._build_where_clause(query_structure)
        group_by_clause = self._build_group_by_clause(query_structure)
        having_clause = self._build_having_clause(query_structure)
        order_by_clause = self._build_order_by_clause(query_structure)
        limit_clause = self._build_limit_clause(query_structure)
        
        # Combine all clauses
        sql_parts = [select_clause, from_clause]
        
        if join_clause:
            sql_parts.append(join_clause)
        if where_clause:
            sql_parts.append(where_clause)
        if group_by_clause:
            sql_parts.append(group_by_clause)
        if having_clause:
            sql_parts.append(having_clause)
        if order_by_clause:
            sql_parts.append(order_by_clause)
        if limit_clause:
            sql_parts.append(limit_clause)
        
        sql = '\n'.join(sql_parts)
        
        # Format and validate SQL
        formatted_sql = self._format_sql(sql)
        self._validate_sql(formatted_sql)
        
        return formatted_sql
    
    def _build_select_clause(self, query_structure: QueryStructure) -> str:
        """Build SELECT clause"""
        
        if query_structure.aggregations:
            # Handle aggregation queries
            select_fields = []
            
            for agg in query_structure.aggregations:
                if agg['function'] == 'COUNT':
                    if agg.get('field') == '*':
                        select_fields.append('COUNT(*) as record_count')
                    else:
                        field = agg.get('field', query_structure.fields[0] if query_structure.fields else '*')
                        select_fields.append(f"COUNT({field}) as {field}_count")
                
                elif agg['function'] in ['SUM', 'AVG', 'MAX', 'MIN']:
                    field = agg.get('field')
                    if not field and query_structure.fields:
                        # Find numeric field
                        numeric_fields = ['totalamount', 'estimatedvalue', 'actualvalue', 'price', 'revenue']
                        field = next((f for f in query_structure.fields if f in numeric_fields), query_structure.fields[0])
                    
                    if field:
                        select_fields.append(f"{agg['function']}({field}) as {field}_{agg['function'].lower()}")
            
            # Add grouping fields if present
            if query_structure.grouping:
                for group_field in query_structure.grouping:
                    if group_field not in [sf.split(' as ')[0] for sf in select_fields]:
                        select_fields.append(group_field)
            
            return f"SELECT {', '.join(select_fields)}"
        
        else:
            # Handle regular SELECT queries
            if not query_structure.fields or query_structure.fields == ['*']:
                # Get default fields for the main entity
                main_entity = query_structure.entities[0]
                default_fields = self._get_entity_default_fields(main_entity)
                fields_str = ', '.join([f"{main_entity}.{field}" for field in default_fields])
            else:
                # Use specified fields
                qualified_fields = []
                main_entity = query_structure.entities[0]
                
                for field in query_structure.fields:
                    if '.' not in field:  # Add table qualifier if not present
                        qualified_fields.append(f"{main_entity}.{field}")
                    else:
                        qualified_fields.append(field)
                
                fields_str = ', '.join(qualified_fields)
            
            return f"SELECT {fields_str}"
    
    def _build_from_clause(self, query_structure: QueryStructure) -> str:
        """Build FROM clause"""
        main_entity = query_structure.entities[0]
        return f"FROM {main_entity}"
    
    def _build_join_clause(self, query_structure: QueryStructure) -> str:
        """Build JOIN clauses"""
        if not query_structure.joins:
            return ""
        
        join_clauses = []
        for join in query_structure.joins:
            join_type = join.get('type', 'LEFT JOIN')
            condition = join.get('condition', '')
            join_clauses.append(f"{join_type} {condition}")
        
        return '\n'.join(join_clauses)
    
    def _build_where_clause(self, query_structure: QueryStructure) -> str:
        """Build WHERE clause"""
        conditions = []
        
        # Add regular filters
        for filter_item in query_structure.filters:
            condition = self._build_filter_condition(filter_item, query_structure.entities[0])
            if condition:
                conditions.append(condition)
        
        # Add date filters
        for date_filter in query_structure.date_filters:
            condition = self._build_date_condition(date_filter, query_structure.entities[0])
            if condition:
                conditions.append(condition)
        
        if conditions:
            return f"WHERE {' AND '.join(conditions)}"
        
        return ""
    
    def _build_filter_condition(self, filter_item: Dict, main_entity: str) -> str:
        """Build individual filter condition"""
        
        filter_type = filter_item.get('type')
        
        if filter_type == 'comparison':
            operator = filter_item['operator']
            value = filter_item['value']
            field = filter_item.get('field', 'name')  # Default field
            
            # Add table qualifier
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            if isinstance(value, str):
                return f"{field} {operator} '{value}'"
            else:
                return f"{field} {operator} {value}"
        
        elif filter_type == 'range':
            field = filter_item.get('field', 'totalamount')
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            value1 = filter_item['value1']
            value2 = filter_item['value2']
            return f"{field} BETWEEN {value1} AND {value2}"
        
        elif filter_type == 'text':
            field = filter_item.get('field', 'name')
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            value = filter_item['value']
            return f"{field} LIKE '{value}'"
        
        elif filter_type == 'status':
            field = filter_item.get('field', 'statecode')
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            value = filter_item['value']
            return f"{field} = {value}"
        
        elif filter_type == 'location':
            field = filter_item.get('field', 'address1_city')
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            value = filter_item['value']
            return f"{field} = '{value}'"
        
        return ""
    
    def _build_date_condition(self, date_filter: Dict, main_entity: str) -> str:
        """Build date filter condition"""
        
        field = date_filter.get('field', 'createdon')
        if '.' not in field:
            field = f"{main_entity}.{field}"
        
        if date_filter['type'] == 'date_range':
            start_date = date_filter['start_date']
            end_date = date_filter['end_date']
            return f"{field} BETWEEN '{start_date}' AND '{end_date}'"
        
        return ""
    
    def _build_group_by_clause(self, query_structure: QueryStructure) -> str:
        """Build GROUP BY clause"""
        if not query_structure.grouping:
            return ""
        
        group_fields = []
        main_entity = query_structure.entities[0]
        
        for field in query_structure.grouping:
            if '.' not in field:
                field = f"{main_entity}.{field}"
            group_fields.append(field)
        
        return f"GROUP BY {', '.join(group_fields)}"
    
    def _build_having_clause(self, query_structure: QueryStructure) -> str:
        """Build HAVING clause (for aggregation filters)"""
        # This would be implemented for more complex aggregation filtering
        return ""
    
    def _build_order_by_clause(self, query_structure: QueryStructure) -> str:
        """Build ORDER BY clause"""
        if not query_structure.sorting:
            return ""
        
        order_fields = []
        main_entity = query_structure.entities[0]
        
        for sort_item in query_structure.sorting:
            field = sort_item['field']
            direction = sort_item['direction']
            
            if '.' not in field:
                field = f"{main_entity}.{field}"
            
            order_fields.append(f"{field} {direction}")
        
        return f"ORDER BY {', '.join(order_fields)}"
    
    def _build_limit_clause(self, query_structure: QueryStructure) -> str:
        """Build LIMIT/TOP clause"""
        if query_structure.limit:
            # SQL Server uses TOP instead of LIMIT
            return f"-- Note: Add TOP {query_structure.limit} after SELECT for SQL Server"
        
        return ""
    
    def _get_entity_default_fields(self, entity: str) -> List[str]:
        """Get default fields for an entity"""
        
        default_fields = {
            'account': ['accountid', 'name', 'telephone1', 'emailaddress1', 'address1_city', 'statecode'],
            'contact': ['contactid', 'fullname', 'emailaddress1', 'jobtitle', 'telephone1', 'statecode'],
            'invoice': ['invoiceid', 'invoicenumber', 'totalamount', 'invoicedate', 'statecode'],
            'product': ['productid', 'name', 'productnumber', 'price', 'statecode'],
            'opportunity': ['opportunityid', 'name', 'estimatedvalue', 'estimatedclosedate', 'statecode'],
            'lead': ['leadid', 'fullname', 'companyname', 'emailaddress1', 'telephone1', 'statecode'],
            'incident': ['incidentid', 'title', 'createdon', 'statecode', 'prioritycode']
        }
        
        return default_fields.get(entity, ['*'])
    
    def _format_sql(self, sql: str) -> str:
        """Format SQL for better readability"""
        try:
            # Use sqlparse to format the SQL
            formatted = sqlparse.format(
                sql,
                reindent=True,
                keyword_case='upper',
                identifier_case='lower',
                strip_comments=False,
                use_space_around_operators=True
            )
            return formatted
        except Exception:
            # If formatting fails, return original SQL
            return sql
    
    def _validate_sql(self, sql: str) -> bool:
        """Basic SQL validation"""
        try:
            # Parse SQL to check for syntax errors
            parsed = sqlparse.parse(sql)
            
            if not parsed:
                raise ValueError("Invalid SQL syntax")
            
            # Check for potential SQL injection patterns
            dangerous_patterns = [
                r';\s*(drop|delete|truncate|alter|create)\s+',
                r'union\s+select',
                r'--\s*\w',
                r'/\*.*\*/',
                r'xp_cmdshell',
                r'sp_executesql'
            ]
            
            sql_lower = sql.lower()
            for pattern in dangerous_patterns:
                if re.search(pattern, sql_lower):
                    raise ValueError(f"Potentially dangerous SQL pattern detected: {pattern}")
            
            return True
            
        except Exception as e:
            raise ValueError(f"SQL validation failed: {str(e)}")
    
    def optimize_query(self, sql: str) -> str:
        """Apply basic query optimizations"""
        
        # Add common optimizations
        optimizations = []
        
        # Suggest indexes for WHERE clauses
        where_match = re.search(r'WHERE\s+(.+?)(?:\s+GROUP\s+BY|\s+ORDER\s+BY|\s*$)', sql, re.IGNORECASE | re.DOTALL)
        if where_match:
            where_clause = where_match.group(1)
            # Extract field names from WHERE clause
            field_matches = re.findall(r'(\w+\.\w+)\s*[=<>]', where_clause)
            if field_matches:
                optimizations.append(f"-- Consider adding indexes on: {', '.join(set(field_matches))}")
        
        # Add optimization comments
        if optimizations:
            return '\n'.join(optimizations) + '\n\n' + sql
        
        return sql
    
    def explain_query(self, query_structure: QueryStructure) -> Dict[str, Any]:
        """Generate explanation of what the query does"""
        
        explanation = {
            'summary': '',
            'entities': query_structure.entities,
            'fields': query_structure.fields,
            'filters_count': len(query_structure.filters) + len(query_structure.date_filters),
            'has_aggregation': len(query_structure.aggregations) > 0,
            'has_sorting': len(query_structure.sorting) > 0,
            'has_limit': query_structure.limit is not None,
            'estimated_complexity': 'low'
        }
        
        # Generate summary
        if query_structure.aggregations:
            agg_types = [agg['function'] for agg in query_structure.aggregations]
            explanation['summary'] = f"Aggregation query using {', '.join(agg_types)} on {', '.join(query_structure.entities)}"
        else:
            explanation['summary'] = f"Data retrieval query from {', '.join(query_structure.entities)}"
        
        # Estimate complexity
        complexity_score = 0
        complexity_score += len(query_structure.entities) * 2
        complexity_score += len(query_structure.joins) * 3
        complexity_score += len(query_structure.filters) * 1
        complexity_score += len(query_structure.aggregations) * 2
        
        if complexity_score <= 5:
            explanation['estimated_complexity'] = 'low'
        elif complexity_score <= 15:
            explanation['estimated_complexity'] = 'medium'
        else:
            explanation['estimated_complexity'] = 'high'
        
        return explanation
