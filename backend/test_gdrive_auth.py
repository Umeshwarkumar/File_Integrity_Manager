"""
Quick Test Script for Google Drive Authorization
Run this directly to test OAuth flow without the web server
"""

import os
import sys

# Check if credentials.json exists
if not os.path.exists('credentials.json'):
    print("=" * 60)
    print("❌ ERROR: credentials.json not found!")
    print("=" * 60)
    print("\nYou need to download OAuth 2.0 credentials from Google Cloud Console:")
    print("\n📋 Step-by-step:")
    print("1. Go to: https://console.cloud.google.com/")
    print("2. Select your project (or create one)")
    print("3. Go to: APIs & Services → Credentials")
    print("4. Click: + CREATE CREDENTIALS → OAuth client ID")
    print("5. Application type: Desktop app")
    print("6. Click: DOWNLOAD JSON")
    print("7. Rename to: credentials.json")
    print("8. Move to: C:\\21-10-2025\\backend\\credentials.json")
    print("\n" + "=" * 60)
    sys.exit(1)

print("=" * 60)
print("✅ Found credentials.json")
print("=" * 60)

# Now try to authorize
print("\n🔄 Starting Google Drive authorization...")
print("📌 A browser window should open automatically")
print("📌 Please sign in and grant permissions")
print("\n")

try:
    from gdrive_manager import GoogleDriveManager
    
    gdrive = GoogleDriveManager()
    result = gdrive.authorize()
    
    print("\n" + "=" * 60)
    if result['success']:
        print("✅ SUCCESS! Google Drive authorized!")
        print("=" * 60)
        print("\n📂 Testing connection...")
        
        # Test by listing backup folder
        if gdrive.backup_folder_id:
            print(f"✅ Backup folder ID: {gdrive.backup_folder_id}")
            print(f"✅ Folder name: {gdrive.backup_folder_name}")
        
        print("\n🎉 All set! You can now use Google Drive backup in the app.")
        
        # Show storage info if available
        storage = gdrive.get_storage_info()
        if storage:
            print(f"\n💾 Storage used: {storage['used_space']:,} bytes")
            print(f"💾 Total space: {storage['total_space']:,} bytes")
            percentage = (storage['used_space'] / storage['total_space']) * 100
            print(f"💾 Usage: {percentage:.1f}%")
    else:
        print("❌ FAILED: Google Drive authorization failed")
        print("=" * 60)
        print(f"\nError: {result.get('error', 'Unknown error')}")
        
        if 'credentials.json' in result.get('error', ''):
            print("\n💡 TIP: Make sure credentials.json is in the backend folder")
        elif 'OAuth flow failed' in result.get('error', ''):
            print("\n💡 TIPS:")
            print("   - Make sure OAuth client type is 'Desktop app' (not Web app)")
            print("   - Try disabling browser extensions temporarily")
            print("   - Check if firewall is blocking localhost connections")

except Exception as e:
    print("\n" + "=" * 60)
    print("❌ ERROR: Unexpected error occurred")
    print("=" * 60)
    print(f"\n{type(e).__name__}: {str(e)}")
    print("\n💡 TIP: Make sure you have the required packages:")
    print("   pip install google-api-python-client google-auth-oauthlib")

print("\n" + "=" * 60)
input("\nPress Enter to exit...")
