# Quick Start Guide - Sfallinone_v3

## ✅ Application is Running!

Your unified Test Automation Platform is now live at:
**http://localhost:5003**

---

## 🚀 Getting Started

### 1. Access the Dashboard
Open your browser and navigate to:
```
http://localhost:5003
```

You'll see the main dashboard with two module cards:
- **Web Element Scanner**
- **Salesforce UAT Testing**

---

## 🔍 Using Web Element Scanner

### Access Web Scanner
Click "Open Web Scanner" or navigate to:
```
http://localhost:5003/scanner
```

### Quick Workflow
1. **Add a Webpage**
   - Enter URL (e.g., `https://example.com`)
   - Give it a name (e.g., `Production - Homepage`)
   - Click "Add Webpage"

2. **Create a Scan**
   - Click on your webpage
   - Enter a scan name (e.g., `Initial Scan`)
   - Click "Scan Now"
   - Wait for the scan to complete

3. **View Scan Results**
   - Click on the scan to see all elements found
   - View interactive vs non-interactive elements
   - See visual charts

4. **Compare Scans**
   - Create multiple scans at different times
   - Use "Compare Scans" to see differences
   - View added, removed, and modified elements

5. **Cross-Environment Comparison**
   - Add webpages with naming: `[Environment] - [Page Name]`
   - Example: `Production - Login`, `Staging - Login`
   - Use "Cross-Environment Compare" feature

### Authentication Support
Navigate to `/scanner/auth-config` to configure:
- **Standard Web Authentication** (username/password forms)
- **Salesforce Authentication** (for Salesforce pages)

---

## ☁️ Using Salesforce UAT Testing

### Access Salesforce UAT
Click "Open Salesforce UAT" or navigate to:
```
http://localhost:5003/salesforce
```

### Setup (First Time Only)

#### 1. Update Salesforce Connected App
In Salesforce Setup:
1. Go to **App Manager**
2. Find your Connected App
3. Click **Edit**
4. Update **Callback URL** to:
   ```
   http://localhost:5003/salesforce/auth/callback
   ```
5. Save changes

#### 2. Connect to Salesforce
1. Click "Connect to Salesforce"
2. Login with your Salesforce credentials
3. Authorize the application

### Permission Testing Workflow

1. **Navigate to Permission Test**
   ```
   http://localhost:5003/salesforce/permission-test
   ```

2. **Select Users**
   - Choose one or more users to test
   - Users are loaded from your Salesforce org

3. **Select Objects**
   - Choose Salesforce objects (e.g., Account, Contact, Opportunity)
   - Multiple objects can be selected

4. **Select Test Types**
   - **Read** - Test if user can view records
   - **Create** - Test if user can create records
   - **Edit** - Test if user can update records
   - **Delete** - Test if user can delete records

5. **Run Tests**
   - Click "Run Permission Tests"
   - Watch real-time progress
   - View results in a matrix format

6. **Export Results**
   - Click "Export to CSV" to download results
   - Use for documentation or reporting

### Natural Language Queries

1. **Navigate to NL Query**
   ```
   http://localhost:5003/salesforce/nl-query
   ```

2. **Enter Natural Language Query**
   Examples:
   - "Show me all accounts created this month"
   - "Find contacts with email ending in @example.com"
   - "List opportunities closing this quarter"

3. **View Results**
   - See the generated SOQL query
   - View query results in a table
   - Results are formatted and easy to read

---

## 🔧 Configuration

### Environment Variables (`.env` file)
```env
# Flask Configuration
SECRET_KEY=your_secret_key
DEBUG=True
PORT=5003

# Salesforce OAuth
SF_CLIENT_ID=your_client_id
SF_CLIENT_SECRET=your_client_secret
SF_REDIRECT_URI=http://localhost:5003/salesforce/auth/callback
SF_LOGIN_URL=https://test.salesforce.com  # or https://login.salesforce.com

# Salesforce Credentials (for Web Scanner auth)
SALESFORCE_USERNAME=your_username
SALESFORCE_PASSWORD=your_password
SALESFORCE_SECURITY_TOKEN=your_token
SALESFORCE_IS_SANDBOX=true
```

---

## 📊 Key Features

### Web Scanner
✅ Automated element scanning  
✅ Change tracking over time  
✅ Cross-environment comparison  
✅ Authentication support  
✅ Visual charts and reports  
✅ Screenshot capture  

### Salesforce UAT
✅ OAuth 2.0 authentication  
✅ Bulk permission testing  
✅ Permission source analysis  
✅ Natural language to SOQL  
✅ Real-time progress tracking  
✅ CSV export  

---

## 🎯 Common Tasks

### Task 1: Scan a Public Website
```
1. Go to http://localhost:5003/scanner
2. Add webpage: https://example.com
3. Name it: "Example Site"
4. Click "Scan Now"
5. View results
```

### Task 2: Compare Two Scans
```
1. Create first scan of a webpage
2. Wait some time (or make changes to the site)
3. Create second scan
4. Click "Compare Scans"
5. Select both scans
6. View differences
```

### Task 3: Test Salesforce Permissions
```
1. Go to http://localhost:5003/salesforce
2. Connect to Salesforce
3. Go to Permission Test
4. Select users and objects
5. Choose test types (Read, Create, Edit, Delete)
6. Run tests
7. Export results
```

### Task 4: Query Salesforce with Natural Language
```
1. Go to http://localhost:5003/salesforce/nl-query
2. Type: "Show me all accounts"
3. Click "Execute Query"
4. View results
```

---

## 🐛 Troubleshooting

### Issue: Application won't start
**Solution**: Check if port 5003 is available
```bash
# Stop other applications using port 5003
# Or change PORT in .env file
```

### Issue: Web scanner fails
**Solution**: Ensure ChromeDriver is installed
```bash
# ChromeDriver is installed via webdriver-manager
# It should download automatically
```

### Issue: Salesforce OAuth fails
**Solution**: 
1. Verify callback URL in Salesforce Connected App
2. Check SF_CLIENT_ID and SF_CLIENT_SECRET in .env
3. Ensure you're using correct login URL (sandbox vs production)

### Issue: Permission tests fail
**Solution**:
1. Verify you're connected to Salesforce
2. Ensure user has API access
3. Check if objects are accessible

---

## 📞 Need Help?

1. **Check the logs** - Application prints detailed logs in the terminal
2. **Review README.md** - Comprehensive documentation
3. **Check MIGRATION_GUIDE.md** - If migrating from original projects
4. **Review PROJECT_SUMMARY.md** - Technical details

---

## 🎉 You're All Set!

The unified platform is ready to use. Start by:
1. Exploring the dashboard at http://localhost:5003
2. Trying the Web Scanner with a test website
3. Connecting to Salesforce and running permission tests

**Enjoy your unified Test Automation Platform!** 🚀

---

## ⚡ Quick Links

- **Main Dashboard**: http://localhost:5003/
- **Web Scanner**: http://localhost:5003/scanner
- **Salesforce UAT**: http://localhost:5003/salesforce
- **Health Check**: http://localhost:5003/health
- **Scanner Auth Config**: http://localhost:5003/scanner/auth-config

---

**Version**: 3.0.0  
**Status**: ✅ Running  
**Port**: 5003
