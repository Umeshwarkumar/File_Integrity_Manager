# 🌐 Complete API Documentation

## Base URL
```
http://localhost:5000/api
```

## Authentication
All API endpoints (except `/auth/login` and `/auth/status`) require authentication via session cookies.

---

## 🔐 Authentication Endpoints

### 1. Login
**POST** `/api/auth/login`

**Description:** Authenticate user and create session

**Request Body:**
```json
{
  "username": "admin",
  "password": "admin123"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin",
    "email": "admin@filemonitor.local"
  }
}
```

**Response (401 Unauthorized):**
```json
{
  "success": false,
  "error": "Invalid username or password"
}
```

---

### 2. Logout
**POST** `/api/auth/logout`

**Description:** Clear user session

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

---

### 3. Check Auth Status
**GET** `/api/auth/status`

**Description:** Check if user is authenticated

**Response (Authenticated):**
```json
{
  "authenticated": true,
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin",
    "email": "admin@filemonitor.local"
  }
}
```

**Response (Not Authenticated):**
```json
{
  "authenticated": false
}
```

---

## 👥 User Management Endpoints (Admin Only)

### 1. List Users
**GET** `/api/users`

**Description:** Get all users

**Response (200 OK):**
```json
{
  "success": true,
  "users": [
    {
      "id": 1,
      "username": "admin",
      "role": "admin",
      "email": "admin@filemonitor.local",
      "created_at": "2025-10-21 10:00:00",
      "last_login": "2025-10-21 10:30:00",
      "is_active": 1
    },
    {
      "id": 2,
      "username": "john_doe",
      "role": "standard",
      "email": "john@example.com",
      "created_at": "2025-10-21 11:00:00",
      "last_login": null,
      "is_active": 1
    }
  ]
}
```

---

### 2. Create User
**POST** `/api/users`

**Description:** Create a new user

**Request Body:**
```json
{
  "username": "new_user",
  "password": "SecurePass123!",
  "email": "user@example.com",
  "role": "standard"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "User created successfully",
  "user_id": 3
}
```

**Response (400 Bad Request):**
```json
{
  "success": false,
  "error": "Username already exists"
}
```

---

### 3. Delete User
**DELETE** `/api/users/{user_id}`

**Description:** Delete a user (cannot delete last admin)

**Response (200 OK):**
```json
{
  "success": true,
  "message": "User deleted successfully"
}
```

**Response (400 Bad Request):**
```json
{
  "success": false,
  "message": "Cannot delete the last admin user"
}
```

---

## 🔍 File Monitoring Endpoints

### 1. Start Monitoring
**POST** `/api/monitor/start`

**Description:** Start file monitoring with baseline scan

**Request Body:**
```json
{
  "directory": "C:\\Users\\Documents",
  "interval": 300,
  "ignore_patterns": [
    "*.tmp",
    "*.log",
    ".git/*"
  ]
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Monitoring started",
  "scan_result": {
    "success": true,
    "scan_id": 1,
    "total_files": 1234,
    "directory": "C:\\Users\\Documents",
    "summary": {
      "total_files": 1234,
      "total_size_bytes": 52428800,
      "total_size_mb": 50.0,
      "total_size_gb": 0.05,
      "timestamp": "2025-10-21T10:30:00"
    }
  }
}
```

---

### 2. Stop Monitoring
**POST** `/api/monitor/stop`

