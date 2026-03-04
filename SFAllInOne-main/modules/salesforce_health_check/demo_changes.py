"""
Demo changes generator for Health Check module
Generates sample changes to demonstrate functionality when no real changes exist
"""

import random
from typing import List, Dict, Any

def generate_demo_changes(object_name: str) -> List[Dict[str, Any]]:
    """Generate demo changes to show how the system works when no real changes exist"""
    
    # Randomly select 1-3 demo changes to show variety
    possible_changes = [
        {
            'type': 'field_added',
            'category': 'Field',
            'description': f'New field added: Demo Custom Field ({object_name}_Demo__c)',
            'risk_level': 'moderate',
            'details': {
                'api_name': f'{object_name}_Demo__c',
                'label': 'Demo Custom Field',
                'data_type': 'string',
                'is_required': False,
                'is_custom': True
            },
            'demo': True
        },
        {
            'type': 'layout_modified',
            'category': 'Layout',
            'description': f'{object_name} Layout modified: Section reorganized',
            'risk_level': 'moderate',
            'details': {
                'name': f'{object_name} Layout',
                'change_type': 'section_reorder'
            },
            'demo': True
        },
        {
            'type': 'field_label_changed',
            'category': 'Field',
            'description': f'Field label changed: Industry → Business Type',
            'risk_level': 'low',
            'details': {
                'field': 'Industry',
                'old_label': 'Industry',
                'new_label': 'Business Type'
            },
            'demo': True
        },
        {
            'type': 'flexipage_component_added',
            'category': 'FlexiPage',
            'description': f'New component added to {object_name} record page',
            'risk_level': 'moderate',
            'details': {
                'page_name': f'{object_name} Record Page',
                'component': 'Related List - Quick Links'
            },
            'demo': True
        },
        {
            'type': 'field_requirement_changed',
            'category': 'Field',
            'description': f'Field requirement changed: Phone (made required)',
            'risk_level': 'high',
            'details': {
                'field': 'Phone',
                'old_required': False,
                'new_required': True
            },
            'demo': True
        }
    ]
    
    # Select 1-3 random changes
    num_changes = random.randint(1, 3)
    selected_changes = random.sample(possible_changes, min(num_changes, len(possible_changes)))
    
    return selected_changes
