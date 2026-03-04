# Troubleshooting Guide

## Issue 1: Graphs Not Displaying in Web Scanner

### Symptoms
- Charts/graphs don't show on scan detail or comparison pages
- Empty spaces where charts should be

### Possible Causes & Solutions

#### 1. Check Browser Console
Open browser developer tools (F12) and check for JavaScript errors:
- Look for Chart.js or Plotly errors
- Check if libraries are loading correctly

#### 2. Verify Chart.js is Loading
The scan_detail page uses Chart.js. Check if it's loading:
```html
<!-- Should be in scan_detail.html -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
```

#### 3. Check Data is Being Passed
In the scan detail route, verify data is being passed to template:
- `element_types` dictionary
- `interactivity_counts` dictionary

#### 4. Quick Fix
Try refreshing the page (Ctrl+F5 for hard refresh)

### Debug Steps
1. Open scan detail page
2. Press F12 to open developer tools
3. Go to Console tab
4. Look for any red errors
5. Check Network tab to see if Chart.js loaded

---

## Issue 2: Salesforce Authentication Not Working

### Symptoms
- "Connect to Salesforce" button doesn't work
- OAuth redirect fails
- Authentication errors

### Required Setup

#### Step 1: Update Salesforce Connected App
**This is REQUIRED before authentication will work!**

1. Go to Salesforce Setup
2. Navigate to **App Manager**
3. Find your Connected App
4. Click **Edit**
5. Update **Callback URL** to:
   ```
   http://localhost:5003/salesforce/auth/callback
   ```
6. Click **Save**
7. Wait 2-10 minutes for changes to propagate

#### Step 2: Verify Environment Variables
Check your `.env` file has correct values:
```env
SF_CLIENT_ID=your_actual_client_id
SF_CLIENT_SECRET=your_actual_client_secret
SF_REDIRECT_URI=http://localhost:5003/salesforce/auth/callback
SF_LOGIN_URL=https://test.salesforce.com  # or https://login.salesforce.com
```

#### Step 3: Check Config is Loading
When you start the app, you should see:
```
Starting OAuth login with:
  Client ID: 3MVG9HtWXc...
  Redirect URI: http://localhost:5003/salesforce/auth/callback
  Login URL: https://test.salesforce.com
```

### Common Issues

#### Issue: "redirect_uri_mismatch" Error
**Solution**: The callback URL in Salesforce doesn't match the one in your `.env` file
- Verify both are exactly: `http://localhost:5003/salesforce/auth/callback`
- No trailing slash
- Correct port (5003)

#### Issue: "invalid_client_id" Error
**Solution**: Client ID is incorrect
- Copy Client ID from Salesforce Connected App
- Paste into `.env` file
- Restart the application

#### Issue: "invalid_client" Error
**Solution**: Client Secret is incorrect
- Copy Client Secret from Salesforce Connected App
- Paste into `.env` file
- Restart the application

#### Issue: Authentication works but redirects to wrong page
**Solution**: Check the callback route
- Should redirect to `/salesforce/auth/callback`
- Blueprint prefix is important

### Debug Steps

1. **Check Environment Variables**
   ```bash
   # In PowerShell
   cd c:\Sfallinone_v3
   Get-Content .env
   ```

2. **Check Salesforce Connected App**
   - Verify callback URL
   - Verify OAuth scopes include: `full refresh_token offline_access`
   - Verify IP restrictions (if any)

3. **Test OAuth URL Manually**
   - Copy the OAuth URL from terminal logs
   - Paste in browser
   - Should redirect to Salesforce login

4. **Check Application Logs**
   - Terminal shows detailed OAuth flow
   - Look for error messages

### Testing Authentication

1. Go to http://localhost:5003/salesforce
2. Click "Connect to Salesforce"
3. Should redirect to Salesforce login
4. Login with your credentials
5. Should redirect back to dashboard

If it fails at any step, check the logs for specific error messages.

---

## Issue 3: Database Errors

### Symptoms
- "unable to open database file"
- SQLite errors

### Solution
Database path is now absolute and should work. If issues persist:

```bash
# Delete database and recreate
cd c:\Sfallinone_v3
del instance\web_element_scanner.db
python app.py
```

---

## Issue 4: Import Errors

### Symptoms
- "ModuleNotFoundError"
- "No module named 'scanner'"

### Solution
All imports have been fixed. If you see this:
1. Ensure you're in the correct directory
2. Check if you modified any files
3. Restart the application

---

## Issue 5: Template Errors (BuildError)

### Symptoms
- "Could not build url for endpoint"
- "Did you mean 'web_scanner.xxx' instead?"

### Solution
All templates have been fixed. If you see this:
1. Clear browser cache
2. Restart the application
3. Hard refresh the page (Ctrl+F5)

---

## General Debugging Tips

### 1. Check Application Logs
The terminal where you run `python app.py` shows detailed logs:
- OAuth flow details
- Database operations
- Error messages

### 2. Check Browser Console
Press F12 in your browser:
- Console tab: JavaScript errors
- Network tab: Failed requests
- Application tab: Session storage

### 3. Restart Application
Many issues are resolved by restarting:
```bash
# Stop the app (Ctrl+C)
# Start it again
cd c:\Sfallinone_v3
python app.py
```

### 4. Clear Browser Cache
Sometimes old files are cached:
- Hard refresh: Ctrl+F5
- Or clear cache in browser settings

### 5. Check File Permissions
Ensure the application can write to:
- `instance/` directory
- `static/screenshots/` directory

---

## Getting Help

### Information to Provide

When seeking help, provide:

1. **Error Message**: Exact error from terminal or browser
2. **Steps to Reproduce**: What you did before the error
3. **Environment**: 
   - Python version
   - Operating system
   - Browser used
4. **Logs**: Relevant lines from terminal output

### Quick Checks

Before reporting an issue:
- [ ] Application is running
- [ ] No errors in terminal
- [ ] Browser console is clear
- [ ] Correct URL (port 5003)
- [ ] Environment variables are set
- [ ] Salesforce Connected App is updated

---

## Success Indicators

### Application is Working Correctly When:

✅ **Web Scanner**:
- Can add webpages
- Can create scans
- Scans complete successfully
- Can view scan details
- Charts display correctly
- Can compare scans

✅ **Salesforce UAT**:
- Can connect to Salesforce
- OAuth redirects work
- Can see dashboard after login
- Can access permission test page
- Can run permission tests
- Can use natural language queries

---

## Quick Fixes Summary

| Issue | Quick Fix |
|-------|-----------|
| Graphs not showing | Check browser console (F12) |
| Salesforce auth fails | Update Connected App callback URL |
| Database error | Delete and recreate database |
| Import error | Restart application |
| Template error | Clear browser cache |
| Port in use | Change PORT in .env file |

---

**Last Updated**: 2025-10-07  
**Version**: 3.0.0
