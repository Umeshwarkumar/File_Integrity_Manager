# Google Drive Integration Setup Guide

Follow these steps to enable Google Drive backup/restore functionality:

## Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Name it something like "File Integrity Monitor"

## Step 2: Enable Google Drive API

1. In your Google Cloud project, go to **APIs & Services** > **Library**
2. Search for "Google Drive API"
3. Click on it and press **Enable**

## Step 3: Create OAuth 2.0 Credentials

1. Go to **APIs & Services** > **Credentials**
2. Click **+ CREATE CREDENTIALS** > **OAuth client ID**
3. If prompted, configure the OAuth consent screen:
   - Choose **External** user type
   - Fill in app name: "File Integrity Monitor"
   - Add your email as developer contact
   - Save and continue through the steps
4. Back in Credentials, create OAuth client ID:
   - Application type: **Desktop app**
   - Name: "File Monitor Desktop Client"
   - Click **Create**

## Step 4: Download Credentials

1. After creating the OAuth client, a dialog appears with your credentials
2. Click **DOWNLOAD JSON**
3. Rename the downloaded file to **`credentials.json`**
4. Move it to your project's **`backend`** folder:
   ```
   C:\21-10-2025\backend\credentials.json
   ```

## Step 5: Authorize in the Application

1. Start your application: `python app.py` (from backend folder)
2. Login as Admin (username: `admin`, password: `admin123`)
3. Go to the **Settings** tab
4. Click **"Authorize Google Drive"**
5. A browser window will open automatically
6. Sign in with your Google account
7. Grant the requested permissions
8. You should see "Authorization successful" message

## Step 6: Test the Integration

1. Go to the **Files** tab
2. Select any file
3. Click the **cloud upload icon** to backup
4. Check your Google Drive - you should see a folder named "FileIntegrityMonitor_Backups"

## Troubleshooting

### "credentials.json not found"
- Make sure the file is in the `backend` folder
- Check the filename is exactly `credentials.json` (not `credentials.json.txt`)

### "OAuth flow failed"
- Ensure Google Drive API is enabled in your Cloud project
- Check that you created a Desktop app (not Web app) OAuth client
- Verify the credentials.json file is not corrupted

### "Access denied" during authorization
- Make sure you're using the correct Google account
- Check that the OAuth consent screen is properly configured
- Try using a different browser or incognito mode

### Browser doesn't open automatically
- Check if Python has permission to open URLs
- Manually copy the authorization URL from the console and paste in browser
- Make sure no firewall is blocking localhost connections

## Security Notes

- **Never commit `credentials.json` to version control** (it's in .gitignore)
- The `token.pickle` file stores your authorized session - keep it secure
- Only admin users can access Google Drive features
- All backup/restore actions are logged in the audit trail

## Storage Limits

- Free Google accounts: 15 GB
- The application shows your storage usage in the Settings tab
- Consider upgrading to Google One if you need more space

---

**Need Help?** Check the main [README.md](README.md) or [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for more information.
