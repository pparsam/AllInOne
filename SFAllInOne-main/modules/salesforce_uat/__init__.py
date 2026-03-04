"""
Salesforce UAT Module

This module provides functionality for testing Salesforce user permissions and access controls.
"""

# Import key components to make them available when importing the package
from .salesforce_client import SalesforceClient
from .permission_tester import PermissionTester
from .permission_config import PermissionConfig

# Define what gets imported with 'from salesforce_uat import *'
__all__ = [
    'SalesforceClient',
    'PermissionTester',
    'PermissionConfig'
]
