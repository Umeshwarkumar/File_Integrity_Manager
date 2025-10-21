"""
Google Drive Manager
Handles backup and restore operations with OAuth2 authentication
"""

import os
import io
import json
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from googleapiclient.errors import HttpError


# Scopes required for Google Drive API
SCOPES = ['https://www.googleapis.com/auth/drive.file']


class GoogleDriveManager:
    """Manages Google Drive backup and restore operations"""
    
    def __init__(self, credentials_path='credentials.json', token_path='token.pickle'):
        """
        Initialize Google Drive Manager
        
        Args:
            credentials_path: Path to credentials.json from Google Cloud Console
            token_path: Path to store authentication token
        """
        # Use absolute paths relative to this file's directory
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.credentials_path = os.path.join(base_dir, credentials_path) if not os.path.isabs(credentials_path) else credentials_path
        self.token_path = os.path.join(base_dir, token_path) if not os.path.isabs(token_path) else token_path
        self.service = None
        self.backup_folder_id = None
        self.backup_folder_name = 'FileIntegrityMonitor_Backups'
        
        # Auto-initialize from existing token if available
        self._auto_initialize()
    
    def _auto_initialize(self):
        """Automatically initialize service from existing token"""
        try:
            if os.path.exists(self.token_path):
                with open(self.token_path, 'rb') as token:
                    creds = pickle.load(token)
                
                # Refresh token if expired
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                    with open(self.token_path, 'wb') as token:
                        pickle.dump(creds, token)
                
                if creds and creds.valid:
                    self.service = build('drive', 'v3', credentials=creds)
                    self.backup_folder_id = self._ensure_backup_folder()
                    print(f"✓ Google Drive auto-initialized successfully")
                else:
                    print("⚠ Token exists but invalid - please authorize")
            else:
                print("ℹ No token found - authorization required")
        except Exception as e:
            print(f"⚠ Failed to auto-initialize Google Drive: {e}")
    
    def authorize(self):
        """
        Authorize with Google Drive using OAuth2
        
        Returns:
            Boolean indicating success
        """
        creds = None
        
        # Load existing token if available
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, initiate OAuth flow
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Token refresh failed: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_path):
                    print(f"❌ credentials.json not found at: {self.credentials_path}")
                    print("📝 Please download OAuth 2.0 credentials from Google Cloud Console")
                    print("   https://console.cloud.google.com/apis/credentials")
                    return {
                        'success': False,
                        'error': 'credentials.json not found. Please download from Google Cloud Console and place in backend folder.'
                    }
                
                try:
                    print("🔐 Starting Google Drive authorization flow...")
                    print("📌 A browser window will open automatically")
                    print("📌 If the browser doesn't open, you'll see a URL to visit manually")
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, SCOPES)
                    # Run OAuth flow with browser auto-open
                    # Use port 0 for automatic port selection to avoid conflicts
                    creds = flow.run_local_server(
                        port=0,
                        open_browser=True,
                        authorization_prompt_message='Please visit this URL to authorize: {url}',
                        success_message='Authorization successful! You can close this window.',
                    )
                    print("✅ Google Drive authorization successful!")
                except Exception as e:
                    print(f"❌ OAuth flow error: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    return {
                        'success': False,
                        'error': f'OAuth flow failed: {str(e)}. Please ensure you have authorized the app and the browser window opened correctly.'
                    }
            
            # Save credentials for future use
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        try:
            self.service = build('drive', 'v3', credentials=creds)
            
            # Create or get backup folder
            self._ensure_backup_folder()
            
            return {
                'success': True,
                'message': 'Successfully authorized with Google Drive'
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to build Drive service: {str(e)}'
            }
    
    def _ensure_backup_folder(self):
        """Create or find the backup folder in Google Drive"""
        if not self.service:
            return None
        
        try:
            # Search for existing backup folder
            query = f"name='{self.backup_folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)'
            ).execute()
            
            folders = results.get('files', [])
            
            if folders:
                self.backup_folder_id = folders[0]['id']
            else:
                # Create new backup folder
                folder_metadata = {
                    'name': self.backup_folder_name,
                    'mimeType': 'application/vnd.google-apps.folder'
                }
                folder = self.service.files().create(
                    body=folder_metadata,
                    fields='id'
                ).execute()
                self.backup_folder_id = folder.get('id')
            
            return self.backup_folder_id
        
        except HttpError as e:
            print(f"Error ensuring backup folder: {e}")
            return None
    
    def backup_file(self, filepath, relative_path=None):
        """
        Backup a file to Google Drive
        
        Args:
            filepath: Absolute path to file
            relative_path: Relative path to preserve directory structure
        
        Returns:
            Result dictionary with file_id
        """
        if not self.service or not self.backup_folder_id:
            return {
                'success': False,
                'error': 'Not authorized. Please authorize first.'
            }
        
        try:
            # Use relative path if provided, otherwise use filename
            drive_filename = relative_path if relative_path else os.path.basename(filepath)
            
            # Create folder structure if needed
            parent_folder_id = self._create_folder_structure(
                os.path.dirname(relative_path) if relative_path else None
            )
            
            # Check if file already exists
            existing_file_id = self._find_file(drive_filename, parent_folder_id)
            
            file_metadata = {
                'name': os.path.basename(filepath),
                'parents': [parent_folder_id or self.backup_folder_id]
            }
            
            media = MediaFileUpload(
                filepath,
                resumable=True
            )
            
            if existing_file_id:
                # Update existing file
                file = self.service.files().update(
                    fileId=existing_file_id,
                    media_body=media,
                    fields='id, name, size, modifiedTime'
                ).execute()
            else:
                # Create new file
                file = self.service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id, name, size, modifiedTime'
                ).execute()
            
            return {
                'success': True,
                'file_id': file.get('id'),
                'name': file.get('name'),
                'size': file.get('size'),
                'modified': file.get('modifiedTime')
            }
        
        except HttpError as e:
            return {
                'success': False,
                'error': f'Backup failed: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }
    
    def restore_file(self, file_id, destination_path):
        """
        Restore a file from Google Drive
        
        Args:
            file_id: Google Drive file ID
            destination_path: Local path to restore file
        
        Returns:
            Result dictionary
        """
        if not self.service:
            return {
                'success': False,
                'error': 'Not authorized. Please authorize first.'
            }
        
        try:
            # Get file metadata
            file_metadata = self.service.files().get(fileId=file_id).execute()
            
            # Download file
            request = self.service.files().get_media(fileId=file_id)
            
            # Create destination directory if needed
            os.makedirs(os.path.dirname(destination_path), exist_ok=True)
            
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
            
            # Write to destination
            with open(destination_path, 'wb') as f:
                f.write(fh.getvalue())
            
            return {
                'success': True,
                'filepath': destination_path,
                'name': file_metadata.get('name'),
                'size': file_metadata.get('size')
            }
        
        except HttpError as e:
            return {
                'success': False,
                'error': f'Restore failed: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }
    
    def _create_folder_structure(self, folder_path):
        """
        Create folder structure in Google Drive
        
        Args:
            folder_path: Relative folder path (e.g., 'dir1/dir2')
        
        Returns:
            Folder ID of the deepest folder
        """
        if not folder_path:
            return self.backup_folder_id
        
        parts = folder_path.split(os.sep)
        parent_id = self.backup_folder_id
        
        for folder_name in parts:
            if not folder_name:
                continue
            
            # Check if folder exists
            folder_id = self._find_folder(folder_name, parent_id)
            
            if not folder_id:
                # Create folder
                folder_metadata = {
                    'name': folder_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [parent_id]
                }
                folder = self.service.files().create(
                    body=folder_metadata,
                    fields='id'
                ).execute()
                folder_id = folder.get('id')
            
            parent_id = folder_id
        
        return parent_id
    
    def _find_folder(self, folder_name, parent_id):
        """Find folder by name and parent"""
        try:
            query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and '{parent_id}' in parents and trashed=false"
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id)'
            ).execute()
            
            folders = results.get('files', [])
            return folders[0]['id'] if folders else None
        
        except Exception:
            return None
    
    def _find_file(self, filename, parent_id):
        """Find file by name and parent"""
        try:
            query = f"name='{filename}' and '{parent_id}' in parents and trashed=false"
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id)'
            ).execute()
            
            files = results.get('files', [])
            return files[0]['id'] if files else None
        
        except Exception:
            return None
    
    def list_backups(self):
        """
        List all backed up files
        
        Returns:
            List of file information
        """
        if not self.service or not self.backup_folder_id:
            return {
                'success': False,
                'error': 'Not authorized'
            }
        
        try:
            results = self.service.files().list(
                q=f"'{self.backup_folder_id}' in parents and trashed=false",
                spaces='drive',
                fields='files(id, name, size, modifiedTime, mimeType)',
                pageSize=1000
            ).execute()
            
            files = results.get('files', [])
            
            return {
                'success': True,
                'files': files,
                'count': len(files)
            }
        
        except HttpError as e:
            return {
                'success': False,
                'error': f'Failed to list backups: {str(e)}'
            }
    
    def delete_file(self, file_id):
        """
        Delete a file from Google Drive (alias for delete_backup)
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            Result dictionary
        """
        return self.delete_backup(file_id)
    
    def delete_backup(self, file_id):
        """
        Delete a backup from Google Drive
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            Result dictionary
        """
        if not self.service:
            return {
                'success': False,
                'error': 'Not authorized'
            }
        
        try:
            self.service.files().delete(fileId=file_id).execute()
            return {
                'success': True,
                'message': 'Backup deleted successfully'
            }
        
        except HttpError as e:
            return {
                'success': False,
                'error': f'Delete failed: {str(e)}'
            }
    
    def is_authorized(self):
        """Check if currently authorized"""
        return self.service is not None
    
    def reset_authorization(self):
        """
        Reset authorization by deleting token file
        Forces re-authorization on next attempt
        
        Returns:
            Result dictionary
        """
        try:
            if os.path.exists(self.token_path):
                os.remove(self.token_path)
                print(f"✓ Deleted token file: {self.token_path}")
            
            self.service = None
            self.backup_folder_id = None
            
            return {
                'success': True,
                'message': 'Authorization reset successfully. Please authorize again.'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to reset authorization: {str(e)}'
            }
    
    def get_storage_info(self):
        """Get Google Drive storage information"""
        if not self.service:
            return None
        
        try:
            about = self.service.about().get(fields='storageQuota, user').execute()
            
            quota = about.get('storageQuota', {})
            user = about.get('user', {})
            
            return {
                'user_email': user.get('emailAddress'),
                'total_space': int(quota.get('limit', 0)),
                'used_space': int(quota.get('usage', 0)),
                'free_space': int(quota.get('limit', 0)) - int(quota.get('usage', 0))
            }
        
        except Exception as e:
            print(f"Error getting storage info: {e}")
            return None
