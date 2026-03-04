import requests
import json
from typing import List, Dict, Any

class SalesforceClient:
    """Salesforce API client for permission testing"""
    
    def __init__(self, access_token: str, instance_url: str):
        self.access_token = access_token
        self.instance_url = instance_url
        self.headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
    
    def _make_request(self, endpoint: str, method: str = 'GET', data: dict = None) -> dict:
        """Make API request to Salesforce"""
        url = f"{self.instance_url}{endpoint}"
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method == 'PATCH':
                response = requests.patch(url, headers=self.headers, json=data)
            elif method == 'DELETE':
                response = requests.delete(url, headers=self.headers)
            
            response.raise_for_status()
            return response.json() if response.content else {}
        except requests.exceptions.RequestException as e:
            raise Exception(f"Salesforce API error: {str(e)}")
    
    def query(self, soql_query: str) -> Dict[str, Any]:
        """Execute a SOQL query
        
        Args:
            soql_query: The SOQL query string
            
        Returns:
            Dict containing query results with 'records' key
        """
        import requests.utils
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(soql_query)}"
        return self._make_request(endpoint)
    
    def get_users(self) -> List[Dict[str, Any]]:
        """Get list of active users"""
        query = """
        SELECT Id, Name, Username, Email, Profile.Name, IsActive 
        FROM User 
        WHERE IsActive = true 
        ORDER BY Name 
        LIMIT 100
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        return result.get('records', [])
    
    #def get_user(self, user_id: str) -> Dict[str, Any]:
        """Get user details by ID
        
        Args:
            user_id: Salesforce User ID (starts with '005')
            
        Returns:
            Dict containing user details
        """
        query = """
        SELECT Id, Name, Username, Email, Profile.Name, ProfileId, UserRoleId, IsActive,
               UserType, UserPermissionsApiEnabled, UserPermissionsMarketingUser,
               UserPermissionsOfflineUser, UserPermissionsAvantgoUser, UserPermissionsCallCenterAutoLogin,
               UserPermissionsMobileUser, UserPermissionsSFContentUser, UserPermissionsKnowledgeUser,
               UserPermissionsInteractionUser, UserPermissionsSupportUser, UserPermissionsJigsawProspectingUser,
               UserPermissionsSiteforceContributorUser, UserPermissionsSiteforcePublisherUser, UserPermissionsWorkDotComUserFeature,
               UserPermissionsChatterAnswersUser, UserPermissionsContentUser, UserPermissionsForceComFlowUser,
               UserPermissionsContactlessPortalUser, UserPermissionsCreateCustomizeDashboards, UserPermissionsCreateCustomizeReports,
               UserPermissionsCustomizeApplication, UserPermissionsEditEvent, UserPermissionsEditReadonlyFields,
               UserPermissionsEditTask, UserPermissionsImportLeads, UserPermissionsInstallMultiforce,
               UserPermissionsManageBusinessHourHolidays, UserPermissionsManageCallCenters, UserPermissionsManageCases,
               UserPermissionsManageCategories, UserPermissionsManageConnections, UserPermissionsManageContentPermissions,
               UserPermissionsManageContentProperties, UserPermissionsManageCustomPermissions, UserPermissionsManageCustomReportTypes,
               UserPermissionsManageDashbdsInPubFolders, UserPermissionsManageDataCategories, UserPermissionsManageDataIntegrations,
               UserPermissionsManageDynamicDashboards, UserPermissionsManageInternalUsers, UserPermissionsManageIpAddresses,
               UserPermissionsManageLeads, UserPermissionsManageMobile, UserPermissionsManageProfilesPermissionsets,
               UserPermissionsManagePvtRptsAndDashbds, UserPermissionsManageRemoteAccess, UserPermissionsManageReportsInPubFolders,
               UserPermissionsManageRoles, UserPermissionsManageSearchPromotionRules, UserPermissionsManageSharing,
               UserPermissionsManageSolutions, UserPermissionsManageSurveys, UserPermissionsManageTags, UserPermissionsManageTemplatedApp,
               UserPermissionsManageTwoFactor, UserPermissionsManageUnlistedGroups, UserPermissionsManageUsers,
               UserPermissionsModerateChatter, UserPermissionsModerateNetworkUsers, UserPermissionsModifyAllData,
               UserPermissionsNewReportBuilder, UserPermissionsPackaging2, UserPermissionsPasswordNeverExpires,
               UserPermissionsPreventClassicExperience, UserPermissionsPublishMultiforce, UserPermissionsResetPasswords,
               UserPermissionsRunFlow, UserPermissionsRunReports, UserPermissionsSendSitRequests,
               UserPermissionsSubmitMacrosAllowed, UserPermissionsTransferAnyEntity, UserPermissionsUseTeamReassignWizards,
               UserPermissionsWorkCalibrationUser, UserPermissionsWorkDotComUser, UserPermissionsWorkThanksUser,
               UserPermissionsViewAllData, UserPermissionsViewSetup, UserPermissionsWorkBadgeDefUser,
               UserPermissionsWorkCalendarUser, UserPermissionsWorkComUserFeature, UserPermissionsWorkComUser,
               UserPermissionsWorkComUserProximity, UserPermissionsWorkComUserSendMessage
        FROM User 
        WHERE Id = :userId
        LIMIT 1
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}&userId={user_id}"
        result = self._make_request(endpoint)
        return result.get('records', [{}])[0] if result.get('records') else {}
    
    def get_users(self) -> List[Dict[str, Any]]:
        """Get list of active users"""
        query = """
        SELECT Id, Name, Username, Email, Profile.Name, IsActive 
        FROM User 
        WHERE IsActive = true 
        ORDER BY Name 
        LIMIT 100
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        return result.get('records', [])
    
    def get_objects(self) -> List[Dict[str, Any]]:
        """Get list of Salesforce objects"""
        # Get the list of objects from the describe global endpoint
        endpoint = "/services/data/v58.0/sobjects/"
        result = self._make_request(endpoint)
        
        # Filter and format the objects
        objects = []
        
        # Define priority objects that should appear first (using correct API names)
        priority_objects = [
            'Account', 'Contact', 'Lead', 'Opportunity', 'Case', 'Task', 'Event',
            'Campaign', 'Asset', 'Contract', 'Product2', 'Pricebook2', 'Quote',
            'Order', 'OrderItem', 'User', 'Profile', 'PermissionSet', 'CampaignMember'
        ]
        
        for obj in result.get('sobjects', []):
            name = obj.get('name', '')
            
            # Skip objects that are not queryable
            if not obj.get('queryable', False):
                continue
            
            # Skip certain system/metadata objects that are not useful for permission testing
            # Use more precise filtering to avoid excluding valid objects like Campaign
            skip_exact_matches = [
                'AuthSession', 'SetupAuditTrail', 'MetadataContainer', 'ToolingApi',
                'FlexiPageRegion', 'LightningComponentBundle', 'ContentDocument', 'ContentVersion'
            ]
            
            skip_endings = ['__Share', '__History', '__Feed', '__Tag', '__Vote', '__ViewStat']
            skip_beginnings = ['Auth', 'Setup']
            
            # Check exact matches
            if name in skip_exact_matches:
                continue
                
            # Check endings (but be more specific)
            if any(name.endswith(ending) for ending in skip_endings):
                continue
                
            # Check beginnings (but exclude common false positives)
            if any(name.startswith(beginning) for beginning in skip_beginnings):
                # Don't skip if it's a legitimate object that happens to start with these
                if name not in ['AuthProvider']:  # Add exceptions as needed
                    continue
                
            # Add object to the list
            objects.append({
                'name': name,
                'label': obj.get('label', ''),
                'custom': obj.get('custom', False),
                'queryable': obj.get('queryable', False),
                'retrievable': obj.get('retrievable', False),
                'createable': obj.get('createable', False),
                'updateable': obj.get('updateable', False),
                'deletable': obj.get('deletable', False)
            })
        
        # Sort objects: priority objects first, then alphabetically by label
        def sort_key(obj):
            name = obj['name']
            if name in priority_objects:
                return (0, priority_objects.index(name))  # Priority objects first
            elif obj['custom']:
                return (2, obj['label'])  # Custom objects last
            else:
                return (1, obj['label'])  # Standard objects in middle
        
        objects.sort(key=sort_key)
        
        # Validate that these objects actually exist in ObjectPermissions
        # This helps ensure we're showing objects that can actually be tested
        validated_objects = self._validate_objects_for_permissions(objects)
        
        return validated_objects
    
    def _validate_objects_for_permissions(self, objects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate that objects exist in ObjectPermissions table"""
        try:
            # Get a sample of ObjectPermissions to see which SobjectTypes exist
            validation_query = """
                SELECT SobjectType, COUNT(Id) 
                FROM ObjectPermissions 
                GROUP BY SobjectType 
                ORDER BY COUNT(Id) DESC 
                LIMIT 200
            """
            
            result = self._make_request(f"/services/data/v58.0/query/?q={requests.utils.quote(validation_query)}")
            valid_sobject_types = {record['SobjectType'] for record in result.get('records', [])}
            
            # Filter objects to only include those that exist in ObjectPermissions
            validated_objects = []
            skipped_objects = []
            
            for obj in objects:
                if obj['name'] in valid_sobject_types:
                    validated_objects.append(obj)
                else:
                    skipped_objects.append(obj['name'])
            
            # Log the results for debugging
            print(f"Validated {len(validated_objects)} objects for ObjectPermissions")
            if skipped_objects:
                print(f"Skipped {len(skipped_objects)} objects not found in ObjectPermissions: {skipped_objects[:10]}")
            
            return validated_objects
            
        except Exception as e:
            # If validation fails, return all objects (fallback)
            print(f"Object validation failed: {str(e)}. Returning all objects.")
            return objects
    
    def get_permission_sets(self) -> List[Dict[str, Any]]:
        """Get list of permission sets"""
        query = """
        SELECT Id, Name, Label, Description, Type 
        FROM PermissionSet 
        WHERE IsOwnedByProfile = false 
        ORDER BY Name
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        return result.get('records', [])
    

    
    def get_user_permission_sets(self, user_id: str) -> List[Dict[str, Any]]:
        """Get permission sets assigned to a user"""
        query = f"""
        SELECT PermissionSet.Id, PermissionSet.Name, PermissionSet.Label 
        FROM PermissionSetAssignment 
        WHERE AssigneeId = '{user_id}' 
        AND PermissionSet.IsOwnedByProfile = false
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        return result.get('records', [])
    
    def get_object_permissions(self, permission_set_id: str, object_name: str) -> Dict[str, Any]:
        """Get object permissions for a permission set"""
        query = f"""
        SELECT PermissionsCreate, PermissionsRead, PermissionsEdit, PermissionsDelete, 
               PermissionsViewAllRecords, PermissionsModifyAllRecords
        FROM ObjectPermissions 
        WHERE ParentId = '{permission_set_id}' 
        AND SobjectType = '{object_name}'
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        records = result.get('records', [])
        return records[0] if records else {}
    
    def test_object_access(self, object_name: str, operation: str = 'read', user_id: str = None) -> Dict[str, Any]:
        """Test object access with comprehensive checks using both describe and direct API tests
        
        This enhanced method uses multiple approaches to verify permissions:
        1. Object describe call to check metadata permissions
        2. Direct API tests (query for read, describe for create/edit/delete)
        3. ObjectPermissions records check if user_id is provided
        
        Args:
            object_name: API name of the Salesforce object
            operation: Permission type to test (read, create, edit, delete)
            user_id: Optional user ID to check explicit permissions from ObjectPermissions
            
        Returns:
            Dictionary with test results including success flag and detailed information
        """
        try:
            # Get object describe information (runtime permissions)
            describe_endpoint = f"/services/data/v58.0/sobjects/{object_name}/describe/"
            describe = self._make_request(describe_endpoint)
            
            # Get runtime permissions from describe
            # The describe call returns object-level permissions, not user-specific permissions
            # These values represent what the object is capable of, not what the current user can do
            object_permissions = {
                'retrievable': describe.get('retrievable', False),
                'createable': describe.get('createable', False),
                'updateable': describe.get('updateable', False),
                'deletable': describe.get('deletable', False)
            }
            
            # For user-specific permissions, we need to check the userPermissions section
            user_permissions = {
                'read': False,
                'create': False,
                'edit': False,
                'delete': False
            }
            
            # Check if the describe call includes user permissions
            if 'objectPermissions' in describe:
                user_permissions['read'] = describe['objectPermissions'].get('readable', False)
                user_permissions['create'] = describe['objectPermissions'].get('creatable', False)
                user_permissions['edit'] = describe['objectPermissions'].get('updateable', False)
                user_permissions['delete'] = describe['objectPermissions'].get('deletable', False)
            
            # Use user-specific permissions if available, otherwise fall back to object permissions
            runtime_permissions = {
                'read': user_permissions['read'] if 'objectPermissions' in describe else object_permissions['retrievable'],
                'create': user_permissions['create'] if 'objectPermissions' in describe else object_permissions['createable'],
                'edit': user_permissions['edit'] if 'objectPermissions' in describe else object_permissions['updateable'],
                'delete': user_permissions['delete'] if 'objectPermissions' in describe else object_permissions['deletable']
            }
            
            # Print debug information
            print(f"DEBUG - Object: {object_name}, Operation: {operation}")
            print(f"DEBUG - Object permissions: {object_permissions}")
            print(f"DEBUG - User permissions: {user_permissions}")
            print(f"DEBUG - Runtime permissions: {runtime_permissions}")
            
            # This section is moved up in the new implementation
            
            # Get explicit permissions from ObjectPermissions if user_id is provided
            explicit_permissions = None
            if user_id:
                explicit_permissions = self.get_object_permissions_for_user(user_id, object_name)
                
                # Remove debug print statements in production
                print(f"DEBUG - Explicit permissions for {user_id} on {object_name}: {explicit_permissions}")
            
            # For each operation type, perform the appropriate test
            if operation == 'read':
                # Test read permission by attempting to query the object
                direct_test_success = False
                direct_test_message = ""
                try:
                    query = f"SELECT Id FROM {object_name} LIMIT 1"
                    endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
                    result = self._make_request(endpoint)
                    direct_test_success = True
                    direct_test_message = f'Successfully queried {object_name}'
                except Exception as e:
                    error_msg = str(e)
                    if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                        direct_test_message = f'Read permission denied for {object_name}'
                    else:
                        direct_test_message = f'Error testing read permission: {error_msg}'
                
                # For read operations, we need to be careful about how we determine success
                # In Salesforce, it's possible to have create/edit/delete permissions without read
                # But in practice, users need read access to do most operations
                
                # First, check if the direct API test succeeded
                if direct_test_success:
                    success = True
                    direct_test_message = f'Successfully queried {object_name}'
                else:
                    # If direct test failed but explicit permissions say user should have access,
                    # this could be due to other factors (like field-level security)
                    explicit_read = explicit_permissions.get('read', False) if explicit_permissions else False
                    
                    if explicit_read:
                        # User should have read access according to permissions, but test failed
                        success = False
                        direct_test_message = f'Read permission configured but API test failed for {object_name}'
                    else:
                        # User doesn't have read permission according to both tests
                        success = False
                        direct_test_message = f'No read permission for {object_name}'
                
                result = {
                    'success': success,  # Based on explicit permissions if available
                    'operation': operation,
                    'object': object_name,
                    'runtime_permission': runtime_permissions['read'],
                    'direct_test': direct_test_success,
                    'message': direct_test_message
                }
                
                # Add explicit permissions if available
                if explicit_permissions:
                    result['explicit_permission'] = explicit_permissions.get('read', False)
                
                return result
                
            elif operation == 'create':
                # For create, we need to do a direct test to verify actual permissions
                direct_test_success = False
                direct_test_message = ""
                
                try:
                    # Use the describe call to get required fields for object creation
                    describe_endpoint = f"/services/data/v58.0/sobjects/{object_name}/describe/"
                    describe = self._make_request(describe_endpoint)
                    
                    # Build a minimal valid record for testing create permission
                    test_record = {}
                    for field in describe.get('fields', []):
                        if field.get('createable') and field.get('nillable') == False and field.get('defaultedOnCreate') == False:
                            # This is a required field that needs a value
                            field_name = field['name']
                            field_type = field['type']
                            
                            # Provide dummy values based on field type
                            if field_type == 'string' or field_type == 'textarea':
                                test_record[field_name] = 'Test Value'
                            elif field_type == 'boolean':
                                test_record[field_name] = False
                            elif field_type == 'int':
                                test_record[field_name] = 0
                            elif field_type == 'double' or field_type == 'currency':
                                test_record[field_name] = 0.0
                            elif field_type == 'date':
                                test_record[field_name] = '2023-01-01'
                            elif field_type == 'datetime':
                                test_record[field_name] = '2023-01-01T00:00:00.000Z'
                            elif field_type == 'picklist':
                                # Get the first picklist value
                                if field.get('picklistValues') and len(field['picklistValues']) > 0:
                                    test_record[field_name] = field['picklistValues'][0].get('value')
                    
                    # Use the checkCreate API to test create permission without actually creating
                    check_endpoint = f"/services/data/v58.0/sobjects/{object_name}/checkCreate"
                    try:
                        check_result = self._make_request(check_endpoint, method='POST', data=test_record)
                        # If we get here, create is allowed
                        direct_test_success = True
                        direct_test_message = f'Create permission verified for {object_name}'
                    except Exception as e:
                        error_msg = str(e)
                        if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                            direct_test_message = f'Create permission denied for {object_name} (API test)'
                        else:
                            direct_test_message = f'Error testing create permission: {error_msg}'
                except Exception as e:
                    error_msg = str(e)
                    direct_test_message = f'Error testing create permission: {error_msg}'
                    # Fall back to explicit permissions
                    direct_test_success = None
                
                # For create operations, we need to consider both explicit permissions and direct test results
                # Direct test is the most reliable indicator of actual permissions
                if direct_test_success is not None:
                    success = direct_test_success
                else:
                    # If direct test couldn't be performed, fall back to explicit permissions
                    explicit_permission = explicit_permissions.get('create', False) if explicit_permissions else None
                    success = explicit_permission if explicit_permission is not None else runtime_permissions['create']
                
                # Log any mismatches between explicit permissions and direct test results
                explicit_permission = explicit_permissions.get('create', False) if explicit_permissions else None
                if explicit_permission is not None and direct_test_success is not None and explicit_permission != direct_test_success:
                    if explicit_permission:
                        direct_test_message += f" (NOTE: User has explicit create permission but API test {direct_test_success})"
                    else:
                        direct_test_message += f" (NOTE: User doesn't have explicit create permission but API test {direct_test_success})"
                
                result = {
                    'success': success,
                    'operation': operation,
                    'object': object_name,
                    'runtime_permission': runtime_permissions['create'],
                    'direct_test': direct_test_success if direct_test_success is not None else 'Not tested',
                    'message': direct_test_message or f'Create permission {"available" if success else "not available"} for {object_name}'
                }
                
                # Add explicit permissions if available
                if explicit_permissions:
                    result['explicit_permission'] = explicit_permissions.get('create', False)
                
                return result
                
            elif operation == 'edit':
                # For edit, we need to do a direct test to verify actual permissions
                direct_test_success = False
                direct_test_message = ""
                
                try:
                    # First, check if we can query a record
                    query = f"SELECT Id FROM {object_name} LIMIT 1"
                    endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
                    query_result = self._make_request(endpoint)
                    
                    if query_result.get('records') and len(query_result['records']) > 0:
                        # We found a record, now check edit permission
                        record_id = query_result['records'][0]['Id']
                        
                        # Get the record to see what fields we can update
                        get_endpoint = f"/services/data/v58.0/sobjects/{object_name}/{record_id}"
                        record_data = self._make_request(get_endpoint)
                        
                        # Use the describe call to find an updateable field
                        describe_endpoint = f"/services/data/v58.0/sobjects/{object_name}/describe/"
                        describe = self._make_request(describe_endpoint)
                        
                        # Find a simple field we can use for testing update
                        test_field = None
                        test_value = None
                        
                        for field in describe.get('fields', []):
                            if field.get('updateable') and field.get('type') in ['string', 'textarea', 'boolean']:
                                test_field = field['name']
                                if field['type'] == 'boolean':
                                    # Toggle the current value
                                    current_value = record_data.get(test_field, False)
                                    test_value = not current_value
                                else:
                                    # For string fields, append a test marker
                                    current_value = record_data.get(test_field, '')
                                    test_value = f"{current_value}_test" if current_value else "Test Value"
                                break
                        
                        if test_field:
                            # Create a minimal update payload
                            update_data = {test_field: test_value}
                            
                            # Use the checkUpdate API to test update permission without actually updating
                            check_endpoint = f"/services/data/v58.0/sobjects/{object_name}/{record_id}/checkUpdate"
                            try:
                                check_result = self._make_request(check_endpoint, method='POST', data=update_data)
                                # If we get here, update is allowed
                                direct_test_success = True
                                direct_test_message = f'Edit permission verified for {object_name}'
                            except Exception as e:
                                error_msg = str(e)
                                if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                                    direct_test_message = f'Edit permission denied for {object_name} (API test)'
                                else:
                                    direct_test_message = f'Error testing edit permission: {error_msg}'
                        else:
                            direct_test_message = f'No updateable fields found for {object_name}'
                            direct_test_success = None
                    else:
                        # No records found to test edit permission
                        direct_test_message = f'No records found to test edit permission for {object_name}'
                        direct_test_success = None
                except Exception as e:
                    error_msg = str(e)
                    if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                        direct_test_message = f'Cannot query {object_name} to test edit permission'
                    else:
                        direct_test_message = f'Error testing edit permission: {error_msg}'
                    direct_test_success = None
                
                # For edit operations, we need to consider both explicit permissions and direct test results
                # Direct test is the most reliable indicator of actual permissions
                if direct_test_success is not None:
                    success = direct_test_success
                else:
                    # If direct test couldn't be performed, fall back to explicit permissions
                    explicit_permission = explicit_permissions.get('edit', False) if explicit_permissions else None
                    success = explicit_permission if explicit_permission is not None else runtime_permissions['edit']
                
                # Log any mismatches between explicit permissions and direct test results
                explicit_permission = explicit_permissions.get('edit', False) if explicit_permissions else None
                if explicit_permission is not None and direct_test_success is not None and explicit_permission != direct_test_success:
                    if explicit_permission:
                        direct_test_message += f" (NOTE: User has explicit edit permission but API test {direct_test_success})"
                    else:
                        direct_test_message += f" (NOTE: User doesn't have explicit edit permission but API test {direct_test_success})"
                
                result = {
                    'success': success,
                    'operation': operation,
                    'object': object_name,
                    'runtime_permission': runtime_permissions['edit'],
                    'direct_test': direct_test_success if direct_test_success is not None else 'Not tested',
                    'message': direct_test_message or f'Edit permission {"available" if success else "not available"} for {object_name}'
                }
                
                # Add explicit permissions if available
                if explicit_permissions:
                    result['explicit_permission'] = explicit_permissions.get('edit', False)
                
                return result
                
            elif operation == 'delete':
                # For delete, we need to do a direct test to verify actual permissions
                # First, try to get a record ID to test deletion
                direct_test_success = False
                direct_test_message = ""
                
                try:
                    # First, check if we can query a record
                    query = f"SELECT Id FROM {object_name} LIMIT 1"
                    endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
                    query_result = self._make_request(endpoint)
                    
                    if query_result.get('records') and len(query_result['records']) > 0:
                        # We found a record, now check delete permission using checkDelete API
                        record_id = query_result['records'][0]['Id']
                        
                        # Use the checkDelete API to test delete permission without actually deleting
                        check_endpoint = f"/services/data/v58.0/sobjects/{object_name}/{record_id}/checkDelete"
                        try:
                            check_result = self._make_request(check_endpoint)
                            # If we get here, delete is allowed
                            direct_test_success = True
                            direct_test_message = f'Delete permission verified for {object_name}'
                        except Exception as e:
                            error_msg = str(e)
                            if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                                direct_test_message = f'Delete permission denied for {object_name} (API test)'
                            else:
                                direct_test_message = f'Error testing delete permission: {error_msg}'
                    else:
                        # No records found to test delete permission
                        direct_test_message = f'No records found to test delete permission for {object_name}'
                        # Fall back to explicit permissions
                        direct_test_success = None
                except Exception as e:
                    error_msg = str(e)
                    if 'INSUFFICIENT_ACCESS' in error_msg or 'insufficient access rights' in error_msg.lower():
                        direct_test_message = f'Cannot query {object_name} to test delete permission'
                    else:
                        direct_test_message = f'Error testing delete permission: {error_msg}'
                
                # For delete operations, we need to consider both explicit permissions and direct test results
                # Direct test is the most reliable indicator of actual permissions
                if direct_test_success is not None:
                    success = direct_test_success
                else:
                    # If direct test couldn't be performed, fall back to explicit permissions
                    explicit_permission = explicit_permissions.get('delete', False) if explicit_permissions else None
                    success = explicit_permission if explicit_permission is not None else runtime_permissions['delete']
                
                # Log any mismatches between explicit permissions and direct test results
                explicit_permission = explicit_permissions.get('delete', False) if explicit_permissions else None
                if explicit_permission is not None and direct_test_success is not None and explicit_permission != direct_test_success:
                    if explicit_permission:
                        direct_test_message += f" (NOTE: User has explicit delete permission but API test {direct_test_success})"
                    else:
                        direct_test_message += f" (NOTE: User doesn't have explicit delete permission but API test {direct_test_success})"
                
                result = {
                    'success': success,
                    'operation': operation,
                    'object': object_name,
                    'runtime_permission': runtime_permissions['delete'],
                    'direct_test': direct_test_success if direct_test_success is not None else 'Not tested',
                    'message': direct_test_message or f'Delete permission {"available" if success else "not available"} for {object_name}'
                }
                
                # Add explicit permissions if available
                if explicit_permissions:
                    result['explicit_permission'] = explicit_permissions.get('delete', False)
            
            # Unsupported operation
            return {
                'success': False,
                'operation': operation,
                'object': object_name,
                'message': f'Unsupported operation: {operation}'
            }
        
        except Exception as e:
            return {
                'success': False,
                'operation': operation,
                'object': object_name,
                'message': f'Access denied: {str(e)}',
                'error': str(e)
            }
    
    def get_user_profile_permissions(self, user_id: str) -> Dict[str, Any]:
        """Get user's profile and permission set information"""
        query = f"""
        SELECT Id, Name, Username, Profile.Name, Profile.Id
        FROM User 
        WHERE Id = '{user_id}'
        """
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        
        user_data = result.get('records', [{}])[0]
        permission_sets = self.get_user_permission_sets(user_id)
        
        return {
            'user': user_data,
            'permission_sets': permission_sets
        }
        
    def get_object_permissions_for_user(self, user_id: str, object_name: str) -> Dict[str, bool]:
        """Query ObjectPermissions for a user's profile and permission sets
        
        This method provides a comprehensive view of a user's permissions on an object
        by querying the ObjectPermissions table for both their profile and all assigned
        permission sets. It returns aggregated permission flags for CRUD operations.
        """
        # Get user's profile ID
        user_info = self.get_user_profile_permissions(user_id)
        user = user_info.get('user', {})
        profile_id = user.get('Profile', {}).get('Id')
        profile_name = user.get('Profile', {}).get('Name')
        
        # Check if user is System Administrator
        is_admin = False
        if profile_name and 'System Administrator' in profile_name:
            is_admin = True
            # System Administrators typically have all permissions
            return {
                'read': True,
                'create': True,
                'edit': True,
                'delete': True,
                'view_all': True,
                'modify_all': True,
                'is_admin': True
            }
        
        # Get permission set IDs
        permission_sets = user_info.get('permission_sets', [])
        permission_set_ids = [ps.get('PermissionSet', {}).get('Id') 
                             for ps in permission_sets 
                             if ps.get('PermissionSet', {}).get('Id')]
        
        # Add profile ID to the list
        parent_ids = []
        if profile_id:
            parent_ids.append(f"'{profile_id}'")
        
        parent_ids.extend([f"'{ps_id}'" for ps_id in permission_set_ids if ps_id])
        
        # Initialize permissions with all set to False (don't assume any default permissions)
        permissions = {
            'read': False,  # Changed from True to False - don't assume read access by default
            'create': False,
            'edit': False,
            'delete': False,
            'view_all': False,
            'modify_all': False,
            'is_admin': is_admin
        }
        
        # If no valid IDs, return default permissions (all False)
        if not parent_ids:
            return permissions
        
        # Query ObjectPermissions
        parent_ids_str = ','.join(parent_ids)
        query = f"""
        SELECT ParentId, PermissionsRead, PermissionsCreate, PermissionsEdit, PermissionsDelete,
               PermissionsViewAllRecords, PermissionsModifyAllRecords
        FROM ObjectPermissions 
        WHERE SobjectType = '{object_name}'
        AND ParentId IN ({parent_ids_str})
        """
        
        endpoint = f"/services/data/v58.0/query/?q={requests.utils.quote(query)}"
        result = self._make_request(endpoint)
        
        # Check if we got any permission records
        records = result.get('records', [])
        
        # If no explicit permission records found, try to get object describe info
        if not records:
            try:
                # Get object describe information to check if object is accessible
                describe_endpoint = f"/services/data/v58.0/sobjects/{object_name}/describe/"
                describe = self._make_request(describe_endpoint)
                
                # If we can access the describe, we likely have at least read access
                if describe:
                    permissions['read'] = describe.get('retrievable', False)
                    permissions['create'] = describe.get('createable', False)
                    permissions['edit'] = describe.get('updateable', False)
                    permissions['delete'] = describe.get('deletable', False)
            except Exception as e:
                # If describe fails, we likely don't have access
                print(f"DEBUG - Describe failed for {object_name}: {str(e)}")
                pass
        
        # Aggregate permissions (user has permission if ANY source grants it)
        for record in records:
            permissions['read'] |= record.get('PermissionsRead', False)
            permissions['create'] |= record.get('PermissionsCreate', False)
            permissions['edit'] |= record.get('PermissionsEdit', False)
            permissions['delete'] |= record.get('PermissionsDelete', False)
            permissions['view_all'] |= record.get('PermissionsViewAllRecords', False)
            permissions['modify_all'] |= record.get('PermissionsModifyAllRecords', False)
        
        # Log the final permissions for debugging
        print(f"DEBUG - Final permissions for {user_id} on {object_name}: {permissions}")
        
        return permissions
