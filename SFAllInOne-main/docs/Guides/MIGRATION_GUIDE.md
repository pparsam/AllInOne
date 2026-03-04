# Migration Guide: From Separate Projects to Unified Platform

This guide helps you migrate from the original **TestAutomationAsService_v3** and **Sfalinone** projects to the new unified **Sfallinone_v3** platform.

## 📋 Overview

The new platform combines both projects into a single application using Flask Blueprints while maintaining all original functionality.

## 🔄 Key Changes

### URL Structure Changes

| Original Project | Old URL | New URL |
|-----------------|---------|---------|
| TestAutomationAsService | `http://localhost:5002/` | `http://localhost:5003/scanner/` |
| TestAutomationAsService | `http://localhost:5002/webpage/<id>` | `http://localhost:5003/scanner/webpage/<id>` |
| TestAutomationAsService | `http://localhost:5002/scan/<id>` | `http://localhost:5003/scanner/scan/<id>` |
| Sfalinone | `http://localhost:5000/` | `http://localhost:5003/salesforce/` |
| Sfalinone | `http://localhost:5000/permission-test` | `http://localhost:5003/salesforce/permission-test` |
| Sfalinone | `http://localhost:5000/nl-query` | `http://localhost:5003/salesforce/nl-query` |

### Port Changes
- **TestAutomationAsService**: Port 5002 → Port 5003 (with `/scanner` prefix)
- **Sfalinone**: Port 5000 → Port 5003 (with `/salesforce` prefix)
- **Unified Platform**: Port 5003 (main dashboard at `/`)

## 📦 Migration Steps

### Step 1: Backup Your Data

#### From TestAutomationAsService_v3
```bash
# Backup database
copy c:\TestAutomationAsService_v3\instance\web_element_scanner.db c:\backup\

# Backup auth config
copy c:\TestAutomationAsService_v3\instance\auth_config.json c:\backup\

# Backup screenshots
xcopy c:\TestAutomationAsService_v3\static\screenshots c:\backup\screenshots\ /E /I
```

#### From Sfalinone
```bash
# Backup query history
copy c:\Sfalinone\query_history.json c:\backup\

# Backup environment config
copy c:\Sfalinone\.env c:\backup\.env.sfalinone
```

### Step 2: Restore Data to New Platform

#### Restore Web Scanner Data
```bash
# Restore database
copy c:\backup\web_element_scanner.db c:\Sfallinone_v3\instance\

# Restore auth config
copy c:\backup\auth_config.json c:\Sfallinone_v3\instance\

# Restore screenshots
xcopy c:\backup\screenshots c:\Sfallinone_v3\static\screenshots\ /E /I
```

#### Restore Salesforce Data
```bash
# Restore query history
copy c:\backup\query_history.json c:\Sfallinone_v3\instance\
```

### Step 3: Update Environment Variables

The new platform uses a unified `.env` file. Merge your settings:

```env
# From TestAutomationAsService_v3
SECRET_KEY=your_secret_key

# From Sfalinone
SF_CLIENT_ID=your_client_id
SF_CLIENT_SECRET=your_client_secret

# Update redirect URI to new port
SF_REDIRECT_URI=http://localhost:5003/salesforce/auth/callback
```

### Step 4: Update Salesforce Connected App

In Salesforce Setup:
1. Go to App Manager → Your Connected App → Edit
2. Update Callback URL to: `http://localhost:5003/salesforce/auth/callback`
3. Save changes

### Step 5: Test the Migration

1. **Start the new platform**
   ```bash
   cd c:\Sfallinone_v3
   python app.py
   ```

2. **Test Web Scanner**
   - Navigate to `http://localhost:5003/scanner`
   - Verify your webpages are listed
   - Check that scans are accessible
   - Test creating a new scan

3. **Test Salesforce UAT**
   - Navigate to `http://localhost:5003/salesforce`
   - Re-authenticate with Salesforce
   - Test permission testing
   - Verify natural language queries work

## 🔧 Code Migration (If Customized)

### Template Changes

If you customized templates, update the extends path:

**Old (TestAutomationAsService):**
```html
{% extends "base.html" %}
```

