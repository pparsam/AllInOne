# Global Authentication Module Documentation
**Documentation Version: v3.2.0 - Updated January 29, 2026**

## 🎯 Overview

The Global Authentication module provides a unified authentication system across all platform modules, enabling single sign-on (SSO) capabilities, centralized user management, and consistent security policies throughout the application.

## ✨ Key Features

### 🔐 Unified Authentication
- Single sign-on (SSO) across all modules
- Centralized user session management
- Consistent authentication flow
- Automatic session synchronization

### 👥 User Management
- Role-based access control (RBAC)
- User profile management
- Permission inheritance
- Group-based permissions

### 🛡️ Security Features
- Multi-factor authentication (MFA) support
- Session timeout management
- Password policy enforcement
- Audit logging and monitoring

### 🔄 Integration Support
- Salesforce OAuth 2.0 integration
- Microsoft Dynamics 365 authentication
- LDAP/Active Directory support
- Custom authentication providers

## 🚀 Getting Started

### Authentication Flow
1. User accesses any module
2. Global auth checks for valid session
3. If not authenticated, redirects to login
4. After successful login, grants access to all modules
5. Session maintained across platform

### Supported Authentication Methods

#### 1. Salesforce OAuth 2.0
- Seamless Salesforce integration
- Automatic token refresh
- Organization-specific access
- Profile-based permissions

#### 2. Standard Web Authentication
- Username/password login
- Local user database
- Custom role assignments
- Password reset functionality

#### 3. Microsoft Authentication
- Azure AD integration
- Office 365 SSO
- Dynamics 365 connectivity
- Enterprise directory sync

## 🔧 Technical Implementation

### Architecture
- **Backend**: Flask-Login with custom providers
- **Session Management**: Redis/SQLite session store
- **Security**: JWT tokens with refresh capability
- **Integration**: OAuth 2.0 and SAML support

### Key Components
- `auth_manager.py` - Core authentication logic
- `user_manager.py` - User and role management
- `session_handler.py` - Session lifecycle management
- `oauth_providers.py` - External authentication providers
- `security_middleware.py` - Security policy enforcement

### Database Schema
```sql
-- Users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username VARCHAR(100) UNIQUE,
    email VARCHAR(255) UNIQUE,
    password_hash VARCHAR(255),
    role VARCHAR(50),
    created_at TIMESTAMP,
    last_login TIMESTAMP,
    is_active BOOLEAN
);

-- Sessions table
CREATE TABLE user_sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    session_token VARCHAR(255),
    expires_at TIMESTAMP,
    created_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Roles and permissions
CREATE TABLE roles (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) UNIQUE,
    description TEXT,
    permissions JSON
);
```

## 📋 Configuration

### Environment Variables
```env
# Global Authentication Configuration
AUTH_SECRET_KEY=your_secret_key_here
SESSION_TIMEOUT=3600
MFA_ENABLED=true
PASSWORD_MIN_LENGTH=8

# Salesforce OAuth
SF_CLIENT_ID=your_salesforce_client_id
SF_CLIENT_SECRET=your_salesforce_client_secret
SF_REDIRECT_URI=http://localhost:5003/auth/callback

# Azure AD (Optional)
AZURE_CLIENT_ID=your_azure_client_id
AZURE_CLIENT_SECRET=your_azure_client_secret
AZURE_TENANT_ID=your_tenant_id
```

### Role Configuration
```python
# Default roles and permissions
ROLES = {
    'admin': {
        'permissions': ['*'],  # All permissions
        'description': 'Full system access'
    },
    'user': {
        'permissions': ['read', 'execute'],
        'description': 'Standard user access'
    },
    'viewer': {
        'permissions': ['read'],
        'description': 'Read-only access'
    }
}
```

## 🛡️ Security Features

### Password Policies
- Minimum length requirements
- Complexity requirements (uppercase, lowercase, numbers, symbols)
- Password history tracking
- Regular password expiration
- Account lockout after failed attempts

### Session Security
- Secure session tokens (JWT)
- Automatic session timeout
- Session invalidation on logout
- Concurrent session limits
- IP address validation

### Audit Logging
- Login/logout events
- Permission changes
- Failed authentication attempts
- Session activities
- Administrative actions

## 👥 User Roles and Permissions

### Built-in Roles

#### Administrator
- Full system access
- User management capabilities
- Configuration changes
- Audit log access
- All module permissions

#### Power User
- Access to all modules
- Data export capabilities
- Query execution rights
- Report generation
- Limited administrative functions

#### Standard User
- Module access based on assignment
- Read and execute permissions
- Personal data management
- Basic reporting capabilities

#### Viewer
- Read-only access
- View reports and dashboards
- No data modification
- No export capabilities

### Custom Roles
- Create custom roles with specific permissions
- Assign granular module access
- Define data-level security
- Set time-based access restrictions

## 🔍 Module Integration

### How Modules Use Global Auth

#### Web Scanner Module
```python
from modules.shared.salesforce_global_auth import require_auth, get_current_user

@require_auth
def scan_webpage():
    user = get_current_user()
    # Module logic here
```

#### Salesforce UAT Module
```python
from modules.shared.salesforce_global_auth import require_salesforce_auth

@require_salesforce_auth
def test_permissions():
    # Salesforce-specific logic
```

### Permission Checking
```python
from modules.shared.salesforce_global_auth import has_permission

if has_permission('export_data'):
    # Allow data export
else:
    # Deny access
```

## 📊 Monitoring and Analytics

### Authentication Metrics
- Login success/failure rates
- Session duration statistics
- User activity patterns
- Geographic access patterns
- Device and browser analytics

### Security Monitoring
- Failed login attempts
- Suspicious activity detection
- Concurrent session tracking
- Permission escalation attempts
- Unusual access patterns

## 🔧 Troubleshooting

### Common Issues

1. **"Authentication failed"**
   - Verify credentials
   - Check account status (active/locked)
   - Validate authentication provider
   - Review audit logs

2. **"Session expired"**
   - Normal timeout behavior
   - Re-authenticate to continue
   - Check session timeout settings
   - Verify token validity

3. **"Permission denied"**
   - Check user role assignments
   - Verify module permissions
   - Review access policies
   - Contact administrator

### Maintenance Tasks
- Regular session cleanup
- Audit log rotation
- Password policy updates
- Security certificate renewal
- User account reviews

## 🚀 Future Enhancements

- Biometric authentication support
- Risk-based authentication
- Advanced threat detection
- Integration with external SIEM systems
- Mobile app authentication
- API key management
- Federation with external identity providers

## 🔗 Related Documentation

- [User Management Guide](USER_MANAGEMENT.md)
- [Security Best Practices](SECURITY_GUIDE.md)
- [Module Integration Guide](MODULE_INTEGRATION.md)
- [Troubleshooting Guide](TROUBLESHOOTING.md)
