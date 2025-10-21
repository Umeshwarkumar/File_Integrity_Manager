# Troubleshooting Guide

## Common Issues and Solutions

### 🔐 Session/Authentication Issues

#### Problem: "Session expired" message keeps appearing
**Cause:** Session timeout or browser cookie issues

**Solutions:**
1. **Clear browser cookies:**
   - Press `Ctrl+Shift+Delete`
   - Clear cookies for `localhost`
   - Refresh the page
   
2. **Check browser settings:**
   - Ensure cookies are enabled
   - Disable "block third-party cookies" for localhost
   
3. **Restart the server:**
   ```powershell
   # Stop the server (Ctrl+C)
   python app.py  # Start again
   ```

#### Problem: Keep getting logged out while using the app
**Cause:** Session not being refreshed properly

**Solution:**
- The application now auto-refreshes sessions every 5 minutes
- If issue persists, check browser console for errors (F12)
- Make sure you're not blocking JavaScript

---

### 🔄 Monitoring Issues

#### Problem: "No Files Being Monitored" message in Files tab
**Cause:** Baseline scan not configured yet

**Solution:**
1. Go to **Settings** tab
2. Fill in the monitoring form:
   - **Target Directory:** Full path (e.g., `C:\MyDocuments`)
   - **Scan Interval:** How often to check (300 = 5 minutes)
   - **Ignore Patterns:** Optional patterns to skip (one per line)
     ```
     *.tmp
     *.log
     node_modules
     __pycache__
     ```
3. Click **"Start Monitoring"**
4. Wait for initial baseline scan to complete
5. Check **Dashboard** for progress

#### Problem: Monitoring won't start
**Cause:** Invalid directory path or permissions

**Solutions:**
1. **Check directory path:**
   - Use full absolute path (e.g., `C:\Users\YourName\Documents`)
   - Avoid spaces or special characters if possible
   - Use forward slashes `/` or double backslashes `\\`

2. **Verify permissions:**
   - Ensure Python has read access to the directory
   - Right-click folder → Properties → Security
   - Add Python.exe if needed

3. **Check disk space:**
   - Database needs space to store file hashes
   - Ensure at least 1 GB free space

#### Problem: Scan is very slow
**Cause:** Large number of files or slow disk

**Solutions:**
1. **Add ignore patterns** to skip unnecessary files:
   ```
   *.tmp
   *.cache
   *.log
   node_modules
   .git
   ```

2. **Monitor smaller directories** initially

3. **Increase scan interval** (e.g., 600 seconds = 10 minutes)

4. **Check system resources:**
   - Open Task Manager
   - Look for high CPU/disk usage
   - Close unnecessary applications

---

### ☁️ Google Drive Issues

#### Problem: "credentials.json not found"
**Cause:** Google Cloud credentials not set up