**New:**
```html
{% extends "../../base.html" %}
```

### Route Changes

If you added custom routes, update the blueprint registration:

**Old:**
```python
@app.route('/my-custom-route')
def my_route():
    ...
```

**New:**
```python
@web_scanner_bp.route('/my-custom-route')
def my_route():
    ...
```

### URL Generation Changes

Update `url_for()` calls to include blueprint name:

**Old:**
```python
redirect(url_for('index'))
```

**New:**
```python
redirect(url_for('web_scanner.index'))  # For web scanner
redirect(url_for('salesforce_uat.index'))  # For Salesforce
redirect(url_for('index'))  # For main dashboard
```

## 📊 Feature Comparison

### All Original Features Maintained ✅

| Feature | TestAutomationAsService | Sfalinone | Sfallinone_v3 |
|---------|------------------------|-----------|---------------|
| Web Element Scanning | ✅ | ❌ | ✅ |
| Scan Comparison | ✅ | ❌ | ✅ |
| Cross-Environment Compare | ✅ | ❌ | ✅ |
| Authentication Scanning | ✅ | ❌ | ✅ |
| Permission Testing | ❌ | ✅ | ✅ |
| Natural Language Queries | ❌ | ✅ | ✅ |
| Bulk Testing | ❌ | ✅ | ✅ |
| Unified Dashboard | ❌ | ❌ | ✅ |
| Modular Architecture | ❌ | ❌ | ✅ |

## 🚀 New Features in Unified Platform

1. **Unified Dashboard** - Single entry point for all features
2. **Consistent Navigation** - Easy switching between modules
3. **Shared Authentication** - Single session management
4. **Modular Design** - Easy to extend with new features
5. **Improved UI/UX** - Modern, responsive design

## ⚠️ Important Notes

### Database Compatibility
- The database schema remains unchanged
- All existing data is compatible
- No migration scripts needed

### Session Management
- Sessions are now shared across modules
- Salesforce authentication is module-specific
- Web scanner auth config is preserved

### Static Files
- Screenshots remain in `static/screenshots/`
- CSS/JS files are shared across modules
- Module-specific assets in module directories

## 🐛 Troubleshooting

### Issue: "Module not found" errors
**Solution**: Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: Database not found
**Solution**: Copy your database to the `instance/` directory:
```bash
copy c:\TestAutomationAsService_v3\instance\*.db c:\Sfallinone_v3\instance\
```

### Issue: Salesforce OAuth fails
**Solution**: Update the callback URL in both:
1. Salesforce Connected App settings
2. `.env` file (`SF_REDIRECT_URI`)

### Issue: Screenshots not displaying
**Solution**: Ensure screenshots are in the correct location:
```bash
xcopy c:\TestAutomationAsService_v3\static\screenshots c:\Sfallinone_v3\static\screenshots\ /E /I
```

## 🔄 Rollback Plan

If you need to revert to the original projects:

1. **Stop the unified platform**
2. **Restore backups** to original locations
3. **Start original applications**:
   ```bash
   # Terminal 1
   cd c:\TestAutomationAsService_v3
   python app.py
   
   # Terminal 2
   cd c:\Sfalinone
   python app.py
   ```

## ✅ Post-Migration Checklist

- [ ] All webpages visible in Web Scanner
- [ ] Scans are accessible and viewable
- [ ] Scan comparison works
- [ ] Authentication configuration preserved
- [ ] Salesforce OAuth working
- [ ] Permission tests running
- [ ] Natural language queries functional
- [ ] Screenshots displaying correctly
- [ ] All data migrated successfully

## 📞 Support

If you encounter issues during migration:
1. Check the troubleshooting section above
2. Review application logs for errors
3. Verify environment configuration
4. Ensure all files are in correct locations

## 🎉 Benefits of Migration

- ✅ **Single Deployment** - One application to manage
- ✅ **Unified Experience** - Consistent UI across features
- ✅ **Easier Maintenance** - One codebase to update
- ✅ **Better Organization** - Modular architecture
- ✅ **Future-Proof** - Easy to add new features

---

**Migration Complete!** 🎊

You now have a unified platform with all the features of both original projects plus improved architecture and user experience.
