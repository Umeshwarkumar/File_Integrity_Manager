# ✅ Installation & Verification Checklist

## Pre-Installation

- [ ] Python 3.8+ installed
- [ ] pip available
- [ ] Modern web browser installed
- [ ] Administrator access (Windows)

## Installation Steps

### Step 1: Install Dependencies
```powershell
cd C:\21-10-2025
pip install -r requirements.txt
```

**Expected Output:**
```
Successfully installed Flask-3.0.0 Flask-CORS-4.0.0 ...
```

**Verify:**
- [ ] No error messages
- [ ] All packages installed successfully

### Step 2: Start Server

**Option A: Using Startup Script**
```powershell
.\START.bat
```

**Option B: Manual Start**
```powershell
cd backend
python app.py
```

**Expected Output:**
```
==================================================
File Integrity Monitor - Starting Server
==================================================
Server running on: http://localhost:5000
Default admin credentials:
  Username: admin
  Password: admin123

⚠️  Change default password after first login!
==================================================
 * Running on http://0.0.0.0:5000
```

**Verify:**
- [ ] Server starts without errors
- [ ] No port conflicts
- [ ] Console shows startup message

### Step 3: Access Web Interface

**Open Browser:**
```
http://localhost:5000
```

**Verify:**
- [ ] Login page appears
- [ ] Animated background visible
- [ ] Glassmorphic card displayed
- [ ] No JavaScript errors in console (F12)

### Step 4: Login

**Credentials:**
- Username: `admin`
- Password: `admin123`

**Verify:**
- [ ] Login button works
- [ ] Dashboard loads
- [ ] Navigation bar visible
- [ ] User name displayed

## Feature Verification

### 1. Dashboard

**Check:**
- [ ] Stats cards display (Total, Modified, New, Deleted)
- [ ] Integrity score shows (circle chart)
- [ ] Recent activity section visible
- [ ] No console errors

### 2. Navigation

**Test:**
- [ ] Overview tab works
- [ ] Files tab works
- [ ] Alerts tab works
- [ ] Users tab works (admin only)
- [ ] Audit Logs tab works (admin only)
- [ ] Settings tab works (admin only)

### 3. Monitoring Setup

**Navigate to Settings:**
- [ ] Target directory input visible
- [ ] Scan interval input visible
- [ ] Ignore patterns textarea visible
- [ ] Start/Stop buttons visible

**Test Monitoring:**
```
1. Enter directory: C:\Windows\System32\drivers\etc
2. Set interval: 300
3. Click "Start Monitoring"
```

**Verify:**
- [ ] Baseline scan starts
- [ ] Progress bar appears
- [ ] Files are scanned
- [ ] Success notification shows
- [ ] Stats update

### 4. File Management

**Navigate to Files tab:**
- [ ] Files table displays
- [ ] Filter buttons work (All, Modified, New, etc.)
- [ ] Status badges show colors
- [ ] Action buttons visible (admin only)

### 5. User Management (Admin Only)

**Navigate to Users tab:**
- [ ] Existing users display
- [ ] "Add User" button works
- [ ] Modal opens
- [ ] Can create new user
- [ ] User appears in list

**Test User Creation:**
```
Username: testuser
Password: Test123!@#
Role: Standard User
```

**Verify:**
- [ ] User created successfully
- [ ] Success notification appears
- [ ] User in list

### 6. Audit Logs

**Navigate to Audit Logs tab:**
- [ ] Logs table displays
- [ ] Shows login events
- [ ] Shows monitoring events
- [ ] Export button works

### 7. Alerts

**Navigate to Alerts tab:**
- [ ] Alerts display (if any)
- [ ] Color-coded by severity
- [ ] Timestamps visible
- [ ] "Mark All Read" button works

### 8. Real-Time Updates

**Test WebSocket:**
- [ ] Open browser console
- [ ] See "WebSocket connected" message
- [ ] Start a scan
- [ ] Progress updates in real-time
- [ ] Toast notifications appear

### 9. Google Drive (Optional)

**Setup:**
- [ ] credentials.json in backend folder
- [ ] Click "Authorize Google Drive"
- [ ] OAuth flow works
- [ ] Authorization succeeds
- [ ] Storage info displays

**Test Backup:**
- [ ] Select a file
- [ ] Click backup button
- [ ] File uploads successfully
- [ ] Success notification shows

## Database Verification

**Check Database File:**
```powershell
dir backend\file_monitor.db
```

**Verify:**
- [ ] Database file exists
- [ ] File size > 0
- [ ] No corruption errors

**Check Encryption Key:**
```powershell
dir backend\.encryption_key
```

**Verify:**
- [ ] Key file exists
- [ ] Auto-generated
- [ ] Not in git

## Security Verification

### Password Security
- [ ] Default password works
- [ ] Password hashing active
- [ ] Can change password
- [ ] Strong passwords enforced

### Session Management
- [ ] Login creates session
- [ ] Logout clears session
- [ ] Session persists on refresh
- [ ] Session expires after 24h

