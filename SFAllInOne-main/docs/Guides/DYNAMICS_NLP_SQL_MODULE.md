# Dynamics NLP SQL Module Documentation
**Documentation Version: v3.2.0 - Updated January 29, 2026**

## 🎯 Overview

The Dynamics NLP SQL module provides natural language processing capabilities for Microsoft Dynamics 365, converting plain English queries into SQL statements for database operations. This module bridges the gap between business users and technical database queries.

## ✨ Key Features

### 🤖 Advanced NLP Engine
- Natural language to SQL conversion
- Dynamics 365 schema recognition and mapping
- Context-aware query interpretation
- Intelligent field and table identification

### 🔐 Security & Validation
- Input validation and sanitization
- SQL injection prevention
- Secure database connections
- Query execution permissions

### 📊 Report Generation
- Export results in multiple formats (CSV, XLSX, PDF)
- Custom formatting options
- Automated report scheduling
- Visual data representation

### 🔍 Query Management
- Query history and versioning
- Saved query templates
- Performance optimization suggestions
- Error handling with meaningful messages

## 🚀 Getting Started

### Access the Module
Navigate to: `http://localhost:5003/dynamics-nlp`

### Prerequisites
- Microsoft Dynamics 365 access
- Database connection credentials
- Appropriate user permissions

### Example Queries

1. **Customer Queries:**
   - "Get all active customers in London"
   - "Show customers with outstanding invoices"
   - "Find customers by industry type"

2. **Sales Queries:**
   - "Show sales orders from last quarter"
   - "Get top 10 customers by revenue"
   - "Find overdue invoices"

3. **Product Queries:**
   - "List all products in stock"
   - "Show products with low inventory"
   - "Get product sales performance"

4. **Financial Queries:**
   - "Calculate total revenue by month"
   - "Show profit margins by product"
   - "Get accounts receivable aging"

## 🔧 Technical Implementation

### Architecture
- **Backend**: Python Flask with NLTK for NLP processing
- **Database**: Direct connection to Dynamics 365 database
- **Security**: Parameterized queries and input validation
- **Export**: Multiple format support with formatting options

### Key Components
- `nlp_processor.py` - Natural language processing engine
- `sql_generator.py` - SQL query generation
- `dynamics_connector.py` - Database connection management
- `report_generator.py` - Export and formatting
- `query_validator.py` - Security and validation

### Database Schema Mapping
The module maintains mappings for common Dynamics 365 entities:
- **Accounts** → Customer master data
- **Contacts** → Individual contact records
- **Opportunities** → Sales pipeline data
- **Products** → Product catalog
- **Invoices** → Financial transactions

## 📋 Configuration

### Environment Variables
```env
# Dynamics NLP SQL Configuration
DYNAMICS_DB_SERVER=your_server_name
DYNAMICS_DB_NAME=your_database_name
DYNAMICS_DB_USER=your_username
DYNAMICS_DB_PASSWORD=your_password
DYNAMICS_CONNECTION_TIMEOUT=30
```

### Required Permissions
- Read access to Dynamics 365 database
- Execute permissions for stored procedures
- Access to relevant entity tables

## 🛡️ Security Features

### Input Validation
- SQL injection prevention
- Parameter sanitization
- Query complexity limits
- Execution time limits

### Access Control
- User authentication required
- Role-based permissions
- Audit logging
- Query approval workflows

## 📊 Supported Operations

### Query Types
- **SELECT**: Data retrieval and reporting
- **COUNT**: Aggregation and statistics
- **JOIN**: Multi-table relationships
- **GROUP BY**: Data summarization

### Export Formats
- **CSV**: Comma-separated values
- **XLSX**: Excel spreadsheet with formatting
- **PDF**: Professional reports with charts
- **JSON**: API-friendly data format

## 🔍 Troubleshooting

### Common Issues

1. **"Database connection failed"**
   - Verify connection string parameters
   - Check network connectivity
   - Validate user credentials
   - Ensure database server is accessible

2. **"Query execution timeout"**
   - Simplify complex queries
   - Add appropriate filters
   - Check database performance
   - Optimize query structure

3. **"Permission denied"**
   - Verify user database permissions
   - Check entity-level access rights
   - Validate authentication credentials

### Performance Optimization
- Use specific filters to limit result sets
- Avoid complex joins on large tables
- Implement query caching where appropriate
- Monitor execution times and optimize

## 🔗 Integration Points

### Related Modules
- **Global Authentication**: For user management
- **Documentation Hub**: For help and examples
- **Smart Queries**: For Salesforce comparison

### External Systems
- Microsoft Dynamics 365 CRM
- Power BI for advanced analytics
- Azure SQL Database
- Office 365 integration

## 📈 Usage Analytics

The module tracks:
- Query execution statistics
- User activity patterns
- Performance metrics
- Error rates and types
- Export format preferences

## 🚀 Future Enhancements

- Power BI integration for advanced visualizations
- Real-time data streaming capabilities
- Machine learning query optimization
- Multi-tenant support
- Advanced security features
- Custom entity support
- Workflow automation integration

## 📞 Support

For technical support or feature requests:
- Check the troubleshooting section
- Review query examples
- Contact system administrator
- Submit enhancement requests through the platform
