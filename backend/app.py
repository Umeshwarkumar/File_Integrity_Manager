"""
Flask Application - Main API Server
Handles authentication, file monitoring, and real-time updates
"""

from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from functools import wraps
from datetime import datetime, timedelta
import secrets
import os
import threading
from apscheduler.schedulers.background import BackgroundScheduler

# Import our modules
from database import Database
from monitor import FileIntegrityMonitor
from gdrive_manager import GoogleDriveManager
from scanner import format_file_size


# Initialize Flask app
app = Flask(__name__, static_folder='../frontend', static_url_path='')

# Use a consistent SECRET_KEY (not random) so sessions persist across restarts
SECRET_KEY_FILE = '.secret_key'
if os.path.exists(SECRET_KEY_FILE):
    with open(SECRET_KEY_FILE, 'r') as f:
        app.config['SECRET_KEY'] = f.read().strip()
else:
    app.config['SECRET_KEY'] = secrets.token_hex(32)
    with open(SECRET_KEY_FILE, 'w') as f:
        f.write(app.config['SECRET_KEY'])

app.config['SESSION_COOKIE_NAME'] = 'file_monitor_session'
app.config['SESSION_COOKIE_HTTPONLY'] = False
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)

# Disable default CORS, we'll handle it manually
CORS(app)

# Custom CORS handler to support credentials with any origin
@app.after_request
def after_request(response):
    origin = request.headers.get('Origin')
    if origin:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    return response

# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize database and Google Drive
db = Database()
gdrive = GoogleDriveManager()

# Initialize monitor with Google Drive integration
monitor = FileIntegrityMonitor(db, gdrive)

# Background scheduler for periodic scans
scheduler = BackgroundScheduler()
scheduler.start()

# Global state
monitoring_active = False
scan_progress = {'current': 0, 'total': 0, 'percentage': 0}


# ============ AUTHENTICATION DECORATORS ============

def login_required(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        
        # Refresh session on every request to prevent timeout
        session.modified = True
        
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        
        if session.get('role') != 'admin':
            return jsonify({'success': False, 'error': 'Admin access required'}), 403
        
        # Refresh session on every request to prevent timeout
        session.modified = True
        
        return f(*args, **kwargs)
    return decorated_function


# ============ PROGRESS CALLBACK ============

def progress_callback(current, total, percentage):
    """Callback for scan progress updates"""
    global scan_progress
    scan_progress = {
        'current': current,
        'total': total,
        'percentage': round(percentage, 2)
    }
    # Emit progress to all connected clients
    socketio.emit('scan_progress', scan_progress)


# ============ AUTHENTICATION ROUTES ============

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({
            'success': False,
            'error': 'Username and password required'
        }), 400
    
    user = db.authenticate_user(username, password)
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['email'] = user['email']
        session.permanent = True
        
        # Log login
        db.log_action(
            user_id=user['id'],
            username=user['username'],
            action='LOGIN',
            details='User logged in successfully',
            ip_address=request.remote_addr
        )
        
        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'email': user['email']
            }
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Invalid username or password'
        }), 401


@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    """User logout endpoint"""
    username = session.get('username')
    user_id = session.get('user_id')
    
    # Log logout
    db.log_action(
        user_id=user_id,
        username=username,
        action='LOGOUT',
        details='User logged out',
        ip_address=request.remote_addr
    )
    
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})


@app.route('/api/auth/status', methods=['GET'])
def auth_status():
    """Check authentication status and refresh session"""
    if 'user_id' in session:
        # Refresh session timestamp
        session.modified = True
        return jsonify({
            'authenticated': True,
            'user': {
                'id': session['user_id'],
                'username': session['username'],
                'role': session['role'],
                'email': session.get('email')
            }
        })
    else:
        return jsonify({'authenticated': False})


# ============ USER MANAGEMENT ROUTES (ADMIN ONLY) ============

