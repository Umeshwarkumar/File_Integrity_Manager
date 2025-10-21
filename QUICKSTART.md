# 🚀 Quick Start Guide

## Installation (2 minutes)

### Step 1: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 2: Start Server
```powershell
cd backend
python app.py
```

### Step 3: Open Browser
```
http://localhost:5000
```

### Step 4: Login
```
Username: admin
Password: admin123
```

## First Time Setup

### 1. Change Default Password (IMPORTANT!)
1. Click **Settings** tab
2. Go to **Users** section
3. Delete or update admin user

### 2. Start Monitoring
1. Go to **Settings** tab
2. Enter directory path: `C:\path\to\monitor`
3. Set scan interval: `300` (5 minutes)
4. Add ignore patterns (optional):
   ```
   *.tmp
   *.log
   .git/*
   ```
5. Click **Start Monitoring**

### 3. Wait for Baseline Scan
- Progress bar will show
- First scan creates baseline
- Subsequent scans detect changes

## Google Drive Setup (Optional)

### Prerequisites
1. Create Google Cloud Project
2. Enable Google Drive API
3. Create OAuth credentials
4. Download `credentials.json`
5. Place in `backend/` folder

### Authorize
1. Go to **Settings** → **Google Drive Backup**
2. Click **Authorize Google Drive**
3. Sign in with Google
4. Grant permissions
5. Done! ✅

## Common Tasks

### Backup a File
1. Go to **Files** tab
2. Find file to backup
3. Click cloud upload icon
4. Wait for confirmation

### Restore a File
1. Go to **Files** tab
2. Find backed up file
3. Click restore icon
4. Confirm restoration

### Add a User
1. Go to **Users** tab
2. Click **Add User**
3. Fill in details
4. Select role
5. Click **Create User**

### View Alerts
1. Go to **Alerts** tab
2. Review security alerts
3. Take action if needed

### Check Audit Logs
1. Go to **Audit Logs** tab
2. Review user activities
3. Export to CSV if needed

## Troubleshooting

### Server won't start?
```powershell
pip install -r requirements.txt --force-reinstall
```

### Can't access web interface?
- Check if port 5000 is free
- Try: http://127.0.0.1:5000
- Disable firewall temporarily

### Scan is slow?
- Add more ignore patterns
- Increase thread count in `scanner.py`
- Use SSD storage

### Permission errors?
- Run PowerShell as Administrator
- Check folder permissions
- Add folder to ignore patterns

## Tips

✅ Use strong passwords  
✅ Monitor critical folders only  
✅ Review alerts daily  
✅ Backup database weekly  
✅ Export audit logs monthly  

## Need Help?

1. Read full `README.md`
2. Check code comments
3. Review audit logs
4. Check browser console (F12)

---

**Happy Monitoring! 🛡️**
