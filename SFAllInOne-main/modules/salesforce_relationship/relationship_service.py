from simple_salesforce import Salesforce
from functools import lru_cache
import json
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class SalesforceRelationshipService:
    def __init__(self, sf: Salesforce):
        self.sf = sf
        self._cache = {}
    
    @lru_cache(maxsize=100)
    def get_objects(self) -> List[Dict]:
        """Get all queryable objects including custom objects"""
        try:
            objects = self.sf.restful('sobjects/')['sobjects']
            result = []
            custom_count = 0
            standard_count = 0
            
            for obj in objects:
                # Include objects that are queryable and not deprecated
                if obj.get('queryable', False) and not obj.get('deprecatedAndHidden', False):
                    is_custom = obj.get('custom', False)
                    
                    result.append({
                        'name': obj['name'],
                        'label': obj.get('label', obj['name']),
                        'custom': is_custom,
                        'keyPrefix': obj.get('keyPrefix', '')
                    })
                    
                    if is_custom:
                        custom_count += 1
                    else:
                        standard_count += 1
            
            logger.info(f"Found {len(result)} total objects: {standard_count} standard, {custom_count} custom")
            
            # Log some custom object examples if found
            custom_examples = [obj['name'] for obj in result if obj['custom']][:5]
            if custom_examples:
                logger.info(f"Custom object examples: {', '.join(custom_examples)}")
            else:
                logger.warning("No custom objects found in this org")
            
            # Sort by custom first, then by label for better UX
            return sorted(result, key=lambda x: (not x['custom'], x['label']))
            
        except Exception as e:
            logger.error(f"Error getting objects: {str(e)}")
            return []
    
    def get_relationships(self, object_name: str, depth: int = 2) -> dict:
        """Get relationship graph for an object up to specified depth"""
        graph = {
            'nodes': [],
            'links': [],
            'node_set': set()
        }
        
        # Add the root object first
        self._add_node_to_graph(object_name, graph, 0)
        logger.info(f"Building relationships for: {object_name}")
        
        # Get parent relationships (what this object looks up to)
        logger.info(f"Looking for parent relationships for {object_name}... (depth={depth})")
        self._get_parent_relationships(object_name, graph, depth)
        
        # Get child relationships (what looks up to this object)
        logger.info(f"Looking for child relationships for {object_name}...")
        self._get_child_relationships(object_name, graph, depth)
        
        logger.info(f"Found {len(graph['nodes'])} nodes and {len(graph['links'])} relationships")
        
        del graph['node_set']  # Remove helper set before returning
        
        # Ensure we have proper arrays even if empty
        if 'nodes' not in graph:
            graph['nodes'] = []
        if 'links' not in graph:
            graph['links'] = []
            
        # Add stats
        graph['stats'] = {
            'total_nodes': len(graph['nodes']),
            'total_edges': len(graph['links']),
            'max_depth': depth
        }
        
        return graph
    
    def _process_object_relationships(self, object_name: str, graph: dict, depth: int):
        visited = set()
        queue = [(object_name, 0, None, None)]  # (object_name, current_depth, parent, relationship_name)
        
        nodes = []
        edges = []
        
        while queue and len(nodes) < 50:  # Limit for performance
            current_obj, current_depth, parent, rel_name = queue.pop(0)
            
            if current_obj in visited or current_depth > depth:
                continue
                
            visited.add(current_obj)
            
            # Add node
            nodes.append({
                'id': current_obj,
                'label': current_obj,
                'level': current_depth,
                'type': 'custom' if current_obj.endswith('__c') else 'standard'
            })
            
            # Add edge to parent if exists
            if parent and rel_name:
                edges.append({
                    'from': parent,
                    'to': current_obj,
                    'label': rel_name,
                    'id': f"{parent}_{current_obj}"
                })
            
            # Get child relationships if we haven't reached max depth
            if current_depth < depth:
                relationships = self._get_object_relationships(current_obj)
                for rel in relationships:
                    child_obj = rel['childSObject']
                    rel_name = rel.get('relationshipName', 'relates to')
                    
                    if child_obj not in visited and rel_name:
                        queue.append((child_obj, current_depth + 1, current_obj, rel_name))
        
        return {
            'nodes': nodes, 
            'edges': edges,
            'stats': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'max_depth': depth
            }
        }
    
    @lru_cache(maxsize=200)
    def _get_object_relationships(self, object_name: str) -> List[Dict]:
        """Get relationships for a specific object"""
        try:
            metadata = self.sf.restful(f'sobjects/{object_name}/describe/')
            relationships = metadata.get('childRelationships', [])
            
            # Filter out system relationships and those without names
            filtered_relationships = []
            for rel in relationships:
                if (rel.get('relationshipName') and 
                    not rel.get('relationshipName').startswith('__') and
                    rel.get('childSObject')):
                    filtered_relationships.append(rel)
            
            return filtered_relationships
            
        except Exception as e:
            logger.error(f"Error getting relationships for {object_name}: {str(e)}")
            return []
    
    def _add_node_to_graph(self, object_name: str, graph: dict, level: int):
        """Add a node to the graph if it doesn't exist"""
        if object_name not in graph['node_set']:
            graph['node_set'].add(object_name)
            graph['nodes'].append({
                'id': object_name,
                'label': object_name,
                'level': level,
                'type': 'custom' if object_name.endswith('__c') else 'standard'
            })
    
    def _get_parent_relationships(self, object_name: str, graph: dict, depth: int):
        """Get parent relationships (what this object looks up to) - limited to key relationships"""
        try:
            metadata = self.sf.restful(f'sobjects/{object_name}/describe/')
            fields = metadata.get('fields', [])
            
            parent_count = 0
            # Scale limits based on depth: depth 1=3, depth 2=5, depth 3=7, depth 4=10
            max_parents = min(3 + (depth * 2), 10)
            logger.info(f"  Parent limit for depth {depth}: {max_parents}")
            
            # Prioritize important lookup fields
            priority_fields = ['AccountId', 'ContactId', 'OwnerId', 'ParentId', 'MasterRecordId']
            
            # First, add priority fields
            for field in fields:
                if (field.get('type') == 'reference' and 
                    field.get('referenceTo') and 
                    field.get('name') in priority_fields and
                    parent_count < max_parents):
                    
                    for parent_obj in field['referenceTo']:
                        if parent_obj != object_name and parent_count < max_parents:
                            self._add_node_to_graph(parent_obj, graph, -1)
                            
                            graph['links'].append({
                                'from': object_name,
                                'to': parent_obj,
                                'label': field.get('relationshipName', field.get('name', 'lookup')),
                                'type': 'parent',
                                'id': f"{object_name}_{parent_obj}_{field.get('name')}"
                            })
                            parent_count += 1
            
            # Then add other lookup fields if we haven't reached the limit
            for field in fields:
                if (field.get('type') == 'reference' and 
                    field.get('referenceTo') and 
                    field.get('name') not in priority_fields and
                    parent_count < max_parents):
                    
                    for parent_obj in field['referenceTo']:
                        if parent_obj != object_name and parent_count < max_parents:
                            self._add_node_to_graph(parent_obj, graph, -1)
                            
                            graph['links'].append({
                                'from': object_name,
                                'to': parent_obj,
                                'label': field.get('relationshipName', field.get('name', 'lookup')),
                                'type': 'parent',
                                'id': f"{object_name}_{parent_obj}_{field.get('name')}"
                            })
                            parent_count += 1
                                
        except Exception as e:
            logger.error(f"Error getting parent relationships for {object_name}: {str(e)}")
    
    def _get_child_relationships(self, object_name: str, graph: dict, depth: int):
        """Get child relationships (what looks up to this object) - limited to key relationships"""
        try:
            metadata = self.sf.restful(f'sobjects/{object_name}/describe/')
            child_relationships = metadata.get('childRelationships', [])
            
            child_count = 0
            # Scale limits based on depth: depth 1=3, depth 2=5, depth 3=7, depth 4=10
            max_children = min(3 + (depth * 2), 10)
            logger.info(f"  Child limit for depth {depth}: {max_children}")
            
            # Prioritize important child relationships
            priority_children = ['Contacts', 'Opportunities', 'Cases', 'Tasks', 'Events', 'Notes', 'Attachments']
            
            # First, add priority child relationships
            for rel in child_relationships:
                if (rel.get('relationshipName') and 
                    not rel.get('relationshipName').startswith('__') and
                    rel.get('childSObject') and
                    rel.get('relationshipName') in priority_children and
                    child_count < max_children):
                    
                    child_obj = rel['childSObject']
                    if child_obj != object_name:
                        self._add_node_to_graph(child_obj, graph, 1)
                        
                        graph['links'].append({
                            'from': object_name,
                            'to': child_obj,
                            'label': rel.get('relationshipName'),
                            'type': 'child',
                            'id': f"{object_name}_{child_obj}_{rel.get('relationshipName')}"
                        })
                        child_count += 1
            
            # Then add other child relationships if we haven't reached the limit
            for rel in child_relationships:
                if (rel.get('relationshipName') and 
                    not rel.get('relationshipName').startswith('__') and
                    rel.get('childSObject') and
                    rel.get('relationshipName') not in priority_children and
                    child_count < max_children):
                    
                    child_obj = rel['childSObject']
                    if child_obj != object_name:
                        self._add_node_to_graph(child_obj, graph, 1)
                        
                        graph['links'].append({
                            'from': object_name,
                            'to': child_obj,
                            'label': rel.get('relationshipName'),
                            'type': 'child',
                            'id': f"{object_name}_{child_obj}_{rel.get('relationshipName')}"
                        })
                        child_count += 1
                            
        except Exception as e:
            logger.error(f"Error getting child relationships for {object_name}: {str(e)}")
    
    def get_object_details(self, object_name: str) -> Dict:
        """Get detailed information about an object"""
        try:
            metadata = self.sf.restful(f'sobjects/{object_name}/describe/')
            return {
                'name': metadata.get('name'),
                'label': metadata.get('label'),
                'custom': metadata.get('custom', False),
                'fields_count': len(metadata.get('fields', [])),
                'child_relationships_count': len(metadata.get('childRelationships', [])),
                'recordTypeInfos_count': len(metadata.get('recordTypeInfos', [])),
                'keyPrefix': metadata.get('keyPrefix', ''),
                'createable': metadata.get('createable', False),
                'updateable': metadata.get('updateable', False),
                'deletable': metadata.get('deletable', False),
                'queryable': metadata.get('queryable', False),
                'searchable': metadata.get('searchable', False),
                'layoutable': metadata.get('layoutable', False),
                'activateable': metadata.get('activateable', False),
                'undeletable': metadata.get('undeletable', False),
                'replicateable': metadata.get('replicateable', False),
                'retrieveable': metadata.get('retrieveable', False),
                'mergeable': metadata.get('mergeable', False),
                'deprecatedAndHidden': metadata.get('deprecatedAndHidden', False),
                'feedEnabled': metadata.get('feedEnabled', False),
                'hasSubtypes': metadata.get('hasSubtypes', False),
                'isSubtype': metadata.get('isSubtype', False),
                'description': metadata.get('description', 'No description available')
            }
        except Exception as e:
            logger.error(f"Error getting object details for {object_name}: {str(e)}")
            return {'error': str(e)}
    
    def get_detailed_object_info(self, object_name: str) -> Dict:
        """Get comprehensive object information for enhanced text view"""
        try:
            metadata = self.sf.restful(f'sobjects/{object_name}/describe/')
            fields = metadata.get('fields', [])
            child_relationships = metadata.get('childRelationships', [])
            
            # Calculate field statistics
            standard_fields = [f for f in fields if not f.get('custom', False)]
            custom_fields = [f for f in fields if f.get('custom', False)]
            required_fields = [f for f in fields if not f.get('nillable', True) and f.get('createable', False)]
            formula_fields = [f for f in fields if f.get('calculated', False)]
            
            # Get parent relationships (lookup/master-detail fields)
            parent_relationships = []
            for field in fields:
                if field.get('type') in ['reference', 'lookup'] and field.get('referenceTo'):
                    for ref_obj in field.get('referenceTo', []):
                        parent_relationships.append({
                            'object_name': ref_obj,
                            'field_name': field.get('name'),
                            'field_label': field.get('label'),
                            'relationship_type': 'Master-Detail' if not field.get('nillable', True) else 'Lookup',
                            'required': not field.get('nillable', True),
                            'cascade_delete': field.get('cascadeDelete', False),
                            'createable': field.get('createable', False),
                            'updateable': field.get('updateable', False)
                        })
            
            # Process child relationships with more details
            detailed_child_relationships = []
            for child_rel in child_relationships:
                if not child_rel.get('deprecatedAndHidden', False):
                    detailed_child_relationships.append({
                        'object_name': child_rel.get('childSObject'),
                        'field_name': child_rel.get('field'),
                        'relationship_name': child_rel.get('relationshipName'),
                        'cascade_delete': child_rel.get('cascadeDelete', False),
                        'restricted_delete': child_rel.get('restrictedDelete', False)
                    })
            
            return {
                # Basic object information
                'name': metadata.get('name'),
                'label': metadata.get('label'),
                'api_name': metadata.get('name'),
                'key_prefix': metadata.get('keyPrefix', 'N/A'),
                'object_type': 'Custom' if metadata.get('custom', False) else 'Standard',
                'is_custom': metadata.get('custom', False),
                
                # Object capabilities
                'createable': metadata.get('createable', False),
                'updateable': metadata.get('updateable', False),
                'deletable': metadata.get('deletable', False),
                'queryable': metadata.get('queryable', False),
                'searchable': metadata.get('searchable', False),
                'mergeable': metadata.get('mergeable', False),
                'replicateable': metadata.get('replicateable', False),
                'retrieveable': metadata.get('retrieveable', False),
                'undeletable': metadata.get('undeletable', False),
                'feed_enabled': metadata.get('feedEnabled', False),
                'layoutable': metadata.get('layoutable', False),
                
                # Field statistics
                'total_fields': len(fields),
                'standard_fields_count': len(standard_fields),
                'custom_fields_count': len(custom_fields),
                'required_fields_count': len(required_fields),
                'formula_fields_count': len(formula_fields),
                
                # Record types
                'record_types_count': len(metadata.get('recordTypeInfos', [])),
                'record_types': [{
                    'name': rt.get('name'),
                    'developer_name': rt.get('developerName'),
                    'active': rt.get('active', False),
                    'default': rt.get('defaultRecordTypeMapping', False)
                } for rt in metadata.get('recordTypeInfos', [])],
                
                # Relationships
                'parent_relationships': parent_relationships,
                'child_relationships': detailed_child_relationships,
                'parent_count': len(parent_relationships),
                'child_count': len(detailed_child_relationships),
                
                # Additional metadata
                'description': metadata.get('description', 'No description available'),
                'has_subtypes': metadata.get('hasSubtypes', False),
                'is_subtype': metadata.get('isSubtype', False),
                'deprecated_and_hidden': metadata.get('deprecatedAndHidden', False)
            }
            
        except Exception as e:
            logger.error(f"Error getting detailed object info for {object_name}: {str(e)}")
            return {'error': str(e)}
    
    def get_object_permissions(self, object_name: str) -> Dict:
        """Get comprehensive permission matrix for an object showing effective permissions per profile"""
        try:
            logger.info(f"Getting comprehensive permissions for object: {object_name}")
            
            # Get all profiles first
            profiles_query = "SELECT Id, Name FROM Profile WHERE Name != 'Automated Process' ORDER BY Name"
            profiles_result = self.sf.query(profiles_query)
            
            # Get user counts for all profiles in one query
            user_counts_query = "SELECT ProfileId, COUNT(Id) UserCount FROM User WHERE IsActive = true GROUP BY ProfileId"
            user_counts_result = self.sf.query(user_counts_query)
            
            # Create a lookup dictionary for user counts
            user_counts = {}
            for record in user_counts_result['records']:
                user_counts[record['ProfileId']] = record['UserCount']
            
            permissions_matrix = []
            
            for profile in profiles_result['records']:
                profile_id = profile['Id']
                profile_name = profile['Name']
                user_count = user_counts.get(profile_id, 0)
                
                try:
                    # Get effective permissions for this profile (includes permission sets)
                    effective_perms = self._get_effective_profile_permissions(profile_id, profile_name, object_name)
                    
                    permissions_matrix.append({
                        'profile_name': profile_name,
                        'profile_id': profile_id,
                        'user_count': user_count,
                        'create': effective_perms.get('create', False),
                        'read': effective_perms.get('read', False),
                        'edit': effective_perms.get('edit', False),
                        'delete': effective_perms.get('delete', False),
                        'view_all': effective_perms.get('view_all', False),
                        'modify_all': effective_perms.get('modify_all', False),
                        'source': effective_perms.get('source', 'no_access')
                    })
                        
                except Exception as profile_error:
                    logger.warning(f"Error getting permissions for profile {profile_name}: {str(profile_error)}")
                    # Add default no-access entry for failed profiles
                    permissions_matrix.append({
                        'profile_name': profile_name,
                        'profile_id': profile_id,
                        'user_count': user_count,
                        'create': False,
                        'read': False,
                        'edit': False,
                        'delete': False,
                        'view_all': False,
                        'modify_all': False,
                        'source': 'query_failed'
                    })
                    continue
            
            return {
                'object_name': object_name,
                'permissions': permissions_matrix,
                'total_profiles': len(permissions_matrix)
            }
            
        except Exception as e:
            logger.error(f"Error getting object permissions for {object_name}: {str(e)}")
            return {'error': str(e)}
    
    def _get_effective_profile_permissions(self, profile_id: str, profile_name: str, object_name: str) -> Dict:
        """Get effective permissions for a profile including permission sets from users with that profile"""
        try:
            # Step 1: Get profile baseline permissions
            profile_perms = self._get_profile_baseline_permissions(profile_id, profile_name, object_name)
            
            # Step 2: Get common permission sets for users with this profile
            common_permission_sets = self._get_common_permission_sets_for_profile(profile_id, object_name)
            
            # Step 3: Calculate effective permissions (profile + permission sets)
            effective_perms = {
                'create': profile_perms.get('create', False),
                'read': profile_perms.get('read', False),
                'edit': profile_perms.get('edit', False),
                'delete': profile_perms.get('delete', False),
                'view_all': profile_perms.get('view_all', False),
                'modify_all': profile_perms.get('modify_all', False)
            }
            
            # Add permission set permissions (additive)
            for perm_set in common_permission_sets:
                for perm_type in ['create', 'read', 'edit', 'delete', 'view_all', 'modify_all']:
                    if perm_set.get('permissions', {}).get(perm_type, False):
                        effective_perms[perm_type] = True
            
            # Determine source
            has_profile_perms = any(profile_perms.get(p, False) for p in ['create', 'read', 'edit', 'delete', 'view_all', 'modify_all'])
            has_permission_set_perms = len(common_permission_sets) > 0
            
            if has_profile_perms and has_permission_set_perms:
                effective_perms['source'] = 'profile_and_permission_sets'
            elif has_permission_set_perms:
                effective_perms['source'] = 'permission_sets_only'
            elif has_profile_perms:
                effective_perms['source'] = 'profile_only'
            else:
                effective_perms['source'] = 'no_access'
            
            return effective_perms
            
        except Exception as e:
            logger.error(f"Error getting effective permissions for profile {profile_name}: {str(e)}")
            return {
                'create': False, 'read': False, 'edit': False, 'delete': False,
                'view_all': False, 'modify_all': False, 'source': 'error'
            }
    
    def _get_profile_baseline_permissions(self, profile_id: str, profile_name: str, object_name: str) -> Dict:
        """Get baseline permissions from the profile itself"""
        try:
            # First check for explicit ObjectPermissions
            perm_query = f"""
                SELECT PermissionsCreate, PermissionsRead, PermissionsEdit, PermissionsDelete, 
                       PermissionsViewAllRecords, PermissionsModifyAllRecords
                FROM ObjectPermissions 
                WHERE ParentId = '{profile_id}' 
                AND SobjectType = '{object_name}'
            """
            
            perm_result = self.sf.query(perm_query)
            
            if perm_result['records']:
                # Found explicit ObjectPermissions
                perm = perm_result['records'][0]
                return {
                    'create': perm.get('PermissionsCreate', False),
                    'read': perm.get('PermissionsRead', False),
                    'edit': perm.get('PermissionsEdit', False),
                    'delete': perm.get('PermissionsDelete', False),
                    'view_all': perm.get('PermissionsViewAllRecords', False),
                    'modify_all': perm.get('PermissionsModifyAllRecords', False)
                }
            
            # No explicit ObjectPermissions - check system permissions
            profile_query = f"""
                SELECT PermissionsModifyAllData, PermissionsViewAllData, PermissionsCustomizeApplication
                FROM Profile 
                WHERE Id = '{profile_id}'
            """
            
            profile_result = self.sf.query(profile_query)
            
            if profile_result['records']:
                profile = profile_result['records'][0]
                modify_all = profile.get('PermissionsModifyAllData', False)
                view_all = profile.get('PermissionsViewAllData', False)
                customize_app = profile.get('PermissionsCustomizeApplication', False)
                
                # System Administrator logic
                if modify_all and view_all:
                    return {
                        'create': True, 'read': True, 'edit': True, 'delete': True,
                        'view_all': True, 'modify_all': True
                    }
                
                # Standard object access for profiles with customization rights
                is_standard = not object_name.endswith('__c')
                if customize_app and is_standard and object_name in ['Account', 'Contact', 'Opportunity', 'Lead', 'Case', 'Campaign']:
                    return {
                        'create': False, 'read': True, 'edit': False, 'delete': False,
                        'view_all': False, 'modify_all': False
                    }
            
            # Default: no permissions
            return {
                'create': False, 'read': False, 'edit': False, 'delete': False,
                'view_all': False, 'modify_all': False
            }
            
        except Exception as e:
            logger.error(f"Error getting profile baseline permissions: {str(e)}")
            return {
                'create': False, 'read': False, 'edit': False, 'delete': False,
                'view_all': False, 'modify_all': False
            }
    
    def _get_common_permission_sets_for_profile(self, profile_id: str, object_name: str) -> List[Dict]:
        """Get permission sets commonly assigned to users with this profile that grant access to the object"""
        try:
            # Get users with this profile
            users_query = f"SELECT Id FROM User WHERE ProfileId = '{profile_id}' AND IsActive = true LIMIT 10"
            users_result = self.sf.query(users_query)
            
            if not users_result['records']:
                return []
            
            # Get permission sets for these users (sample approach)
            user_ids = [user['Id'] for user in users_result['records'][:3]]  # Sample first 3 users
            
            permission_sets_with_access = []
            
            for user_id in user_ids:
                # Get permission sets for this user
                ps_query = f"""
                    SELECT PermissionSetId, PermissionSet.Name, PermissionSet.Label
                    FROM PermissionSetAssignment 
                    WHERE AssigneeId = '{user_id}'
                """
                
                ps_result = self.sf.query(ps_query)
                
                for ps_assignment in ps_result['records']:
                    ps_id = ps_assignment['PermissionSetId']
                    ps_name = ps_assignment['PermissionSet']['Name']
                    ps_label = ps_assignment['PermissionSet']['Label']
                    
                    # Check if this permission set has ObjectPermissions for our object
                    obj_perm_query = f"""
                        SELECT PermissionsCreate, PermissionsRead, PermissionsEdit, PermissionsDelete,
                               PermissionsViewAllRecords, PermissionsModifyAllRecords
                        FROM ObjectPermissions 
                        WHERE ParentId = '{ps_id}' AND SobjectType = '{object_name}'
                    """
                    
                    obj_perm_result = self.sf.query(obj_perm_query)
                    
                    if obj_perm_result['records']:
                        perm = obj_perm_result['records'][0]
                        
                        # Only include if it grants some access
                        if any(perm.get(p, False) for p in ['PermissionsCreate', 'PermissionsRead', 'PermissionsEdit', 'PermissionsDelete']):
                            permission_sets_with_access.append({
                                'id': ps_id,
                                'name': ps_name,
                                'label': ps_label,
                                'permissions': {
                                    'create': perm.get('PermissionsCreate', False),
                                    'read': perm.get('PermissionsRead', False),
                                    'edit': perm.get('PermissionsEdit', False),
                                    'delete': perm.get('PermissionsDelete', False),
                                    'view_all': perm.get('PermissionsViewAllRecords', False),
                                    'modify_all': perm.get('PermissionsModifyAllRecords', False)
                                }
                            })
                            break  # Found access for this permission set, no need to check other users
            
            # Remove duplicates based on permission set ID
            unique_permission_sets = []
            seen_ids = set()
            for ps in permission_sets_with_access:
                if ps['id'] not in seen_ids:
                    unique_permission_sets.append(ps)
                    seen_ids.add(ps['id'])
            
            return unique_permission_sets
            
        except Exception as e:
            logger.error(f"Error getting common permission sets for profile: {str(e)}")
            return []
    