**Description:** Stop file monitoring

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Monitoring stopped"
}
```

---

### 3. Get Monitor Status
**GET** `/api/monitor/status`

**Description:** Get current monitoring status and file statistics

**Response (200 OK):**
```json
{
  "success": true,
  "status": {
    "is_monitoring": true,
    "target_directory": "C:\\Users\\Documents",
    "last_scan": "2025-10-21T10:30:00",
    "statistics": {
      "total_files": 1234,
      "file_status": {
        "unchanged": 1180,
        "modified": 45,
        "new": 12,
        "deleted": 3
      },
      "unread_alerts": 5,
      "scans_today": 8,
      "backed_up_files": 100
    },
    "modified_files": [...],
    "new_files": [...],
    "deleted_files": [...],
    "unread_alerts": [...]
  },
  "integrity_score": {
    "score": 85,
    "grade": "B",
    "message": "Good integrity",
    "details": {
      "total_files": 1234,
      "unchanged": 1180,
      "modified": 45,
      "deleted": 3,
      "new": 12
    }
  },
  "scan_progress": {
    "current": 0,
    "total": 0,
    "percentage": 0
  }
}
```

---

### 4. Perform Manual Scan
**POST** `/api/monitor/scan`

**Description:** Manually trigger an integrity scan

**Response (200 OK):**
```json
{
  "success": true,
  "scan_id": 2,
  "comparison": {
    "new": [...],
    "modified": [...],
    "deleted": [...],
    "unchanged": [...]
  },
  "summary": {
    "total_files": 1234,
    "new_files": 12,
    "modified_files": 45,
    "deleted_files": 3,
    "unchanged_files": 1174
  }
}
```

---

## 📊 Statistics & Data Endpoints

### 1. Get Statistics
**GET** `/api/stats`

**Description:** Get dashboard statistics

**Response (200 OK):**
```json
{
  "success": true,
  "statistics": {
    "total_files": 1234,
    "file_status": {
      "unchanged": 1180,
      "modified": 45,
      "new": 12,
      "deleted": 3
    },
    "unread_alerts": 5,
    "scans_today": 8,
    "backed_up_files": 100
  },
  "integrity_score": {
    "score": 85,
    "grade": "B",
    "message": "Good integrity",
    "details": {...}
  },
  "scan_history": [...]
}
```

---

### 2. Get Files
**GET** `/api/files?status={status}`

**Description:** Get monitored files (optionally filtered by status)

**Query Parameters:**
- `status` (optional): `modified`, `new`, `deleted`, `unchanged`

**Response (200 OK):**
```json
{
  "success": true,
  "files": [
    {
      "id": 1,
      "filepath": "C:\\Users\\Documents\\file.pdf",
      "baseline_hash": "abc123...",
      "current_hash": "def456...",
      "file_size": 2048000,
      "status": "modified",
      "last_scanned": "2025-10-21T10:30:00",
      "is_backed_up": 1,
      "gdrive_file_id": "1abc..."
    }
  ]
}
```

---

### 3. Verify File
**POST** `/api/files/verify`

**Description:** Verify a single file against baseline

**Request Body:**
```json
{
  "filepath": "C:\\Users\\Documents\\file.pdf"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "result": {
    "status": "unchanged",
    "message": "File integrity verified",
    "hash": "abc123..."
  }
}
```

---

## 🔔 Alerts Endpoints

### 1. Get Alerts
**GET** `/api/alerts?unread={true|false}`

**Description:** Get security alerts

**Query Parameters:**
- `unread` (optional): `true` to get only unread alerts

**Response (200 OK):**
```json
{
  "success": true,
  "alerts": [
    {
      "id": 1,
      "timestamp": "2025-10-21T10:30:00",
      "alert_type": "FILE_MODIFIED",
      "severity": "high",
      "message": "File modified: C:\\Users\\Documents\\file.pdf",
      "filepath": "C:\\Users\\Documents\\file.pdf",
      "is_read": 0,
      "user_id": null
    }
  ]
}
```

---

### 2. Mark Alert as Read
**POST** `/api/alerts/{alert_id}/read`

**Description:** Mark a specific alert as read

**Response (200 OK):**
```json
{
  "success": true
}
```

---

## 📋 Audit Logs Endpoints (Admin Only)

### 1. Get Audit Logs
**GET** `/api/logs?limit={limit}`

**Description:** Get audit logs

**Query Parameters:**
- `limit` (optional): Number of logs to return (default: 100)

**Response (200 OK):**
```json
{
  "success": true,
  "logs": [
    {
      "id": 1,
      "timestamp": "2025-10-21T10:30:00",
      "user_id": 1,
      "username": "admin",
      "action": "LOGIN",
      "details": "User logged in successfully",
      "ip_address": "127.0.0.1",
      "severity": "info"
    }
  ]
}
```

---

### 2. Export Audit Logs
**GET** `/api/logs/export`

**Description:** Export audit logs as CSV

**Response (200 OK):**
Returns CSV file with headers: `timestamp`, `username`, `action`, `details`, `severity`

---

## ☁️ Google Drive Endpoints (Admin Only)

### 1. Authorize Google Drive
**POST** `/api/gdrive/authorize`

**Description:** Initiate Google Drive OAuth flow

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Successfully authorized with Google Drive"
}
```

**Response (Error):**
```json
{
  "success": false,
  "error": "credentials.json not found. Please download from Google Cloud Console."
}
```

---

### 2. Check Google Drive Status
**GET** `/api/gdrive/status`

**Description:** Check authorization status and storage info

**Response (200 OK):**
```json
{
  "success": true,
  "authorized": true,
  "storage_info": {
    "user_email": "user@gmail.com",
    "total_space": 16106127360,
    "used_space": 2684354560,
    "free_space": 13421772800
  }
}
```

---

### 3. Backup File
**POST** `/api/gdrive/backup`

**Description:** Backup a file to Google Drive

**Request Body:**
```json
{
  "filepath": "C:\\Users\\Documents\\important.pdf"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "file_id": "1abc123...",
  "name": "important.pdf",
  "size": "2048000",
  "modified": "2025-10-21T10:30:00"
}
```

---

### 4. Restore File
**POST** `/api/gdrive/restore`

**Description:** Restore a file from Google Drive

