# Smart Queries Module Documentation
**Documentation Version: v3.2.0 - Updated January 29, 2026**

## 🎯 Overview

The Smart Queries module provides natural language to SOQL (Salesforce Object Query Language) conversion capabilities, enabling business users to query Salesforce data using plain English instead of complex SOQL syntax.

## ✨ Key Features

### 🤖 Natural Language Processing
- Advanced NLP engine with intelligent object/field recognition
- Context-aware query interpretation
- Support for complex relationships and joins
- Automatic field mapping and validation

### 📝 Query Management
- Query history and learning system
- Saved queries with custom names
- Query templates and examples
- Version control for query iterations

### ⚡ Real-time Execution
- Instant SOQL generation from natural language
- Real-time query validation
- Interactive result display
- Export capabilities (CSV, Excel, JSON)

### 🎯 Business User Friendly
- 25+ example queries for inspiration
- No SOQL knowledge required
- Intuitive interface design
- Error handling with helpful suggestions

## 🚀 Getting Started

### Access the Module
Navigate to: `http://localhost:5003/smart-queries`

### Example Queries

1. **Basic Object Queries:**
   - "Show me all active accounts"
   - "Get all contacts created this month"
   - "Find opportunities closing this quarter"

2. **Relationship Queries:**
   - "Show accounts with their primary contacts"
   - "Get opportunities with their account names"
   - "Find contacts and their account industries"

3. **Filtered Queries:**
   - "Show accounts in California with revenue over 1 million"
   - "Get closed won opportunities from last year"
   - "Find contacts with email addresses containing gmail"

4. **Aggregate Queries:**
   - "Count accounts by industry"
   - "Sum opportunity amounts by stage"
   - "Average deal size by account owner"

## 🔧 Technical Implementation

### Architecture
- **Backend**: Python Flask with NLTK/spaCy for NLP
- **Frontend**: JavaScript with real-time query preview
- **Database**: SQLite for query history storage
- **API Integration**: Salesforce REST API for data retrieval

### Key Components
- `nl_to_soql_service_improved.py` - Core NLP to SOQL conversion
- `nlp_parser_improved.py` - Natural language parsing engine
- `soql_builder.py` - SOQL query construction
- `query_executor.py` - Query execution and result handling
- `schema_service_improved.py` - Salesforce schema management

## 📊 Usage Analytics

The module tracks:
- Query success rates
- Most common query patterns
- User learning progression
- Performance metrics

## 🛠️ Configuration

### Environment Variables
```env
# Smart Queries Configuration
SMART_QUERIES_ENABLED=true
QUERY_HISTORY_LIMIT=100
NLP_MODEL_PATH=./models/nlp_model
```

### Salesforce Permissions Required
- Read access to target objects
- API access enabled
- Connected App configured

## 🔍 Troubleshooting

### Common Issues

1. **"Object not recognized"**
   - Ensure object exists in your Salesforce org
   - Check user permissions for the object
   - Verify object API name spelling

2. **"Field not found"**
   - Confirm field exists and is accessible
   - Check field-level security settings
   - Use exact field labels or API names

3. **"Query timeout"**
   - Simplify complex queries
   - Add more specific filters
   - Check Salesforce API limits

### Best Practices
- Start with simple queries and build complexity
- Use specific object and field names
- Include relevant filters to limit results
- Test queries with small datasets first

## 🔗 Related Modules

- **Salesforce UAT Testing**: For permission validation
- **Object Relationships**: For understanding data model
- **Global Authentication**: For Salesforce connectivity

## 📈 Future Enhancements

- Machine learning query optimization
- Advanced aggregation support
- Custom object auto-discovery
- Multi-org query capabilities
- Query performance analytics
