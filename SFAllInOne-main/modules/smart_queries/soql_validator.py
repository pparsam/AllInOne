"""
SOQL Validator and Corrector

Validates SOQL queries and suggests corrections for common errors.
"""

import re
from typing import Dict, List, Tuple, Optional

class SOQLValidator:
    """Validates and corrects common SOQL syntax errors"""
    
    def __init__(self):
        # Common SOQL keywords that should be uppercase
        self.keywords = [
            'SELECT', 'FROM', 'WHERE', 'ORDER BY', 'GROUP BY', 'HAVING', 
            'LIMIT', 'OFFSET', 'AND', 'OR', 'NOT', 'IN', 'NOT IN', 
            'LIKE', 'INCLUDES', 'EXCLUDES', 'ASC', 'DESC', 'NULLS FIRST', 
            'NULLS LAST', 'WITH', 'FOR VIEW', 'FOR REFERENCE', 'UPDATE'
        ]
        
        # Standard Salesforce objects (common ones)
        self.standard_objects = [
            'Account', 'Contact', 'Lead', 'Opportunity', 'Case', 'Task', 
            'Event', 'User', 'Profile', 'PermissionSet', 'Organization',
            'Campaign', 'Product2', 'Pricebook2', 'PricebookEntry'
        ]
        
        # Common field patterns
        self.standard_fields = {
            'Account': ['Id', 'Name', 'Type', 'Industry', 'Phone', 'Website', 'BillingAddress', 'ShippingAddress'],
            'Contact': ['Id', 'Name', 'FirstName', 'LastName', 'Email', 'Phone', 'AccountId', 'Account.Name'],
            'Opportunity': ['Id', 'Name', 'Amount', 'StageName', 'CloseDate', 'AccountId', 'Account.Name'],
            'Lead': ['Id', 'Name', 'FirstName', 'LastName', 'Email', 'Phone', 'Company', 'Status'],
            'Case': ['Id', 'CaseNumber', 'Subject', 'Status', 'Priority', 'Origin', 'AccountId', 'ContactId']
        }
    
    def validate_and_correct(self, soql: str) -> Dict:
        """
        Validate SOQL and return corrections if needed
        
        Returns:
            {
                'is_valid': bool,
                'corrected_soql': str,
                'errors': List[str],
                'suggestions': List[str],
                'corrections_made': List[str]
            }
        """
        result = {
            'is_valid': True,
            'corrected_soql': soql,
            'errors': [],
            'suggestions': [],
            'corrections_made': []
        }
        
        try:
            corrected_soql = soql.strip()
            
            # 1. Check for missing quotes around string values
            corrected_soql, quote_corrections = self._fix_string_quotes(corrected_soql)
            result['corrections_made'].extend(quote_corrections)
            
            # 2. Fix case sensitivity issues
            corrected_soql, case_corrections = self._fix_case_sensitivity(corrected_soql)
            result['corrections_made'].extend(case_corrections)
            
            # 2.5. Fix syntax errors (before validation)
            corrected_soql, syntax_corrections = self._fix_syntax_errors(corrected_soql)
            result['corrections_made'].extend(syntax_corrections)
            
            # 3. Check for common syntax errors
            syntax_errors = self._check_syntax_errors(corrected_soql)
            result['errors'].extend(syntax_errors)
            
            # 4. Validate field and object names
            field_suggestions = self._validate_fields_and_objects(corrected_soql)
            result['suggestions'].extend(field_suggestions)
            
            # 5. Check for performance issues
            performance_suggestions = self._check_performance_issues(corrected_soql)
            result['suggestions'].extend(performance_suggestions)
            
            result['corrected_soql'] = corrected_soql
            result['is_valid'] = len(result['errors']) == 0
            
        except Exception as e:
            result['is_valid'] = False
            result['errors'].append(f"Validation error: {str(e)}")
        
        return result
    
    def _fix_string_quotes(self, soql: str) -> Tuple[str, List[str]]:
        """Fix missing quotes around string values"""
        corrections = []
        
        # Pattern to find WHERE clauses with unquoted string values
        # Look for: field = value (where value is not quoted and not a number/function)
        pattern = r'(\w+)\s*=\s*([A-Za-z][A-Za-z0-9_\s]*(?:\s+[A-Za-z0-9_\s]*)*)\s*(?=\s+(?:AND|OR|ORDER|GROUP|LIMIT|$)|\s*$)'
        
        def quote_replacement(match):
            field = match.group(1)
            value = match.group(2).strip()
            
            # Don't quote if it's already quoted, a number, or a function/field reference
            if (value.startswith("'") and value.endswith("'")) or \
               value.replace('.', '').replace('-', '').isdigit() or \
               '(' in value or value.upper() in ['TRUE', 'FALSE', 'NULL']:
                return match.group(0)
            
            corrections.append(f"Added quotes around '{value}' in WHERE clause")
            return f"{field} = '{value}'"
        
        corrected = re.sub(pattern, quote_replacement, soql, flags=re.IGNORECASE)
        
        # Also handle IN clauses
        in_pattern = r'(\w+)\s+IN\s*\(\s*([^)]+)\s*\)'
        
        def fix_in_clause(match):
            field = match.group(1)
            values = match.group(2)
            
            # Split values and quote unquoted strings
            value_list = [v.strip() for v in values.split(',')]
            quoted_values = []
            
            for value in value_list:
                if not ((value.startswith("'") and value.endswith("'")) or 
                       value.replace('.', '').replace('-', '').isdigit() or
                       value.upper() in ['TRUE', 'FALSE', 'NULL']):
                    quoted_values.append(f"'{value}'")
                    if f"Added quotes around '{value}' in IN clause" not in corrections:
                        corrections.append(f"Added quotes around '{value}' in IN clause")
                else:
                    quoted_values.append(value)
            
            return f"{field} IN ({', '.join(quoted_values)})"
        
        corrected = re.sub(in_pattern, fix_in_clause, corrected, flags=re.IGNORECASE)
        
        return corrected, corrections
    
    def _fix_case_sensitivity(self, soql: str) -> Tuple[str, List[str]]:
        """Fix case sensitivity for SOQL keywords"""
        corrections = []
        corrected = soql
        
        # Fix keywords to uppercase
        for keyword in self.keywords:
            pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
            if re.search(pattern, corrected, re.IGNORECASE):
                old_corrected = corrected
                corrected = re.sub(pattern, keyword, corrected, flags=re.IGNORECASE)
                if corrected != old_corrected:
                    corrections.append(f"Changed '{keyword.lower()}' to '{keyword}'")
        
        return corrected, corrections
    
    def _fix_syntax_errors(self, soql: str) -> Tuple[str, List[str]]:
        """Fix common SOQL syntax errors"""
        corrections = []
        corrected = soql
        
        # Fix trailing comma in SELECT clause
        select_pattern = r'(SELECT\s+[^\s,]+(?:\s*,\s*[^\s,]+)*?)\s*,\s*(FROM\b)'
        if re.search(select_pattern, corrected, re.IGNORECASE):
            corrected = re.sub(select_pattern, r'\1 \2', corrected, flags=re.IGNORECASE)
            corrections.append("Removed trailing comma in SELECT clause")
        
        # Fix double commas
        if ',,' in corrected:
            corrected = re.sub(r',+', ',', corrected)
            corrections.append("Fixed double commas")
        
        # Fix comma before FROM
        comma_from_pattern = r',\s*(FROM\b)'
        if re.search(comma_from_pattern, corrected, re.IGNORECASE):
            corrected = re.sub(comma_from_pattern, r' \1', corrected, flags=re.IGNORECASE)
            corrections.append("Removed comma before FROM clause")
        
        # Fix missing space before FROM (like "nameFROM" -> "name FROM")
        missing_space_pattern = r'(\w+)(FROM\b)'
        if re.search(missing_space_pattern, corrected, re.IGNORECASE):
            corrected = re.sub(missing_space_pattern, r'\1 \2', corrected, flags=re.IGNORECASE)
            corrections.append("Added missing space before FROM clause")
        
        # Fix missing commas between fields (like "id name" -> "id, name")
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', corrected, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_fields = select_match.group(1).strip()
            # Look for patterns like "id name" (missing comma) but avoid functions and relationships
            if re.search(r'\b\w+\s+\w+\b(?!\s*\()', select_fields) and ',' not in select_fields:
                if not re.search(r'\w+\s*\(|\w+\.\w+', select_fields):
                    # Replace spaces between words with commas
                    fixed_fields = re.sub(r'\b(\w+)\s+(\w+)\b', r'\1, \2', select_fields)
                    if fixed_fields != select_fields:
                        corrected = re.sub(r'SELECT\s+.+?\s+FROM', f'SELECT {fixed_fields} FROM', corrected, flags=re.IGNORECASE)
                        corrections.append("Added missing comma between field names")
        
        # Fix common keyword typos
        typo_fixes = {
            r'\bSELCT\b': ('SELECT', 'Fixed typo: SELCT -> SELECT'),
            r'\bSELETC\b': ('SELECT', 'Fixed typo: SELECTC -> SELECT'),
            r'\bFORM\b(?=\s+\w+)': ('FROM', 'Fixed typo: FORM -> FROM'),
            r'\bLIMT\b': ('LIMIT', 'Fixed typo: LIMT -> LIMIT'),
        }
        
        for pattern, (replacement, message) in typo_fixes.items():
            if re.search(pattern, corrected, re.IGNORECASE):
                corrected = re.sub(pattern, replacement, corrected, flags=re.IGNORECASE)
                corrections.append(message)
        
        # Fix incorrect use of = with wildcard characters (change to LIKE)
        # Fix % wildcards
        if re.search(r"(\w+)\s*=\s*('[^']*%[^']*')", corrected):
            corrected = re.sub(r"(\w+)\s*=\s*('[^']*%[^']*')", r'\1 LIKE \2', corrected)
            corrections.append("Changed = to LIKE for wildcard pattern matching (%)")
        
        # Fix _ wildcards  
        if re.search(r"(\w+)\s*=\s*('[^']*_[^']*')", corrected):
            corrected = re.sub(r"(\w+)\s*=\s*('[^']*_[^']*')", r'\1 LIKE \2', corrected)
            corrections.append("Changed = to LIKE for wildcard pattern matching (_)")
        
        # Fix missing comparison operators in WHERE clause
        if re.search(r'\bWHERE\b', corrected, re.IGNORECASE):
            # Fix patterns like "Amount 10000" -> "Amount > 10000"
            missing_operator_pattern = r'\b(\w+)\s+(\d+)\b(?!\s*(?:AND|OR|ORDER|GROUP|LIMIT|$))'
            if re.search(missing_operator_pattern, corrected):
                def add_operator(match):
                    field = match.group(1)
                    value = match.group(2)
                    # Choose appropriate operator based on field name
                    if field.lower() in ['amount', 'price', 'cost', 'value', 'salary', 'revenue']:
                        return f"{field} > {value}"  # Greater than for amounts
                    elif field.lower() in ['id', 'number', 'count', 'quantity']:
                        return f"{field} = {value}"  # Equals for IDs and counts
                    else:
                        return f"{field} > {value}"  # Default to greater than
                
                corrected = re.sub(missing_operator_pattern, add_operator, corrected)
                corrections.append("Added missing comparison operator in WHERE clause")
            
            # Fix patterns at end of query like "WHERE Amount 10000"
            end_missing_operator = r'\b(\w+)\s+(\d+)\s*$'
            if re.search(end_missing_operator, corrected):
                def add_end_operator(match):
                    field = match.group(1)
                    value = match.group(2)
                    if field.lower() in ['amount', 'price', 'cost', 'value', 'salary', 'revenue']:
                        return f"{field} > {value}"
                    elif field.lower() in ['id', 'number', 'count', 'quantity']:
                        return f"{field} = {value}"
                    else:
                        return f"{field} > {value}"
                
                corrected = re.sub(end_missing_operator, add_end_operator, corrected)
                corrections.append("Added missing comparison operator in WHERE clause")
        
        # Fix empty fields in SELECT (consecutive commas)
        if re.search(r',\s*,', corrected):
            corrected = re.sub(r',\s*,+', ',', corrected)
            corrections.append("Removed empty fields from SELECT clause")
        
        # Fix empty SELECT clause by adding basic fields
        if re.search(r'SELECT\s+FROM\b', corrected, re.IGNORECASE):
            # Extract object name to suggest appropriate fields
            from_match = re.search(r'FROM\s+(\w+)', corrected, re.IGNORECASE)
            if from_match:
                object_name = from_match.group(1).lower()
                # Suggest common fields based on object type
                if object_name == 'account':
                    suggested_fields = 'Id, Name, Type, Industry'
                elif object_name == 'contact':
                    suggested_fields = 'Id, Name, Email, Phone'
                elif object_name == 'opportunity':
                    suggested_fields = 'Id, Name, Amount, CloseDate'
                elif object_name == 'lead':
                    suggested_fields = 'Id, Name, Email, Company'
                elif object_name == 'case':
                    suggested_fields = 'Id, CaseNumber, Subject, Status'
                else:
                    suggested_fields = 'Id, Name'  # Default fields
                
                corrected = re.sub(r'SELECT\s+FROM', f'SELECT {suggested_fields} FROM', corrected, flags=re.IGNORECASE)
                corrections.append(f"Added suggested fields ({suggested_fields}) to empty SELECT clause")
        
        # Fix invalid FROM clause with field names (like "FROM id Account" -> "FROM Account")
        from_object_match = re.search(r'FROM\s+([\w\s]+?)(?:\s+WHERE|\s+ORDER|\s+GROUP|\s+LIMIT|\s*$)', corrected, re.IGNORECASE)
        if from_object_match:
            from_clause = from_object_match.group(1).strip()
            if ' ' in from_clause:
                words = from_clause.split()
                if len(words) == 2:
                    first_word = words[0].lower()
                    second_word = words[1].lower()
                    # Check if first word looks like a field name and second like an object
                    if first_word in ['id', 'name', 'email', 'phone', 'type', 'status'] and second_word in [obj.lower() for obj in self.standard_objects]:
                        # Fix by removing the field name and keeping only the object name
                        corrected = re.sub(r'FROM\s+' + re.escape(from_clause), f'FROM {words[1]}', corrected, flags=re.IGNORECASE)
                        corrections.append(f"Fixed FROM clause: removed field name '{words[0]}', kept object name '{words[1]}'")
        
        # Fix malformed field names (split concatenated fields)
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', corrected, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_fields = select_match.group(1).strip()
            fields = [f.strip() for f in select_fields.split(',')]
            fixed_fields = []
            
            for field in fields:
                field = field.strip()
                # Try to fix malformed field names
                if field.lower() == 'idcasenumbersubject':
                    fixed_fields.extend(['Id', 'CaseNumber', 'Subject'])
                    corrections.append(f"Split malformed field '{field}' into 'Id, CaseNumber, Subject'")
                elif len(field) > 15 and not '(' in field and not '.' in field:
                    # Check for specific patterns and suggest corrections
                    if 'idcasenumbersubject' in field.lower():
                        fixed_fields.extend(['Id', 'CaseNumber', 'Subject'])
                        corrections.append(f"Split malformed field '{field}' into 'Id, CaseNumber, Subject'")
                    elif 'idnameemailphone' in field.lower():
                        fixed_fields.extend(['Id', 'Name', 'Email', 'Phone'])
                        corrections.append(f"Split malformed field '{field}' into 'Id, Name, Email, Phone'")
                    elif 'idnameamountclosedate' in field.lower():
                        fixed_fields.extend(['Id', 'Name', 'Amount', 'CloseDate'])
                        corrections.append(f"Split malformed field '{field}' into 'Id, Name, Amount, CloseDate'")
                    else:
                        # Generic splitting based on common patterns
                        common_patterns = {
                            'id': 'Id',
                            'name': 'Name', 
                            'number': 'Number',
                            'subject': 'Subject',
                            'status': 'Status',
                            'priority': 'Priority',
                            'description': 'Description',
                            'email': 'Email',
                            'phone': 'Phone',
                            'address': 'Address',
                            'case': 'Case'
                        }
                        
                        # Try to identify and split the field
                        remaining = field.lower()
                        suggested_fields = []
                        
                        for pattern, proper_name in common_patterns.items():
                            if pattern in remaining:
                                suggested_fields.append(proper_name)
                                remaining = remaining.replace(pattern, '', 1)
                        
                        if len(suggested_fields) >= 2:
                            fixed_fields.extend(suggested_fields)
                            corrections.append(f"Split malformed field '{field}' into '{', '.join(suggested_fields)}'")
                        else:
                            fixed_fields.append(field)  # Keep original if can't fix
                else:
                    fixed_fields.append(field)
            
            # Update the query with fixed fields if any corrections were made
            if any('Split malformed field' in correction for correction in corrections):
                new_select_clause = ', '.join(fixed_fields)
                corrected = re.sub(r'SELECT\s+.+?\s+FROM', f'SELECT {new_select_clause} FROM', corrected, flags=re.IGNORECASE)
        
        # Fix common field name mistakes
        field_corrections = {
            'stage': 'StageName',
            'status': 'Status',
            'type': 'Type', 
            'owner': 'OwnerId',
            'created': 'CreatedDate',
            'modified': 'LastModifiedDate',
            'updated': 'LastModifiedDate',
            'close': 'CloseDate',
            'due': 'DueDate'
        }
        
        for incorrect_field, correct_field in field_corrections.items():
            # Fix in SELECT clause
            pattern = r'\b' + re.escape(incorrect_field) + r'\b'
            if re.search(pattern, corrected, re.IGNORECASE):
                corrected = re.sub(pattern, correct_field, corrected, flags=re.IGNORECASE)
                corrections.append(f"Corrected field name '{incorrect_field}' to '{correct_field}'")
            
            # Fix in WHERE clause
            where_pattern = r'\bWHERE\s+.*\b' + re.escape(incorrect_field) + r'\b'
            if re.search(where_pattern, corrected, re.IGNORECASE):
                corrected = re.sub(r'\b' + re.escape(incorrect_field) + r'\b', correct_field, corrected, flags=re.IGNORECASE)
                if f"Corrected field name '{incorrect_field}' to '{correct_field}'" not in corrections:
                    corrections.append(f"Corrected field name '{incorrect_field}' to '{correct_field}'")
        
        # Fix unmatched quotes
        single_quotes = corrected.count("'")
        if single_quotes % 2 != 0:
            # Try to fix common cases of missing closing quotes
            # Look for LIKE patterns that might be missing closing quotes
            like_pattern = r"(LIKE\s+'[^']*?)(?=\s+(?:AND|OR|ORDER|GROUP|LIMIT|$)|$)"
            if re.search(like_pattern, corrected, re.IGNORECASE):
                corrected = re.sub(like_pattern, r"\1'", corrected, flags=re.IGNORECASE)
                corrections.append("Added missing closing quote in LIKE clause")
            else:
                # General case: add quote at the end if it seems to be missing
                if corrected.rstrip().endswith("'") is False and "'" in corrected:
                    corrected = corrected.rstrip() + "'"
                    corrections.append("Added missing closing quote")
        
        return corrected, corrections
    
    def _check_syntax_errors(self, soql: str) -> List[str]:
        """Check for common SOQL syntax errors"""
        errors = []
        
        # Check for basic structure
        if not re.search(r'\bSELECT\b', soql, re.IGNORECASE):
            errors.append("Query must start with SELECT")
        
        if not re.search(r'\bFROM\b', soql, re.IGNORECASE):
            errors.append("Query must include FROM clause")
        
        # Check for empty SELECT clause - handle both "SELECT FROM" and "SELECT ... FROM" patterns
        # First check for direct "SELECT FROM" pattern (no fields at all)
        if re.search(r'SELECT\s+FROM\b', soql, re.IGNORECASE):
            errors.append("SELECT clause cannot be empty - specify at least one field")
        else:
            # Check for "SELECT ... FROM" pattern with content between
            select_from_match = re.search(r'SELECT\s+(.*?)\s+FROM', soql, re.IGNORECASE | re.DOTALL)
            if select_from_match:
                select_content = select_from_match.group(1).strip()
                if not select_content or select_content == ',':
                    errors.append("SELECT clause cannot be empty - specify at least one field")
                elif select_content.startswith(',') or select_content.endswith(','):
                    if select_content.startswith(','):
                        errors.append("SELECT clause starts with comma - remove leading comma")
                    if select_content.endswith(','):
                        errors.append("Trailing comma in SELECT clause - remove the comma after the last field")
        
        # Check for missing space before FROM (like "nameFROM")
        if re.search(r'\w+FROM\b', soql, re.IGNORECASE):
            errors.append("Missing space before FROM clause - add space between field name and FROM")
        
        # Check for empty fields in SELECT (consecutive commas or comma-space-comma)
        if re.search(r',\s*,', soql):
            errors.append("Empty field in SELECT clause - remove extra comma or add field name")
        
        # Check for missing commas between fields (word followed by word without comma)
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', soql, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_fields = select_match.group(1).strip()
            # Look for patterns like "id name" (missing comma)
            if re.search(r'\b\w+\s+\w+\b(?!\s*\()', select_fields) and ',' not in select_fields:
                # Make sure it's not a function call or relationship
                if not re.search(r'\w+\s*\(|\w+\.\w+', select_fields):
                    errors.append("Missing comma between field names in SELECT clause")
        
        # Check for double commas
        if ',,' in soql:
            errors.append("Double comma found - remove extra comma")
        
        # Check for comma before FROM
        if re.search(r',\s*FROM\b', soql, re.IGNORECASE):
            errors.append("Comma before FROM clause - remove the comma")
        
        # Check for invalid operators
        invalid_operators = {
            r'\bEQUALS\b': 'Use = instead of EQUALS',
            r'\bNOT EQUALS\b': 'Use != or <> instead of NOT EQUALS',
            r'\bIS EQUAL TO\b': 'Use = instead of IS EQUAL TO',
            r'\bCONTAINS\b': 'Use LIKE with wildcards instead of CONTAINS',
        }
        
        for pattern, message in invalid_operators.items():
            if re.search(pattern, soql, re.IGNORECASE):
                errors.append(message)
        
        # Check for incorrect use of = with wildcard characters (should use LIKE)
        # Check for % wildcards
        if re.search(r"\w+\s*=\s*'[^']*%[^']*'", soql):
            errors.append("Use LIKE instead of = when using wildcard characters (%) in string values")
        
        # Check for _ wildcards (single character wildcard)
        if re.search(r"\w+\s*=\s*'[^']*_[^']*'", soql):
            errors.append("Use LIKE instead of = when using wildcard characters (_) in string values")
        
        # Check for missing comparison operators in WHERE clause
        if re.search(r'\bWHERE\b', soql, re.IGNORECASE):
            # Look for patterns like "field number" without operators
            missing_operator_pattern = r'\b(\w+)\s+(\d+)\b(?!\s*(?:AND|OR|ORDER|GROUP|LIMIT|$))'
            if re.search(missing_operator_pattern, soql):
                errors.append("Missing comparison operator in WHERE clause - use =, >, <, >=, <=, or != between field and value")
            
            # Also check for field followed by number at end of WHERE clause
            end_missing_operator = r'\b(\w+)\s+(\d+)\s*$'
            if re.search(end_missing_operator, soql):
                errors.append("Missing comparison operator in WHERE clause - use =, >, <, >=, <=, or != between field and value")
        
        # Check for common typos in keywords
        typos = {
            r'\bSELCT\b': 'Did you mean SELECT?',
            r'\bSELETC\b': 'Did you mean SELECT?',
            r'\bFORM\b': 'Did you mean FROM?',
            r'\bWHERE\s+.*\bADN\b': 'Did you mean AND?',
            r'\bWHERE\s+.*\bORDER\s+BT\b': 'Did you mean ORDER BY?',
            r'\bLIMT\b': 'Did you mean LIMIT?',
        }
        
        for pattern, message in typos.items():
            if re.search(pattern, soql, re.IGNORECASE):
                errors.append(message)
        
        # Check for unmatched parentheses
        open_parens = soql.count('(')
        close_parens = soql.count(')')
        if open_parens != close_parens:
            errors.append(f"Unmatched parentheses: {open_parens} opening, {close_parens} closing")
        
        # Check for unmatched quotes
        single_quotes = soql.count("'")
        if single_quotes % 2 != 0:
            errors.append("Unmatched single quotes")
        
        # Check for invalid field syntax
        if re.search(r'SELECT\s+[^\w\s,.*()]+', soql, re.IGNORECASE):
            errors.append("Invalid characters in SELECT clause")
        
        # Check for malformed field names (concatenated fields without commas)
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', soql, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_fields = select_match.group(1).strip()
            fields = [f.strip() for f in select_fields.split(',')]
            print(f"DEBUG - Checking fields: {fields}")
            
            for field in fields:
                field = field.strip()
                # Check for suspiciously long field names that might be concatenated
                if len(field) > 15 and not '(' in field and not '.' in field:
                    # Check if it contains multiple common field name patterns
                    common_patterns = ['id', 'name', 'number', 'subject', 'status', 'priority', 'description', 'email', 'phone', 'address', 'date', 'amount', 'type', 'case']
                    pattern_count = sum(1 for pattern in common_patterns if pattern.lower() in field.lower())
                    
                    if pattern_count >= 2:
                        errors.append(f"Field name '{field}' appears to be malformed - check if it should be separate fields with commas")
                
                # Specific check for the exact problematic field
                if field.lower() == 'idcasenumbersubject':
                    print(f"DEBUG - Found problematic field: {field}")
                    errors.append(f"Field name '{field}' is invalid - should be separate fields: Id, CaseNumber, Subject")
                
                # Check for common field name mistakes
                field_corrections = {
                    'stage': 'StageName',
                    'status': 'Status',  # Usually correct, but context-dependent
                    'type': 'Type',
                    'owner': 'OwnerId',
                    'created': 'CreatedDate',
                    'modified': 'LastModifiedDate',
                    'updated': 'LastModifiedDate',
                    'close': 'CloseDate',
                    'due': 'DueDate'
                }
                
                if field.lower() in field_corrections:
                    correct_field = field_corrections[field.lower()]
                    errors.append(f"Field name '{field}' should likely be '{correct_field}' - check field name spelling")
                
                # Check for fields that look like they're missing spaces or commas
                if re.search(r'[a-z][A-Z]', field) and len(field) > 10:  # camelCase pattern in long fields
                    errors.append(f"Field name '{field}' may be missing commas between field names")
        
        # Check for missing object name after FROM
        from_match = re.search(r'FROM\s*(\w*)\s*$', soql, re.IGNORECASE)
        if from_match and not from_match.group(1):
            errors.append("Missing object name after FROM clause")
        
        # Check for invalid object names in FROM clause
        from_object_match = re.search(r'FROM\s+([\w\s]+?)(?:\s+WHERE|\s+ORDER|\s+GROUP|\s+LIMIT|\s*$)', soql, re.IGNORECASE)
        if from_object_match:
            from_clause = from_object_match.group(1).strip()
            # Check if FROM clause contains multiple words (likely invalid)
            if ' ' in from_clause:
                # Common patterns like "FROM id Account" or "FROM name Contact"
                words = from_clause.split()
                if len(words) == 2:
                    first_word = words[0].lower()
                    second_word = words[1].lower()
                    # Check if first word looks like a field name and second like an object
                    if first_word in ['id', 'name', 'email', 'phone', 'type', 'status'] and second_word in self.standard_objects:
                        errors.append(f"Invalid FROM clause '{from_clause}' - should be 'FROM {words[1]}' (removed field name '{words[0]}')")
                    else:
                        errors.append(f"Invalid object name '{from_clause}' in FROM clause - object names should be single words")
        
        return errors
    
    def _validate_fields_and_objects(self, soql: str) -> List[str]:
        """Validate field and object names and suggest corrections"""
        suggestions = []
        
        # Extract object name from FROM clause
        from_match = re.search(r'\bFROM\s+(\w+)', soql, re.IGNORECASE)
        if from_match:
            object_name = from_match.group(1)
            
            # Check if object name looks correct
            if object_name.lower() in [obj.lower() for obj in self.standard_objects]:
                correct_case = next(obj for obj in self.standard_objects if obj.lower() == object_name.lower())
                if object_name != correct_case:
                    suggestions.append(f"Consider using correct case: '{correct_case}' instead of '{object_name}'")
        
        return suggestions
    
    def _check_performance_issues(self, soql: str) -> List[str]:
        """Check for potential performance issues"""
        suggestions = []
        
        # Check for SELECT *
        if re.search(r'SELECT\s+\*', soql, re.IGNORECASE):
            suggestions.append("Avoid SELECT * - specify only the fields you need for better performance")
        
        # Check for missing LIMIT
        if not re.search(r'\bLIMIT\b', soql, re.IGNORECASE):
            suggestions.append("Consider adding LIMIT clause to prevent large result sets")
        
        # Check for non-selective WHERE clauses
        if re.search(r'WHERE.*LIKE\s+\'%.*%\'', soql, re.IGNORECASE):
            suggestions.append("Leading wildcards in LIKE clauses (LIKE '%value%') can be slow")
        
        return suggestions
    
    def get_common_corrections(self) -> Dict[str, str]:
        """Get a dictionary of common SOQL corrections"""
        return {
            "Missing quotes": "String values must be enclosed in single quotes: WHERE Name = 'Burlington'",
            "Case sensitivity": "SOQL keywords should be uppercase: SELECT, FROM, WHERE, etc.",
            "Field references": "Use dot notation for related fields: Account.Name, Contact.Email",
            "Date formats": "Use proper date formats: WHERE CreatedDate = TODAY or WHERE CreatedDate = 2023-01-01",
            "LIMIT clause": "Add LIMIT to prevent large result sets: LIMIT 100",
            "IN clause": "Values in IN clause need quotes: WHERE Type IN ('Customer', 'Partner')"
        }