**Request Body:**
```json
{
  "file_id": "1abc123...",
  "filepath": "C:\\Users\\Documents\\important.pdf"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "filepath": "C:\\Users\\Documents\\important.pdf",
  "name": "important.pdf",
  "size": "2048000"
}
```

---

## 🔌 WebSocket Events

### Connection
```javascript
const socket = io('http://localhost:5000');

socket.on('connect', () => {
  console.log('Connected to server');
});
```

---

### Scan Progress Event
**Event:** `scan_progress`

**Data:**
```json
{
  "current": 500,
  "total": 1234,
  "percentage": 40.52
}
```

**Example:**
```javascript
socket.on('scan_progress', (data) => {
  console.log(`Progress: ${data.percentage}%`);
  updateProgressBar(data.percentage);
});
```

---

### Status Update Event
**Event:** `status_update`

**Data:**
```json
{
  "message": "Running scheduled scan...",
  "status": "active"
}
```

**Example:**
```javascript
socket.on('status_update', (data) => {
  showNotification(data.message);
});
```

---

### Scan Complete Event
**Event:** `scan_complete`

**Data:**
```json
{
  "total_files": 1234,
  "new_files": 12,
  "modified_files": 45,
  "deleted_files": 3,
  "unchanged_files": 1174
}
```

**Example:**
```javascript
socket.on('scan_complete', (summary) => {
  console.log('Scan complete!');
  refreshDashboard();
});
```

---

### Backup Complete Event
**Event:** `backup_complete`

**Data:**
```json
{
  "filepath": "C:\\Users\\Documents\\file.pdf",
  "file_id": "1abc123..."
}
```

---

### Restore Complete Event
**Event:** `restore_complete`

**Data:**
```json
{
  "filepath": "C:\\Users\\Documents\\file.pdf"
}
```

---

## ⚠️ Error Responses

### Standard Error Format
```json
{
  "success": false,
  "error": "Error message description"
}
```

### Common HTTP Status Codes

- **200 OK**: Request successful
- **400 Bad Request**: Invalid request data
- **401 Unauthorized**: Authentication required
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server error

---

## 🔧 Usage Examples

### JavaScript (Fetch API)

```javascript
// Login
async function login(username, password) {
  const response = await fetch('http://localhost:5000/api/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ username, password })
  });
  
  const data = await response.json();
  return data;
}

// Get files
async function getFiles(status = null) {
  const url = status 
    ? `http://localhost:5000/api/files?status=${status}`
    : 'http://localhost:5000/api/files';
    
  const response = await fetch(url, {
    credentials: 'include'
  });
  
  const data = await response.json();
  return data.files;
}

// Start monitoring
async function startMonitoring(directory, interval) {
  const response = await fetch('http://localhost:5000/api/monitor/start', {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      directory,
      interval,
      ignore_patterns: ['*.tmp', '*.log']
    })
  });
  
  const data = await response.json();
  return data;
}
```

---

### Python (Requests)

```python
import requests

# Base URL
BASE_URL = 'http://localhost:5000/api'

# Create session for cookies
session = requests.Session()

# Login
def login(username, password):
    response = session.post(f'{BASE_URL}/auth/login', json={
        'username': username,
        'password': password
    })
    return response.json()

# Get files
def get_files(status=None):
    params = {'status': status} if status else {}
    response = session.get(f'{BASE_URL}/files', params=params)
    return response.json()['files']

# Start monitoring
def start_monitoring(directory, interval=300):
    response = session.post(f'{BASE_URL}/monitor/start', json={
        'directory': directory,
        'interval': interval,
        'ignore_patterns': ['*.tmp', '*.log']
    })
    return response.json()
```

---

### cURL

```bash
# Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  -c cookies.txt

# Get files (using saved cookies)
curl -X GET http://localhost:5000/api/files \
  -b cookies.txt

# Start monitoring
curl -X POST http://localhost:5000/api/monitor/start \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{
    "directory": "C:\\Users\\Documents",
    "interval": 300,
    "ignore_patterns": ["*.tmp", "*.log"]
  }'
```

---

## 📝 Notes

1. **Authentication**: All endpoints (except login and status) require authentication
2. **Sessions**: Sessions expire after 24 hours of inactivity
3. **CORS**: Enabled for development (localhost)
4. **WebSocket**: Uses Socket.IO protocol
5. **Rate Limiting**: Not implemented (recommended for production)
6. **HTTPS**: Not configured (recommended for production)

---

## 🔒 Security Recommendations

1. ✅ Use HTTPS in production
2. ✅ Implement rate limiting
3. ✅ Use strong session secrets
4. ✅ Enable CSRF protection
5. ✅ Validate all inputs
6. ✅ Sanitize file paths
7. ✅ Use prepared SQL statements
8. ✅ Keep dependencies updated

---

**API Documentation Version:** 1.0.0  
**Last Updated:** October 21, 2025

🌐 **Complete REST API for File Integrity Monitoring** 🌐