### Access Control
- [ ] Standard users can't access admin features
- [ ] Admin features hidden for standard users
- [ ] API endpoints check permissions
- [ ] Unauthorized access denied

### Data Protection
- [ ] Database encrypted
- [ ] Passwords hashed
- [ ] No plain text secrets
- [ ] Encryption key secure

## Performance Verification

### Scan Performance
**Test Directory:** C:\Windows\System32\drivers\etc (small)

**Measure:**
- [ ] Scan completes < 5 seconds
- [ ] Progress updates smoothly
- [ ] No freezing
- [ ] Memory stable

### UI Performance
- [ ] Page loads fast (< 2s)
- [ ] Animations smooth (60fps)
- [ ] No lag on interactions
- [ ] Responsive on mobile

### Resource Usage
**Check Task Manager:**
- [ ] Python process < 200MB RAM
- [ ] CPU usage reasonable
- [ ] No memory leaks
- [ ] Browser responsive

## Error Handling

### Test Error Cases

**Invalid Login:**
```
Username: wrong
Password: wrong
```
- [ ] Error message displayed
- [ ] No crash
- [ ] Can retry

**Invalid Directory:**
```
Directory: Z:\nonexistent\path
```
- [ ] Error message shown
- [ ] Monitoring doesn't start
- [ ] No crash

**Network Issues:**
```
Disconnect WiFi
Try scan
```
- [ ] Graceful error handling
- [ ] User informed
- [ ] Can recover

## Browser Compatibility

### Test Browsers

**Chrome/Edge:**
- [ ] Login works
- [ ] Dashboard loads
- [ ] All features work
- [ ] Animations smooth

**Firefox:**
- [ ] Login works
- [ ] Dashboard loads
- [ ] All features work
- [ ] Animations smooth

**Safari (if available):**
- [ ] Login works
- [ ] Dashboard loads
- [ ] All features work
- [ ] Animations smooth

## Responsive Design

### Test Screen Sizes

**Desktop (1920x1080):**
- [ ] Layout proper
- [ ] All elements visible
- [ ] No overflow

**Tablet (768x1024):**
- [ ] Responsive layout
- [ ] Navigation adapted
- [ ] Cards stack properly

**Mobile (375x667):**
- [ ] Single column
- [ ] Touch targets large
- [ ] Scrolling smooth

## Final Checks

### Documentation
- [ ] README.md complete
- [ ] QUICKSTART.md helpful
- [ ] PROJECT_SUMMARY.md informative
- [ ] UI_DESIGN_GUIDE.md detailed

### Code Quality
- [ ] No syntax errors
- [ ] Proper error handling
- [ ] Comments present
- [ ] Functions documented

### Security
- [ ] .gitignore configured
- [ ] Secrets not committed
- [ ] Credentials example provided
- [ ] Security warnings present

### User Experience
- [ ] Intuitive navigation
- [ ] Clear labels
- [ ] Helpful tooltips
- [ ] Error messages clear

## Post-Installation

### Required Actions
- [ ] Change default admin password
- [ ] Set up monitoring directory
- [ ] Configure scan interval
- [ ] Add ignore patterns
- [ ] Create standard user (optional)
- [ ] Set up Google Drive (optional)

### Recommended Actions
- [ ] Backup database
- [ ] Test restore process
- [ ] Review audit logs
- [ ] Configure alerts
- [ ] Document custom settings

## Troubleshooting

### Common Issues

**Port 5000 in use:**
```python
# Edit backend/app.py line ~450
socketio.run(app, port=5001)  # Use different port
```

**Module not found:**
```powershell
pip install -r requirements.txt --force-reinstall
```

**Database locked:**
```powershell
# Stop all instances, then:
del backend\file_monitor.db
# Restart server (creates new DB)
```

**Permission denied:**
```powershell
# Run PowerShell as Administrator
# Or change target directory
```

## Success Criteria

### ✅ Installation Successful When:

1. Server starts without errors
2. Web interface loads in browser
3. Login works with default credentials
4. Dashboard displays correctly
5. Can start monitoring a directory
6. Files are scanned successfully
7. Stats update in real-time
8. All tabs are accessible
9. No console errors
10. Performance is acceptable

### ✅ Fully Operational When:

1. Monitoring active on target directory
2. Baseline scan completed
3. Integrity scans running on schedule
4. Alerts generated for changes
5. Audit logs recording actions
6. Users can be managed
7. Google Drive authorized (optional)
8. Backups working (optional)
9. All features tested
10. Documentation reviewed

## Support

If any check fails:

1. Review error messages
2. Check console logs (F12)
3. Check terminal output
4. Review README.md troubleshooting
5. Verify all dependencies installed
6. Check Python version
7. Try different browser
8. Restart server

---

## Completion Statement

**When all checks pass:**

✅ **Installation Complete!**
✅ **System Operational!**
✅ **Ready for Production Use!**

**Default Access:**
- URL: http://localhost:5000
- User: admin
- Pass: admin123

⚠️ **CRITICAL:** Change default password NOW!

---

**System Status:** 🟢 READY

🛡️ **Your Files Are Now Protected** 🛡️
