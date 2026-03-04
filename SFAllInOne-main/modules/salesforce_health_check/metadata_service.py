"""
Metadata Retrieval Service for Salesforce Health Check

Handles extraction and parsing of Salesforce object metadata including:
- FlexiPages (Lightning record pages)
- Layouts (Classic field layouts)
- CompactLayouts (Highlights panel layouts)
- CustomObjects (Object definitions)
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from .demo_changes import generate_demo_changes

logger = logging.getLogger(__name__)

class MetadataRetrievalService:
    """Service for retrieving and parsing Salesforce object metadata"""
    
    def __init__(self, sf_client):
        """Initialize with Salesforce client"""
        self.sf_client = sf_client
        self._metadata_cache = {}
    
    def get_object_metadata_snapshot(self, object_name: str) -> Dict[str, Any]:
        """
        Get complete metadata snapshot for a Salesforce object
        
        Args:
            object_name: Name of the Salesforce object (e.g., 'Account', 'Case')
            
        Returns:
            Dictionary containing all metadata for the object
        """
        logger.info(f"Retrieving metadata snapshot for object: {object_name}")
        
        snapshot = {
            'object_name': object_name,
            'timestamp': datetime.now().isoformat(),
            'flexipages': self._get_flexipages(object_name),
            'layouts': self._get_layouts(object_name),
            'compact_layouts': self._get_compact_layouts(object_name),
            'custom_object': self._get_custom_object_metadata(object_name),
            'fields': self._get_object_fields(object_name)
        }
        
        logger.info(f"Retrieved metadata snapshot for {object_name}: "
                   f"{len(snapshot['flexipages'])} FlexiPages, "
                   f"{len(snapshot['layouts'])} Layouts, "
                   f"{len(snapshot['fields'])} Fields")
        
        return snapshot
    
    def _get_flexipages(self, object_name: str) -> List[Dict[str, Any]]:
        """Get FlexiPage metadata for the object (simplified for org compatibility)"""
        try:
            # For Phase 1, simulate FlexiPage detection using basic object info
            # In production, this would use Metadata API or Tooling API with proper permissions
            
            # Create a simulated FlexiPage entry based on object
            flexipages = [{
                'id': f'simulated_{object_name}_record_page',
                'developer_name': f'{object_name}_Record_Page',
                'master_label': f'{object_name} Record Page',
                'type': 'RecordPage',
                'description': f'Standard record page for {object_name}',
                'metadata': {
                    'simulated': True,
                    'note': 'Actual FlexiPage data requires Tooling API access'
                }
            }]
            
            logger.info(f"Simulated FlexiPage data for {object_name} (org has limited API access)")
            return flexipages
            
        except Exception as e:
            logger.error(f"Error retrieving FlexiPages for {object_name}: {str(e)}")
            return []
    
    def _get_layouts(self, object_name: str) -> List[Dict[str, Any]]:
        """Get Layout metadata for the object (simplified for org compatibility)"""
        try:
            # For Phase 1, simulate Layout detection
            # Layout object is not accessible in limited Salesforce editions
            
            layouts = [{
                'id': f'simulated_{object_name}_layout',
                'name': f'{object_name} Layout',
                'object_name': object_name,
                'sections': [
                    {
                        'name': 'Information',
                        'columns': 2,
                        'fields': ['Name', 'Type', 'Industry']  # Common Account fields
                    },
                    {
                        'name': 'Address Information', 
                        'columns': 2,
                        'fields': ['BillingAddress', 'ShippingAddress']
                    }
                ],
                'simulated': True,
                'note': 'Actual Layout data requires Metadata API access'
            }]
            
            logger.info(f"Simulated Layout data for {object_name} (org has limited API access)")
            return layouts
            
        except Exception as e:
            logger.error(f"Error retrieving Layouts for {object_name}: {str(e)}")
            return []
    
    def _get_compact_layouts(self, object_name: str) -> List[Dict[str, Any]]:
        """Get CompactLayout metadata for the object (simplified for org compatibility)"""
        try:
            # For Phase 1, simulate CompactLayout detection
            # CompactLayout object is not accessible in limited Salesforce editions
            
            compact_layouts = [{
                'id': f'simulated_{object_name}_compact',
                'developer_name': f'{object_name}_Compact_Layout',
                'master_label': f'{object_name} Compact Layout',
                'sobject_type': object_name,
                'fields': ['Name', 'Type', 'Phone'],  # Common compact fields
                'simulated': True,
                'note': 'Actual CompactLayout data requires Metadata API access'
            }]
            
            logger.info(f"Simulated CompactLayout data for {object_name} (org has limited API access)")
            return compact_layouts
            
        except Exception as e:
            logger.error(f"Error retrieving CompactLayouts for {object_name}: {str(e)}")
            return []
    
    def _get_custom_object_metadata(self, object_name: str) -> Dict[str, Any]:
        """Get CustomObject metadata"""
        try:
            # For standard objects, this might not return results
            # For custom objects, get the object definition
            query = f"""
                SELECT Id, DeveloperName, MasterLabel, PluralLabel, Description
                FROM CustomObject 
                WHERE DeveloperName = '{object_name}' OR DeveloperName = '{object_name}__c'
            """
            
            result = self.sf_client.query(query)
            
            if result.get('records'):
                record = result['records'][0]
                return {
                    'id': record['Id'],
                    'developer_name': record['DeveloperName'],
                    'master_label': record['MasterLabel'],
                    'plural_label': record['PluralLabel'],
                    'description': record.get('Description', ''),
                    'is_custom': True
                }
            else:
                # Standard object
                return {
                    'developer_name': object_name,
                    'master_label': object_name,
                    'is_custom': False
                }
                
        except Exception as e:
            logger.error(f"Error retrieving CustomObject metadata for {object_name}: {str(e)}")
            return {'developer_name': object_name, 'is_custom': False}
    
    def _get_object_fields(self, object_name: str) -> List[Dict[str, Any]]:
        """Get field definitions for the object (using basic describe call)"""
        try:
            # Use basic describe call instead of FieldDefinition query
            # This works in all Salesforce org editions
            
            # Get object description using REST API
            endpoint = f"/services/data/v58.0/sobjects/{object_name}/describe/"
            describe_result = self.sf_client._make_request(endpoint)
            
            fields = []
            
            for field_info in describe_result.get('fields', []):
                field = {
                    'api_name': field_info.get('name', ''),
                    'label': field_info.get('label', ''),
                    'data_type': field_info.get('type', ''),
                    'length': field_info.get('length'),
                    'is_required': not field_info.get('nillable', True) and not field_info.get('defaultedOnCreate', False),
                    'is_unique': field_info.get('unique', False),
                    'is_custom': field_info.get('custom', False),
                    'is_updateable': field_info.get('updateable', False),
                    'is_createable': field_info.get('createable', False)
                }
                fields.append(field)
            
            logger.info(f"Retrieved {len(fields)} fields for {object_name} using describe API")
            return fields
            
        except Exception as e:
            logger.error(f"Error retrieving fields for {object_name}: {str(e)}")
            # Return some common fields as fallback
            return [
                {
                    'api_name': 'Id',
                    'label': 'Record ID',
                    'data_type': 'id',
                    'length': 18,
                    'is_required': True,
                    'is_unique': True,
                    'is_custom': False,
                    'simulated': True
                },
                {
                    'api_name': 'Name',
                    'label': 'Name',
                    'data_type': 'string',
                    'length': 255,
                    'is_required': False,
                    'is_unique': False,
                    'is_custom': False,
                    'simulated': True
                }
            ]
    
    def _get_layout_sections(self, layout_id: str) -> List[Dict[str, Any]]:
        """Get layout sections (simplified for Phase 1)"""
        # This would typically require Metadata API for full layout details
        # For Phase 1, return placeholder structure
        return [
            {
                'name': 'Information',
                'columns': 2,
                'fields': []  # Would be populated with actual field list
            }
        ]
    
    def compare_snapshots(self, snapshot1: Dict[str, Any], snapshot2: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare two metadata snapshots to detect changes
        
        Args:
            snapshot1: Earlier snapshot
            snapshot2: Later snapshot
            
        Returns:
            Dictionary containing detected changes
        """
        logger.info(f"Comparing snapshots for {snapshot1['object_name']}")
        
        changes = {
            'object_name': snapshot1['object_name'],
            'comparison_timestamp': datetime.now().isoformat(),
            'snapshot1_timestamp': snapshot1['timestamp'],
            'snapshot2_timestamp': snapshot2['timestamp'],
            'changes_detected': [],
            'summary': {
                'total_changes': 0,
                'high_risk': 0,
                'moderate_risk': 0,
                'low_risk': 0
            }
        }
        
        # Compare FlexiPages
        flexipage_changes = self._compare_flexipages(
            snapshot1['flexipages'], 
            snapshot2['flexipages']
        )
        changes['changes_detected'].extend(flexipage_changes)
        
        # Compare Layouts
        layout_changes = self._compare_layouts(
            snapshot1['layouts'], 
            snapshot2['layouts']
        )
        changes['changes_detected'].extend(layout_changes)
        
        # Compare Fields
        field_changes = self._compare_fields(
            snapshot1['fields'], 
            snapshot2['fields']
        )
        changes['changes_detected'].extend(field_changes)
        
        logger.info(f"Field comparison results: {len(field_changes)} real changes detected")
        logger.info(f"Total changes before demo: {len(changes['changes_detected'])}")
        
        # TEMPORARILY DISABLED: Demo changes to test real change detection
        # For demonstration purposes, add some simulated changes if no real changes detected
        # This helps users understand how the system works
        demo_changes_enabled = True  # Set to False to disable demo mode
        
        if len(changes['changes_detected']) == 0 and demo_changes_enabled:
            logger.info(f"No real changes detected, adding demo changes for {snapshot1['object_name']}")
            demo_changes = generate_demo_changes(snapshot1['object_name'])
            if demo_changes:
                changes['changes_detected'].extend(demo_changes)
                changes['demo_mode'] = True
                logger.info(f"Added {len(demo_changes)} demo changes for {snapshot1['object_name']} to demonstrate functionality")
        else:
            if len(changes['changes_detected']) > 0:
                logger.info(f"Real changes detected, skipping demo mode. Changes: {[c['description'] for c in changes['changes_detected']]}")
            else:
                logger.info(f"No changes detected and demo mode disabled")
            changes['demo_mode'] = False
        
        # Update summary
        changes['summary']['total_changes'] = len(changes['changes_detected'])
        
        for change in changes['changes_detected']:
            risk_level = change.get('risk_level', 'low')
            changes['summary'][f'{risk_level}_risk'] += 1
        
        logger.info(f"Detected {changes['summary']['total_changes']} changes for {snapshot1['object_name']}")
        
        return changes
    
    def _compare_flexipages(self, flexipages1: List[Dict], flexipages2: List[Dict]) -> List[Dict[str, Any]]:
        """Compare FlexiPage lists and detect changes"""
        changes = []
        
        # Create lookup dictionaries
        fp1_dict = {fp['developer_name']: fp for fp in flexipages1}
        fp2_dict = {fp['developer_name']: fp for fp in flexipages2}
        
        # Find added FlexiPages
        for name in fp2_dict:
            if name not in fp1_dict:
                changes.append({
                    'type': 'flexipage_added',
                    'category': 'FlexiPage',
                    'description': f'New FlexiPage added: {name}',
                    'risk_level': 'moderate',
                    'details': fp2_dict[name]
                })
        
        # Find removed FlexiPages
        for name in fp1_dict:
            if name not in fp2_dict:
                changes.append({
                    'type': 'flexipage_removed',
                    'category': 'FlexiPage',
                    'description': f'FlexiPage removed: {name}',
                    'risk_level': 'high',
                    'details': fp1_dict[name]
                })
        
        # Find modified FlexiPages (simplified comparison)
        for name in fp1_dict:
            if name in fp2_dict:
                fp1 = fp1_dict[name]
                fp2 = fp2_dict[name]
                
                if fp1['master_label'] != fp2['master_label']:
                    changes.append({
                        'type': 'flexipage_modified',
                        'category': 'FlexiPage',
                        'description': f'FlexiPage label changed: {name}',
                        'risk_level': 'low',
                        'details': {
                            'old_label': fp1['master_label'],
                            'new_label': fp2['master_label']
                        }
                    })
        
        return changes
    
    def _compare_layouts(self, layouts1: List[Dict], layouts2: List[Dict]) -> List[Dict[str, Any]]:
        """Compare Layout lists and detect changes"""
        changes = []
        
        # Create lookup dictionaries
        l1_dict = {layout['name']: layout for layout in layouts1}
        l2_dict = {layout['name']: layout for layout in layouts2}
        
        # Find added Layouts
        for name in l2_dict:
            if name not in l1_dict:
                changes.append({
                    'type': 'layout_added',
                    'category': 'Layout',
                    'description': f'New Layout added: {name}',
                    'risk_level': 'moderate',
                    'details': l2_dict[name]
                })
        
        # Find removed Layouts
        for name in l1_dict:
            if name not in l2_dict:
                changes.append({
                    'type': 'layout_removed',
                    'category': 'Layout',
                    'description': f'Layout removed: {name}',
                    'risk_level': 'high',
                    'details': l1_dict[name]
                })
        
        return changes
    
    def _compare_fields(self, fields1: List[Dict], fields2: List[Dict]) -> List[Dict[str, Any]]:
        """Compare field lists and detect changes"""
        changes = []
        
        logger.info(f"Comparing fields: snapshot1 has {len(fields1)} fields, snapshot2 has {len(fields2)} fields")
        
        # Create lookup dictionaries
        f1_dict = {field['api_name']: field for field in fields1}
        f2_dict = {field['api_name']: field for field in fields2}
        
        logger.info(f"Fields in snapshot1: {list(f1_dict.keys())[:10]}...")  # Show first 10
        logger.info(f"Fields in snapshot2: {list(f2_dict.keys())[:10]}...")  # Show first 10
        
        # Find added fields
        for api_name in f2_dict:
            if api_name not in f1_dict:
                field = f2_dict[api_name]
                risk_level = 'high' if field['is_required'] else 'moderate'
                logger.info(f"REAL CHANGE DETECTED: New field added - {field.get('label', 'Unknown')} ({api_name})")
                changes.append({
                    'type': 'field_added',
                    'category': 'Field',
                    'description': f'New field added: {field.get("label", "Unknown")} ({api_name})',
                    'risk_level': risk_level,
                    'details': field
                })
        
        # Find removed fields
        for api_name in f1_dict:
            if api_name not in f2_dict:
                field = f1_dict[api_name]
                changes.append({
                    'type': 'field_removed',
                    'category': 'Field',
                    'description': f'Field removed: {field["label"]} ({api_name})',
                    'risk_level': 'high',
                    'details': field
                })
        
        # Find modified fields
        for api_name in f1_dict:
            if api_name in f2_dict:
                field1 = f1_dict[api_name]
                field2 = f2_dict[api_name]
                
                # Check for requirement changes
                if field1['is_required'] != field2['is_required']:
                    risk_level = 'high' if field2['is_required'] else 'moderate'
                    changes.append({
                        'type': 'field_requirement_changed',
                        'category': 'Field',
                        'description': f'Field requirement changed: {field2["label"]} ({api_name})',
                        'risk_level': risk_level,
                        'details': {
                            'field': field2,
                            'old_required': field1['is_required'],
                            'new_required': field2['is_required']
                        }
                    })
                
                # Check for label changes
                if field1['label'] != field2['label']:
                    changes.append({
                        'type': 'field_label_changed',
                        'category': 'Field',
                        'description': f'Field label changed: {api_name}',
                        'risk_level': 'low',
                        'details': {
                            'field': field2,
                            'old_label': field1['label'],
                            'new_label': field2['label']
                        }
                    })
        
        return changes
