"""
Natural Language Processing engine for converting user queries to structured data
"""

import re
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import json

# Optional NLTK imports with fallbacks
try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    from nltk.tag import pos_tag
    from nltk.chunk import ne_chunk
    
    # Download required NLTK data if not already present
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        try:
            nltk.download('punkt')
        except:
            pass
    
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        try:
            nltk.download('stopwords')
        except:
            pass
    
    try:
        nltk.data.find('taggers/averaged_perceptron_tagger')
    except LookupError:
        try:
            nltk.download('averaged_perceptron_tagger')
        except:
            pass
    
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    print("Warning: NLTK not available. Using basic text processing.")

from .schema_mapper import DynamicsSchemaMapper


class QueryStructure:
    """Represents a structured query parsed from natural language"""
    
    def __init__(self):
        self.entities = []  # Tables to query
        self.fields = []    # Fields to select
        self.filters = []   # WHERE conditions
        self.aggregations = []  # COUNT, SUM, AVG, etc.
        self.sorting = []   # ORDER BY
        self.grouping = []  # GROUP BY
        self.limit = None   # LIMIT/TOP
        self.joins = []     # JOIN conditions
        self.date_filters = []  # Special date-based filters
        
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'entities': self.entities,
            'fields': self.fields,
            'filters': self.filters,
            'aggregations': self.aggregations,
            'sorting': self.sorting,
            'grouping': self.grouping,
            'limit': self.limit,
            'joins': self.joins,
            'date_filters': self.date_filters
        }


