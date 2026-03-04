# Testing Guide - Salesforce Authentication & Graphs

## Current Status

✅ Application is running on http://localhost:5003

## Issue 1: Salesforce Authentication Flow

### What Should Happen:
1. User clicks "Salesforce UAT" from main dashboard
2. User sees **login page** with "Connect to Salesforce" button
3. User clicks "Connect to Salesforce"
4. User is redirected to Salesforce OAuth login
5. User logs in and authorizes
6. User is redirected back to **dashboard** with Permission Testing and Smart Queries

### Debug Steps Added:
I've added debug logging to the Salesforce index route. When you access http://localhost:5003/salesforce, check the terminal for:
```
Salesforce UAT Index - Session keys: []
Has sf_access_token: False
User not authenticated, showing login page
```

### To Test:
1. **Restart the application** (Ctrl+C, then `python app.py`)
2. Open http://localhost:5003/salesforce
3. **Check the terminal** for debug output
4. **Check your browser** - what page do you see?
   - If you see the **login page** ✅ - Good! The fix is working
   - If you see the **dashboard** ❌ - There's still an issue

### If You See the Dashboard Without Login:
This means the session check isn't working. Possible causes:
- Template rendering issue
- Session already has a token from previous testing
- Browser cache showing old page

**Quick Fix**: Clear your browser cache or use Incognito/Private mode

---

## Issue 2: Graphs Not Displaying

### Where Graphs Should Appear:
1. **Scan Detail Page** - Shows element type and interactivity charts
2. **Comparison Result Page** - Shows change types and element types charts

### Debug Steps:

#### Step 1: Open Browser Developer Tools
1. Go to a scan detail page
2. Press **F12** to open developer tools
3. Click on **Console** tab
4. Look for any red error messages

#### Step 2: Check if Chart.js is Loading
In the console, type:
```javascript
typeof Chart
```
- If it shows `"function"` ✅ - Chart.js is loaded
- If it shows `"undefined"` ❌ - Chart.js failed to load

#### Step 3: Check Network Tab
1. Click **Network** tab in developer tools
2. Refresh the page (F5)
3. Look for `chart.js` in the list
4. Check if it loaded successfully (status 200)

### Common Causes:
1. **CDN blocked** - Chart.js CDN might be blocked by firewall
2. **JavaScript error** - Another script error preventing Chart.js from running
3. **Canvas element not found** - HTML structure issue

### Quick Test:
1. Open http://localhost:5003/scanner
2. Add a test webpage (e.g., https://example.com)
3. Create a scan
4. View scan details
5. Check if charts appear

---

## Testing Checklist

### Salesforce Authentication:
- [ ] Restart application
- [ ] Go to http://localhost:5003/salesforce
- [ ] Check terminal for debug output
- [ ] Verify you see **login page** (not dashboard)
- [ ] Click "Connect to Salesforce"
- [ ] Complete OAuth flow
- [ ] Verify you see **dashboard** after login

### Graphs:
- [ ] Open browser developer tools (F12)
- [ ] Go to a scan detail page
- [ ] Check Console tab for errors
- [ ] Check if `typeof Chart` returns "function"
- [ ] Check Network tab for chart.js loading
- [ ] Verify charts are visible on page

---

## What to Report Back

Please let me know:

### For Salesforce:
1. What does the terminal show when you visit /salesforce?
   ```
   Salesforce UAT Index - Session keys: [???]
   Has sf_access_token: ???
   User not authenticated/authenticated, showing login/dashboard page
   ```

2. What page do you see in the browser?
   - Login page with "Connect to Salesforce" button?
   - Dashboard with Permission Testing and Smart Queries?

### For Graphs:
1. What errors (if any) appear in browser console?
2. What does `typeof Chart` return in console?
3. Does chart.js load successfully in Network tab?
4. Are the canvas elements visible on the page?

---

## Quick Fixes to Try

### If Salesforce Shows Dashboard Instead of Login:
```bash
# Clear session and restart
# Stop the app (Ctrl+C)
cd c:\Sfallinone_v3
python app.py
# Then use Incognito/Private browsing mode
```

### If Graphs Don't Show:
1. **Hard refresh** the page: Ctrl+F5
2. **Clear browser cache**
3. **Try different browser**
4. **Check if CDN is accessible**: Open https://cdn.jsdelivr.net/npm/chart.js in browser

---

## Expected Behavior Summary

### ✅ Correct Flow:

**First Visit to Salesforce UAT:**
1. http://localhost:5003/salesforce → **Login Page**
2. Click "Connect to Salesforce" → Salesforce OAuth
3. Login and authorize → **Dashboard Page**
4. Dashboard shows: Permission Testing & Smart Queries

**Subsequent Visits (while logged in):**
1. http://localhost:5003/salesforce → **Dashboard Page** (directly)

**After Logout:**
1. http://localhost:5003/salesforce → **Login Page** (again)

### ✅ Graphs:
- Should appear on scan detail pages
- Should appear on comparison result pages
- Should be interactive (hover to see values)

---

## Next Steps

1. **Restart the application** to apply debug logging
2. **Test Salesforce authentication** and report what you see
3. **Test graphs** with browser developer tools open
4. **Report back** with the debug output and any errors

I'm ready to help fix any issues you encounter!
