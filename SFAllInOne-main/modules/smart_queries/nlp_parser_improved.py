"""
Improved NLP Parser for converting natural language to SOQL query components.
Uses local NLP libraries for privacy and cost reasons.
"""

import re
import nltk
import numpy as np
import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Set
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from .schema_service_improved import SchemaService

# Ensure NLTK resources are downloaded
import os
import ssl

# Try to create an unverified HTTPS context to avoid SSL certificate issues
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

# Download required packages
print("Checking NLTK data...")
for package in ['punkt', 'stopwords', 'wordnet']:
    try:
        if package == 'wordnet':
            # Special handling for wordnet
            from nltk.corpus import wordnet
            # Try to use wordnet to verify it's working
            synsets = wordnet.synsets('test')
            print(f"NLTK package '{package}' is available.")
        else:
            # For other packages
            resource_path = f"{'tokenizers' if package == 'punkt' else 'corpora'}/{package}"
            nltk.data.find(resource_path)
            print(f"NLTK package '{package}' is available.")
    except (LookupError, ImportError) as e:
        print(f"Downloading NLTK package '{package}'...")
        nltk.download(package)
        print(f"Downloaded NLTK package '{package}'.")

# Initialize lemmatizer outside the class to catch any errors early
try:
    from nltk.stem import WordNetLemmatizer
    lemmatizer = WordNetLemmatizer()
    lemmatizer.lemmatize('testing')
    print("WordNet lemmatizer is working correctly.")
except Exception as e:
    print(f"Warning: WordNet lemmatizer initialization failed: {e}")
    print("Falling back to simple lemmatization.")
    
    # Define a simple fallback lemmatizer
    class SimpleWordNetLemmatizer:
        def lemmatize(self, word, pos=None):
            # Very simple lemmatization rules
            if word.endswith('s') and not word.endswith('ss'):
                return word[:-1]
            if word.endswith('ing'):
                return word[:-3]
            if word.endswith('ed'):
                return word[:-2]
            return word
    
    # Replace the WordNetLemmatizer with our simple version
    WordNetLemmatizer = SimpleWordNetLemmatizer

