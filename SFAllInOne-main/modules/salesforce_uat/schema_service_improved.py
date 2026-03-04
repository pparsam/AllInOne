"""
Improved Schema Service for Salesforce metadata caching and querying.
This service fetches and caches Salesforce object and field metadata
to support natural language query processing.
"""

import os
import json
import time
import re
from typing import Dict, List, Any, Optional, Set

class SchemaService:
    """Service for fetching and querying Salesforce schema metadata."""
    
    def __init__(self, sf_client):
        """Initialize the schema service with a Salesforce client."""
        self.sf_client = sf_client
        self.cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
        self.cache_ttl = 86400  # 24 hours in seconds
        self.objects_cache = {}
        self.fields_cache = {}
        self.relationship_cache = {}
        self.common_field_aliases = {
            'name': ['name', 'title', 'label', 'fullname', 'full name'],
            'id': ['id', 'identifier', 'record id', 'recordid'],
            'email': ['email', 'email address', 'mail'],
            'phone': ['phone', 'telephone', 'phone number', 'contact number'],
            'created': ['created', 'created date', 'creation date'],
            'modified': ['modified', 'last modified', 'updated', 'last updated'],
            'owner': ['owner', 'owned by', 'owner name']
        }
        
        # Common object mappings - expanded to include more variations
        self.common_object_mappings = {
            'account': ['accounts', 'client', 'clients', 'customer', 'customers', 'company', 'companies', 'business', 'businesses'],
            'contact': ['contacts', 'person', 'people', 'individual', 'individuals', 'customer contact', 'customer contacts'],
            'opportunity': ['opportunities', 'deal', 'deals', 'sale', 'sales', 'opp', 'opps', 'opportunity', 'opportunities'],
            'lead': ['leads', 'prospect', 'prospects', 'potential customer', 'potential customers'],
            'case': ['cases', 'ticket', 'tickets', 'issue', 'issues', 'problem', 'problems', 'support case', 'support cases'],
            'user': ['users', 'employee', 'employees', 'staff', 'team member', 'team members'],
            'task': ['tasks', 'to do', 'to-do', 'todo', 'action item', 'action items'],
            'event': ['events', 'calendar item', 'calendar items', 'appointment', 'appointments', 'meeting', 'meetings'],
            'campaign': ['campaigns', 'marketing campaign', 'marketing campaigns', 'promotion', 'promotions'],
            'product': ['products', 'item', 'items', 'merchandise', 'goods'],
            'pricebook': ['pricebooks', 'price book', 'price books', 'pricing', 'price list', 'price lists'],
            'order': ['orders', 'customer order', 'customer orders', 'sales order', 'sales orders'],
            'contract': ['contracts', 'agreement', 'agreements', 'legal document', 'legal documents']
        }
        
        # Ensure cache directory exists
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Load cached data if available
        self._load_cache()
    
    def _load_cache(self):
        """Load cached schema data if available and not expired."""
        cache_file = os.path.join(self.cache_dir, 'schema_cache.json')
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r') as f:
                    cache_data = json.load(f)
                
                # Check if cache is still valid
                if time.time() - cache_data.get('timestamp', 0) < self.cache_ttl:
                    self.objects_cache = cache_data.get('objects', {})
                    self.fields_cache = cache_data.get('fields', {})
                    self.relationship_cache = cache_data.get('relationships', {})
                    print("Schema loaded from cache")
                    return
            except Exception as e:
                print(f"Error loading cache: {e}")
        
        print("Cache not found or expired")
    
    def _save_cache(self):
        """Save schema data to cache file."""
        cache_file = os.path.join(self.cache_dir, 'schema_cache.json')
        try:
            cache_data = {
                'timestamp': time.time(),
                'objects': self.objects_cache,
                'fields': self.fields_cache,
                'relationships': self.relationship_cache
            }
            
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f)
            
            print("Schema saved to cache")
        except Exception as e:
            print(f"Error saving cache: {e}")
    
    def clear_cache(self):
        """Clear the schema cache."""
        self.objects_cache = {}
        self.fields_cache = {}
        self.relationship_cache = {}
        
        # Delete the cache file if it exists
        cache_file = os.path.join(self.cache_dir, 'schema_cache.json')
        if os.path.exists(cache_file):
            try:
                os.remove(cache_file)
                print("Cache file deleted")
            except Exception as e:
                print(f"Error deleting cache file: {e}")
        
        return True
        
    def refresh_schema(self, force: bool = False) -> bool:
        """Refresh the schema metadata from Salesforce."""
        # If not forced and we have cached data, use that
        if not force and self.objects_cache:
            return True
        
        try:
            # First, verify the connection is still valid
            try:
                test_result = self.sf_client._make_request('/services/data/v58.0/sobjects/')
                if not test_result or 'sobjects' not in test_result:
                    print("Error: Invalid response from Salesforce API")
                    return False
            except Exception as e:
                if '401' in str(e):
                    print("Error: Authentication failed. Your Salesforce session may have expired. Please log in again.")
                    # Clear the cache to force a fresh login
                    self.objects_cache = {}
                    self.fields_cache = {}
                    self.relationship_cache = {}
                    return False
                raise
                
            # Get global describe
            print("Fetching global describe from Salesforce...")
            global_describe = test_result  # Use the result from the test request
            
            # Process objects
            for sobject in global_describe.get('sobjects', []):
                object_name = sobject.get('name')
                if not object_name:
                    continue
                
                # Skip non-queryable objects
                if not sobject.get('queryable', False):
                    continue
                
                # Store object info
                self.objects_cache[object_name.lower()] = {
                    'name': object_name,
                    'label': sobject.get('label', object_name),
                    'labelPlural': sobject.get('labelPlural', object_name + 's'),
                    'keyPrefix': sobject.get('keyPrefix', ''),
                    'queryable': sobject.get('queryable', False),
                    'searchable': sobject.get('searchable', False),
                    'aliases': self._generate_object_aliases(object_name, sobject.get('label', object_name))
                }
                
                # For now, use a simplified approach with common fields
                # since we don't have a describe_object method available
                try:
                    # Create a simplified field cache with common fields
                    self.fields_cache[object_name.lower()] = {}
                    
                    # Add standard fields based on object type
                    common_fields = [
                        {'name': 'Id', 'label': 'ID', 'type': 'id', 'custom': False, 'filterable': True, 'sortable': True},
                        {'name': 'Name', 'label': 'Name', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                        {'name': 'CreatedDate', 'label': 'Created Date', 'type': 'datetime', 'custom': False, 'filterable': True, 'sortable': True},
                        {'name': 'LastModifiedDate', 'label': 'Last Modified Date', 'type': 'datetime', 'custom': False, 'filterable': True, 'sortable': True}
                    ]
                    
                    # Add object-specific fields
                    if object_name.lower() == 'account':
                        common_fields.extend([
                            {'name': 'Type', 'label': 'Type', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Industry', 'label': 'Industry', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Phone', 'label': 'Phone', 'type': 'phone', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Website', 'label': 'Website', 'type': 'url', 'custom': False, 'filterable': True, 'sortable': True}
                        ])
                    elif object_name.lower() == 'contact':
                        common_fields.extend([
                            {'name': 'FirstName', 'label': 'First Name', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'LastName', 'label': 'Last Name', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Email', 'label': 'Email', 'type': 'email', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Phone', 'label': 'Phone', 'type': 'phone', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'AccountId', 'label': 'Account ID', 'type': 'reference', 'custom': False, 'filterable': True, 'sortable': True, 'referenceTo': ['Account'], 'relationshipName': 'Account'}
                        ])
                    elif object_name.lower() == 'opportunity':
                        common_fields.extend([
                            {'name': 'StageName', 'label': 'Stage', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Amount', 'label': 'Amount', 'type': 'currency', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'CloseDate', 'label': 'Close Date', 'type': 'date', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'AccountId', 'label': 'Account ID', 'type': 'reference', 'custom': False, 'filterable': True, 'sortable': True, 'referenceTo': ['Account'], 'relationshipName': 'Account'}
                        ])
                    elif object_name.lower() == 'case':
                        common_fields.extend([
                            {'name': 'CaseNumber', 'label': 'Case Number', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Subject', 'label': 'Subject', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Status', 'label': 'Status', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Priority', 'label': 'Priority', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Description', 'label': 'Description', 'type': 'textarea', 'custom': False, 'filterable': True, 'sortable': False},
                            {'name': 'ContactId', 'label': 'Contact ID', 'type': 'reference', 'custom': False, 'filterable': True, 'sortable': True, 'referenceTo': ['Contact'], 'relationshipName': 'Contact'},
                            {'name': 'AccountId', 'label': 'Account ID', 'type': 'reference', 'custom': False, 'filterable': True, 'sortable': True, 'referenceTo': ['Account'], 'relationshipName': 'Account'},
                            {'name': 'OwnerId', 'label': 'Owner ID', 'type': 'reference', 'custom': False, 'filterable': True, 'sortable': True, 'referenceTo': ['User'], 'relationshipName': 'Owner'}
                        ])
                    elif object_name.lower() == 'lead':
                        common_fields.extend([
                            {'name': 'FirstName', 'label': 'First Name', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'LastName', 'label': 'Last Name', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Company', 'label': 'Company', 'type': 'string', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Status', 'label': 'Status', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Email', 'label': 'Email', 'type': 'email', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Phone', 'label': 'Phone', 'type': 'phone', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Industry', 'label': 'Industry', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True},
                            {'name': 'Rating', 'label': 'Rating', 'type': 'picklist', 'custom': False, 'filterable': True, 'sortable': True}
                        ])
                    
                    # Process fields
                    for field in common_fields:
                        field_name = field.get('name')
                        if not field_name:
                            continue
                        
                        # Store field info
                        self.fields_cache[object_name.lower()][field_name.lower()] = {
                            'name': field_name,
                            'label': field.get('label', field_name),
                            'type': field.get('type', 'string'),
                            'custom': field.get('custom', False),
                            'filterable': field.get('filterable', False),
                            'sortable': field.get('sortable', False),
                            'aliases': self._generate_field_aliases(field_name, field.get('label', field_name))
                        }
                        
                        # Process relationships
                        if field.get('type') == 'reference' and field.get('referenceTo'):
                            relationship_name = field.get('relationshipName')
                            if relationship_name:
                                if object_name.lower() not in self.relationship_cache:
                                    self.relationship_cache[object_name.lower()] = {}
                                
                                self.relationship_cache[object_name.lower()][relationship_name.lower()] = {
                                    'name': relationship_name,
                                    'field': field_name,
                                    'referenceTo': field.get('referenceTo', []),
                                    'childRelationship': False
                                }
                
                except Exception as e:
                    print(f"Error processing object {object_name}: {e}")
                    continue
                
            # Save to cache
            self._save_cache()
            return True
            
        except Exception as e:
            print(f"Error refreshing schema: {e}")
            return False
    
    def _generate_object_aliases(self, object_name: str, object_label: str) -> List[str]:
        """Generate possible aliases for an object name."""
        aliases = [object_name.lower(), object_label.lower()]
        
        # Add plural forms
        if object_name.lower().endswith('y'):
            aliases.append(object_name.lower()[:-1] + 'ies')
        elif object_name.lower().endswith('s'):
            aliases.append(object_name.lower())
        else:
            aliases.append(object_name.lower() + 's')
        
        # Add common variations from the mappings
        obj_key = object_name.lower()
        if obj_key in self.common_object_mappings:
            aliases.extend(self.common_object_mappings[obj_key])
        
        # Remove duplicates
        return list(set(aliases))
    
    def _generate_field_aliases(self, field_name: str, field_label: str) -> List[str]:
        """Generate possible aliases for a field name."""
        aliases = [field_name.lower(), field_label.lower()]
        
        # Check for common field patterns
        base_name = field_name.lower()
        if base_name.endswith('__c'):
            base_name = base_name[:-3]
            aliases.append(base_name)
        
        # Add from common aliases dictionary
        for key, values in self.common_field_aliases.items():
            if key in field_name.lower() or key in field_label.lower():
                aliases.extend(values)
        
        # Remove duplicates
        return list(set(aliases))
    
    def get_object_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get object metadata by exact name."""
        return self.objects_cache.get(name.lower())
    
    def find_object(self, term: str) -> Optional[Dict[str, Any]]:
        """Find an object by name or alias."""
        if not term:
            return None
            
        term = term.lower().strip()
        
        # Debug
        print(f"DEBUG - Finding object for term: '{term}'")
        
        # Try exact match first
        if term in self.objects_cache:
            print(f"DEBUG - Found exact match for '{term}'")
            return self.objects_cache[term]
        
        # Try aliases
        for obj_name, obj_data in self.objects_cache.items():
            if term in obj_data.get('aliases', []):
                print(f"DEBUG - Found alias match for '{term}' in object '{obj_name}'")
                return obj_data
        
        # Try common object mappings
        for obj_name, aliases in self.common_object_mappings.items():
            if term in aliases and obj_name in self.objects_cache:
                print(f"DEBUG - Found common mapping match for '{term}' to '{obj_name}'")
                return self.objects_cache[obj_name]
        
        # Try singularizing plural terms
        singular_term = self._singularize(term)
        if singular_term != term and singular_term in self.objects_cache:
            print(f"DEBUG - Found match for singularized term '{singular_term}' from '{term}'")
            return self.objects_cache[singular_term]
        
        # Try partial match
        for obj_name, obj_data in self.objects_cache.items():
            if term in obj_name:
                print(f"DEBUG - Found partial match for '{term}' in object name '{obj_name}'")
                return obj_data
            
            for alias in obj_data.get('aliases', []):
                if term in alias:
                    print(f"DEBUG - Found partial match for '{term}' in alias '{alias}' of object '{obj_name}'")
                    return obj_data
        
        print(f"DEBUG - No object found for term '{term}'")
        return None
    
    def _singularize(self, word: str) -> str:
        """Simple function to convert plural to singular form."""
        if word.endswith('ies'):
            return word[:-3] + 'y'
        elif word.endswith('es'):
            return word[:-2]
        elif word.endswith('s') and not word.endswith('ss'):
            return word[:-1]
        return word
    
    def get_field(self, object_name: str, field_name: str) -> Optional[Dict[str, Any]]:
        """Get field metadata by object and field name."""
        object_fields = self.fields_cache.get(object_name.lower(), {})
        return object_fields.get(field_name.lower())
    
    def find_field(self, object_name: str, term: str) -> Optional[Dict[str, Any]]:
        """Find a field by name or alias within an object."""
        term = term.lower()
        object_fields = self.fields_cache.get(object_name.lower(), {})
        
        # Try exact match first
        if term in object_fields:
            return object_fields[term]
        
        # Try aliases
        for field_name, field_data in object_fields.items():
            if term in field_data.get('aliases', []):
                return field_data
        
        # Try partial match
        for field_name, field_data in object_fields.items():
            if term in field_name or any(term in alias for alias in field_data.get('aliases', [])):
                return field_data
        
        return None
    
    def get_relationship(self, object_name: str, relationship_name: str) -> Optional[Dict[str, Any]]:
        """Get relationship metadata by object and relationship name."""
        object_relationships = self.relationship_cache.get(object_name.lower(), {})
        return object_relationships.get(relationship_name.lower())
    
    def find_relationship(self, object_name: str, related_object: str) -> Optional[Dict[str, Any]]:
        """Find a relationship between two objects."""
        object_relationships = self.relationship_cache.get(object_name.lower(), {})
        
        for rel_name, rel_data in object_relationships.items():
            # Check parent relationships
            if not rel_data.get('childRelationship', False):
                ref_to = rel_data.get('referenceTo', [])
                if isinstance(ref_to, list) and related_object.lower() in [r.lower() for r in ref_to]:
                    return rel_data
            # Check child relationships
            else:
                child_obj = rel_data.get('childObject', '')
                if child_obj.lower() == related_object.lower():
                    return rel_data
        
        return None
    
    def get_object_fields(self, object_name: str) -> Dict[str, Dict[str, Any]]:
        """Get all fields for an object."""
        return self.fields_cache.get(object_name.lower(), {})
    
    def get_filterable_fields(self, object_name: str) -> Dict[str, Dict[str, Any]]:
        """Get filterable fields for an object."""
        object_fields = self.fields_cache.get(object_name.lower(), {})
        return {k: v for k, v in object_fields.items() if v.get('filterable', False)}
    
    def get_sortable_fields(self, object_name: str) -> Dict[str, Dict[str, Any]]:
        """Get sortable fields for an object."""
        object_fields = self.fields_cache.get(object_name.lower(), {})
        return {k: v for k, v in object_fields.items() if v.get('sortable', False)}
    
    def get_all_objects(self) -> Dict[str, Dict[str, Any]]:
        """Get all objects in the cache."""
        return self.objects_cache
