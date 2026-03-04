"""
Enhanced Permission Analyzer for Salesforce UAT Testing
Provides comprehensive effective permission analysis including:
- Profile baseline permissions
- Permission Set additions
- Field-level security
- Permission source attribution
"""

from typing import List, Dict, Any, Optional
from .salesforce_client import SalesforceClient
import logging

logger = logging.getLogger(__name__)

class EffectivePermissionAnalyzer:
    """Analyzes effective permissions by combining all permission sources"""
    
    def __init__(self, sf_client: SalesforceClient):
        self.sf_client = sf_client
        self._org_capabilities = None  # Cache for org capability detection
    
    def _detect_org_capabilities(self) -> Dict[str, bool]:
        """Detect what SOQL features are supported in this Salesforce org"""
        
        if self._org_capabilities is not None:
            return self._org_capabilities
        
        logger.info("=== DETECTING ORG CAPABILITIES ===")
        
        capabilities = {
            'join_queries': False,
            'like_queries': False,
            'distinct_queries': False,
            'permission_set_groups': False,
            'entity_definition': False
        }
        
        # Test JOIN queries
        try:
            join_test = self.sf_client.query(
                "SELECT p.Name, op.SobjectType FROM ObjectPermissions op JOIN Profile p ON op.ParentId = p.Id LIMIT 1"
            )
            capabilities['join_queries'] = True
            logger.info("✅ JOIN queries supported")
        except Exception:
            logger.info("❌ JOIN queries not supported")
        
        # Test LIKE queries
        try:
            like_test = self.sf_client.query(
                "SELECT SobjectType FROM ObjectPermissions WHERE SobjectType LIKE 'Account%' LIMIT 1"
            )
            capabilities['like_queries'] = True
            logger.info("✅ LIKE queries supported")
        except Exception:
            logger.info("❌ LIKE queries not supported")
        
        # Test DISTINCT queries
        try:
            distinct_test = self.sf_client.query(
                "SELECT DISTINCT SobjectType FROM ObjectPermissions LIMIT 1"
            )
            capabilities['distinct_queries'] = True
            logger.info("✅ DISTINCT queries supported")
        except Exception:
            logger.info("❌ DISTINCT queries not supported")
        
        # Test Permission Set Groups
        try:
            psg_test = self.sf_client.query(
                "SELECT Id FROM PermissionSetGroupAssignment LIMIT 1"
            )
            capabilities['permission_set_groups'] = True
            logger.info("✅ Permission Set Groups supported")
        except Exception:
            logger.info("❌ Permission Set Groups not supported")
        
        # Test EntityDefinition
        try:
            entity_test = self.sf_client.query(
                "SELECT QualifiedApiName FROM EntityDefinition WHERE QualifiedApiName = 'Account' LIMIT 1"
            )
            capabilities['entity_definition'] = True
            logger.info("✅ EntityDefinition queries supported")
        except Exception:
            logger.info("❌ EntityDefinition queries not supported")
        
        self._org_capabilities = capabilities
        
        # Log summary
        advanced_features = sum(capabilities.values())
        total_features = len(capabilities)
        logger.info(f"Org supports {advanced_features}/{total_features} advanced features")
        
        if advanced_features >= 3:
            logger.info("🚀 Using ADVANCED permission analysis (full-featured org)")
        else:
            logger.info("🔧 Using BASIC permission analysis (limited org capabilities)")
        
        return capabilities
    
    def analyze_user_permissions(self, user_id: str, object_name: str) -> Dict[str, Any]:
        """
        Comprehensive analysis of user's effective permissions on an object
        
        Returns:
        {
            'user_info': {...},
            'profile_permissions': {...},
            'permission_sets': [...],
            'field_permissions': {...},
            'effective_permissions': {...},
            'permission_sources': {...},
            'analysis_summary': {...}
        }
        """
        try:
            logger.info(f"=== STARTING EFFECTIVE PERMISSIONS ANALYSIS ===")
            logger.info(f"User ID: {user_id}, Object: {object_name}")
            
            # Get user information and profile
            logger.info(f"Step 1: Getting user information...")
            user_info = self._get_user_info(user_id)
            if not user_info or not user_info.get('profile_id'):
                logger.error(f"FAILED: Unable to retrieve user information for user ID: {user_id}")
                raise Exception(f"Unable to retrieve user information for user ID: {user_id}")
            
            logger.info(f"SUCCESS: User info retrieved - Name: {user_info.get('name')}, Profile: {user_info.get('profile_name')}, Profile ID: {user_info.get('profile_id')}")
            
            # Get profile baseline permissions
            logger.info(f"Step 2: Getting profile baseline permissions...")
            profile_permissions = self._get_profile_permissions(
                user_info['profile_id'], object_name
            )
            if not profile_permissions:
                logger.error(f"FAILED: Unable to retrieve profile permissions for profile: {user_info.get('profile_name', 'Unknown')}")
                raise Exception(f"Unable to retrieve profile permissions for profile: {user_info.get('profile_name', 'Unknown')}")
            
            logger.info(f"SUCCESS: Profile permissions retrieved - Source: {profile_permissions.get('source')}, Create: {profile_permissions.get('create')}, Read: {profile_permissions.get('read')}")
            
            # Get permission sets assigned to user
            logger.info(f"Step 3: Getting permission sets...")
            capabilities = self._detect_org_capabilities()
            
            if capabilities['permission_set_groups']:
                # ADVANCED: Include permission set groups
                logger.info(f"Querying permission set group assignments...")
                try:
                    group_query = f"""
                        SELECT PermissionSetGroupId
                        FROM PermissionSetGroupAssignment 
                        WHERE AssigneeId = '{user_id}'
                    """
                    
                    group_assignments = self.sf_client.query(group_query)
                    logger.info(f"Permission set group assignment query returned {len(group_assignments.get('records', []))} records")
                    
                    # For each permission set group, get the permission sets in that group
                    group_permission_sets = []
                    for group in group_assignments.get('records', []):
                        group_id = group['PermissionSetGroupId']
                        logger.info(f"Getting permission sets for group ID: {group_id}")
                        
                        group_ps_query = f"""
                            SELECT PermissionSet.Id, PermissionSet.Name, PermissionSet.Label,
                                   PermissionSet.Type, PermissionSet.IsOwnedByProfile
                            FROM PermissionSetGroupComponent 
                            WHERE PermissionSetGroupId = '{group_id}'
                        """
                        
                        try:
                            group_ps_result = self.sf_client.query(group_ps_query)
                            group_permission_sets.extend(group_ps_result.get('records', []))
                            logger.info(f"Found {len(group_ps_result.get('records', []))} permission sets in group {group_id}")
                        except Exception as query_error:
                            logger.error(f"Failed to get permission sets for group {group_id}: {str(query_error)}")
                    
                    # Combine direct assignments and group assignments
                    direct_assignments = self._query_direct_permission_sets(user_id)
                    all_permission_sets = list(direct_assignments.get('records', []))
                    for group_ps in group_permission_sets:
                        all_permission_sets.append({
                            'PermissionSetId': group_ps['PermissionSet']['Id'],
                            'PermissionSet': group_ps['PermissionSet']
                        })
                    
                except Exception as group_error:
                    logger.error(f"Permission set group assignment query failed: {str(group_error)}")
                    direct_assignments = self._query_direct_permission_sets(user_id)
                    all_permission_sets = list(direct_assignments.get('records', []))
            else:
                # BASIC: Skip permission set groups
                logger.info(f"Skipping permission set groups - not supported in this org edition")
                direct_assignments = self._query_direct_permission_sets(user_id)
                all_permission_sets = list(direct_assignments.get('records', []))
            
            # Now process the permission sets to get their ObjectPermissions
            permission_sets = self._process_permission_sets(all_permission_sets, object_name)
            if permission_sets is None:
                permission_sets = []  # Default to empty list if None
            
            logger.info(f"SUCCESS: Found {len(permission_sets)} permission sets for user")
            for i, ps in enumerate(permission_sets):
                logger.info(f"  Permission Set {i+1}: {ps.get('label', 'Unknown')} - Grants Access: {ps.get('grants_access', False)}")
            
            # Get field-level security  
            logger.info(f"Step 4: Getting field-level permissions...")
            field_permissions = self._get_field_permissions(user_id, object_name)
            if not field_permissions:
                field_permissions = {'field_count': 0, 'accessible_fields': 0, 'editable_fields': 0}
            
            logger.info(f"SUCCESS: Field permissions - Total: {field_permissions.get('field_count', 0)}, Accessible: {field_permissions.get('accessible_fields', 0)}, Editable: {field_permissions.get('editable_fields', 0)}")
            
            # Calculate effective permissions
            logger.info(f"Step 5: Calculating effective permissions...")
            effective_permissions = self._calculate_effective_permissions(
                profile_permissions, permission_sets, field_permissions
            )
            
            logger.info(f"SUCCESS: Effective permissions calculated - Create: {effective_permissions.get('create')}, Read: {effective_permissions.get('read')}, Edit: {effective_permissions.get('edit')}")
            
            # Determine permission sources
            logger.info(f"Step 6: Analyzing permission sources...")
            permission_sources = self._analyze_permission_sources(
                profile_permissions, permission_sets, effective_permissions
            )
            
            total_sources = sum(len(source_info.get('sources', [])) for source_info in permission_sources.values())
            logger.info(f"SUCCESS: Permission sources analyzed - Total sources: {total_sources}")
            
            # Create analysis summary
            logger.info(f"Step 7: Creating analysis summary...")
            analysis_summary = self._create_analysis_summary(
                user_info, effective_permissions, permission_sources
            )
            
            logger.info(f"SUCCESS: Analysis complete - Granted permissions: {analysis_summary.get('granted_permissions', [])}")
            logger.info(f"=== EFFECTIVE PERMISSIONS ANALYSIS COMPLETE ===")
            
            return {
                'user_info': user_info,
                'profile_permissions': profile_permissions,
                'permission_sets': permission_sets,
                'field_permissions': field_permissions,
                'effective_permissions': effective_permissions,
                'permission_sources': permission_sources,
                'analysis_summary': analysis_summary,
                'timestamp': self._get_timestamp()
            }
            
        except Exception as e:
            logger.error(f"=== EFFECTIVE PERMISSIONS ANALYSIS FAILED ===")
            logger.error(f"Error analyzing permissions for user {user_id} on {object_name}: {str(e)}")
            logger.error(f"Exception type: {type(e).__name__}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {
                'error': str(e),
                'user_id': user_id,
                'object_name': object_name,
                'timestamp': self._get_timestamp()
            }
    
    def _get_user_info(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive user information"""
        try:
            # Query user details including profile
            user_query = f"""
                SELECT Id, Name, Username, Email, ProfileId, Profile.Name, 
                       IsActive, UserRoleId, UserRole.Name
                FROM User 
                WHERE Id = '{user_id}'
            """
            
            # Execute query with additional error handling
            try:
                user_result = self.sf_client.query(user_query)
            except Exception as query_error:
                logger.error(f"Salesforce query failed for user {user_id}: {str(query_error)}")
                raise Exception(f"Failed to query user information: {str(query_error)}")
            
            # Check if query result is valid
            if not user_result or not user_result.get('records') or len(user_result['records']) == 0:
                raise Exception(f"User {user_id} not found or query failed")
            
            user = user_result['records'][0]
            
            # Safe access to Profile relationship
            profile_name = 'Unknown Profile'
            if user.get('Profile') and user['Profile'].get('Name'):
                profile_name = user['Profile']['Name']
            
            # Safe access to UserRole relationship
            role_name = None
            if user.get('UserRole') and user['UserRole'].get('Name'):
                role_name = user['UserRole']['Name']
            
            return {
                'id': user.get('Id', user_id),
                'name': user.get('Name', 'Unknown User'),
                'username': user.get('Username', 'Unknown'),
                'email': user.get('Email', 'Unknown'),
                'profile_id': user.get('ProfileId'),
                'profile_name': profile_name,
                'is_active': user.get('IsActive', False),
                'role_id': user.get('UserRoleId'),
                'role_name': role_name
            }
            
        except Exception as e:
            logger.error(f"Error getting user info for {user_id}: {str(e)}")
            raise
    
    def _get_profile_permissions(self, profile_id: str, object_name: str) -> Dict[str, Any]:
        """Get profile baseline permissions for an object"""
        try:
            # First get the profile details including system permissions
            profile_query = f"""
                SELECT Id, Name, PermissionsModifyAllData, PermissionsViewAllData,
                       PermissionsManageUsers, PermissionsCustomizeApplication,
                       PermissionsEditTask, PermissionsManageLeads, PermissionsTransferAnyLead,
                       PermissionsViewAllActivities, PermissionsEditOppLineItemUnitPrice,
                       PermissionsManageCases
                FROM Profile 
                WHERE Id = '{profile_id}'
            """
            
            # Execute profile query with error handling
            try:
                profile_result = self.sf_client.query(profile_query)
            except Exception as query_error:
                logger.error(f"Profile query failed for profile {profile_id}: {str(query_error)}")
                return {
                    'create': False, 'read': False, 'edit': False, 'delete': False,
                    'view_all': False, 'modify_all': False, 
                    'source': 'profile_query_failed',
                    'profile_name': 'Query Failed'
                }
            profile_name = ''
            is_system_admin = False
            profile_data = None
            
            if profile_result and profile_result.get('records') and len(profile_result['records']) > 0:
                profile_data = profile_result['records'][0]
                profile_name = profile_data.get('Name', 'Unknown Profile')
                
                # Special handling for Automated Process users
                if profile_name == 'Automated Process':
                    return {
                        'create': False, 'read': True, 'edit': False, 'delete': False,
                        'view_all': False, 'modify_all': False,
                        'source': 'automated_process',
                        'profile_name': profile_name
                    }
                
                # Check if profile has system-level admin permissions
                is_system_admin = (
                    profile_data.get('PermissionsModifyAllData', False) and 
                    profile_data.get('PermissionsViewAllData', False)
                )
                
                # COMPREHENSIVE SYSTEM PERMISSIONS CHECK
                logger.info(f"=== PROFILE SYSTEM PERMISSIONS ANALYSIS ===")
                logger.info(f"Profile: {profile_name}")
                logger.info(f"System Admin: {is_system_admin}")
                
                # Check all relevant system permissions
                view_all_data = profile_data.get('PermissionsViewAllData', False)
                modify_all_data = profile_data.get('PermissionsModifyAllData', False)
                customize_app = profile_data.get('PermissionsCustomizeApplication', False)
                manage_users = profile_data.get('PermissionsManageUsers', False)
                
                logger.info(f"ViewAllData: {view_all_data}, ModifyAllData: {modify_all_data}")
                logger.info(f"CustomizeApplication: {customize_app}, ManageUsers: {manage_users}")
                
                # Check for marketing/sales related permissions that might grant Campaign access
                marketing_perms = {
                    'PermissionsEditTask': profile_data.get('PermissionsEditTask', False),
                    'PermissionsManageLeads': profile_data.get('PermissionsManageLeads', False),
                    'PermissionsTransferAnyLead': profile_data.get('PermissionsTransferAnyLead', False),
                    'PermissionsViewAllActivities': profile_data.get('PermissionsViewAllActivities', False),
                    'PermissionsEditOppLineItemUnitPrice': profile_data.get('PermissionsEditOppLineItemUnitPrice', False),
                    'PermissionsManageCases': profile_data.get('PermissionsManageCases', False)
                }
                
                logger.info(f"Marketing/Sales Permissions:")
                for perm_name, perm_value in marketing_perms.items():
                    if perm_value:
                        logger.info(f"  ✅ {perm_name}: {perm_value}")
                    else:
                        logger.info(f"  ❌ {perm_name}: {perm_value}")
                
                # Check if ANY of these permissions might grant Campaign access
                has_campaign_relevant_perms = any(marketing_perms.values()) or customize_app or view_all_data
                logger.info(f"Has Campaign-relevant permissions: {has_campaign_relevant_perms}")
            else:
                # Handle case where profile query fails or returns no results
                return {
                    'create': False, 'read': False, 'edit': False, 'delete': False,
                    'view_all': False, 'modify_all': False, 
                    'source': 'profile_query_error',
                    'profile_name': 'Unknown Profile'
                }
            
            # Query ObjectPermissions for the profile
            # Note: SobjectType in ObjectPermissions uses API names, not labels
            perm_query = f"""
                SELECT PermissionsCreate, PermissionsRead, PermissionsEdit, PermissionsDelete,
                       PermissionsViewAllRecords, PermissionsModifyAllRecords, SobjectType
                FROM ObjectPermissions 
                WHERE ParentId = '{profile_id}' 
                AND SobjectType = '{object_name}'
            """
            
            logger.info(f"Querying ObjectPermissions for profile {profile_name} ({profile_id}) on object {object_name}")
            
            try:
                perm_result = self.sf_client.query(perm_query)
                logger.info(f"ObjectPermissions query returned {len(perm_result.get('records', []))} records")
            except Exception as query_error:
                logger.error(f"ObjectPermissions query failed: {str(query_error)}")
                perm_result = {'records': []}
            
            if perm_result['records']:
                # Explicit permissions found
                perm = perm_result['records'][0]
                logger.info(f"Found explicit ObjectPermissions for {object_name}: Create={perm['PermissionsCreate']}, Read={perm['PermissionsRead']}")
                return {
                    'create': perm['PermissionsCreate'],
                    'read': perm['PermissionsRead'],
                    'edit': perm['PermissionsEdit'],
                    'delete': perm['PermissionsDelete'],
                    'view_all': perm['PermissionsViewAllRecords'],
                    'modify_all': perm['PermissionsModifyAllRecords'],
                    'source': 'profile_explicit'
                }
            else:
                # No explicit permissions found - let's debug this
                logger.warning(f"No ObjectPermissions found for profile {profile_name} on object {object_name}")
                
                # Check if profile has ANY ObjectPermissions at all (for debugging)
                debug_query = f"""
                    SELECT COUNT() FROM ObjectPermissions WHERE ParentId = '{profile_id}'
                """
                try:
                    debug_result = self.sf_client.query(debug_query)
                    total_perms = debug_result.get('totalSize', 0)
                    logger.info(f"Profile {profile_name} has {total_perms} total ObjectPermissions records")
                except Exception as e:
                    logger.error(f"Debug query failed: {str(e)}")
                
                # Check system admin status
                if is_system_admin:
                    # Profile has system-level admin permissions (Modify All Data + View All Data)
                    # These profiles have implicit access to all objects
                    logger.info(f"Profile {profile_name} is system admin - granting implicit permissions")
                    return {
                        'create': True,
                        'read': True,
                        'edit': True,
                        'delete': True,
                        'view_all': True,
                        'modify_all': True,
                        'source': 'profile_system_admin',
                        'profile_name': profile_name
                    }
                elif has_campaign_relevant_perms:
                    # Profile has system permissions - but let's discover what they actually grant
                    logger.info(f"Profile {profile_name} has system permissions - discovering actual grants for {object_name}")
                    
                    # ADAPTIVE APPROACH: Use advanced or basic based on org capabilities
                    capabilities = self._detect_org_capabilities()
                    
                    if capabilities['join_queries']:
                        # ADVANCED APPROACH: Use discovery queries (full-featured orgs)
                        logger.info(f"Profile {profile_name} has system permissions - using ADVANCED discovery for {object_name}")
                        
                        discovery_query = f"""
                            SELECT DISTINCT p.Name, op.SobjectType, op.PermissionsRead, op.PermissionsCreate, 
                                   op.PermissionsEdit, op.PermissionsDelete, op.PermissionsViewAllRecords,
                                   p.PermissionsCustomizeApplication, p.PermissionsViewAllData
                            FROM ObjectPermissions op
                            JOIN Profile p ON op.ParentId = p.Id
                            WHERE op.SobjectType = '{object_name}'
                            AND (p.PermissionsCustomizeApplication = true OR p.PermissionsViewAllData = true)
                            LIMIT 10
                        """
                        
                        try:
                            discovery_result = self.sf_client.query(discovery_query)
                            logger.info(f"  DISCOVERY: Found {len(discovery_result.get('records', []))} profiles with ObjectPermissions for {object_name}")
                            
                            # Analyze what permissions profiles with similar system permissions actually have
                            discovered_permissions = None
                            for record in discovery_result.get('records', []):
                                prof_name = record['Name']
                                has_customize = record.get('PermissionsCustomizeApplication', False)
                                has_view_all = record.get('PermissionsViewAllData', False)
                                
                                logger.info(f"    Profile {prof_name}: CustomizeApp={has_customize}, ViewAll={has_view_all}")
                                logger.info(f"      ObjectPermissions: Read={record['PermissionsRead']}, Create={record['PermissionsCreate']}, Edit={record['PermissionsEdit']}")
                                
                                # If this profile has similar system permissions to ours, use its ObjectPermissions
                                if (customize_app and has_customize) or (view_all_data and has_view_all):
                                    discovered_permissions = {
                                        'create': record['PermissionsCreate'],
                                        'read': record['PermissionsRead'],
                                        'edit': record['PermissionsEdit'],
                                        'delete': record['PermissionsDelete'],
                                        'view_all': record['PermissionsViewAllRecords'],
                                        'modify_all': False,
                                        'source': 'profile_discovered_permissions',
                                        'profile_name': profile_name,
                                        'discovered_from': prof_name
                                    }
                                    logger.info(f"  DISCOVERED: Using permissions pattern from {prof_name}")
                                    break
                            
                            if discovered_permissions:
                                return discovered_permissions
                            else:
                                logger.info(f"  No matching permission patterns found - using conservative defaults")
                                
                        except Exception as discovery_error:
                            logger.error(f"  Discovery query failed: {str(discovery_error)}")
                    else:
                        # BASIC APPROACH: Conservative permissions (limited orgs)
                        logger.info(f"Profile {profile_name} has system permissions - using BASIC approach for {object_name}")
                    
                    # Fallback: Conservative permissions based on system permissions
                    if view_all_data:
                        logger.info(f"  Fallback: Granting read access via ViewAllData permission")
                        return {
                            'create': False,
                            'read': True,
                            'edit': False,
                            'delete': False,
                            'view_all': True,
                            'modify_all': False,
                            'source': 'profile_view_all_data_fallback',
                            'profile_name': profile_name
                        }
                    else:
                        logger.info(f"  Fallback: No clear permission pattern - returning no access")
                # If we reach here, check Organization-Wide Defaults as final fallback
                logger.info(f"Profile {profile_name} has no explicit ObjectPermissions or discoverable permissions for {object_name}")
                logger.info(f"Checking Organization-Wide Defaults (OWD) for {object_name}...")
                
                # ADAPTIVE OWD checking based on org capabilities
                capabilities = self._detect_org_capabilities()
                
                if capabilities['entity_definition']:
                    # ADVANCED: Use EntityDefinition queries
                    logger.info(f"Checking Organization-Wide Defaults (OWD) for {object_name}...")
                    
                    try:
                        owd_query = f"""
                            SELECT SobjectType, DefaultInternalAccess, DefaultExternalAccess
                            FROM EntityDefinition 
                            WHERE QualifiedApiName = '{object_name}'
                        """
                        
                        owd_result = self.sf_client.query(owd_query)
                        if owd_result.get('records'):
                            owd_record = owd_result['records'][0]
                            internal_access = owd_record.get('DefaultInternalAccess', 'None')
                            external_access = owd_record.get('DefaultExternalAccess', 'None')
                            
                            logger.info(f"  OWD for {object_name}: Internal={internal_access}, External={external_access}")
                            
                            # If OWD grants read access to internal users
                            if internal_access in ['Read', 'ReadWrite', 'ReadWriteTransfer']:
                                logger.info(f"  OWD grants access - returning read permission via Organization-Wide Defaults")
                                return {
                                    'create': internal_access in ['ReadWrite', 'ReadWriteTransfer'],
                                    'read': True,
                                    'edit': internal_access in ['ReadWrite', 'ReadWriteTransfer'],
                                    'delete': False,  # OWD typically doesn't grant delete
                                    'view_all': False,
                                    'modify_all': False,
                                    'source': 'profile_owd_access',
                                    'profile_name': profile_name,
                                    'owd_level': internal_access
                                }
                            else:
                                logger.info(f"  OWD does not grant access: {internal_access}")
                        else:
                            logger.warning(f"  No OWD information found for {object_name}")
                            
                    except Exception as owd_error:
                        logger.error(f"  OWD query failed: {str(owd_error)}")
                else:
                    # BASIC: Skip OWD checking
                    logger.info(f"Skipping OWD check - EntityDefinition not supported in this org")
                
                # Final fallback - no permissions found anywhere
                logger.info(f"Returning no profile permissions - will rely on permission sets for access")
                return {
                    'create': False,
                    'read': False,
                    'edit': False,
                    'delete': False,
                    'view_all': False,
                    'modify_all': False,
                    'source': 'profile_no_discoverable_permissions',
                    'profile_name': profile_name
                }
                
        except Exception as e:
            logger.error(f"Error getting profile permissions: {str(e)}")
            return {
                'create': False, 'read': False, 'edit': False, 'delete': False,
                'view_all': False, 'modify_all': False, 'source': 'error'
            }
    
    def _get_user_permission_sets(self, user_id: str, object_name: str) -> List[Dict[str, Any]]:
        """Get all permission sets assigned to user with object permissions"""
        try:
            logger.info(f"=== GETTING PERMISSION SETS FOR USER {user_id} ON OBJECT {object_name} ===")
            
            # Get all permission sets assigned to user (both direct and via groups)
            # First get direct permission set assignments
            assignment_query = f"""
                SELECT PermissionSetId, PermissionSet.Name, PermissionSet.Label,
                       PermissionSet.Type, PermissionSet.IsOwnedByProfile
                FROM PermissionSetAssignment 
                WHERE AssigneeId = '{user_id}'
                AND PermissionSet.IsOwnedByProfile = false
            """
            
            # Also get permission sets from Permission Set Groups (if available in this org)
            # Note: Permission Set Groups might not be available in all Salesforce editions
            group_assignment_query = f"""
                SELECT PermissionSetGroupId
                FROM PermissionSetGroupAssignment 
                WHERE AssigneeId = '{user_id}'
            """
            
            logger.info(f"Querying direct permission set assignments...")
            
            try:
                assignments = self.sf_client.query(assignment_query)
                logger.info(f"Direct permission set assignment query returned {len(assignments.get('records', []))} records")
            except Exception as query_error:
                logger.error(f"Direct permission set assignment query failed: {str(query_error)}")
                assignments = {'records': []}
            
            all_permission_sets = assignments.get('records', [])
            
            logger.info(f"Total permission sets (direct + groups): {len(all_permission_sets)}")
            
            # ADAPTIVE: Use diagnostic queries if supported
            capabilities = self._detect_org_capabilities()
            
            if capabilities['like_queries'] and object_name == 'Campaign' and len(all_permission_sets) > 0:
                # ADVANCED: Use LIKE queries for diagnostics
                campaign_check_query = f"""
                    SELECT DISTINCT SobjectType 
                    FROM ObjectPermissions 
                    WHERE SobjectType LIKE '%Campaign%'
                    ORDER BY SobjectType
                """
                
                try:
                    campaign_check = self.sf_client.query(campaign_check_query)
                    logger.info(f"DIAGNOSTIC: Found {len(campaign_check.get('records', []))} Campaign-related objects in ObjectPermissions:")
                    for obj in campaign_check.get('records', []):
                        logger.info(f"  - {obj['SobjectType']}")
                except Exception as check_error:
                    logger.error(f"Campaign object check failed: {str(check_error)}")
            else:
                # BASIC: Skip diagnostic queries
                logger.info(f"Skipping diagnostic queries - LIKE/DISTINCT not supported in this org")
            
            permission_sets = []
            
            for i, assignment in enumerate(all_permission_sets):
                perm_set_id = assignment['PermissionSetId']
                perm_set_name = assignment['PermissionSet']['Name']
                perm_set_label = assignment['PermissionSet']['Label']
                
                logger.info(f"Processing Permission Set {i+1}: {perm_set_label} ({perm_set_name}) - ID: {perm_set_id}")
                
                # Simplified diagnostic - just count total permissions
                try:
                    count_query = f"""
                        SELECT Id
                        FROM ObjectPermissions 
                        WHERE ParentId = '{perm_set_id}'
                    """
                    
                    count_result = self.sf_client.query(count_query)
                    total_perms = len(count_result.get('records', []))
                    logger.info(f"  Permission set {perm_set_label} has {total_perms} total ObjectPermissions")
                        
                except Exception as count_error:
                    logger.error(f"  Count query failed for {perm_set_label}: {str(count_error)}")
                
                # Get object permissions for this permission set
                obj_perm_query = f"""
                    SELECT PermissionsCreate, PermissionsRead, PermissionsEdit, PermissionsDelete,
                           PermissionsViewAllRecords, PermissionsModifyAllRecords
                    FROM ObjectPermissions 
                    WHERE ParentId = '{perm_set_id}' 
                    AND SobjectType = '{object_name}'
                """
                
                logger.info(f"  Querying ObjectPermissions for permission set {perm_set_label} on object {object_name}")
                
                try:
                    obj_perms = self.sf_client.query(obj_perm_query)
                    logger.info(f"  ObjectPermissions query returned {len(obj_perms.get('records', []))} records")
                except Exception as query_error:
                    logger.error(f"  ObjectPermissions query failed for {perm_set_label}: {str(query_error)}")
                    continue
                
                if obj_perms.get('records'):
                    perm = obj_perms['records'][0]
                    grants_access = any([
                        perm['PermissionsCreate'],
                        perm['PermissionsRead'],
                        perm['PermissionsEdit'],
                        perm['PermissionsDelete'],
                        perm['PermissionsViewAllRecords'],
                        perm['PermissionsModifyAllRecords']
                    ])
                    
                    logger.info(f"  SUCCESS: Found ObjectPermissions for {perm_set_label}")
                    logger.info(f"    Create: {perm['PermissionsCreate']}, Read: {perm['PermissionsRead']}, Edit: {perm['PermissionsEdit']}")
                    logger.info(f"    Delete: {perm['PermissionsDelete']}, View All: {perm['PermissionsViewAllRecords']}, Modify All: {perm['PermissionsModifyAllRecords']}")
                    logger.info(f"    Grants Access: {grants_access}")
                    
                    permission_sets.append({
                        'id': perm_set_id,
                        'name': perm_set_name,
                        'label': perm_set_label,
                        'permissions': {
                            'create': perm['PermissionsCreate'],
                            'read': perm['PermissionsRead'],
                            'edit': perm['PermissionsEdit'],
                            'delete': perm['PermissionsDelete'],
                            'view_all': perm['PermissionsViewAllRecords'],
                            'modify_all': perm['PermissionsModifyAllRecords']
                        },
                        'grants_access': grants_access,
                        'source_type': 'object_permissions'
                    })
                else:
                    logger.warning(f"  No ObjectPermissions found for permission set {perm_set_label} on object {object_name}")
                    
                    # ADAPTIVE: Use system permission checks if needed
                    capabilities = self._detect_org_capabilities()
                    
                    if capabilities['join_queries']:
                        # ADVANCED: Use system permission analysis
                        system_perm_query = f"""
                            SELECT PermissionsViewAllData, PermissionsModifyAllData, PermissionsEditTask,
                                   PermissionsManageLeads, PermissionsTransferAnyLead, PermissionsViewAllActivities
                            FROM PermissionSet 
                            WHERE Id = '{perm_set_id}'
                        """
                        
                        try:
                            system_perms = self.sf_client.query(system_perm_query)
                            if system_perms.get('records'):
                                sys_perm = system_perms['records'][0]
                                
                                # Check for system-level permissions that might grant Campaign access
                                has_view_all = sys_perm.get('PermissionsViewAllData', False)
                                has_modify_all = sys_perm.get('PermissionsModifyAllData', False)
                                has_manage_leads = sys_perm.get('PermissionsManageLeads', False)
                                has_view_activities = sys_perm.get('PermissionsViewAllActivities', False)
                                
                                logger.info(f"  SYSTEM PERMISSIONS for {perm_set_label}:")
                                logger.info(f"    ViewAllData: {has_view_all}, ModifyAllData: {has_modify_all}")
                                logger.info(f"    ManageLeads: {has_manage_leads}, ViewAllActivities: {has_view_activities}")
                                
                                # For Campaign object, check if any system permissions grant access
                                if object_name == 'Campaign':
                                    grants_campaign_access = False
                                    campaign_permissions = {'create': False, 'read': False, 'edit': False, 'delete': False, 'view_all': False, 'modify_all': False}
                                    
                                    if has_view_all and has_modify_all:
                                        # Full system admin permissions
                                        campaign_permissions = {'create': True, 'read': True, 'edit': True, 'delete': True, 'view_all': True, 'modify_all': True}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign access via ViewAllData + ModifyAllData")
                                    elif has_view_all:
                                        # View all data permission
                                        campaign_permissions = {'create': False, 'read': True, 'edit': False, 'delete': False, 'view_all': True, 'modify_all': False}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign READ access via ViewAllData")
                                    elif has_manage_leads or has_view_activities:
                                        # Marketing/sales related permissions might grant Campaign read access
                                        campaign_permissions = {'create': False, 'read': True, 'edit': False, 'delete': False, 'view_all': False, 'modify_all': False}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign read access via marketing/sales permissions")
                                    
                                    if grants_campaign_access:
                                        permission_sets.append({
                                            'id': perm_set_id,
                                            'name': perm_set_name,
                                            'label': perm_set_label,
                                            'permissions': campaign_permissions,
                                            'grants_access': True,
                                            'source_type': 'system_permissions'
                                        })
                                        logger.info(f"  SUCCESS: Added {perm_set_label} with system-level Campaign permissions")
                        
                        except Exception as sys_perm_error:
                            logger.error(f"  System permissions query failed for {perm_set_label}: {str(sys_perm_error)}")
                    else:
                        # BASIC: Skip system permission checks - focus on ObjectPermissions
                        logger.info(f"  Skipping system permission checks - focusing on explicit ObjectPermissions")
            
            logger.info(f"=== PERMISSION SETS SUMMARY ===")
            logger.info(f"Total permission sets found: {len(permission_sets)}")
            for ps in permission_sets:
                source_info = f" (via {ps.get('source_type', 'object_permissions')})"
                logger.info(f"  - {ps['label']}: Grants Access = {ps['grants_access']}{source_info}")
            
            return permission_sets
            
        except Exception as e:
            logger.error(f"=== PERMISSION SETS QUERY FAILED ===")
            logger.error(f"Error getting permission sets: {str(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return []
    
    def _get_object_fields(self, object_name: str) -> List[Dict]:
        """Get all fields for a Salesforce object"""
        try:
            logger.info(f"Getting fields for object: {object_name}")
            # Use describe to get field metadata
            describe_result = self.sf_client.sf.__getattr__(object_name).describe()
            fields = []
            
            for field in describe_result['fields']:
                fields.append({
                    'name': field['name'],
                    'label': field['label'],
                    'type': field['type'],
                    'updateable': field['updateable'],
                    'createable': field['createable']
                })
            
            logger.info(f"Successfully retrieved {len(fields)} fields for {object_name}")
            return fields
            
        except Exception as e:
            logger.error(f"Error getting fields for {object_name}: {str(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
            # Return some common fields as fallback for testing
            logger.info(f"Returning fallback fields for {object_name}")
            return [
                {'name': 'Id', 'label': 'Record ID', 'type': 'id', 'updateable': False, 'createable': False},
                {'name': 'Name', 'label': 'Name', 'type': 'string', 'updateable': True, 'createable': True},
                {'name': 'CreatedDate', 'label': 'Created Date', 'type': 'datetime', 'updateable': False, 'createable': False},
                {'name': 'LastModifiedDate', 'label': 'Last Modified Date', 'type': 'datetime', 'updateable': False, 'createable': False}
            ]
    
    def _get_field_permissions(self, user_id: str, object_name: str) -> Dict[str, Any]:
        """Get field-level security information with enhanced field discovery"""
        try:
            # First, get all fields for the object
            all_fields = self._get_object_fields(object_name)
            logger.info(f"Found {len(all_fields)} fields for {object_name}")
            
            # Get user's profile and permission sets
            user_info = self._get_user_info(user_id)
            profile_id = user_info['profile_id']
            
            # Get permission set IDs
            perm_sets = self._get_user_permission_sets(user_id, object_name)
            perm_set_ids = [ps['id'] for ps in perm_sets]
            all_parent_ids = [profile_id] + perm_set_ids
            
            # Initialize field access with all fields (default: accessible if no FLS restrictions)
            field_access = {}
            for field in all_fields:
                field_access[field['name']] = {
                    'read': True,  # Default to accessible unless restricted
                    'edit': field.get('updateable', False),  # Based on field metadata
                    'label': field.get('label', field['name']),
                    'type': field.get('type', 'unknown')
                }
            
            # Now check for explicit field-level security restrictions
            if all_parent_ids:
                parent_ids_str = "', '".join(all_parent_ids)
                field_perm_query = f"""
                    SELECT Field, PermissionsRead, PermissionsEdit, ParentId
                    FROM FieldPermissions 
                    WHERE ParentId IN ('{parent_ids_str}')
                    AND SobjectType = '{object_name}'
                """
                
                logger.info(f"Field permissions query: {field_perm_query}")
                field_perms = self.sf_client.query(field_perm_query)
                logger.info(f"Field permissions found: {len(field_perms.get('records', []))} records")
                
                # Apply explicit field-level security
                for perm in field_perms['records']:
                    field_name = perm['Field']
                    if field_name in field_access:
                        # FLS overrides default permissions
                        field_access[field_name]['read'] = perm['PermissionsRead']
                        field_access[field_name]['edit'] = perm['PermissionsEdit']
            
            accessible_count = sum(1 for f in field_access.values() if f['read'])
            editable_count = sum(1 for f in field_access.values() if f['edit'])
            
            return {
                'field_count': len(field_access),
                'accessible_fields': accessible_count,
                'editable_fields': editable_count,
                'field_details': field_access
            }
            
        except Exception as e:
            logger.error(f"Error getting field permissions: {str(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {
                'field_count': 0, 
                'accessible_fields': 0, 
                'editable_fields': 0,
                'field_details': {}
            }
    
    def _calculate_effective_permissions(self, profile_perms: Dict, perm_sets: List[Dict], 
                                       field_perms: Dict) -> Dict[str, Any]:
        """Calculate the final effective permissions"""
        # Start with profile baseline
        effective = {
            'create': profile_perms.get('create', False),
            'read': profile_perms.get('read', False),
            'edit': profile_perms.get('edit', False),
            'delete': profile_perms.get('delete', False),
            'view_all': profile_perms.get('view_all', False),
            'modify_all': profile_perms.get('modify_all', False)
        }
        
        # Permission sets can only grant additional permissions, never restrict
        for perm_set in perm_sets:
            perms = perm_set.get('permissions', {})
            effective['create'] = effective['create'] or perms.get('create', False)
            effective['read'] = effective['read'] or perms.get('read', False)
            effective['edit'] = effective['edit'] or perms.get('edit', False)
            effective['delete'] = effective['delete'] or perms.get('delete', False)
            effective['view_all'] = effective['view_all'] or perms.get('view_all', False)
            effective['modify_all'] = effective['modify_all'] or perms.get('modify_all', False)
        
        # Add field-level summary with detailed field information
        effective['field_access'] = {
            'total_fields': field_perms.get('field_count', 0),
            'accessible_fields': field_perms.get('accessible_fields', 0),
            'editable_fields': field_perms.get('editable_fields', 0),
            'field_details': field_perms.get('field_details', {})
        }
        
        return effective
    
    def _analyze_permission_sources(self, profile_perms: Dict, perm_sets: List[Dict], 
                                  effective_perms: Dict) -> Dict[str, Any]:
        """Determine the source of each permission"""
        sources = {}
        
        for perm_type in ['create', 'read', 'edit', 'delete', 'view_all', 'modify_all']:
            sources[perm_type] = {
                'granted': effective_perms.get(perm_type, False),
                'sources': []
            }
            
            # Check profile
            if profile_perms.get(perm_type, False):
                profile_source = profile_perms.get('source', 'profile')
                profile_name = profile_perms.get('profile_name', 'Profile')
                
                if profile_source == 'profile_system_admin':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (System Admin - Modify All Data)',
                        'grants': True
                    })
                elif profile_source == 'profile_standard_object_access':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Standard Object Access)',
                        'grants': True
                    })
                elif profile_source == 'profile_explicit':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Explicit Permission)',
                        'grants': True
                    })
                elif profile_source == 'automated_process':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (System User - Limited Access)',
                        'grants': True
                    })
                elif profile_source == 'profile_query_error':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': 'Profile Query Error - Unable to determine permissions',
                        'grants': True
                    })
                elif profile_source == 'profile_query_failed':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': 'Profile Query Failed - Salesforce API Error',
                        'grants': True
                    })
                elif profile_source == 'profile_no_explicit_permissions':
                    # Profile has no explicit ObjectPermissions - don't add as a source
                    # This allows permission sets to be the actual source
                    pass
                elif profile_source == 'profile_view_all_data':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (View All Data)',
                        'grants': True
                    })
                elif profile_source == 'profile_customize_application':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Customize Application)',
                        'grants': True
                    })
                elif profile_source == 'profile_marketing_permissions':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Marketing/Sales Permissions)',
                        'grants': True
                    })
                elif profile_source == 'profile_discovered_permissions':
                    discovered_from = profile_permissions.get('discovered_from', 'Unknown Profile')
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Discovered from {discovered_from})',
                        'grants': True
                    })
                elif profile_source == 'profile_view_all_data_fallback':
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (View All Data - Fallback)',
                        'grants': True
                    })
                elif profile_source == 'profile_no_discoverable_permissions':
                    # Don't add as source - no permissions granted
                    pass
                elif profile_source == 'profile_owd_access':
                    owd_level = profile_permissions.get('owd_level', 'Read')
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': f'{profile_name} (Organization-Wide Default: {owd_level})',
                        'grants': True
                    })
                else:
                    sources[perm_type]['sources'].append({
                        'type': 'profile',
                        'name': 'Profile Baseline',
                        'grants': True
                    })
            
            # Check permission sets
            for perm_set in perm_sets:
                if perm_set.get('permissions', {}).get(perm_type, False):
                    sources[perm_type]['sources'].append({
                        'type': 'permission_set',
                        'name': perm_set['label'],
                        'grants': True
                    })
        
        return sources
    
    def _create_analysis_summary(self, user_info: Dict, effective_perms: Dict, 
                               sources: Dict) -> Dict[str, Any]:
        """Create a human-readable analysis summary"""
        granted_perms = [perm for perm, granted in effective_perms.items() 
                        if granted and perm != 'field_access']
        
        total_sources = sum(len(source_info['sources']) for source_info in sources.values())
        
        return {
            'user_name': user_info['name'],
            'profile_name': user_info['profile_name'],
            'granted_permissions': granted_perms,
            'permission_count': len(granted_perms),
            'total_permission_sources': total_sources,
            'has_field_access': effective_perms.get('field_access', {}).get('accessible_fields', 0) > 0
        }
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def _query_direct_permission_sets(self, user_id: str) -> Dict[str, Any]:
        """Query direct permission set assignments for a user"""
        logger.info(f"Querying direct permission set assignments...")
        
        assignment_query = f"""
            SELECT PermissionSetId, PermissionSet.Name, PermissionSet.Label,
                   PermissionSet.Type, PermissionSet.IsOwnedByProfile
            FROM PermissionSetAssignment 
            WHERE AssigneeId = '{user_id}'
        """
        
        try:
            assignments = self.sf_client.query(assignment_query)
            logger.info(f"Direct permission set assignment query returned {len(assignments.get('records', []))} records")
            return assignments
        except Exception as query_error:
            logger.error(f"Direct permission set assignment query failed: {str(query_error)}")
            return {'records': []}
    
    def _process_permission_sets(self, all_permission_sets: List[Dict], object_name: str) -> List[Dict]:
        """Process permission sets to get their ObjectPermissions for the specified object"""
        logger.info(f"=== GETTING PERMISSION SETS FOR USER ON OBJECT {object_name} ===")
        logger.info(f"Total permission sets (direct + groups): {len(all_permission_sets)}")
        
        # ADAPTIVE: Use diagnostic queries if supported
        capabilities = self._detect_org_capabilities()
        
        if capabilities['like_queries'] and object_name == 'Campaign' and len(all_permission_sets) > 0:
            # ADVANCED: Use LIKE queries for diagnostics
            campaign_check_query = f"""
                SELECT DISTINCT SobjectType 
                FROM ObjectPermissions 
                WHERE SobjectType LIKE '%Campaign%'
                ORDER BY SobjectType
            """
            
            try:
                campaign_check = self.sf_client.query(campaign_check_query)
                logger.info(f"DIAGNOSTIC: Found {len(campaign_check.get('records', []))} Campaign-related objects in ObjectPermissions:")
                for obj in campaign_check.get('records', []):
                    logger.info(f"  - {obj['SobjectType']}")
            except Exception as check_error:
                logger.error(f"Campaign object check failed: {str(check_error)}")
        else:
            # BASIC: Skip diagnostic queries
            logger.info(f"Skipping diagnostic queries - LIKE/DISTINCT not supported in this org")
        
        permission_sets = []
        
        for i, assignment in enumerate(all_permission_sets):
            perm_set_id = assignment['PermissionSetId']
            perm_set_name = assignment['PermissionSet']['Name']
            perm_set_label = assignment['PermissionSet']['Label']
            
            logger.info(f"Processing Permission Set {i+1}: {perm_set_label} ({perm_set_name}) - ID: {perm_set_id}")
            
            # Simplified diagnostic - just count total permissions
            try:
                count_query = f"""
                    SELECT Id
                    FROM ObjectPermissions 
                    WHERE ParentId = '{perm_set_id}'
                """
                
                count_result = self.sf_client.query(count_query)
                total_perms = len(count_result.get('records', []))
                logger.info(f"  Permission set {perm_set_label} has {total_perms} total ObjectPermissions")
                    
            except Exception as count_error:
                logger.error(f"  Count query failed for {perm_set_label}: {str(count_error)}")
            
            # Get object permissions for this permission set
            obj_perm_query = f"""
                SELECT Id, SobjectType, PermissionsRead, PermissionsCreate, PermissionsEdit, 
                       PermissionsDelete, PermissionsViewAllRecords, PermissionsModifyAllRecords
                FROM ObjectPermissions 
                WHERE ParentId = '{perm_set_id}' AND SobjectType = '{object_name}'
            """
            
            try:
                obj_perms = self.sf_client.query(obj_perm_query)
                logger.info(f"  Querying ObjectPermissions for permission set {perm_set_label} on object {object_name}")
                logger.info(f"  ObjectPermissions query returned {len(obj_perms.get('records', []))} records")
                
                if obj_perms.get('records'):
                    # Found ObjectPermissions for this object
                    perm_record = obj_perms['records'][0]
                    
                    permissions = {
                        'create': perm_record.get('PermissionsCreate', False),
                        'read': perm_record.get('PermissionsRead', False),
                        'edit': perm_record.get('PermissionsEdit', False),
                        'delete': perm_record.get('PermissionsDelete', False),
                        'view_all': perm_record.get('PermissionsViewAllRecords', False),
                        'modify_all': perm_record.get('PermissionsModifyAllRecords', False)
                    }
                    
                    grants_access = any(permissions.values())
                    
                    logger.info(f"  SUCCESS: Found ObjectPermissions for {perm_set_label}")
                    logger.info(f"    Create: {permissions['create']}, Read: {permissions['read']}, Edit: {permissions['edit']}")
                    logger.info(f"    Grants Access: {grants_access}")
                    
                    permission_sets.append({
                        'id': perm_set_id,
                        'name': perm_set_name,
                        'label': perm_set_label,
                        'permissions': permissions,
                        'grants_access': grants_access,
                        'source_type': 'explicit_permissions'
                    })
                    
                else:
                    logger.warning(f"  No ObjectPermissions found for permission set {perm_set_label} on object {object_name}")
                    
                    # ADAPTIVE: Use system permission checks if needed
                    capabilities = self._detect_org_capabilities()
                    
                    if capabilities['join_queries']:
                        # ADVANCED: Use system permission analysis
                        system_perm_query = f"""
                            SELECT PermissionsViewAllData, PermissionsModifyAllData, PermissionsEditTask,
                                   PermissionsManageLeads, PermissionsTransferAnyLead, PermissionsViewAllActivities
                            FROM PermissionSet 
                            WHERE Id = '{perm_set_id}'
                        """
                        
                        try:
                            system_perms = self.sf_client.query(system_perm_query)
                            if system_perms.get('records'):
                                sys_perm = system_perms['records'][0]
                                
                                # Check for system-level permissions that might grant Campaign access
                                has_view_all = sys_perm.get('PermissionsViewAllData', False)
                                has_modify_all = sys_perm.get('PermissionsModifyAllData', False)
                                has_manage_leads = sys_perm.get('PermissionsManageLeads', False)
                                has_view_activities = sys_perm.get('PermissionsViewAllActivities', False)
                                
                                logger.info(f"  SYSTEM PERMISSIONS for {perm_set_label}:")
                                logger.info(f"    ViewAllData: {has_view_all}, ModifyAllData: {has_modify_all}")
                                logger.info(f"    ManageLeads: {has_manage_leads}, ViewAllActivities: {has_view_activities}")
                                
                                # For Campaign object, check if any system permissions grant access
                                if object_name == 'Campaign':
                                    grants_campaign_access = False
                                    campaign_permissions = {'create': False, 'read': False, 'edit': False, 'delete': False, 'view_all': False, 'modify_all': False}
                                    
                                    if has_view_all and has_modify_all:
                                        # Full system admin permissions
                                        campaign_permissions = {'create': True, 'read': True, 'edit': True, 'delete': True, 'view_all': True, 'modify_all': True}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign access via ViewAllData + ModifyAllData")
                                    elif has_view_all:
                                        # View all data permission
                                        campaign_permissions = {'create': False, 'read': True, 'edit': False, 'delete': False, 'view_all': True, 'modify_all': False}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign READ access via ViewAllData")
                                    elif has_manage_leads or has_view_activities:
                                        # Marketing/sales related permissions might grant Campaign read access
                                        campaign_permissions = {'create': False, 'read': True, 'edit': False, 'delete': False, 'view_all': False, 'modify_all': False}
                                        grants_campaign_access = True
                                        logger.info(f"    GRANTS Campaign read access via marketing/sales permissions")
                                    
                                    if grants_campaign_access:
                                        permission_sets.append({
                                            'id': perm_set_id,
                                            'name': perm_set_name,
                                            'label': perm_set_label,
                                            'permissions': campaign_permissions,
                                            'grants_access': True,
                                            'source_type': 'system_permissions'
                                        })
                                        logger.info(f"  SUCCESS: Added {perm_set_label} with system-level Campaign permissions")
                        
                        except Exception as sys_perm_error:
                            logger.error(f"  System permissions query failed for {perm_set_label}: {str(sys_perm_error)}")
                    else:
                        # BASIC: Skip system permission checks - focus on ObjectPermissions
                        logger.info(f"  Skipping system permission checks - focusing on explicit ObjectPermissions")
            
            except Exception as obj_perm_error:
                logger.error(f"  ObjectPermissions query failed for {perm_set_label}: {str(obj_perm_error)}")
        
        logger.info(f"=== PERMISSION SETS SUMMARY ===")
        logger.info(f"Total permission sets found: {len(permission_sets)}")
        for ps in permission_sets:
            logger.info(f"  - {ps['label']}: Grants Access = {ps['grants_access']}")
        
        return permission_sets
    
    def _get_field_permissions(self, user_id: str, object_name: str) -> Dict[str, Any]:
        """Get field-level permissions for the user on the specified object"""
        # For now, return basic field permission info
        # This can be enhanced later to query actual field permissions
        try:
            # Get basic object field count (simplified approach)
            describe_query = f"SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName = '{object_name}' LIMIT 50"
            
            try:
                field_result = self.sf_client.query(describe_query)
                field_count = len(field_result.get('records', []))
            except:
                # Fallback if FieldDefinition not available
                field_count = 0
            
            return {
                'field_count': field_count,
                'accessible_fields': field_count,  # Simplified - assume all fields accessible if object access granted
                'editable_fields': field_count     # Simplified - assume all fields editable if object edit granted
            }
            
        except Exception as e:
            logger.error(f"Field permissions query failed: {str(e)}")
            return {
                'field_count': 0,
                'accessible_fields': 0,
                'editable_fields': 0
            }