**Solution:**
1. See **[GOOGLE_DRIVE_SETUP.md](GOOGLE_DRIVE_SETUP.md)** for complete guide
2. Download `credentials.json` from [Google Cloud Console](https://console.cloud.google.com/)
3. Place in `C:\21-10-2025\backend\` folder
4. Restart application

#### Problem: "OAuth flow failed" during authorization
**Cause:** Browser/firewall blocking OAuth callback

**Solutions:**
1. **Check browser:**
   - Try a different browser (Chrome recommended)
   - Disable browser extensions temporarily
   - Try incognito/private mode

2. **Check firewall:**
   - Allow Python through Windows Firewall
   - Temporarily disable antivirus
   - Ensure port 0 (random) can be used for OAuth callback

3. **Verify credentials:**
   - Make sure OAuth client type is **Desktop app** (not Web app)
   - Re-download credentials.json if unsure
   - Delete `token.pickle` and try again

#### Problem: Authorization button clicked but nothing happens
**Cause:** Background OAuth process not starting

**Solutions:**
1. **Check console for errors:**
   - Look at terminal where `python app.py` is running
   - Check browser console (F12 → Console tab)

2. **Manual authorization:**
   - If URL appears in console, copy and paste in browser
   - Complete authorization manually

3. **Verify file permissions:**
   - Python needs to create `token.pickle` file
   - Check backend folder write permissions

#### Problem: "Token refresh failed"
**Cause:** Expired or revoked OAuth token

**Solution:**
1. Delete `backend\token.pickle`
2. Click "Authorize Google Drive" again
3. Complete OAuth flow fresh

---

### 📁 File Operations Issues

#### Problem: Can't backup files to Google Drive
**Cause:** Not authorized or permissions issue

**Solutions:**
1. **Check authorization:**
   - Settings tab → Check "Status: Authorized ✓"
   - If not, click "Authorize Google Drive"

2. **Verify file exists:**
   - Make sure file still exists at original path
   - Check file isn't locked by another program

3. **Check storage space:**
   - Settings tab shows Google Drive storage
   - Free up space if needed

#### Problem: File restore fails
**Cause:** File backup was deleted or corrupted

**Solutions:**
1. **Check Google Drive:**
   - Open your Google Drive
   - Look for "FileIntegrityMonitor_Backups" folder
   - Verify file exists there

2. **Check file ID:**
   - Audit logs show backup file IDs
   - Compare with Google Drive file properties

3. **Try manual restore:**
   - Download from Google Drive directly
   - Place in original location

---

### 🎨 UI/Display Issues

#### Problem: UI looks broken or styles not loading
**Cause:** CSS/JS files not loading properly

**Solutions:**
1. **Hard refresh:**
   - Press `Ctrl+Shift+R` (Windows)
   - Or `Ctrl+F5`

2. **Clear browser cache:**
   - `Ctrl+Shift+Delete`
   - Clear cached images and files
   - Restart browser

3. **Check file paths:**
   ```powershell
   # Verify frontend files exist
   dir C:\21-10-2025\frontend\
   # Should show: index.html, styles.css, app.js
   ```

#### Problem: Real-time updates not working
**Cause:** WebSocket connection failed

**Solutions:**
1. **Check browser console (F12):**
   - Look for WebSocket errors
   - Connection should show "connected"

2. **Firewall/antivirus:**
   - Allow WebSocket connections
   - Port 5000 must be accessible

3. **Restart server:**
   ```powershell
   # Stop with Ctrl+C
   python app.py
   ```

---

### 🗄️ Database Issues

#### Problem: "Database locked" error
**Cause:** Multiple processes accessing database

**Solutions:**
1. **Close other Python instances:**
   - Check Task Manager for multiple python.exe
   - Kill duplicates

2. **Restart application:**
   ```powershell
   # Stop server
   cd C:\21-10-2025\backend
   python app.py
   ```

3. **If persistent:**
   ```powershell
   # Backup database first!
   copy file_monitor.db file_monitor.db.backup
   
   # Delete and recreate (WARNING: loses data)
   del file_monitor.db
   python app.py  # Will recreate fresh
   ```

#### Problem: Wrong password but sure it's correct
**Cause:** Password changed or database issue

**Solution:**
1. **Reset admin password manually:**
   ```python
   # In backend folder
   python
   >>> from database import Database
   >>> db = Database()
   >>> db.create_user('admin', 'newpassword', 'admin@example.com', 'admin')
   >>> exit()
   ```

2. **Or recreate database:**
   ```powershell
   del file_monitor.db
   python app.py  # Creates fresh with admin/admin123
   ```

---

### 🚀 Performance Issues

#### Problem: Application very slow
**Cause:** Large database or many files

**Solutions:**
1. **Check database size:**
   ```powershell
   dir backend\file_monitor.db
   # If > 1 GB, consider cleanup
   ```

2. **Clean old data:**
   - Go to Audit Logs → Export (save if needed)
   - In Python console:
     ```python
     from database import Database
     db = Database()
     # Delete logs older than 30 days
     db.conn.execute("DELETE FROM audit_logs WHERE timestamp < datetime('now', '-30 days')")
     db.conn.commit()
     ```

3. **Reduce scan frequency:**
   - Settings → Increase Scan Interval
   - Add more ignore patterns

4. **Monitor smaller directories:**
   - Split large directories into smaller ones
   - Monitor only critical folders

---

### 🔧 Installation/Startup Issues

#### Problem: `ModuleNotFoundError` when starting
**Cause:** Missing Python packages

**Solution:**
```powershell
cd C:\21-10-2025
pip install -r requirements.txt
```

#### Problem: Port 5000 already in use
**Cause:** Another application using port 5000

**Solutions:**
1. **Find process:**
   ```powershell
   netstat -ano | findstr :5000
   # Note the PID at the end
   taskkill /PID <PID> /F
   ```

2. **Or change port:**
   - Edit `backend\app.py`
   - Change last line from `port=5000` to `port=8000`
   - Access at `http://localhost:8000`

---

### 📞 Getting Help

If you're still having issues:

1. **Check logs:**
   - Terminal output where `python app.py` is running
   - Browser console (F12 → Console tab)

2. **Collect error information:**
   - Full error message
   - Steps to reproduce
   - Python version (`python --version`)
   - OS version

3. **Try minimal test:**
   ```python
   # Test basic functionality
   from database import Database
   db = Database()
   print("Database OK")
   
   from encryption import EncryptionManager
   em = EncryptionManager()
   print("Encryption OK")
   
   from monitor import FileIntegrityMonitor
   m = FileIntegrityMonitor(db)
   print("Monitor OK")
   ```

4. **Useful commands:**
   ```powershell
   # Python info
   python --version
   pip list
   
   # Check files
   dir C:\21-10-2025\backend
   
   # Test web server
   curl http://localhost:5000
   ```

---

## Quick Fixes Checklist

- [ ] Restarted the server
- [ ] Cleared browser cache and cookies
- [ ] Checked credentials.json is in backend folder
- [ ] Verified directory path is correct
- [ ] Installed all requirements (`pip install -r requirements.txt`)
- [ ] Checked Windows Firewall allows Python
- [ ] Read Google Drive setup guide if using cloud features
- [ ] Tried a different browser
- [ ] Checked disk space and permissions
- [ ] Reviewed terminal/console error messages

---

**Still stuck?** Review the [README.md](README.md), [QUICKSTART.md](QUICKSTART.md), or [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for more information.