class NLPParser:
    """Parser for converting natural language to SOQL query components."""
    
    def __init__(self, schema_service):
        """Initialize the NLP parser with a schema service."""
        self.schema_service = schema_service
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        
        # Path for query history
        self.history_file = "query_history.json"
        self.query_history = self._load_query_history()
        
        # Common query patterns
        self.query_patterns = {
            'list_all': [
                r'(?:show|list|get|find|display|give me|return)(?:\s+me)?(?:\s+all)?\s+(\w+)',
                r'all\s+(\w+)',
                r'(\w+)(?:\s+list)?',
                r'show\s+me\s+all\s+(\w+)'  # Explicit pattern for 'show me all X'
            ],
            'filter_by_id': [
                r'(?:with|where|having|for)?\s+(?:id|identifier)(?:\s+(?:is|=|equal to|equals|of))?\s+[\'"]?([a-zA-Z0-9]+)[\'"]?',
                r'id\s*[=:]\s*[\'"]?([a-zA-Z0-9]+)[\'"]?'
            ],
            'filter_by_name': [
                r'(?:with|where|having|for)?\s+(?:name)(?:\s+(?:is|=|equal to|equals|of|like|contains))?\s+[\'"]?([a-zA-Z0-9\s]+)[\'"]?',
                r'name\s*[=:]\s*[\'"]?([a-zA-Z0-9\s]+)[\'"]?',
                r'named\s+[\'"]?([a-zA-Z0-9\s]+)[\'"]?',
                r'with\s+name\s+([a-zA-Z0-9\s]+)',
                r'where\s+name\s+(?:is|=|contains|like)?\s+([a-zA-Z0-9\s]+)'
            ],
            'related_records': [
                # Pattern for "named" queries with quotes
                r'(?:get|find|show|list|display)(?:\s+all)?\s+(\w+)\s+(?:for|of)\s+(?:the\s+)?(\w+)\s+named\s+[\'"]([^\'"]*)[\'"?]',
                r'(\w+)\s+(?:for|of)\s+(?:the\s+)?(\w+)\s+(?:named|called)\s+[\'"]([^\'"]*)[\'"?]',
                # Pattern for "named" queries without quotes (captures until end of string)
                r'(?:get|find|show|list|display)(?:\s+all)?\s+(\w+)\s+(?:for|of)\s+(?:the\s+)?(\w+)\s+named\s+([a-zA-Z0-9\s]+?)\s*$',
                r'(\w+)\s+(?:for|of)\s+(?:the\s+)?(\w+)\s+(?:named|called)\s+([a-zA-Z0-9\s]+?)\s*$',
                # Pattern for ID-based queries
                r'(?:get|find|show|list|display)(?:\s+all)?\s+(\w+)\s+(?:for|of|related to|under|belonging to)\s+(?:the\s+)?(\w+)\s+(?:with\s+)?(?:id|identifier)?\s*[=:]?\s*[\'"?]?([a-zA-Z0-9]{15,18})[\'"?]?',
                r'(\w+)\s+(?:of|for|under|belonging to)\s+(?:the\s+)?(\w+)\s+(?:with\s+)?(?:id|identifier)?\s*[=:]?\s*[\'"?]?([a-zA-Z0-9]{15,18})[\'"?]?'
            ],
            'object_details': [
                r'(?:details|information|data|details about|info about)(?:\s+for)?\s+(\w+)(?:\s+with)?\s+(?:id|identifier)?\s*[=:]?\s*[\'"]?([a-zA-Z0-9]+)[\'"]?',
                r'(\w+)(?:\s+details|information|data)(?:\s+with)?\s+(?:id|identifier)?\s*[=:]?\s*[\'"]?([a-zA-Z0-9]+)[\'"]?',
                r'(?:details|information|data|details about|info about)(?:\s+for)?\s+(\w+)(?:\s+named|called)?\s+[\'"]?([a-zA-Z0-9\s]+)[\'"]?'
            ]
        }
        
        # Common field mappings
        self.common_fields = {
            'account': ['id', 'name', 'type', 'industry', 'phone', 'website', 'billingaddress', 'shippingaddress'],
            'contact': ['id', 'name', 'firstname', 'lastname', 'email', 'phone', 'title', 'mailingaddress'],
            'opportunity': ['id', 'name', 'stagename', 'amount', 'closedate', 'probability'],
            'lead': ['id', 'name', 'company', 'status', 'email', 'phone'],
            'case': ['id', 'casenumber', 'subject', 'status', 'priority', 'description']
        }
        
        # Example queries - can be customized for specific sandboxes
        self.example_queries = [
            # Account queries
            "Show me all accounts",
            "Find accounts with annual revenue greater than 1000000",
            "Show me accounts with name Burlington",
            "Get accounts created this year",
            "List accounts with type Customer",
            
            # Contact queries
            "Find contacts with email containing 'example.com'",
            "Show contacts for account named Acme",
            "Get contacts with phone numbers",
            "Find contacts created last month",
            "Show me contacts with title Manager",
            
            # Opportunity queries
            "Get opportunities with amount greater than 10000",
            "Show me opportunities closing this month",
            "Find opportunities with stage Closed Won",
            "List opportunities with probability greater than 75",
            "Show opportunities created this quarter",
            
            # Lead queries
            "Find leads with status Open",
            "Show leads with rating Hot",
            "Get leads from California",
            "Find leads created today",
            
            # Case queries
            "List cases with priority High",
            "Show cases with status New",
            "Find cases created this week",
            "Get cases with origin Email",
            
            # User and Task queries
            "Show me all active users",
            "Find tasks due this week"
        ]
        
        # Common object mappings for natural language processing
        self.common_object_mappings = {
            'account': ['account', 'accounts', 'acct', 'accts', 'customer', 'customers'],
            'contact': ['contact', 'contacts', 'person', 'people', 'individual', 'individuals'],
            'opportunity': ['opportunity', 'opportunities', 'opp', 'opps', 'deal', 'deals', 'sale', 'sales'],
            'lead': ['lead', 'leads', 'prospect', 'prospects'],
            'case': ['case', 'cases', 'ticket', 'tickets', 'support case', 'support cases'],
            'user': ['user', 'users', 'personnel', 'employee', 'employees'],
            'task': ['task', 'tasks', 'todo', 'to-do', 'action item', 'action items'],
            'event': ['event', 'events', 'meeting', 'meetings', 'appointment', 'appointments', 'calendar event'],
            'campaign': ['campaign', 'campaigns', 'marketing campaign', 'email campaign'],
            'contract': ['contract', 'contracts', 'agreement', 'agreements']
        }
    
    def _load_query_history(self):
        """Load query history from file"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading query history: {e}")
                return []
        return []
    
    def save_query_history(self, query, result):
        """Save successful query to history"""
        if result.get('success', False):
            timestamp = datetime.now().isoformat()
            entry = {
                'timestamp': timestamp,
                'query': query,
                'soql': result.get('soql', ''),
                'object': result.get('parsed_components', {}).get('object', ''),
                'total_size': result.get('total_size', 0)
            }
            
            # Add to history and keep only the last 50 queries
            self.query_history.append(entry)
            self.query_history = self.query_history[-50:]
            
            # Save to file
            try:
                with open(self.history_file, 'w') as f:
                    json.dump(self.query_history, f)
            except Exception as e:
                print(f"Error saving query history: {e}")
    
    def get_example_queries(self):
        """Get example queries including history"""
        # Combine predefined examples with recent history
        recent_queries = [entry['query'] for entry in sorted(
            self.query_history, 
            key=lambda x: x['timestamp'], 
            reverse=True
        )[:5]]
        
        # Remove duplicates while preserving order
        all_queries = []
        for query in self.example_queries + recent_queries:
            if query not in all_queries:
                all_queries.append(query)
        
        return all_queries[:25]  # Return at most 25 examples
    
    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text by tokenizing, removing stop words, and lemmatizing."""
        # Lowercase and tokenize using a simple approach that doesn't require punkt_tab
        try:
            # Try the standard tokenizer first
            tokens = word_tokenize(text.lower())
        except LookupError:
            # Fall back to simple tokenization if NLTK resources are missing
            print("Using simple tokenization as fallback")
            # Simple tokenization by splitting on spaces and removing punctuation
            text = text.lower()
            # Replace punctuation with spaces
            for char in '.,;:!?()[]{}"\'':
                text = text.replace(char, ' ')
            tokens = text.split()
        
        # Remove stop words and punctuation
        tokens = [t for t in tokens if t not in self.stop_words and t.isalnum()]
        
        # Lemmatize
        tokens = [self.lemmatizer.lemmatize(t) for t in tokens]
        
        return tokens
    
    def singularize(self, word: str) -> str:
        """Simple function to convert plural to singular form"""
        if word.endswith('ies'):
            return word[:-3] + 'y'
        elif word.endswith('es'):
            return word[:-2]
        elif word.endswith('s') and not word.endswith('ss'):
            return word[:-1]
        return word
    
    def extract_query_components(self, query: str) -> Dict[str, Any]:
        """Extract SOQL query components from natural language query."""
        components = {
            'object': None,
            'fields': [],
            'where_conditions': [],
            'related_object': None,
            'related_fields': [],
            'order_by': None,
            'limit': None,
            'query_type': 'list'  # Default query type
        }
        
        # Debug information
        print(f"\nDEBUG - Processing query: '{query}'")
        
        # First, try to find the object in the query
        # This helps with pattern matching later
        object_found = self._find_object_in_query(query)
        if object_found:
            components['object'] = object_found
            print(f"DEBUG - Found object in query: {object_found}")
        
        # Try pattern matching
        pattern_match = self._match_patterns(query)
        if pattern_match:
            print(f"DEBUG - Pattern match successful: {pattern_match}")
            
            # Merge the pattern match results
            if 'where_conditions' in pattern_match and pattern_match['where_conditions']:
                if 'where_conditions' not in components:
                    components['where_conditions'] = []
                components['where_conditions'].extend(pattern_match['where_conditions'])
                print(f"DEBUG - Added conditions from pattern match: {pattern_match['where_conditions']}")
            
            # Update other components from pattern match
            for key, value in pattern_match.items():
                if key != 'where_conditions':
                    components[key] = value
            
            # Extract additional conditions from the query ONLY if it's not a relationship query
            # For relationship queries, the pattern match already handled the conditions correctly
            if 'object' in components and components['object'] and pattern_match.get('query_type') != 'related':
                conditions = self._extract_conditions(query, components['object'])
                if conditions:
                    if 'where_conditions' not in components:
                        components['where_conditions'] = []
                    components['where_conditions'].extend(conditions)
                    print(f"DEBUG - Added conditions from extraction: {conditions}")
            elif pattern_match.get('query_type') == 'related':
                print(f"DEBUG - Skipping condition extraction for relationship query")
        
        # If pattern matching fails, use more general NLP approach
        else:
            tokens = self.preprocess_text(query)
            print(f"DEBUG - Preprocessed tokens: {tokens}")
            
            # Extract object if not already found
            if not components['object']:
                for token in tokens:
                    obj = self.schema_service.find_object(token)
                    if obj:
                        components['object'] = obj['name']
                        print(f"DEBUG - Found object from tokens: {obj['name']}")
                        break
                        
                    # Try singular form if not found
                    singular = self.singularize(token)
                    if singular != token:
                        obj = self.schema_service.find_object(singular)
                        if obj:
                            components['object'] = obj['name']
                            print(f"DEBUG - Found object from singularized token: {obj['name']}")
                            break
            
            # If we found an object, try to extract fields and conditions
            if components['object']:
                # Extract fields
                fields = self._extract_fields(query, components['object'])
                if fields:
                    components['fields'] = fields
                else:
                    # If no specific fields mentioned, use common fields for the object
                    obj_name = components['object'].lower()
                    if obj_name in self.common_fields:
                        components['fields'] = self.common_fields[obj_name]
                    else:
                        components['fields'] = ['Id', 'Name']  # Default fields
                
                # Extract conditions
                conditions = self._extract_conditions(query, components['object'])
                if conditions:
                    components['where_conditions'] = conditions
                
                # Extract related object
                related_obj = self._extract_related_object(query, components['object'])
                if related_obj:
                    components['related_object'] = related_obj
                    
                    # Extract related fields
                    related_fields = self._extract_fields(query, related_obj)
                    if related_fields:
                        components['related_fields'] = related_fields
                    else:
                        # Use default fields for related object
                        rel_obj_name = related_obj.lower()
                        if rel_obj_name in self.common_fields:
                            components['related_fields'] = self.common_fields[rel_obj_name]
                        else:
                            components['related_fields'] = ['Id', 'Name']
        
        # Ensure conditions are properly extracted and included in the result
        if 'where_conditions' not in components:
            components['where_conditions'] = []
        
        return components
    
    def _get_field_info(self, field_term: str, object_name: str) -> dict:
        """Get field information from schema service.
        
        Args:
            field_term: The field name or label to look up
            object_name: The name of the object the field belongs to
            
        Returns:
            dict: Field information with default values if not found
        """
        # Default field info for when we can't find the field
        default_field_info = {
            'name': field_term.title(),
            'label': field_term.title(),
            'type': 'string',
            'referenceTo': None,
            'nillable': True,
            'updateable': True,
            'createable': True,
            'unique': False,
            'length': 255
        }
        
        # If schema service is not available, return default
        if not hasattr(self.schema_service, 'fields_cache'):
            print(f"WARNING: No fields_cache found in schema service")
            return default_field_info
            
        object_name_lower = object_name.lower()
        
        # If object not in cache, return default
        if object_name_lower not in self.schema_service.fields_cache:
            print(f"WARNING: No fields found for object: {object_name}")
            return default_field_info
            
        fields = self.schema_service.fields_cache[object_name_lower]
        field_term_lower = field_term.lower()
        
        # Handle different data structures - fields could be a list or a dict
        if isinstance(fields, dict):
            # If it's a dict, convert to list of field dicts
            fields = list(fields.values()) if fields else []
        
        # If fields is not a list or is empty, return default
        if not isinstance(fields, list) or not fields:
            print(f"WARNING: Invalid fields data for object: {object_name}")
            print(f"DEBUG - Fields type: {type(fields)}, Fields: {fields}")
            return default_field_info
        
        # First try exact match on field name
        for field in fields:
            if not isinstance(field, dict):
                continue
                
            if field.get('name', '').lower() == field_term_lower:
                return field
                
        # Then try exact match on label
        for field in fields:
            if not isinstance(field, dict):
                continue
                
            if field.get('label', '').lower() == field_term_lower:
                return field
        
        # Then try partial match on field name
        for field in fields:
            if not isinstance(field, dict):
                continue
                
            if field_term_lower in field.get('name', '').lower():
                return field
        
        # Finally try partial match on label
        for field in fields:
            if not isinstance(field, dict):
                continue
                
            if field_term_lower in field.get('label', '').lower():
                return field
        
        print(f"WARNING: Field '{field_term}' not found in object '{object_name}'. Using default field info.")
        return default_field_info
        
    def _find_object_in_query(self, query: str) -> Optional[str]:
        """Find object name in query, handling plural forms and common patterns."""
        if not hasattr(self, 'schema_service') or not hasattr(self.schema_service, 'objects_cache'):
            print("WARNING: Schema service or objects_cache not available")
            return None
            
        query_lower = query.lower().strip()
        
        # First, check common object mappings (e.g., 'accounts' -> 'Account')
        for obj_name, aliases in self.common_object_mappings.items():
            # Check if any alias matches a word in the query
            for alias in aliases:
                if f' {alias} ' in f' {query_lower} ':
                    # Check if the mapped object exists in the schema
                    if obj_name in self.schema_service.objects_cache:
                        return self.schema_service.objects_cache[obj_name]['name']
        
        # Then try exact matches in the schema
        for obj_name, obj_data in self.schema_service.objects_cache.items():
            # Check for exact match with word boundaries
            if f' {obj_name} ' in f' {query_lower} ':
                return obj_data['name']
            
            # Check for label match (e.g., 'account' for 'Account')
            if 'label' in obj_data and f' {obj_data["label"].lower()} ' in f' {query_lower} ':
                return obj_data['name']
        
        # Try to find by word boundaries and singular/plural forms
        words = query_lower.split()
        for word in words:
            # Clean the word (remove any non-alphanumeric characters)
            clean_word = ''.join(c for c in word if c.isalnum())
            if not clean_word or len(clean_word) < 3:  # Skip very short words
                continue
                
            # Check if the word is an object name
            if clean_word in self.schema_service.objects_cache:
                return self.schema_service.objects_cache[clean_word]['name']
            
            # Try singular form if not found
            singular = self.singularize(clean_word)
            if singular in self.schema_service.objects_cache:
                return self.schema_service.objects_cache[singular]['name']
        
        # If still not found, try partial matches (only for longer words)
        for word in words:
            clean_word = ''.join(c for c in word if c.isalnum())
            if len(clean_word) >= 4:  # Only consider words of 4+ characters for partial matches
                for obj_name, obj_data in self.schema_service.objects_cache.items():
                    if obj_name.startswith(clean_word) or clean_word in obj_name:
                        return obj_data['name']
        
        # As a last resort, check for common objects
        common_objects = ['account', 'contact', 'opportunity', 'lead', 'case']
        for obj_name in common_objects:
            if obj_name in query_lower and obj_name in self.schema_service.objects_cache:
                return self.schema_service.objects_cache[obj_name]['name']
                
        print(f"DEBUG - Could not find object in query: {query_lower}")
        print(f"DEBUG - Available objects: {list(self.schema_service.objects_cache.keys())[:10]}...")
        return None
    
    def _extract_conditions(self, query: str, object_name: str) -> List[Dict[str, str]]:
        """Extract where conditions for an object from the query."""
        conditions = []
        query_lower = query.lower()
        
        # Debug info
        print(f"DEBUG - Extracting conditions for object: {object_name}")
        print(f"DEBUG - Query: {query}")
        
        # Get fields from the schema service's cache
        object_name_lower = object_name.lower()
        if hasattr(self.schema_service, 'fields_cache') and object_name_lower in self.schema_service.fields_cache:
            object_fields = self.schema_service.fields_cache[object_name_lower]
            print(f"DEBUG - Found {len(object_fields)} fields for {object_name}")
        else:
            print(f"WARNING: No fields cache found for object: {object_name}")
            object_fields = {}
        
        # Define common patterns for field extraction
        patterns = [
            # Name patterns - handle 'with name X' or 'named X' first
            {
                'pattern': r'(?:with|where)\s+name\s+(?:is\s+)?(?:like\s+)?[\'"]([^\'"]+)[\'"]',
                'type': 'name'
            },
            {
                'pattern': r'(?:with|where)\s+name\s+(?:is\s+)?(?:like\s+)?(\w+)',
                'type': 'name'
            },
            {
                'pattern': r'(?:with|named|called|where name is|name=)\s*[\'"]([^\'"]+)[\'"]',
                'type': 'name'
            },
            
            # Email patterns - handle both quoted and unquoted emails
            # Pattern for quoted emails (higher priority) - captures email without quotes
            {
                'pattern': r'email\s+(?:containing|like|has|that contains?|is|=|equals?)\s+[\'"]([\'"\w\.\-]+@[\w\.\-]+\.[a-zA-Z]+)[\'"?]',
                'type': 'email'
            },
            # Pattern for unquoted emails
            {
                'pattern': r'email\s+(?:containing|like|has|that contains?)\s+([\w\.-]+@[\w\.-]+\.[a-zA-Z]+)',
                'type': 'email'
            },
            
            # Numeric comparisons - handle 'with field operator value' pattern
            {
                'pattern': r'(?:with|where|having|for)\s+(\w+)\s+(greater than|less than|equal to|at least|at most|more than|over|above|under|below|>=|<=|>|<|=|!=)\s+([\d,]+(?:\.\d+)?)',
                'type': 'numeric'
            },
            # Numeric comparisons - handle 'field operator value' pattern (without 'with')
            {
                'pattern': r'(\w+)\s+(?:is\s+)?(greater than|less than|equal to|at least|at most|more than|over|above|under|below|>=|<=|>|<|=|!=)\s+([\d,]+(?:\.\d+)?)',
                'type': 'numeric'
            },
            
            # Between patterns
            {
                'pattern': r'(\w+)\s+between\s+(\d[\d,]*\.?\d*)\s+and\s+(\d[\d,]*\.?\d*)',
                'type': 'between'
            },
            
            # Date patterns - handle various date expressions
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:on\s+)?today',
                'type': 'date_today'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:on\s+)?yesterday',
                'type': 'date_yesterday'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?this\s+month',
                'type': 'date_this_month'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?last\s+month',
                'type': 'date_last_month'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?this\s+week',
                'type': 'date_this_week'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?last\s+week',
                'type': 'date_last_week'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?this\s+year',
                'type': 'date_this_year'
            },
            {
                'pattern': r'(?:created|modified|updated|closed?|due)\s+(?:in\s+|during\s+)?this\s+quarter',
                'type': 'date_this_quarter'
            },
            {
                'pattern': r'(?:closing|closes?)\s+(?:in\s+|during\s+)?this\s+month',
                'type': 'closedate_this_month'
            },
            {
                'pattern': r'(?:closing|closes?)\s+(?:in\s+|during\s+)?this\s+quarter',
                'type': 'closedate_this_quarter'
            },
            
            # Field = value patterns
            {
                'pattern': r'(\w+)\s*=\s*[\'"]([^\'"]+)[\'"]',
                'type': 'field_value'
            },
            
            # Contains/LIKE patterns
            {
                'pattern': r'(\w+)\s+(?:contains?|like|matching|that contains?|with|has)\s+[\'"]([^\'"]+)[\'"]',
                'type': 'contains'
            },
            
            # With field patterns (generic)
            {
                'pattern': r'with\s+(\w+)(?:\s+(?:of|is|equals?|equal to|=|like|contains?|has))?\s+[\'"]([^\'"]+)[\'"](?=\s|$)',
                'type': 'with_field'
            },
            
            # Simple with pattern (e.g., "with name Burlington")
            {
                'pattern': r'with\s+(\w+)\s+([^\s\'"]+)',
                'type': 'with_field_simple'
            }
        ]
        
        def process_condition(match, condition_type, obj_name=object_name):
            """Process a matched condition based on its type"""
            nonlocal query, query_lower
            print(f"DEBUG - Processing {condition_type} condition for object: {obj_name}")
            
            if condition_type == 'email':
                email = match.group(1)
                print(f"DEBUG - Email condition - Captured email: {email}")
                return {
                    'field': 'Email',
                    'operator': 'LIKE',
                    'value': f"'%{email}%'",
                    'type': 'email'
                }
                
            elif condition_type == 'numeric':
                try:
                    field_term = match.group(1).lower().strip()
                    operator = match.group(2).strip().lower()
                    value = match.group(3).strip()
                    
                    print(f"DEBUG - Numeric condition - Field: {field_term}, Operator: {operator}, Value: {value}")
                    
                    # Map operator aliases to SOQL operators
                    operator_map = {
                        'greater than': '>',
                        'less than': '<',
                        'equal to': '=',
                        'at least': '>=',
                        'at most': '<=',
                        'more than': '>',
                        'over': '>',
                        'above': '>',
                        'under': '<',
                        'below': '<',
                        '>': '>',
                        '<': '<',
                        '>=': '>=',
                        '<=': '<=',
                        '=': '=',
                        '!=': '!='
                    }
                    
                    # Get the SOQL operator
                    soql_operator = operator_map.get(operator, '=')
                    
                    # Get field info with better error handling
                    try:
                        field_info = self._get_field_info(field_term, obj_name)
                        field_name = field_info.get('name', field_term.title())
                        field_type = field_info.get('type', 'string').lower()
                        
                        # Check if this is a numeric field type
                        is_numeric_field = field_type in ['double', 'currency', 'percent', 'int', 'integer', 'number']
                        
                        print(f"DEBUG - Field info - Name: {field_name}, Type: {field_type}, Is Numeric: {is_numeric_field}")
                    except Exception as e:
                        print(f"WARNING: Error getting field info for {field_term} in {obj_name}: {str(e)}")
                        field_name = field_term.title()
                        field_type = 'string'
                        is_numeric_field = field_term in ['amount', 'total', 'quantity', 'price', 'number', 'count']
                    
                    # For numeric fields or known numeric field names
                    if is_numeric_field:
                        try:
                            # Remove any non-numeric characters except decimal point and minus
                            clean_value = ''.join(c for c in value if c.isdigit() or c in '.-')
                            if not clean_value:  # If no digits found, use original value
                                clean_value = value
                                
                            # For numeric fields, we want to return the raw number (no quotes)
                            return {
                                'field': field_name,
                                'operator': soql_operator,
                                'value': clean_value,
                                'type': field_type if is_numeric_field else 'double'
                            }
                        except (ValueError, TypeError) as e:
                            print(f"WARNING: Could not convert {value} to number: {e}")
                            # Fall through to string comparison
                    
                    # Default to string comparison for non-numeric fields or if conversion failed
                    print(f"DEBUG - Using string comparison for field: {field_name}, value: {value}")
                    return {
                        'field': field_name,
                        'operator': 'LIKE' if soql_operator == '=' else soql_operator,
                        'value': value,  # Let SOQL builder handle the quoting
                        'type': field_type
                    }
                except Exception as e:
                    print(f"ERROR processing numeric condition: {str(e)}")
                    print(f"Match groups: {match.groups() if hasattr(match, 'groups') else 'No match groups'}")
                    return None
                    
            elif condition_type == 'between':
                field_term = match.group(1).lower().strip()
                value1 = match.group(2).strip().replace(',', '')
                value2 = match.group(3).strip().replace(',', '')
                
                field = self._get_field_info(field_term, obj_name)
                if field:
                    return {
                        'field': field['name'],
                        'operator': 'BETWEEN',
                        'value': f"{value1} AND {value2}",
                        'type': field.get('type', 'double')
                    }
                    
            elif condition_type == 'name':
                name = match.group(1)
                print(f"DEBUG - Processing name condition: {name}")
                return {
                    'field': 'Name',
                    'operator': 'LIKE',
                    'value': f"'%{name}%'",
                    'type': 'string'
                }
                
            elif condition_type == 'with_field_simple':
                field_term = match.group(1).lower().strip()
                value = match.group(2).strip()
                print(f"DEBUG - Processing simple with field: {field_term} = {value}")
                
                # Special handling for common fields
                if field_term == 'name':
                    return {
                        'field': 'Name',
                        'operator': 'LIKE',
                        'value': f"'%{value}%'",
                        'type': 'string'
                    }
                
                # For other fields, try to determine the field type
                field = self._get_field_info(field_term, obj_name)
                
                # Apply common field name corrections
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
                
                field_name = field_corrections.get(field_term, field_term.title())  # Apply correction or default to title case
                
                # Check if it's a known numeric field
                if field_term in ['amount', 'total', 'quantity', 'price', 'number', 'count']:
                    try:
                        # Remove any non-numeric characters except decimal point and minus
                        clean_value = ''.join(c for c in value if c.isdigit() or c in '.-')
                        numeric_value = float(clean_value)
                        return {
                            'field': field_name,
                            'operator': '=',
                            'value': str(numeric_value),
                            'type': 'double'
                        }
                    except (ValueError, TypeError):
                        pass
                
                # Default to string comparison
                return {
                    'field': field_name,
                    'operator': 'LIKE',
                    'value': f"'%{value}%'",
                    'type': 'string'
                }
                
            elif condition_type == 'field_value':
                field_term = match.group(1).lower().strip()
                value = match.group(2).strip()
                
                field = self._get_field_info(field_term, obj_name)
                if field:
                    return {
                        'field': field['name'],
                        'operator': '=',
                        'value': f"'{value}'",
                        'type': field.get('type', 'string')
                    }
                    
            elif condition_type == 'contains':
                field_term = match.group(1).lower().strip()
                value = match.group(2).strip()
                
                field = self._get_field_info(field_term, obj_name)
                if field:
                    return {
                        'field': field['name'],
                        'operator': 'LIKE',
                        'value': f"'%{value}%'",
                        'type': field.get('type', 'string')
                    }
            
            # Date processing conditions
            elif condition_type.startswith('date_'):
                # Extract the action from the matched text
                matched_text = match.group(0).lower()
                
                # Determine field based on the action word
                if 'created' in matched_text:
                    field_name = 'CreatedDate'
                elif 'modified' in matched_text or 'updated' in matched_text:
                    field_name = 'LastModifiedDate'
                elif 'closed' in matched_text:
                    field_name = 'ClosedDate'
                elif 'due' in matched_text:
                    field_name = 'DueDate'
                else:
                    field_name = 'CreatedDate'  # Default
                
                # Map date period to SOQL date literal
                date_map = {
                    'date_today': 'TODAY',
                    'date_yesterday': 'YESTERDAY', 
                    'date_this_week': 'THIS_WEEK',
                    'date_last_week': 'LAST_WEEK',
                    'date_this_month': 'THIS_MONTH',
                    'date_last_month': 'LAST_MONTH',
                    'date_this_quarter': 'THIS_QUARTER',
                    'date_this_year': 'THIS_YEAR'
                }
                
                soql_date = date_map.get(condition_type, 'TODAY')
                print(f"DEBUG - Date condition - Field: {field_name}, Date: {soql_date}")
                
                return {
                    'field': field_name,
                    'operator': '=',
                    'value': soql_date,
                    'type': 'date'
                }
            
            elif condition_type.startswith('closedate_'):
                # Handle specific close date patterns
                field_name = 'CloseDate'
                
                if condition_type == 'closedate_this_month':
                    soql_date = 'THIS_MONTH'
                elif condition_type == 'closedate_this_quarter':
                    soql_date = 'THIS_QUARTER'
                else:
                    soql_date = 'THIS_MONTH'  # Default
                
                print(f"DEBUG - CloseDate condition - Field: {field_name}, Date: {soql_date}")
                
                return {
                    'field': field_name,
                    'operator': '=',
                    'value': soql_date,
                    'type': 'date'
                }
                    
            elif condition_type == 'with_field':
                field_term = match.group(1).lower().strip()
                value = match.group(2).strip()
                
                field = self._get_field_info(field_term, obj_name)
                if field:
                    return {
                        'field': field['name'],
                        'operator': '=',
                        'value': f"'{value}'",
                        'type': field.get('type', 'string')
                    }
                    
            return None
        
        # Track which parts of the query we've already processed
        used_spans = set()
        conditions = []
        
        # Process each pattern in order of specificity
        for pattern_info in patterns:
            for match in re.finditer(pattern_info['pattern'], query, re.IGNORECASE):
                # Skip if this part of the query was already matched
                if any(s[0] <= match.start() < s[1] or s[0] < match.end() <= s[1] for s in used_spans):
                    continue
                
                # Process the match
                condition = process_condition(match, pattern_info['type'], object_name)
                if condition:
                    conditions.append(condition)
                    # Mark this span as used
                    used_spans.add(match.span())
                    continue  # Skip fallback processing if condition was successfully created
                
                # Fallback processing if process_condition returned None
                field_term = None
                value = None
                
                if len(match.groups()) >= 2:
                    # For most patterns, group 1 is field, group 2 is value
                    field_term = match.group(1).lower().strip() if match.group(1) else None
                    value = match.group(2).strip() if match.group(2) else None
                    
                    # For some patterns, the value might be in group 3
                    if not value and len(match.groups()) >= 3:
                        value = match.group(3).strip() if match.group(3) else None
                # Special case for named/called patterns where we don't have a field term
                elif len(match.groups()) == 1 and match.group(1):
                    field_term = 'name'
                    value = match.group(1).strip()
                
                if not field_term or not value:
                    continue
                
                # Find the actual field in the cache (case-insensitive)
                field = None
                if field_term:  # Only proceed if we have a field term
                    field_term_lower = field_term.lower()
                    
                    # First, try exact match (case-insensitive)
                    if field_term_lower in object_fields:
                        field = object_fields[field_term_lower].copy()  # Create a copy to avoid modifying the original
                        field['name'] = field['name']  # Use the correct case from the field definition
                    else:
                        # If no exact match, try matching against aliases
                        for field_name, field_data in object_fields.items():
                            aliases = [a.lower() for a in field_data.get('aliases', [])]
                            if field_term_lower in aliases or field_term_lower == field_name.lower():
                                field = field_data.copy()  # Create a copy to avoid modifying the original
                                field['name'] = field_data['name']  # Use the correct case from the field definition
                                if field and field.get('filterable', True):  # Only use filterable fields
                                    break
                    
                # Default operator
                operator = '='
                
                # Only proceed if we have a valid field
                if field is not None:
                    # Special handling for email fields
                    if field['name'].lower() == 'email' or field.get('type', '').lower() == 'email':
                        if any(word in match.re.pattern for word in ['contains?', 'like', 'matching']):
                            operator = 'LIKE'
                            if not value.startswith('%'):
                                value = f'%{value}'
                            if not value.endswith('%'):
                                value = f'{value}%'
                    # For other fields
                    elif any(word in match.re.pattern for word in ['contains?', 'like', 'matching']):
                        operator = 'LIKE'
                        if not value.startswith('%'):
                            value = f'%{value}'
                        if not value.endswith('%'):
                            value = f'{value}%'
                
                # Only add the condition if we have a valid field and value
                if field is not None and value is not None:
                    condition = {
                        'field': field['name'],
                        'operator': operator,
                        'value': value,
                        'type': field.get('type', 'string')
                    }
                    print(f"DEBUG - Adding condition: {condition}")
                    conditions.append(condition)
                else:
                    print(f"DEBUG - Skipping condition - field: {field is not None}, value: {value is not None}")
        
        # Handle priority terms (e.g., 'priority High' or 'high priority')
        priority_terms = {
            'high priority': 'High',
            'priority high': 'High',
            'medium priority': 'Medium',
            'priority medium': 'Medium',
            'low priority': 'Low',
            'priority low': 'Low'
        }
        
        # Check for priority patterns
        for term, priority_value in priority_terms.items():
            if term in query_lower:
                # Add priority condition
                conditions.append({
                    'field': 'Priority',
                    'operator': '=',
                    'value': f"{priority_value}",  # Don't add quotes here - they'll be added by the SOQL builder
                    'type': 'picklist'
                })
                print(f"DEBUG - Adding {term} condition")
                # Remove the term to prevent duplicate processing
                query_lower = query_lower.replace(term, '')
                
                # Only process the first matching priority term
                break
                
        # Handle status conditions (e.g., "status Open", "with status New")
        status_terms = ['status', 'with status', 'where status', 'that are', 'that is']
        status_pattern = r'(?:{})\s+([\w\s-]+)'.format('|'.join(status_terms))
        
        # Find all status matches in the original query (case-sensitive)
        for match in re.finditer(status_pattern, query, re.IGNORECASE):
            status_value = match.group(1).strip()
            if status_value:
                # Find the status field (case-insensitive)
                status_field = None
                for field_name, field_data in object_fields.items():
                    if field_name.lower() == 'status' or 'status' in [a.lower() for a in field_data.get('aliases', [])]:
                        status_field = field_data['name']
                        break
                
                if status_field:
                    # Get the actual status value from the original query to preserve case
                    original_status = query[match.start(1):match.end(1)].strip()
                    
                    # Map operator aliases to SOQL operators
                    operator_mapping = {
                        'greater than': '>',
                        'less than': '<',
                        'equal to': '=',
                        'at least': '>=',
                        'at most': '<=',
                        'more than': '>',
                        'over': '>',
                        'above': '>',
                        'under': '<',
                        'below': '<',
                        'between': 'BETWEEN',
                        'from': 'BETWEEN'  # For 'from X to Y' patterns
                    }
                    
                    # Handle special cases for common status values
                    status_mapping = {
                        'open': 'Open',
                        'closed': 'Closed',
                        'new': 'New',
                        'in progress': 'In Progress',
                        'closed - converted': 'Closed - Converted',
                        'closed - not converted': 'Closed - Not Converted'
                    }
                    
                    # Use mapped value if available, otherwise use the original with proper case
                    status_value = status_mapping.get(original_status.lower(), original_status)
                    
                    condition = {
                        'field': status_field,
                        'operator': '=',
                        'value': status_value,
                        'preserve_case': True  # Flag to indicate case should be preserved
                    }
                    print(f"DEBUG - Adding status condition: {condition}")
                    conditions.append(condition)
                else:
                    print(f"DEBUG - Status field not found in object {object_name}")
                
        # Debug: Print all conditions found
        if conditions:
            print(f"DEBUG - Found {len(conditions)} conditions: {conditions}")
        else:
            print("DEBUG - No conditions found in query")
        
        return conditions

    def _match_patterns(self, query: str) -> Optional[Dict[str, Any]]:
        """Match query against common patterns."""
        query = query.lower().strip()
        
        # Try list all pattern
        for pattern in self.query_patterns['list_all']:
            match = re.search(pattern, query)
            if match:
                obj_term = match.group(1)
                # Try both the term and its singular form
                obj = self.schema_service.find_object(obj_term)
                if not obj:
                    obj = self.schema_service.find_object(self.singularize(obj_term))
                
                if obj:
                    return {
                        'object': obj['name'],
                        'query_type': 'list',
                        'fields': self.common_fields.get(obj['name'].lower(), ['Id', 'Name'])
                    }
        
        # Try filter by name pattern - this is crucial for "accounts with name Burlington"
        for pattern in self.query_patterns['filter_by_name']:
            match = re.search(pattern, query)
            if match:
                # Find the object in the query
                object_name = self._find_object_in_query(query)
                if object_name:
                    return {
                        'object': object_name,
                        'query_type': 'detail',
                        'fields': self.common_fields.get(object_name.lower(), ['Id', 'Name']),
                        'where_conditions': [{'field': 'Name', 'operator': 'LIKE', 'value': f"%{match.group(1).strip()}%"}]
                    }
        
        # Try filter by ID pattern
        for pattern in self.query_patterns['filter_by_id']:
            match = re.search(pattern, query)
            if match:
                # Find the object in the query
                object_name = self._find_object_in_query(query)
                if object_name:
                    return {
                        'object': object_name,
                        'query_type': 'detail',
                        'fields': self.common_fields.get(object_name.lower(), ['Id', 'Name']),
                        'where_conditions': [{'field': 'Id', 'operator': '=', 'value': match.group(1)}]
                    }
        
        # Try related records pattern
        for pattern in self.query_patterns['related_records']:
            match = re.search(pattern, query)
            if match:
                child_obj_term = match.group(1)
                parent_obj_term = match.group(2)
                id_or_name = match.group(3)
                
                # Try both the term and its singular form
                child_obj = self.schema_service.find_object(child_obj_term)
                if not child_obj:
                    child_obj = self.schema_service.find_object(self.singularize(child_obj_term))
                
                parent_obj = self.schema_service.find_object(parent_obj_term)
                if not parent_obj:
                    parent_obj = self.schema_service.find_object(self.singularize(parent_obj_term))
                
                if child_obj and parent_obj:
                    # Find relationship between objects
                    relationship = self.schema_service.find_relationship(parent_obj['name'], child_obj['name'])
                    
                    if relationship:
                        # Check if it looks like an ID or a name
                        if re.match(r'^[a-zA-Z0-9]{15,18}$', id_or_name):
                            # It's an ID - filter by the relationship field
                            where_field = relationship['field']  # e.g., 'AccountId'
                            where_operator = '='
                            where_value = id_or_name
                        else:
                            # It's a name - filter by the parent object's Name field through the relationship
                            # Use dot notation to reference the parent object's Name field
                            # e.g., 'Account.Name' for contacts related to an account
                            relationship_name = relationship['field'].replace('Id', '')  # Remove 'Id' suffix
                            where_field = f"{relationship_name}.Name"  # e.g., 'Account.Name'
                            where_operator = 'LIKE'
                            where_value = f"%{id_or_name}%"
                        
                        return {
                            'object': child_obj['name'],
                            'query_type': 'related',
                            'fields': self.common_fields.get(child_obj['name'].lower(), ['Id', 'Name']),
                            'related_object': parent_obj['name'],
                            'relationship_name': relationship['name'],
                            'where_conditions': [{
                                'field': where_field,
                                'operator': where_operator,
                                'value': where_value
                            }]
                        }
        
        return None