class NLPProcessor:
    """Main NLP processing engine for query parsing"""
    
    def __init__(self, connection_id: Optional[int] = None):
        self.schema_mapper = DynamicsSchemaMapper(connection_id)
        
        # Initialize stop words
        if NLTK_AVAILABLE:
            try:
                self.stop_words = set(stopwords.words('english'))
            except:
                self.stop_words = self._get_basic_stop_words()
        else:
            self.stop_words = self._get_basic_stop_words()
        
        self._load_patterns()
    
    def _get_basic_stop_words(self):
        """Basic English stop words for when NLTK is not available"""
        return {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'will', 'with', 'the', 'this', 'but', 'they', 'have',
            'had', 'what', 'said', 'each', 'which', 'she', 'do', 'how', 'their',
            'if', 'up', 'out', 'many', 'then', 'them', 'these', 'so', 'some',
            'her', 'would', 'make', 'like', 'into', 'him', 'time', 'two', 'more',
            'go', 'no', 'way', 'could', 'my', 'than', 'first', 'been', 'call',
            'who', 'oil', 'sit', 'now', 'find', 'down', 'day', 'did', 'get',
            'come', 'made', 'may', 'part'
        }
    
    def _basic_tokenize(self, text: str) -> List[str]:
        """Basic tokenization when NLTK is not available"""
        # Simple word tokenization using regex
        tokens = re.findall(r'\b\w+\b', text.lower())
        return tokens
    
    def _basic_pos_tag(self, tokens: List[str]) -> List[Tuple[str, str]]:
        """Basic POS tagging when NLTK is not available"""
        # Very basic POS tagging - just identify plurals as potential entities
        pos_tags = []
        for token in tokens:
            if token.endswith('s') and len(token) > 3:
                pos_tags.append((token, 'NNS'))  # Plural noun
            elif len(token) > 2:
                pos_tags.append((token, 'NN'))   # Singular noun
            else:
                pos_tags.append((token, 'DT'))   # Determiner/other
        return pos_tags
    
    def _load_patterns(self):
        """Load regex patterns for various query components"""
        
        # Date patterns
        self.date_patterns = {
            'last_month': r'\b(?:last|previous)\s+month\b',
            'this_month': r'\bthis\s+month\b',
            'last_week': r'\b(?:last|previous)\s+week\b',
            'this_week': r'\bthis\s+week\b',
            'yesterday': r'\byesterday\b',
            'today': r'\btoday\b',
            'last_year': r'\b(?:last|previous)\s+year\b',
            'this_year': r'\bthis\s+year\b',
            'last_n_days': r'\b(?:last|previous)\s+(\d+)\s+days?\b',
            'last_n_months': r'\b(?:last|previous)\s+(\d+)\s+months?\b',
            'specific_date': r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
            'month_year': r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{4})\b'
        }
        
        # Aggregation patterns
        self.aggregation_patterns = {
            'count': r'\b(?:count|number|total|how many)\b',
            'sum': r'\b(?:sum|total|add up)\b',
            'average': r'\b(?:average|avg|mean)\b',
            'max': r'\b(?:maximum|max|highest|largest)\b',
            'min': r'\b(?:minimum|min|lowest|smallest)\b'
        }
        
        # Comparison patterns
        self.comparison_patterns = {
            'greater_than': r'\b(?:greater than|more than|above|over|>)\s*(\d+(?:\.\d+)?)\b',
            'less_than': r'\b(?:less than|under|below|<)\s*(\d+(?:\.\d+)?)\b',
            'equal_to': r'\b(?:equal to|equals|is|=)\s*([^\s]+)\b',
            'not_equal': r'\b(?:not equal|not|!=|<>)\s*([^\s]+)\b',
            'between': r'\bbetween\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)\b',
            'in_list': r'\bin\s*\(([^)]+)\)',
            'like': r'\b(?:like|contains|includes)\s+["\']([^"\']+)["\']'
        }
        
        # Sorting patterns
        self.sorting_patterns = {
            'order_by': r'\b(?:order by|sort by|sorted by)\s+([^\s]+)(?:\s+(asc|desc|ascending|descending))?\b',
            'top': r'\b(?:top|first|limit)\s+(\d+)\b'
        }
        
        # Status patterns
        self.status_patterns = {
            'active': r'\b(?:active|enabled|open)\b',
            'inactive': r'\b(?:inactive|disabled|closed)\b',
            'outstanding': r'\b(?:outstanding|unpaid|pending)\b',
            'paid': r'\b(?:paid|completed|settled)\b',
            'overdue': r'\b(?:overdue|late)\b'
        }
    
    def parse_query(self, natural_query: str) -> QueryStructure:
        """Main method to parse natural language query into structured format"""
        
        query = QueryStructure()
        natural_query = natural_query.lower().strip()
        
        # Tokenize and tag parts of speech
        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(natural_query)
                pos_tags = pos_tag(tokens)
            except:
                tokens = self._basic_tokenize(natural_query)
                pos_tags = self._basic_pos_tag(tokens)
        else:
            tokens = self._basic_tokenize(natural_query)
            pos_tags = self._basic_pos_tag(tokens)
        
        # Extract different components
        query.entities = self._extract_entities(natural_query, tokens, pos_tags)
        query.fields = self._extract_fields(natural_query, tokens, pos_tags)
        query.filters = self._extract_filters(natural_query, tokens, pos_tags)
        query.aggregations = self._extract_aggregations(natural_query)
        query.sorting = self._extract_sorting(natural_query)
        query.limit = self._extract_limit(natural_query)
        query.date_filters = self._extract_date_filters(natural_query)
        query.joins = self._infer_joins(query.entities)
        
        # If no specific fields mentioned, default to common fields
        if not query.fields and query.entities:
            query.fields = self._get_default_fields(query.entities[0])
        
        return query
    
    def _extract_entities(self, query: str, tokens: List[str], pos_tags: List[Tuple]) -> List[str]:
        """Extract entities (tables) from the query"""
        entities = []
        
        # Look for known entity keywords
        for token in tokens:
            if token in self.schema_mapper.entity_mappings:
                mapped_entity = self.schema_mapper.map_entity(token)
                if mapped_entity not in entities:
                    entities.append(mapped_entity)
        
        # If no entities found, try to infer from context
        if not entities:
            # Look for plural nouns that might be entities
            for token, pos in pos_tags:
                if pos in ['NNS', 'NN'] and len(token) > 3:
                    # Check if it's close to a known entity
                    suggestions = self.schema_mapper.get_entity_suggestions(token)
                    if suggestions:
                        mapped_entity = self.schema_mapper.map_entity(suggestions[0])
                        if mapped_entity not in entities:
                            entities.append(mapped_entity)
                            break
        
        return entities
    
    def _extract_fields(self, query: str, tokens: List[str], pos_tags: List[Tuple]) -> List[str]:
        """Extract fields to select from the query"""
        fields = []
        
        # Look for explicit field mentions
        for token in tokens:
            if token in self.schema_mapper.field_mappings:
                mapped_field = self.schema_mapper.map_field(token)
                if mapped_field not in fields:
                    fields.append(mapped_field)
        
        # Look for compound field names (e.g., "customer name", "invoice amount")
        for i in range(len(tokens) - 1):
            compound = f"{tokens[i]}_{tokens[i+1]}"
            if compound in self.schema_mapper.field_mappings:
                mapped_field = self.schema_mapper.map_field(compound)
                if mapped_field not in fields:
                    fields.append(mapped_field)
        
        return fields
    
    def _extract_filters(self, query: str, tokens: List[str], pos_tags: List[Tuple]) -> List[Dict]:
        """Extract WHERE clause filters from the query"""
        filters = []
        
        # Extract comparison filters
        for pattern_type, pattern in self.comparison_patterns.items():
            matches = re.finditer(pattern, query, re.IGNORECASE)
            for match in matches:
                if pattern_type == 'greater_than':
                    filters.append({
                        'type': 'comparison',
                        'operator': '>',
                        'value': float(match.group(1))
                    })
                elif pattern_type == 'less_than':
                    filters.append({
                        'type': 'comparison',
                        'operator': '<',
                        'value': float(match.group(1))
                    })
                elif pattern_type == 'equal_to':
                    filters.append({
                        'type': 'comparison',
                        'operator': '=',
                        'value': match.group(1).strip('\'"')
                    })
                elif pattern_type == 'between':
                    filters.append({
                        'type': 'range',
                        'operator': 'BETWEEN',
                        'value1': float(match.group(1)),
                        'value2': float(match.group(2))
                    })
                elif pattern_type == 'like':
                    filters.append({
                        'type': 'text',
                        'operator': 'LIKE',
                        'value': f"%{match.group(1)}%"
                    })
        
        # Extract status filters
        for status, pattern in self.status_patterns.items():
            if re.search(pattern, query, re.IGNORECASE):
                filters.append({
                    'type': 'status',
                    'field': 'statecode',
                    'operator': '=',
                    'value': self.schema_mapper.map_status_value(status)
                })
        
        # Extract location filters
        location_match = re.search(r'\bin\s+([a-zA-Z\s]+?)(?:\s+with|\s+and|\s*$)', query, re.IGNORECASE)
        if location_match:
            location = location_match.group(1).strip()
            if len(location.split()) <= 3:  # Likely a city/state/country
                filters.append({
                    'type': 'location',
                    'field': 'address1_city',
                    'operator': '=',
                    'value': location.title()
                })
        
        return filters
    
    def _extract_aggregations(self, query: str) -> List[Dict]:
        """Extract aggregation functions from the query"""
        aggregations = []
        
        for agg_type, pattern in self.aggregation_patterns.items():
            if re.search(pattern, query, re.IGNORECASE):
                aggregations.append({
                    'function': agg_type.upper(),
                    'field': '*' if agg_type == 'count' else None
                })
        
        return aggregations
    
    def _extract_sorting(self, query: str) -> List[Dict]:
        """Extract ORDER BY clauses from the query"""
        sorting = []
        
        for pattern_type, pattern in self.sorting_patterns.items():
            if pattern_type == 'order_by':
                match = re.search(pattern, query, re.IGNORECASE)
                if match:
                    field = match.group(1)
                    direction = match.group(2) if match.group(2) else 'asc'
                    
                    # Map field name
                    mapped_field = self.schema_mapper.map_field(field)
                    
                    sorting.append({
                        'field': mapped_field,
                        'direction': 'DESC' if direction.lower() in ['desc', 'descending'] else 'ASC'
                    })
        
        return sorting
    
    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract LIMIT/TOP clause from the query"""
        
        for pattern_type, pattern in self.sorting_patterns.items():
            if pattern_type == 'top':
                match = re.search(pattern, query, re.IGNORECASE)
                if match:
                    return int(match.group(1))
        
        return None
    
    def _extract_date_filters(self, query: str) -> List[Dict]:
        """Extract date-based filters from the query"""
        date_filters = []
        
        for date_type, pattern in self.date_patterns.items():
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                date_filter = self._convert_date_pattern(date_type, match)
                if date_filter:
                    date_filters.append(date_filter)
        
        return date_filters
    
    def _convert_date_pattern(self, date_type: str, match) -> Optional[Dict]:
        """Convert date pattern match to SQL date filter"""
        
        now = datetime.now()
        
        if date_type == 'last_month':
            start_date = (now.replace(day=1) - timedelta(days=1)).replace(day=1)
            end_date = now.replace(day=1) - timedelta(days=1)
            return {
                'type': 'date_range',
                'field': 'createdon',
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d')
            }
        
        elif date_type == 'this_month':
            start_date = now.replace(day=1)
            return {
                'type': 'date_range',
                'field': 'createdon',
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': now.strftime('%Y-%m-%d')
            }
        
        elif date_type == 'last_n_days':
            days = int(match.group(1))
            start_date = now - timedelta(days=days)
            return {
                'type': 'date_range',
                'field': 'createdon',
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': now.strftime('%Y-%m-%d')
            }
        
        elif date_type == 'today':
            return {
                'type': 'date_range',
                'field': 'createdon',
                'start_date': now.strftime('%Y-%m-%d'),
                'end_date': now.strftime('%Y-%m-%d')
            }
        
        return None
    
    def _infer_joins(self, entities: List[str]) -> List[Dict]:
        """Infer necessary JOINs based on entities"""
        joins = []
        
        # Common join patterns in Dynamics 365
        join_patterns = {
            ('account', 'contact'): {
                'type': 'LEFT JOIN',
                'condition': 'account.accountid = contact.parentcustomerid'
            },
            ('account', 'invoice'): {
                'type': 'LEFT JOIN',
                'condition': 'account.accountid = invoice.customerid'
            },
            ('contact', 'invoice'): {
                'type': 'LEFT JOIN',
                'condition': 'contact.contactid = invoice.customerid'
            },
            ('account', 'opportunity'): {
                'type': 'LEFT JOIN',
                'condition': 'account.accountid = opportunity.customerid'
            }
        }
        
        # Check all entity pairs for possible joins
        for i in range(len(entities)):
            for j in range(i + 1, len(entities)):
                entity1, entity2 = entities[i], entities[j]
                
                # Check both directions
                if (entity1, entity2) in join_patterns:
                    joins.append(join_patterns[(entity1, entity2)])
                elif (entity2, entity1) in join_patterns:
                    joins.append(join_patterns[(entity2, entity1)])
        
        return joins
    
    def _get_default_fields(self, entity: str) -> List[str]:
        """Get default fields to select for an entity"""
        
        default_fields = {
            'account': ['name', 'telephone1', 'emailaddress1', 'address1_city'],
            'contact': ['fullname', 'emailaddress1', 'jobtitle', 'telephone1'],
            'invoice': ['invoicenumber', 'totalamount', 'invoicedate', 'statecode'],
            'product': ['name', 'productnumber', 'price'],
            'opportunity': ['name', 'estimatedvalue', 'estimatedclosedate', 'statecode'],
            'lead': ['fullname', 'companyname', 'emailaddress1', 'telephone1'],
            'incident': ['title', 'createdon', 'statecode', 'prioritycode']
        }
        
        return default_fields.get(entity, ['*'])
    
    def validate_query_structure(self, query: QueryStructure) -> Tuple[bool, List[str]]:
        """Validate the parsed query structure"""
        errors = []
        
        # Check if at least one entity is present
        if not query.entities:
            errors.append("No valid entities found in the query")
        
        # Validate entities exist in schema
        for entity in query.entities:
            if not self.schema_mapper.validate_entity(entity):
                errors.append(f"Unknown entity: {entity}")
        
        # Validate fields exist in schema
        for field in query.fields:
            if field != '*' and not self.schema_mapper.validate_field(field):
                errors.append(f"Unknown field: {field}")
        
        return len(errors) == 0, errors
