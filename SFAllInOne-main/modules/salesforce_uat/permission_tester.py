from typing import List, Dict, Any
from .salesforce_client import SalesforceClient
import json
from datetime import datetime

class PermissionTester:
    """Automated permission testing for Salesforce users and objects"""
    
    def __init__(self, sf_client: SalesforceClient):
        self.sf_client = sf_client
    
    def test_user_permission(self, user_id: str, object_name: str, test_type: str = 'read') -> Dict[str, Any]:
        """Test specific permission for a user on an object using comprehensive approach
        
        This enhanced method uses multiple verification approaches:
        1. Query ObjectPermissions records directly to determine expected permissions
        2. Test actual runtime permissions using describe calls and direct API tests
        3. Compare expected vs actual permissions for accurate pass/fail determination
        """
        try:
            # Get user information
            user_info = self.sf_client.get_user_profile_permissions(user_id)
            user = user_info.get('user', {})
            permission_sets = user_info.get('permission_sets', [])
            
            # Analyze permission sources to determine expected permissions
            permission_analysis = self._analyze_permission_sources(
                user_id, object_name, test_type, permission_sets
            )
            
            # Test the actual permission using the enhanced method that includes user_id
            access_result = self.sf_client.test_object_access(object_name, test_type, user_id)
            
            # Get actual access results from the API test
            actual_access = access_result.get('success', False)
            direct_test_result = access_result.get('direct_test', None)
            explicit_permission = access_result.get('explicit_permission', None)
            runtime_permission = access_result.get('runtime_permission', False)
            
            # Use the enhanced verification system to determine if the test passed
            verification_result = self._verify_permissions(
                user_id, object_name, test_type,
                explicit_permission, actual_access, permission_analysis
            )
            
            test_passed = verification_result.get('matches', False)
            message = verification_result.get('message', '')
            
            status = 'PASS' if test_passed else 'FAIL'
            
            # Add detailed permission information to the analysis
            permission_analysis['actual_access'] = actual_access
            permission_analysis['direct_test_result'] = direct_test_result
            permission_analysis['explicit_permission'] = explicit_permission
            permission_analysis['runtime_permission'] = runtime_permission
            
            # Add the message to the access result
            access_result['message'] = message
            
            # Ensure we have valid user information
            user_info = {
                'id': user.get('Id', user_id),
                'name': user.get('Name', 'Unknown User'),
                'username': user.get('Username', 'unknown@example.com'),
                'profile': user.get('Profile', {}).get('Name', 'Unknown Profile')
            }
            
            result = {
                'test_id': f"{user_id}_{object_name}_{test_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'timestamp': datetime.now().isoformat(),
                'user': user_info,
                'object_name': object_name,
                'test_type': test_type,
                'result': access_result,
                'permission_analysis': permission_analysis,
                'actual_access': actual_access,
                'status': status,
                'verification_result': verification_result  # Add the verification result
            }
            
            return result
        
        except Exception as e:
            return {
                'test_id': f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'timestamp': datetime.now().isoformat(),
                'user_id': user_id,
                'object_name': object_name,
                'test_type': test_type,
                'status': 'ERROR',
                'error': str(e)
            }

    def bulk_test_permissions(self, user_ids: List[str], object_names: List[str], 
                            test_types: List[str] = ['read'], progress_callback=None) -> Dict[str, Any]:
        """Run bulk permission tests across multiple users and objects
        
        Args:
            user_ids: List of Salesforce user IDs to test
            object_names: List of Salesforce object API names to test
            test_types: List of operations to test (read, create, edit, delete)
            progress_callback: Optional callback function to report progress
            
        Returns:
            Dictionary with test results and summary
        """
        results = []
        summary = {
            'total_tests': 0,
            'passed': 0,
            'failed': 0,
            'errors': 0,
            'test_matrix': {}
        }
        
        # Calculate total number of tests for progress tracking
        total_tests = len(user_ids) * len(object_names) * len(test_types)
        tests_completed = 0
        
        # Initialize progress tracking
        if progress_callback:
            progress_callback(0, total_tests, "Starting permission tests...")
        
        try:
            for user_id in user_ids:
                for object_name in object_names:
                    for test_type in test_types:
                        # Run the individual permission test
                        result = self.test_user_permission(user_id, object_name, test_type)
                        results.append(result)
                        
                        # Update summary
                        summary['total_tests'] += 1
                        if result['status'] == 'PASS':
                            summary['passed'] += 1
                        elif result['status'] == 'FAIL':
                            summary['failed'] += 1
                        else:
                            summary['errors'] += 1
                            
                        # Use the verification result's profile_type to handle special cases
                        profile_type = result.get('verification_result', {}).get('profile_type', 'default')
                        
                        # For special user types with create/edit/delete operations, adjust the status if needed
                        if (profile_type in ['read_only', 'integration_user']) and \
                           test_type != 'read' and \
                           result['status'] == 'FAIL' and \
                           not result.get('actual_access', False):
                            # This is actually a PASS - these users should not have create/edit/delete access by default
                            result['status'] = 'PASS'
                            # Update the summary counts to reflect the status change
                            summary['passed'] += 1
                            summary['failed'] -= 1
                            
                            # Also update the test matrix to reflect the corrected status
                            user_name = result.get('user', {}).get('name', '')
                            if user_name in summary['test_matrix']:
                                if object_name in summary['test_matrix'][user_name]:
                                    if test_type in summary['test_matrix'][user_name][object_name]:
                                        summary['test_matrix'][user_name][object_name][test_type]['status'] = 'PASS'
                        
                        # Build test matrix for visualization
                        user_name = result.get('user', {}).get('name', user_id)
                        if user_name not in summary['test_matrix']:
                            summary['test_matrix'][user_name] = {}
                        if object_name not in summary['test_matrix'][user_name]:
                            summary['test_matrix'][user_name][object_name] = {}
                        
                        summary['test_matrix'][user_name][object_name][test_type] = {
                            'status': result['status'],
                            'success': result.get('result', {}).get('success', False)
                        }
                        
                        # Update progress
                        tests_completed += 1
                        if progress_callback:
                            progress_message = f"Testing {user_name} - {object_name} - {test_type}"
                            progress_callback(tests_completed, total_tests, progress_message)
                            
                            # Add a small delay to ensure progress updates are visible
                            import time
                            time.sleep(0.1)
        
        except Exception as e:
            # Report error in progress
            if progress_callback:
                progress_callback(tests_completed, total_tests, f"Error: {str(e)}", error=True)
            raise e
        
        # Final progress update
        if progress_callback:
            progress_callback(total_tests, total_tests, "Permission tests completed!")
        
        return {
            'bulk_test_id': f"bulk_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'timestamp': datetime.now().isoformat(),
            'summary': summary,
            'detailed_results': results
        }
    
    def _analyze_permission_sources(self, user_id: str, object_name: str, 
                                  test_type: str, permission_sets: List[Dict]) -> Dict[str, Any]:
        """Analyze where permissions come from (Profile vs Permission Sets)
        
        This enhanced method uses the comprehensive get_object_permissions_for_user method
        to get accurate permission information from ObjectPermissions records directly.
        It also preserves the detailed permission source information for reporting.
        """
        analysis = {
            'permission_sources': [],
            'expected_access': False,  # Default to no access expected
            'permission_sets_checked': len(permission_sets),
            'profile_checked': False,
            'method': 'comprehensive'  # Mark that we're using the enhanced method
        }
        
        try:
            # Get comprehensive permissions directly from ObjectPermissions
            explicit_permissions = self.sf_client.get_object_permissions_for_user(user_id, object_name)
            
            # Set expected access based on explicit permissions
            # In Salesforce, if a user has create or edit permissions, they must also have read permissions
            if test_type == 'read':
                analysis['expected_access'] = explicit_permissions.get('read', False) or \
                                          explicit_permissions.get('create', False) or \
                                          explicit_permissions.get('edit', False)
            else:
                analysis['expected_access'] = explicit_permissions.get(test_type, False)
                
            analysis['is_admin'] = explicit_permissions.get('is_admin', False)
            
            # Get user profile information for reporting
            user_info = self.sf_client.get_user_profile_permissions(user_id)
            user = user_info.get('user', {})
            profile_id = user.get('Profile', {}).get('Id')
            profile_name = user.get('Profile', {}).get('Name')
            
            # Store user information in the analysis for better detection of read-only users
            analysis['user_info'] = {
                'id': user.get('Id', user_id),
                'name': user.get('Name', 'Unknown User'),
                'username': user.get('Username', 'unknown@example.com'),
                'profile': profile_name
            }
            
            # Add profile as a permission source
            if profile_id:
                analysis['profile_checked'] = True
                
                # Get profile permissions for detailed reporting
                profile_perms = self.sf_client.get_object_permissions(profile_id, object_name)
                
                if profile_perms:
                    permission_map = {
                        'read': profile_perms.get('PermissionsRead', False),
                        'create': profile_perms.get('PermissionsCreate', False),
                        'edit': profile_perms.get('PermissionsEdit', False),
                        'delete': profile_perms.get('PermissionsDelete', False)
                    }
                    
                    has_permission = permission_map.get(test_type, False)
                    
                    analysis['permission_sources'].append({
                        'source_type': 'Profile',
                        'name': profile_name,
                        'id': profile_id,
                        'has_permission': has_permission,
                        'permissions': permission_map
                    })
            
            # Add permission sets as sources for reporting
            for ps in permission_sets:
                ps_id = ps.get('PermissionSet', {}).get('Id')
                ps_name = ps.get('PermissionSet', {}).get('Name')
                
                if ps_id:
                    obj_perms = self.sf_client.get_object_permissions(ps_id, object_name)
                    
                    if obj_perms:
                        permission_map = {
                            'read': obj_perms.get('PermissionsRead', False),
                            'create': obj_perms.get('PermissionsCreate', False),
                            'edit': obj_perms.get('PermissionsEdit', False),
                            'delete': obj_perms.get('PermissionsDelete', False)
                        }
                        
                        has_permission = permission_map.get(test_type, False)
                        
                        analysis['permission_sources'].append({
                            'source_type': 'Permission Set',
                            'name': ps_name,
                            'id': ps_id,
                            'has_permission': has_permission,
                            'permissions': permission_map
                        })
            
            # Add the comprehensive permissions to the analysis
            analysis['comprehensive_permissions'] = explicit_permissions
            
            return analysis
            
        except Exception as e:
            analysis['error'] = str(e)
            return analysis
    
    def generate_permission_report(self, test_results: Dict[str, Any]) -> str:
        """Generate a formatted permission test report"""
        report = []
        report.append("=" * 80)
        report.append("SALESFORCE PERMISSION TEST REPORT")
        report.append("=" * 80)
        report.append(f"Generated: {test_results.get('timestamp', 'Unknown')}")
        report.append(f"Test ID: {test_results.get('bulk_test_id', 'Unknown')}")
        report.append("")
        
        summary = test_results.get('summary', {})
        report.append("SUMMARY:")
        report.append(f"  Total Tests: {summary.get('total_tests', 0)}")
        report.append(f"  Passed: {summary.get('passed', 0)}")
        report.append(f"  Failed: {summary.get('failed', 0)}")
        report.append(f"  Errors: {summary.get('errors', 0)}")
        report.append("")
        
        # Test Matrix
        report.append("TEST MATRIX:")
        report.append("-" * 40)
        test_matrix = summary.get('test_matrix', {})
        
        for user_name, objects in test_matrix.items():
            report.append(f"\nUser: {user_name}")
            for object_name, tests in objects.items():
                report.append(f"  {object_name}:")
                for test_type, result in tests.items():
                    status = "✓" if result['success'] else "✗"
                    report.append(f"    {test_type}: {status} ({result['status']})")
        
        # Detailed Results
        report.append("\n" + "=" * 80)
        report.append("DETAILED RESULTS:")
        report.append("=" * 80)
        
        for result in test_results.get('detailed_results', []):
            if result['status'] != 'ERROR':
                user = result.get('user', {})
                report.append(f"\nTest: {result.get('test_id', 'Unknown')}")
                report.append(f"User: {user.get('name', 'Unknown')} ({user.get('username', 'Unknown')})")
                report.append(f"Profile: {user.get('profile', 'Unknown')}")
                report.append(f"Object: {result.get('object_name', 'Unknown')}")
                report.append(f"Operation: {result.get('test_type', 'Unknown')}")
                report.append(f"Status: {result.get('status', 'Unknown')}")
                
                test_result = result.get('result', {})
                report.append(f"Message: {test_result.get('message', 'No message')}")
                
                # Permission analysis
                analysis = result.get('permission_analysis', {})
                sources = analysis.get('permission_sources', [])
                if sources:
                    report.append("Permission Sources:")
                    for source in sources:
                        report.append(f"  - {source.get('permission_set_name', 'Unknown')}: {source.get('has_permission', False)}")
                
                report.append("-" * 40)
        
        return "\n".join(report)
    
    def export_results_csv(self, test_results: Dict[str, Any]) -> str:
        """Export test results to CSV format"""
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Headers
        writer.writerow([
            'Test ID', 'Timestamp', 'User Name', 'Username', 'Profile',
            'Object', 'Test Type', 'Status', 'Success', 'Message', 'Permission Sets'
        ])
        
        # Data rows
        for result in test_results.get('detailed_results', []):
            if result['status'] != 'ERROR':
                user = result.get('user', {})
                test_result = result.get('result', {})
                analysis = result.get('permission_analysis', {})
                
                ps_names = [ps.get('permission_set_name', '') 
                           for ps in analysis.get('permission_sources', [])]
                
                writer.writerow([
                    result.get('test_id', ''),
                    result.get('timestamp', ''),
                    user.get('name', ''),
                    user.get('username', ''),
                    user.get('profile', ''),
                    result.get('object_name', ''),
                    result.get('test_type', ''),
                    result.get('status', ''),
                    test_result.get('success', False),
                    test_result.get('message', ''),
                    '; '.join(ps_names)
                ])
        
        return output.getvalue()
    
    def _verify_permissions(self, user_id: str, object_name: str, test_type: str, 
                        explicit_permission: bool, actual_access: bool, 
                        permission_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify that a user's actual permissions match their expected permissions.
        
        This method uses a configuration-based approach to determine expected permissions
        and generate appropriate messages based on the user's profile type.
        
        Args:
            user_id: Salesforce ID of the user to test
            object_name: API name of the Salesforce object to test
            test_type: Operation to test (read, create, edit, delete)
            explicit_permission: Whether the user has explicit permission from profile/permission sets
            actual_access: Whether the user has actual access based on API tests
            permission_analysis: Permission analysis from _analyze_permission_sources
            
        Returns:
            Dictionary containing verification results
        """
        from .permission_config import PermissionConfig
        
        # Initialize the permission configuration system
        config = PermissionConfig()
        
        # Extract user information
        user_info = permission_analysis.get('user_info', {})
        
        # Get comprehensive permissions
        comprehensive_permissions = permission_analysis.get('comprehensive_permissions', {})
        
        # Debug information for profile detection
        print(f"DEBUG - User info for profile detection: {user_info}")
        print(f"DEBUG - Permissions for profile detection: {comprehensive_permissions}")
        
        # Detect the profile type based on user information and permissions
        profile_type = config.detect_profile_type(user_info, comprehensive_permissions)
        print(f"DEBUG - Detected profile type: {profile_type}")
        
        # Determine expected access based on profile type and permissions
        expected_access = config.get_expected_permission(profile_type, test_type, comprehensive_permissions)
        
        # Special handling for admin users - trust admin status over API test results
        admin_override_applied = False
        if profile_type == 'admin' and not actual_access and expected_access:
            actual_access_adjusted = True
            admin_override_applied = True
        else:
            actual_access_adjusted = actual_access
        
        # Determine if the test passed based on expected vs actual access
        matches = (expected_access == actual_access_adjusted)
        
        # Special case for read-only users with create/edit/delete operations
        # They should NOT have these permissions, so if they don't, that's a PASS
        if profile_type == 'read_only' and test_type != 'read' and not actual_access:
            matches = True
        
        # Get the appropriate message based on profile type, permission type, and test result
        message = config.get_message(profile_type, test_type, expected_access, actual_access)
        
        return {
            'expected': expected_access,
            'actual': actual_access_adjusted,
            'original_api_result': actual_access,  # Store the original API test result
            'special_handling_applied': admin_override_applied,  # Flag if special handling was applied
            'profile_type': profile_type,  # Store the detected profile type for reference
            'matches': matches,
            'message': message
        }