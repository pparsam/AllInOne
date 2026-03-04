# Salesforce All In One Platform v3.0
**Documentation Version: v3.2.0 - Updated January 29, 2026**

A comprehensive unified Flask-based platform providing powerful Salesforce testing, analytics, and automation capabilities.

## 🎯 Overview

This platform provides eight powerful modules:

1. **Web Element Scanner** - Scan web pages, track element changes, and compare across environments
2. **Business User Tests** - Automated permission testing and user access analysis for Salesforce
3. **Smart Queries** - Natural language to SOQL conversion for business users
4. **Object Relationships** - Interactive visualization of Salesforce object relationships and data models
5. **Salesforce Health Check** - Proactive object change monitoring and risk assessment
6. **Dynamics NLP SQL** - Natural language processing for MS Dynamics 365 SQL query generation
7. **Global Authentication** - Unified authentication system across all modules
8. **Documentation Hub** - Integrated documentation and help system

## ✨ Features

### 1. Web Element Scanner
- 🔍 Automated web page element scanning
- 📊 Visual comparison of scans with interactive charts
- 🌍 Cross-environment comparison
- 🔐 Authentication support (Salesforce & Standard Web Auth)
- 📸 Screenshot capture
- 🎯 Interactive vs non-interactive element categorization

### 2. Business User Tests
- 🔐 Effective permission analysis (Profile + Permission Sets + Field Security)
- 👥 Bulk user and object testing
- 📋 Permission source attribution (why users have access)
- 🔍 Detailed permission breakdown with visual indicators
- 📤 Export results to CSV
- 🔄 Real-time progress tracking

### 3. Smart Queries
- 💬 Natural language to SOQL conversion
- 🤖 Advanced NLP engine with intelligent object/field recognition
- 📝 Query history and learning system
- ⚡ Real-time query execution
- 📊 Interactive result display with export capabilities
- 🎯 25+ example queries for inspiration

### 4. Object Relationships
- 🕸️ Interactive graph visualization of object relationships
- 📋 Multiple view modes (Graph, Text, Tree, Permissions)
- 🔍 Relationship depth control
- 📊 Permission matrix showing profile-level CRUD access
- 💾 Export capabilities (Image, Data)
- 📱 Responsive design with mobile support

### 5. Salesforce Health Check
- 🔍 Object change detection and monitoring
- ⚠️ Risk assessment (Low, Moderate, High)
- 🎯 Predictive issue analysis
- 📸 Snapshot management for baseline comparisons
- 📊 Visual risk analytics and health overview
- 🧪 Test scenario generation based on changes

### 6. Dynamics NLP SQL
- 💬 Natural language to SQL conversion for MS Dynamics 365
- 🤖 Advanced NLP engine with Dynamics schema recognition
- 📝 Query history and learning system
- ⚡ Real-time SQL execution and validation
- 📊 Interactive result display with export capabilities
- 🔐 Secure database connections and query sanitization

### 7. Global Authentication
- 🔐 Unified authentication across all platform modules
- 🔄 Single sign-on (SSO) capabilities
- 👥 User session management and security
- 🛡️ Role-based access control
- 📊 Authentication analytics and monitoring
- 🔑 Multi-factor authentication support

### 8. Documentation Hub
- 📚 Integrated help system and user guides
- 🔍 Searchable documentation with examples
- 📖 Interactive tutorials and walkthroughs
- 📋 API documentation and code samples
- 🎯 Context-sensitive help within modules
- 📱 Mobile-responsive documentation interface

## 📋 Prerequisites

- Python 3.8+
- Chrome browser and ChromeDriver (for web scanning)
- Salesforce Developer/Admin access (for Salesforce features)
- Salesforce Connected App (for OAuth)

## 🚀 Installation

