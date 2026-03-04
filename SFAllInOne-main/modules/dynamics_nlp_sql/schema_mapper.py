"""
Schema mapping utilities for Microsoft Dynamics 365
Maps natural language entities to Dynamics 365 table and field names
"""

import re
from typing import Dict, List, Tuple, Optional
from .models import SchemaMapping, DynamicsConnection


class DynamicsSchemaMapper:
    """Maps natural language entities and attributes to Dynamics 365 schema"""
    
    def __init__(self, connection_id: Optional[int] = None):
        self.connection_id = connection_id
        self._load_default_mappings()
        if connection_id:
            self._load_custom_mappings(connection_id)
    
    def _load_default_mappings(self):
        """Load default entity and field mappings for Dynamics 365"""
        
        # Default entity mappings (natural language -> Dynamics 365 table)
        self.entity_mappings = {
            # Customer related
            'customers': 'account',
            'customer': 'account',
            'accounts': 'account',
            'account': 'account',
            'clients': 'account',
            'client': 'account',
            
            # Contact related
            'contacts': 'contact',
            'contact': 'contact',
            'people': 'contact',
            'person': 'contact',
            
            # Invoice related
            'invoices': 'invoice',
            'invoice': 'invoice',
            'bills': 'invoice',
            'bill': 'invoice',
            
            # Product related
            'products': 'product',
            'product': 'product',
            'items': 'product',
            'item': 'product',
            
            # Opportunity related
            'opportunities': 'opportunity',
            'opportunity': 'opportunity',
            'deals': 'opportunity',
            'deal': 'opportunity',
            'sales': 'opportunity',
            
            # Lead related
            'leads': 'lead',
            'lead': 'lead',
            'prospects': 'lead',
            'prospect': 'lead',
            
            # Case related
            'cases': 'incident',
            'case': 'incident',
            'tickets': 'incident',
            'ticket': 'incident',
            'incidents': 'incident',
            'incident': 'incident'
        }
        
        # Default field mappings (natural language -> Dynamics 365 field)
        self.field_mappings = {
            # Account fields
            'customer_name': 'name',
            'account_name': 'name',
            'company_name': 'name',
            'customer_id': 'accountid',
            'account_id': 'accountid',
            'phone': 'telephone1',
            'phone_number': 'telephone1',
            'email': 'emailaddress1',
            'email_address': 'emailaddress1',
            'city': 'address1_city',
            'state': 'address1_stateorprovince',
            'country': 'address1_country',
            'zip': 'address1_postalcode',
            'postal_code': 'address1_postalcode',
            'status': 'statecode',
            'account_status': 'statecode',
            'revenue': 'revenue',
            'annual_revenue': 'revenue',
            
            # Contact fields
            'first_name': 'firstname',
            'last_name': 'lastname',
            'full_name': 'fullname',
            'contact_name': 'fullname',
            'job_title': 'jobtitle',
            'title': 'jobtitle',
            
            # Invoice fields
            'invoice_number': 'invoicenumber',
            'invoice_amount': 'totalamount',
            'total_amount': 'totalamount',
            'amount': 'totalamount',
            'invoice_date': 'invoicedate',
            'due_date': 'duedate',
            'invoice_status': 'statecode',
            
            # Product fields
            'product_name': 'name',
            'product_id': 'productid',
            'price': 'price',
            'unit_price': 'price',
            'product_number': 'productnumber',
            
            # Opportunity fields
            'opportunity_name': 'name',
            'deal_name': 'name',
            'estimated_value': 'estimatedvalue',
            'actual_value': 'actualvalue',
            'close_date': 'estimatedclosedate',
            'probability': 'closeprobability',
            'stage': 'salesstagecode',
            'sales_stage': 'salesstagecode',
            
            # Lead fields
            'lead_name': 'fullname',
            'company': 'companyname',
            'lead_source': 'leadsourcecode',
            'rating': 'leadqualitycode',
            
            # Common date fields
            'created_date': 'createdon',
            'created_on': 'createdon',
            'modified_date': 'modifiedon',
            'modified_on': 'modifiedon',
            'last_modified': 'modifiedon'
        }
        
        # Status value mappings
        self.status_mappings = {
            'active': 0,
            'inactive': 1,
            'open': 0,
            'closed': 1,
            'won': 1,
            'lost': 2,
            'outstanding': 1,
            'paid': 2,
            'overdue': 3
        }
    
    def _load_custom_mappings(self, connection_id: int):
        """Load custom mappings from database for specific connection"""
        try:
            custom_mappings = SchemaMapping.query.filter_by(
                connection_id=connection_id,
                is_active=True
            ).all()
            
            for mapping in custom_mappings:
                if mapping.entity_type == 'entity':
                    self.entity_mappings[mapping.natural_name.lower()] = mapping.dynamics_name
                elif mapping.entity_type == 'field':
                    self.field_mappings[mapping.natural_name.lower()] = mapping.dynamics_name
                    
        except Exception as e:
            print(f"Warning: Could not load custom mappings: {e}")
    
    def map_entity(self, natural_entity: str) -> str:
        """Map natural language entity to Dynamics 365 table name"""
        natural_entity = natural_entity.lower().strip()
        return self.entity_mappings.get(natural_entity, natural_entity)
    
    def map_field(self, natural_field: str) -> str:
        """Map natural language field to Dynamics 365 field name"""
        natural_field = natural_field.lower().strip()
        return self.field_mappings.get(natural_field, natural_field)
    
    def map_status_value(self, status_text: str) -> int:
        """Map status text to Dynamics 365 status code"""
        status_text = status_text.lower().strip()
        return self.status_mappings.get(status_text, status_text)
    
    def get_entity_suggestions(self, partial_text: str) -> List[str]:
        """Get entity suggestions based on partial text"""
        partial_text = partial_text.lower()
        suggestions = []
        
        for natural_name, dynamics_name in self.entity_mappings.items():
            if partial_text in natural_name:
                suggestions.append(natural_name)
        
        return sorted(suggestions)
    
    def get_field_suggestions(self, partial_text: str, entity: str = None) -> List[str]:
        """Get field suggestions based on partial text and optional entity context"""
        partial_text = partial_text.lower()
        suggestions = []
        
        for natural_name, dynamics_name in self.field_mappings.items():
            if partial_text in natural_name:
                # If entity context is provided, filter relevant fields
                if entity:
                    entity_lower = entity.lower()
                    # Simple heuristic to match fields to entities
                    if (entity_lower in ['customer', 'account', 'client'] and 
                        any(prefix in natural_name for prefix in ['customer', 'account', 'company', 'phone', 'email', 'address'])):
                        suggestions.append(natural_name)
                    elif (entity_lower in ['contact', 'person'] and 
                          any(prefix in natural_name for prefix in ['first', 'last', 'full', 'contact', 'job', 'title'])):
                        suggestions.append(natural_name)
                    elif (entity_lower in ['invoice', 'bill'] and 
                          any(prefix in natural_name for prefix in ['invoice', 'amount', 'total', 'due', 'date'])):
                        suggestions.append(natural_name)
                    else:
                        suggestions.append(natural_name)
                else:
                    suggestions.append(natural_name)
        
        return sorted(suggestions)
    
    def validate_entity(self, entity: str) -> bool:
        """Validate if entity exists in mappings"""
        return entity.lower() in self.entity_mappings
    
    def validate_field(self, field: str) -> bool:
        """Validate if field exists in mappings"""
        return field.lower() in self.field_mappings
    
    def get_primary_key_field(self, entity: str) -> str:
        """Get the primary key field for a given entity"""
        entity_lower = entity.lower()
        dynamics_entity = self.map_entity(entity_lower)
        
        # Common primary key patterns in Dynamics 365
        pk_mappings = {
            'account': 'accountid',
            'contact': 'contactid',
            'invoice': 'invoiceid',
            'product': 'productid',
            'opportunity': 'opportunityid',
            'lead': 'leadid',
            'incident': 'incidentid'
        }
        
        return pk_mappings.get(dynamics_entity, f"{dynamics_entity}id")
    
    def add_custom_mapping(self, natural_name: str, dynamics_name: str, 
                          entity_type: str, data_type: str = None) -> bool:
        """Add a custom mapping to the database"""
        if not self.connection_id:
            return False
        
        try:
            mapping = SchemaMapping(
                connection_id=self.connection_id,
                entity_type=entity_type,
                natural_name=natural_name.lower(),
                dynamics_name=dynamics_name,
                data_type=data_type
            )
            
            from modules.web_scanner.models import db
            db.session.add(mapping)
            db.session.commit()
            
            # Update in-memory mappings
            if entity_type == 'entity':
                self.entity_mappings[natural_name.lower()] = dynamics_name
            elif entity_type == 'field':
                self.field_mappings[natural_name.lower()] = dynamics_name
            
            return True
            
        except Exception as e:
            print(f"Error adding custom mapping: {e}")
            return False