@app.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    """Get all users"""
    users = db.get_all_users()
    return jsonify({'success': True, 'users': users})


@app.route('/api/users', methods=['POST'])
@admin_required
def create_user():
    """Create new user"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'standard')
    email = data.get('email')
    
    if not username or not password:
        return jsonify({
            'success': False,
            'error': 'Username and password required'
        }), 400
    
    user_id = db.create_user(username, password, role, email)
    
    if user_id:
        # Log user creation
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='USER_CREATE',
            details=f'Created user: {username}',
            ip_address=request.remote_addr
        )
        
        return jsonify({
            'success': True,
            'message': 'User created successfully',
            'user_id': user_id
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Username already exists'
        }), 400


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """Delete user"""
    success, message = db.delete_user(user_id)
    
    if success:
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='USER_DELETE',
            details=f'Deleted user ID: {user_id}',
            ip_address=request.remote_addr
        )
    
    return jsonify({'success': success, 'message': message})


# ============ FILE MONITORING ROUTES ============

@app.route('/api/monitor/start', methods=['POST'])
@admin_required
def start_monitoring():
    """Start file monitoring"""
    global monitoring_active
    
    data = request.get_json()
    directory = data.get('directory')
    interval = data.get('interval', 300)  # Default 5 minutes
    ignore_patterns = data.get('ignore_patterns', [])
    
    if not directory:
        return jsonify({
            'success': False,
            'error': 'Directory path required'
        }), 400
    
    if not os.path.exists(directory):
        return jsonify({
            'success': False,
            'error': 'Directory does not exist'
        }), 400
    
    # Perform baseline scan
    socketio.emit('status_update', {'message': 'Starting baseline scan...'})
    
    result = monitor.perform_baseline_scan(
        directory,
        user_id=session['user_id'],
        progress_callback=progress_callback
    )
    
    if result['success']:
        # Update config
        db.update_monitor_config(
            target_directory=directory,
            scan_interval=interval,
            is_monitoring=1,
            ignore_patterns=ignore_patterns
        )
        
        # Schedule periodic scans
        monitoring_active = True
        schedule_periodic_scan(directory, interval)
        
        # Log action
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='MONITORING_START',
            details=f'Started monitoring: {directory}',
            ip_address=request.remote_addr,
            severity='info'
        )
        
        socketio.emit('status_update', {
            'message': 'Monitoring started successfully',
            'status': 'active'
        })
        
        # Emit baseline complete to trigger UI refresh
        socketio.emit('baseline_complete', {
            'total_files': result.get('total_files', 0),
            'directory': directory
        })
        
        return jsonify({
            'success': True,
            'message': 'Monitoring started',
            'scan_result': result
        })
    else:
        return jsonify(result), 500


@app.route('/api/monitor/stop', methods=['POST'])
@admin_required
def stop_monitoring():
    """Stop file monitoring"""
    global monitoring_active
    
    monitoring_active = False
    
    # Remove scheduled jobs
    for job in scheduler.get_jobs():
        if job.id == 'integrity_scan':
            scheduler.remove_job(job.id)
    
    # Update config
    db.update_monitor_config(is_monitoring=0)
    
    # Log action
    db.log_action(
        user_id=session['user_id'],
        username=session['username'],
        action='MONITORING_STOP',
        details='Stopped monitoring',
        ip_address=request.remote_addr
    )
    
    socketio.emit('status_update', {
        'message': 'Monitoring stopped',
        'status': 'inactive'
    })
    
    return jsonify({'success': True, 'message': 'Monitoring stopped'})


@app.route('/api/monitor/status', methods=['GET'])
@login_required
def get_monitor_status():
    """Get current monitoring status"""
    status = monitor.get_current_status()
    integrity_score = monitor.calculate_integrity_score()
    
    return jsonify({
        'success': True,
        'status': status,
        'integrity_score': integrity_score,
        'scan_progress': scan_progress
    })


@app.route('/api/monitor/scan', methods=['POST'])
@admin_required
def perform_scan():
    """Manually trigger an integrity scan"""
    config = db.get_monitor_config()
    
    if not config or not config['target_directory']:
        return jsonify({
            'success': False,
            'error': 'No monitoring configured'
        }), 400
    
    socketio.emit('status_update', {'message': 'Starting integrity scan...'})
    
    result = monitor.perform_integrity_scan(
        config['target_directory'],
        user_id=session['user_id'],
        progress_callback=progress_callback
    )
    
    if result['success']:
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='MANUAL_SCAN',
            details=f"Scan completed: {result['summary']}",
            ip_address=request.remote_addr
        )
        
        # Emit scan complete with full data
        socketio.emit('scan_complete', {
            'summary': result['summary'],
            'comparison': result.get('comparison', {})
        })
        
        # Emit specific alerts for changes
        if result['summary']['new_files'] > 0:
            socketio.emit('files_changed', {'type': 'new', 'count': result['summary']['new_files']})
        if result['summary']['modified_files'] > 0:
            socketio.emit('files_changed', {'type': 'modified', 'count': result['summary']['modified_files']})
        if result['summary']['deleted_files'] > 0:
            socketio.emit('files_changed', {'type': 'deleted', 'count': result['summary']['deleted_files']})
    
    return jsonify(result)


def schedule_periodic_scan(directory, interval):
    """Schedule periodic integrity scans"""
    def run_scan():
        if monitoring_active:
            socketio.emit('status_update', {'message': 'Running scheduled scan...'})
            
            result = monitor.perform_integrity_scan(
                directory,
                progress_callback=progress_callback
            )
            
            if result['success']:
                # Emit scan complete with full data
                socketio.emit('scan_complete', {
                    'summary': result['summary'],
                    'comparison': result.get('comparison', {})
                })
                
                # Emit specific alerts for changes
                if result['summary']['new_files'] > 0:
                    socketio.emit('files_changed', {'type': 'new', 'count': result['summary']['new_files']})
                if result['summary']['modified_files'] > 0:
                    socketio.emit('files_changed', {'type': 'modified', 'count': result['summary']['modified_files']})
                if result['summary']['deleted_files'] > 0:
                    socketio.emit('files_changed', {'type': 'deleted', 'count': result['summary']['deleted_files']})
    
    # Remove existing job if any
    for job in scheduler.get_jobs():
        if job.id == 'integrity_scan':
            scheduler.remove_job(job.id)
    
    # Schedule new job
    scheduler.add_job(
        func=run_scan,
        trigger='interval',
        seconds=interval,
        id='integrity_scan',
        replace_existing=True
    )


# ============ GOOGLE DRIVE ROUTES (ADMIN ONLY) ============

@app.route('/api/gdrive/authorize', methods=['POST'])
@admin_required
def authorize_gdrive():
    """Authorize Google Drive"""
    # Check if credentials.json exists in backend folder
    credentials_path = os.path.join(os.path.dirname(__file__), 'credentials.json')
    if not os.path.exists(credentials_path):
        return jsonify({
            'success': False,
            'error': 'credentials.json not found. Please download OAuth 2.0 Client credentials from Google Cloud Console and place it in the backend folder.'
        })
    
    # Capture session/request data before thread starts (they're not available in thread)
    user_id = session.get('user_id')
    username = session.get('username')
    ip_address = request.remote_addr
    
    # Run authorization in a separate thread to avoid blocking
    def run_auth():
        result = gdrive.authorize()
        if result['success']:
            db.update_monitor_config(gdrive_authorized=1)
            db.log_action(
                user_id=user_id,
                username=username,
                action='GDRIVE_AUTHORIZE',
                details='Google Drive authorized',
                ip_address=ip_address
            )
            # Emit success to client
            socketio.emit('gdrive_authorized', {'success': True})
        else:
            # Emit failure to client
            socketio.emit('gdrive_authorized', {
                'success': False,
                'error': result.get('error', 'Authorization failed')
            })
    
    # Start authorization in background
    auth_thread = threading.Thread(target=run_auth)
    auth_thread.daemon = True
    auth_thread.start()
    
    return jsonify({
        'success': True,
        'message': 'Authorization process started. A browser window will open for Google OAuth. Please complete the authorization.'
    })


@app.route('/api/gdrive/reset', methods=['POST'])
@admin_required
def reset_gdrive_auth():
    """Reset Google Drive authorization"""
    result = gdrive.reset_authorization()
    
    if result['success']:
        db.update_monitor_config(gdrive_authorized=0)
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='GDRIVE_RESET',
            details='Google Drive authorization reset',
            ip_address=request.remote_addr
        )
    
    return jsonify(result)


@app.route('/api/gdrive/backup', methods=['POST'])
@admin_required
def backup_to_gdrive():
    """Backup file to Google Drive"""
    data = request.get_json()
    filepath = data.get('filepath')
    
    # Validate filepath
    if not filepath:
        return jsonify({
            'success': False,
            'error': 'Filepath is required'
        }), 400
    
    if not os.path.exists(filepath):
        return jsonify({
            'success': False,
            'error': f'File not found: {filepath}'
        }), 400
    
    # Check if Google Drive is authorized
    if not gdrive.service:
        return jsonify({
            'success': False,
            'error': 'Google Drive not authorized. Please authorize first.'
        }), 400
    
    result = gdrive.backup_file(filepath)
    
    if result['success']:
        # Update database
        db.update_backup_status(filepath, result['file_id'])
        
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='FILE_BACKUP',
            details=f'Backed up: {filepath}',
            ip_address=request.remote_addr
        )
        
        socketio.emit('backup_complete', {
            'filepath': filepath,
            'file_id': result['file_id']
        })
    
    return jsonify(result)


@app.route('/api/gdrive/restore', methods=['POST'])
@admin_required
def restore_from_gdrive():
    """Restore file from Google Drive"""
    data = request.get_json()
    file_id = data.get('file_id')
    filepath = data.get('filepath')
    
    if not file_id or not filepath:
        return jsonify({
            'success': False,
            'error': 'File ID and filepath required'
        }), 400
    
    # Check if Google Drive is authorized
    if not gdrive.service:
        return jsonify({
            'success': False,
            'error': 'Google Drive not authorized. Please authorize first.'
        }), 400
    
    result = gdrive.restore_file(file_id, filepath)
    
    if result['success']:
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='FILE_RESTORE',
            details=f'Restored: {filepath}',
            ip_address=request.remote_addr,
            severity='warning'
        )
        
        socketio.emit('restore_complete', {'filepath': filepath})
    
    return jsonify(result)


@app.route('/api/gdrive/status', methods=['GET'])
@admin_required
def gdrive_status():
    """Get Google Drive authorization status"""
    is_auth = gdrive.is_authorized()
    storage_info = gdrive.get_storage_info() if is_auth else None
    
    return jsonify({
        'success': True,
        'authorized': is_auth,
        'storage_info': storage_info,
        'auto_backup_enabled': monitor.auto_backup_enabled
    })


@app.route('/api/gdrive/auto-backup', methods=['POST'])
@admin_required
def toggle_auto_backup():
    """Toggle auto-backup for new files"""
    data = request.get_json()
    enabled = data.get('enabled', False)
    
    monitor.set_auto_backup(enabled)
    
    db.log_action(
        user_id=session['user_id'],
        username=session['username'],
        action='AUTO_BACKUP_TOGGLE',
        details=f'Auto-backup {"enabled" if enabled else "disabled"}',
        ip_address=request.remote_addr
    )
    
    return jsonify({
        'success': True,
        'auto_backup_enabled': enabled
    })


@app.route('/api/gdrive/deleted-conflicts', methods=['GET'])
@admin_required
def get_deleted_conflicts():
    """Get deleted files that have cloud backups"""
    files = monitor.get_deleted_files_with_backup()
    
    return jsonify({
        'success': True,
        'files': files
    })


@app.route('/api/gdrive/resolve-conflict', methods=['POST'])
@admin_required
def resolve_deletion_conflict():
    """Resolve deletion conflict - either restore or delete from cloud"""
    data = request.get_json()
    filepath = data.get('filepath')
    action = data.get('action')  # 'restore' or 'delete'
    file_id = data.get('file_id')
    
    if not filepath or not action or not file_id:
        return jsonify({
            'success': False,
            'error': 'filepath, action, and file_id required'
        }), 400
    
    if action == 'restore':
        # Restore file from cloud
        result = gdrive.restore_file(file_id, filepath)
        
        if result['success']:
            # Update file status back to 'unchanged'
            db.update_file_status(filepath, 'unchanged')
            
            db.log_action(
                user_id=session['user_id'],
                username=session['username'],
                action='CONFLICT_RESOLVED_RESTORE',
                details=f'Restored deleted file from cloud: {filepath}',
                ip_address=request.remote_addr,
                severity='warning'
            )
            
            socketio.emit('conflict_resolved', {
                'filepath': filepath,
                'action': 'restored'
            })
        
        return jsonify(result)
    
    elif action == 'delete':
        # Delete file from cloud
        result = gdrive.delete_file(file_id)
        
        if result['success']:
            # Clear backup status in database
            db.update_backup_status(filepath, None)
            
            db.log_action(
                user_id=session['user_id'],
                username=session['username'],
                action='CONFLICT_RESOLVED_DELETE',
                details=f'Deleted from cloud: {filepath}',
                ip_address=request.remote_addr
            )
            
            socketio.emit('conflict_resolved', {
                'filepath': filepath,
                'action': 'deleted_from_cloud'
            })
        
        return jsonify(result)
    
    else:
        return jsonify({
            'success': False,
            'error': 'Invalid action. Use "restore" or "delete"'
        }), 400


@app.route('/api/backup/download', methods=['POST'])
@admin_required
def download_backup():
    """Create and download a ZIP backup of the monitored directory"""
    import zipfile
    import io
    from flask import send_file
    
    data = request.get_json()
    include_unchanged = data.get('include_unchanged', True)
    
    config = db.get_monitor_config()
    if not config or not config['target_directory']:
        return jsonify({
            'success': False,
            'error': 'No monitoring configured'
        }), 400
    
    target_dir = config['target_directory']
    
    if not os.path.exists(target_dir):
        return jsonify({
            'success': False,
            'error': 'Target directory does not exist'
        }), 400
    
    try:
        # Create in-memory ZIP file
        memory_file = io.BytesIO()
        
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Get files from database if filtering
            if not include_unchanged:
                files = db.get_files_by_status('new') + db.get_files_by_status('modified')
                file_paths = [f['filepath'] for f in files]
                
                for filepath in file_paths:
                    if os.path.exists(filepath):
                        arcname = os.path.relpath(filepath, target_dir)
                        zf.write(filepath, arcname)
            else:
                # Include all files
                for root, dirs, files in os.walk(target_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, target_dir)
                        zf.write(file_path, arcname)
        
        memory_file.seek(0)
        
        # Log action
        db.log_action(
            user_id=session['user_id'],
            username=session['username'],
            action='BACKUP_DOWNLOAD',
            details=f'Downloaded backup of: {target_dir}',
            ip_address=request.remote_addr
        )
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        dir_name = os.path.basename(target_dir)
        filename = f'backup_{dir_name}_{timestamp}.zip'
        
        return send_file(
            memory_file,
            mimetype='application/zip',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to create backup: {str(e)}'
        }), 500


# ============ AUDIT LOG ROUTES ============

@app.route('/api/logs', methods=['GET'])
@admin_required
def get_logs():
    """Get audit logs"""
    limit = request.args.get('limit', 100, type=int)
    logs = db.get_audit_logs(limit=limit)
    
    return jsonify({'success': True, 'logs': logs})


@app.route('/api/logs/export', methods=['GET'])
@admin_required
def export_logs():
    """Export audit logs to CSV"""
    import csv
    import io
    
    logs = db.get_audit_logs(limit=10000)
    
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=['timestamp', 'username', 'action', 'details', 'severity'])
    writer.writeheader()
    writer.writerows(logs)
    
    return output.getvalue(), 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=audit_logs.csv'
    }


# ============ STATISTICS & DASHBOARD ROUTES ============

@app.route('/api/stats', methods=['GET'])
@login_required
def get_statistics():
    """Get dashboard statistics"""
    stats = db.get_statistics()
    integrity_score = monitor.calculate_integrity_score()
    scan_history = db.get_scan_history(limit=10)
    
    return jsonify({
        'success': True,
        'statistics': stats,
        'integrity_score': integrity_score,
        'scan_history': scan_history
    })


@app.route('/api/alerts', methods=['GET'])
@login_required
def get_alerts():
    """Get alerts"""
    unread_only = request.args.get('unread', 'false').lower() == 'true'
    alerts = db.get_alerts(unread_only=unread_only)
    
    return jsonify({'success': True, 'alerts': alerts})


@app.route('/api/alerts/<int:alert_id>/read', methods=['POST'])
@login_required
def mark_alert_read(alert_id):
    """Mark alert as read"""
    db.mark_alert_read(alert_id)
    return jsonify({'success': True})


@app.route('/api/alerts/mark-all-read', methods=['POST'])
@login_required
def mark_all_alerts_read():
    """Mark all alerts as read"""
    db.mark_all_alerts_read()
    return jsonify({'success': True})


# ============ FILE ROUTES ============

@app.route('/api/files', methods=['GET'])
@login_required
def get_files():
    """Get monitored files"""
    status = request.args.get('status')
    files = db.get_files_by_status(status)
    
    print(f"📁 Files API called - Status filter: '{status}' - Returned: {len(files)} files")
    if status and files:
        print(f"   Sample statuses: {[f['status'] for f in files[:3]]}")
    
    return jsonify({'success': True, 'files': files})


@app.route('/api/files/verify', methods=['POST'])
@login_required
def verify_file():
    """Verify a single file"""
    data = request.get_json()
    filepath = data.get('filepath')
    
    if not filepath:
        return jsonify({'success': False, 'error': 'Filepath required'}), 400
    
    result = monitor.verify_file(filepath)
    return jsonify({'success': True, 'result': result})


# ============ WEBSOCKET EVENTS ============

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('connection_status', {'status': 'connected'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')


@socketio.on('request_status')
def handle_status_request():
    """Handle status request from client"""
    status = monitor.get_current_status()
    emit('status_update', status)


# ============ FRONTEND ROUTES ============

@app.route('/')
def index():
    """Serve frontend"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/<path:path>')
def static_files(path):
    """Serve static files"""
    return send_from_directory(app.static_folder, path)


# ============ ERROR HANDLERS ============

@app.errorhandler(404)
def not_found(e):
    return jsonify({'success': False, 'error': 'Resource not found'}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


# ============ MAIN ============

if __name__ == '__main__':
    print("=" * 50)
    print("File Integrity Monitor - Starting Server")
    print("=" * 50)
    print(f"Server running on: http://localhost:5000")
    print(f"Default admin credentials:")
    print(f"  Username: admin")
    print(f"  Password: admin123")
    print(f"\n⚠️  Change default password after first login!")
    print("=" * 50)
    
    # Run with SocketIO
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
