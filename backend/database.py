"""
Database Module with Encryption Support
Manages users, file baselines, audit logs, and scan history
"""

import sqlite3
import json
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from encryption import get_encryption_manager
import threading


class Database:
    """Thread-safe database manager with encryption support"""
    
    def __init__(self, db_path='file_monitor.db'):
        self.db_path = db_path
        self.encryption = get_encryption_manager()
        self._local = threading.local()
        self.initialize_database()
    
    def get_connection(self):
        """Get thread-local database connection"""
        if not hasattr(self._local, 'connection'):
            self._local.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self._local.connection.row_factory = sqlite3.Row
        return self._local.connection
    
    def initialize_database(self):
        """Create all necessary tables with enhanced schema"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table with encrypted credentials
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'standard',
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                permissions TEXT
            )
        ''')
        
        # Monitored files table with encryption support
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitored_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filepath TEXT UNIQUE NOT NULL,
                baseline_hash TEXT NOT NULL,
                current_hash TEXT,
                file_size INTEGER,
                status TEXT DEFAULT 'unchanged',
                last_modified TIMESTAMP,
                last_scanned TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_backed_up INTEGER DEFAULT 0,
                gdrive_file_id TEXT,
                is_encrypted INTEGER DEFAULT 0
            )
        ''')
        
        # Audit logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                username TEXT,
                action TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                severity TEXT DEFAULT 'info',
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Scan history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_type TEXT NOT NULL,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                total_files INTEGER,
                new_files INTEGER,
                modified_files INTEGER,
                deleted_files INTEGER,
                unchanged_files INTEGER,
                status TEXT DEFAULT 'running',
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Monitoring configuration table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitor_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                target_directory TEXT,
                scan_interval INTEGER DEFAULT 300,
                is_monitoring INTEGER DEFAULT 0,
                ignore_patterns TEXT,
                last_scan TIMESTAMP,
                gdrive_authorized INTEGER DEFAULT 0
            )
        ''')
        
        # Alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                filepath TEXT,
                is_read INTEGER DEFAULT 0,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        conn.commit()
        
        # Create default admin user if none exists
        self._create_default_admin()
    
    def _create_default_admin(self):
        """Create default admin user on first run"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
        if cursor.fetchone()[0] == 0:
            self.create_user(
                username='admin',
                password='admin123',
                role='admin',
                email='admin@filemonitor.local'
            )
            self.log_action(
                user_id=1,
                username='system',
                action='SYSTEM_INIT',
                details='Default admin user created'
            )
    
    # ============ USER MANAGEMENT ============
    
    def create_user(self, username, password, role='standard', email=None, permissions=None):
        """Create a new user with encrypted password"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        
        try:
            cursor.execute('''
                INSERT INTO users (username, password_hash, role, email, permissions)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, password_hash, role, email, json.dumps(permissions) if permissions else None))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
    
    def authenticate_user(self, username, password):
        """Authenticate user and return user data if valid"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, password_hash, role, email, permissions, is_active
            FROM users WHERE username = ?
        ''', (username,))
        
        user = cursor.fetchone()
        if user and user['is_active'] and check_password_hash(user['password_hash'], password):
            # Update last login
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user['id'],))
            conn.commit()
            
            return {
                'id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'email': user['email'],
                'permissions': json.loads(user['permissions']) if user['permissions'] else {}
            }
        return None
    
    def get_all_users(self):
        """Get all users (admin only)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, username, role, email, created_at, last_login, is_active
            FROM users ORDER BY created_at DESC
        ''')
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_user(self, user_id):
        """Delete a user (cannot delete last admin)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Check if this is the last admin
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1")
        admin_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        
        if user and user['role'] == 'admin' and admin_count <= 1:
            return False, "Cannot delete the last admin user"
        
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return True, "User deleted successfully"
    
    def update_user(self, user_id, **kwargs):
        """Update user information"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        allowed_fields = ['email', 'role', 'is_active', 'permissions']
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'permissions' and isinstance(value, dict):
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)
        
        if updates:
            values.append(user_id)
            cursor.execute(f'''
                UPDATE users SET {", ".join(updates)} WHERE id = ?
            ''', values)
            conn.commit()
            return True
        return False
    
    # ============ FILE MONITORING ============
    
    def store_baseline(self, file_hashes, scan_id=None):
        """Store baseline scan results"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        for filepath, file_info in file_hashes.items():
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO monitored_files 
                    (filepath, baseline_hash, current_hash, file_size, status, last_modified)
                    VALUES (?, ?, ?, ?, 'unchanged', CURRENT_TIMESTAMP)
                ''', (filepath, file_info['hash'], file_info['hash'], file_info.get('size', 0)))
            except Exception as e:
                print(f"Error storing baseline for {filepath}: {e}")
        
        conn.commit()
        return len(file_hashes)
    
    def get_baseline(self):
        """Retrieve all baseline file hashes"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT filepath, baseline_hash, file_size, is_backed_up, gdrive_file_id
            FROM monitored_files
        ''')
        return {row['filepath']: dict(row) for row in cursor.fetchall()}
    
    def update_file_status(self, filepath, status, current_hash=None):
        """Update the status of a monitored file (creates if doesn't exist)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # First check if file exists
        cursor.execute('SELECT id, baseline_hash, file_size FROM monitored_files WHERE filepath = ?', (filepath,))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing file
            if current_hash:
                cursor.execute('''
                    UPDATE monitored_files 
                    SET status = ?, current_hash = ?, last_scanned = CURRENT_TIMESTAMP
                    WHERE filepath = ?
                ''', (status, current_hash, filepath))
            else:
                cursor.execute('''
                    UPDATE monitored_files 
                    SET status = ?, last_scanned = CURRENT_TIMESTAMP
                    WHERE filepath = ?
                ''', (status, filepath))
        else:
            # Insert new file (for files added after baseline)
            # Set baseline_hash = current_hash so next scan treats it as baseline
            baseline_hash = current_hash
            file_size = 0  # Will be updated by next scan
            try:
                import os
                if os.path.exists(filepath):
                    file_size = os.path.getsize(filepath)
            except:
                pass
            
            cursor.execute('''
                INSERT INTO monitored_files 
                (filepath, baseline_hash, current_hash, file_size, status, last_modified)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (filepath, baseline_hash, current_hash, file_size, status))
            print(f"✅ Inserted new file: {filepath} (status={status}, hash={current_hash[:8]}...)")
        
        conn.commit()
    
    def get_files_by_status(self, status=None):
        """Get files filtered by status"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if status:
            print(f"🔍 DB Query: Filtering by status = '{status}'")
            cursor.execute('''
                SELECT * FROM monitored_files WHERE status = ?
                ORDER BY last_scanned DESC
            ''', (status,))
        else:
            print(f"🔍 DB Query: Getting all files (no filter)")
            cursor.execute('SELECT * FROM monitored_files ORDER BY last_scanned DESC')
        
        results = [dict(row) for row in cursor.fetchall()]
        
        # Debug: Show status distribution
        if results:
            status_counts = {}
            for row in results:
                s = row.get('status', 'unknown')
                status_counts[s] = status_counts.get(s, 0) + 1
            print(f"   Results: {len(results)} files - Status breakdown: {status_counts}")
        else:
            print(f"   Results: 0 files")
        
        return results
    
    def update_backup_status(self, filepath, gdrive_file_id=None):
        """Mark a file as backed up with its Google Drive ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE monitored_files 
            SET is_backed_up = 1, gdrive_file_id = ?
            WHERE filepath = ?
        ''', (gdrive_file_id, filepath))
        conn.commit()
    
    # ============ AUDIT LOGGING ============
    
    def log_action(self, user_id, username, action, details=None, ip_address=None, severity='info'):
        """Log user action to audit trail"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if isinstance(details, dict):
            details = json.dumps(details)
        
        cursor.execute('''
            INSERT INTO audit_logs (user_id, username, action, details, ip_address, severity)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username, action, details, ip_address, severity))
        conn.commit()
        return cursor.lastrowid
    
    def get_audit_logs(self, limit=100, user_id=None):
        """Retrieve audit logs"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute('''
                SELECT * FROM audit_logs WHERE user_id = ?
                ORDER BY timestamp DESC LIMIT ?
            ''', (user_id, limit))
        else:
            cursor.execute('''
                SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?
            ''', (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    # ============ SCAN HISTORY ============
    
    def create_scan_record(self, scan_type, user_id=None):
        """Create a new scan history record"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO scan_history (scan_type, user_id)
            VALUES (?, ?)
        ''', (scan_type, user_id))
        conn.commit()
        return cursor.lastrowid
    
    def update_scan_record(self, scan_id, **kwargs):
        """Update scan record with results"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        values = []
        
        for field, value in kwargs.items():
            updates.append(f"{field} = ?")
            values.append(value)
        
        if 'completed_at' not in kwargs:
            updates.append("completed_at = CURRENT_TIMESTAMP")
        
        values.append(scan_id)
        cursor.execute(f'''
            UPDATE scan_history SET {", ".join(updates)} WHERE id = ?
        ''', values)
        conn.commit()
    
    def get_scan_history(self, limit=20):
        """Get recent scan history"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM scan_history ORDER BY started_at DESC LIMIT ?
        ''', (limit,))
        return [dict(row) for row in cursor.fetchall()]
    
    # ============ MONITORING CONFIGURATION ============
    
    def update_monitor_config(self, **kwargs):
        """Update monitoring configuration"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Ensure config row exists
        cursor.execute("INSERT OR IGNORE INTO monitor_config (id) VALUES (1)")
        
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field == 'ignore_patterns' and isinstance(value, list):
                value = json.dumps(value)
            updates.append(f"{field} = ?")
            values.append(value)
        
        if updates:
            cursor.execute(f'''
                UPDATE monitor_config SET {", ".join(updates)} WHERE id = 1
            ''', values)
            conn.commit()
    
    def get_monitor_config(self):
        """Get current monitoring configuration"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM monitor_config WHERE id = 1")
        row = cursor.fetchone()
        if row:
            config = dict(row)
            if config.get('ignore_patterns'):
                config['ignore_patterns'] = json.loads(config['ignore_patterns'])
            return config
        return None
    
    # ============ ALERTS ============
    
    def create_alert(self, alert_type, severity, message, filepath=None, user_id=None):
        """Create a new alert"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO alerts (alert_type, severity, message, filepath, user_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (alert_type, severity, message, filepath, user_id))
        conn.commit()
        return cursor.lastrowid
    
    def get_alerts(self, unread_only=False, limit=50):
        """Get alerts"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if unread_only:
            cursor.execute('''
                SELECT * FROM alerts WHERE is_read = 0 
                ORDER BY timestamp DESC LIMIT ?
            ''', (limit,))
        else:
            cursor.execute('''
                SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?
            ''', (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def mark_alert_read(self, alert_id):
        """Mark an alert as read"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE alerts SET is_read = 1 WHERE id = ?", (alert_id,))
        conn.commit()
    
    def mark_all_alerts_read(self):
        """Mark all alerts as read"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE alerts SET is_read = 1 WHERE is_read = 0")
        conn.commit()
    
    def get_statistics(self):
        """Get dashboard statistics"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # File status counts
        cursor.execute('''
            SELECT status, COUNT(*) as count FROM monitored_files GROUP BY status
        ''')
        stats['file_status'] = {row['status']: row['count'] for row in cursor.fetchall()}
        
        # Total files
        cursor.execute("SELECT COUNT(*) as total FROM monitored_files")
        stats['total_files'] = cursor.fetchone()['total']
        
        # Unread alerts
        cursor.execute("SELECT COUNT(*) as count FROM alerts WHERE is_read = 0")
        stats['unread_alerts'] = cursor.fetchone()['count']
        
        # Recent scans
        cursor.execute("SELECT COUNT(*) as count FROM scan_history WHERE DATE(started_at) = DATE('now')")
        stats['scans_today'] = cursor.fetchone()['count']
        
        # Backed up files
        cursor.execute("SELECT COUNT(*) as count FROM monitored_files WHERE is_backed_up = 1")
        stats['backed_up_files'] = cursor.fetchone()['count']
        
        return stats
    
    def close(self):
        """Close database connection"""
        if hasattr(self._local, 'connection'):
            self._local.connection.close()