1. **Clone or navigate to the project directory**
   ```bash
   cd c:\Sfallinone_v3
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Copy `.env.example` to `.env` and update with your credentials:
   ```bash
   copy .env.example .env
   ```
   
   Edit `.env` file:
   ```env
   # Flask Configuration
   SECRET_KEY=your_secret_key_here
   DEBUG=False
   PORT=5003
   
   # Salesforce OAuth Configuration
   SF_CLIENT_ID=your_salesforce_client_id
   SF_CLIENT_SECRET=your_salesforce_client_secret
   SF_REDIRECT_URI=http://localhost:5003/salesforce/auth/callback
   SF_LOGIN_URL=https://login.salesforce.com
   ```

## 🎮 Usage

1. **Start the application**
   ```bash
   python app.py
   ```

2. **Open your browser**
   ```
   http://localhost:5003
   ```

3. **Navigate to modules**
   - **Dashboard**: http://localhost:5003
   - **Web Element Scanner**: http://localhost:5003/scanner
   - **Business User Tests**: http://localhost:5003/salesforce
   - **Smart Queries**: http://localhost:5003/smart-queries
   - **Object Relationships**: http://localhost:5003/relationship
   - **Salesforce Health Check**: http://localhost:5003/salesforce-health-check

## 📁 Project Structure

```
Sfallinone_v3/
├── app.py                          # Main Flask application
├── config.py                       # Configuration management
├── requirements.txt                # Python dependencies
├── .env                           # Environment variables (create from .env.example)
│
├── modules/                       # Modular architecture
│   ├── web_scanner/              # Web Element Scanner module
│   │   ├── routes.py             # Blueprint routes
│   │   ├── routes_auth.py        # Authentication routes
│   │   ├── models.py             # Database models
│   │   ├── scanner.py            # Scanning logic
│   │   ├── auth_scanner.py       # Authenticated scanning
│   │   ├── comparator.py         # Comparison logic
│   │   └── templates/            # Module templates
│   │
│   ├── salesforce_uat/           # Business User Tests module
│   │   ├── routes.py             # Blueprint routes
│   │   ├── salesforce_client.py  # Salesforce API client
│   │   ├── permission_tester.py  # Permission testing logic
│   │   ├── effective_permission_analyzer.py  # Effective permissions
│   │   └── templates/            # Module templates
│   │
│   ├── smart_queries/            # Smart Queries module
│   │   ├── routes.py             # Blueprint routes
│   │   ├── nl_to_soql_service.py # NL to SOQL orchestrator
│   │   ├── schema_service.py     # Salesforce metadata
│   │   ├── nlp_parser.py         # Natural language processing
│   │   ├── soql_builder.py       # SOQL construction
│   │   ├── query_executor.py     # Query execution
│   │   └── templates/            # Module templates
│   │
│   ├── salesforce_relationship/  # Object Relationships module
│   │   ├── routes.py             # Blueprint routes
│   │   ├── relationship_service.py  # Relationship analysis
│   │   ├── salesforce_client.py  # Salesforce API client
│   │   └── templates/            # Module templates
│   │
│   ├── salesforce_health_check/  # Health Check module
│   │   ├── routes.py             # Blueprint routes
│   │   ├── health_check_service.py  # Change detection
│   │   ├── salesforce_client.py  # Salesforce API client
│   │   └── templates/            # Module templates
│   │
│   └── shared/                   # Shared utilities
│       └── salesforce_global_auth.py  # Global Salesforce auth
│
├── templates/                    # Shared templates
│   ├── base.html                # Base template
│   └── dashboard.html           # Main dashboard
│
├── static/                      # Static assets
│   ├── css/
│   ├── js/
│   └── screenshots/
│
└── instance/                    # Instance-specific files
    ├── web_element_scanner.db   # SQLite database
    ├── auth_config.json         # Auth configurations
    └── query_history.json       # Query history
```

## 🔧 Configuration

### Web Scanner Configuration
- Configured via web interface at `/scanner/auth-config`
- Supports Standard Web Authentication and Salesforce authentication
- Stores credentials securely in `instance/auth_config.json`

### Salesforce Configuration
- Requires a Salesforce Connected App
- OAuth 2.0 authentication flow
- Configure callback URL in Salesforce: `http://localhost:5003/salesforce/auth/callback`

## 🛠️ Development

### Adding New Modules
1. Create a new directory under `modules/`
2. Create `routes.py` with a Flask Blueprint
3. Register the blueprint in `app.py`
4. Add templates in `modules/your_module/templates/`

### Database Migrations
The application uses SQLAlchemy with SQLite. Database tables are created automatically on first run.

## 📊 Key Differences from Original Projects

### Architecture
- **Modular Design**: Uses Flask Blueprints for separation of concerns
- **Unified Navigation**: Single entry point with consistent UI/UX
- **Shared Resources**: Common authentication, database, and static assets
- **Scalable**: Easy to add new modules without affecting existing ones

### URL Structure
- **Main Dashboard**: Root URL `/`
- **Web Element Scanner**: All routes prefixed with `/scanner`
- **Business User Tests**: All routes prefixed with `/salesforce`
- **Smart Queries**: All routes prefixed with `/smart-queries`
- **Object Relationships**: All routes prefixed with `/relationship`
- **Salesforce Health Check**: All routes prefixed with `/salesforce-health-check`

### Benefits
- ✅ Single deployment and maintenance
- ✅ Unified authentication and session management
- ✅ Consistent user experience
- ✅ Shared utilities and helpers
- ✅ Easy to extend with new features

## 🔒 Security Notes

- Never commit `.env` file to version control
- Use strong SECRET_KEY in production
- Keep Salesforce credentials secure
- Use HTTPS in production environments
- Regularly update dependencies

## 🐛 Troubleshooting

### Web Scanner Issues
- **ChromeDriver errors**: Ensure Chrome and ChromeDriver versions match
- **Authentication failures**: Verify selectors in auth configuration
- **Scan failures**: Check if target website is accessible

### Salesforce Issues
- **OAuth errors**: Verify Connected App settings in Salesforce
- **Permission test failures**: Ensure user has proper API access
- **Token expiration**: Re-authenticate if session expires

## 📝 Migration from Original Projects

If you're migrating from the original projects:

1. **Backup your data**
   - Copy `instance/web_element_scanner.db` from TestAutomationAsService_v3
   - Copy `instance/auth_config.json` if it exists
   - Copy `query_history.json` from Sfalinone

2. **Update environment variables**
   - Merge settings from both `.env` files
   - Update redirect URI to use port 5003

3. **Test both modules**
   - Verify web scanner functionality
   - Test Salesforce authentication
   - Run sample permission tests

## 🤝 Contributing

This is a unified platform combining two separate projects. When contributing:
- Follow the modular architecture
- Keep modules independent
- Update documentation
- Test both modules after changes

## 📄 License

This project combines features from TestAutomationAsService and SFAllInOne.

## 🎉 Version History

- **v3.0.0** (2025-10-07): Initial unified platform release
  - Combined Web Element Scanner and Salesforce UAT Testing
  - Implemented modular blueprint architecture
  - Created unified dashboard and navigation
  - Maintained all original functionality

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review module-specific documentation
3. Verify environment configuration
4. Check application logs for detailed error messages

---

**Note**: This platform runs on port 5003 by default to avoid conflicts with the original projects (ports 5000 and 5002).
