"""
File Integrity Monitor Module
Handles comparison, change detection, and alerting
"""

from datetime import datetime
from scanner import FileScanner
from database import Database


class FileIntegrityMonitor:
    """Intelligent file integrity monitoring and comparison"""
    
    def __init__(self, database, gdrive_manager=None):
        """
        Initialize monitor
        
        Args:
            database: Database instance
            gdrive_manager: Google Drive manager for auto-backup (optional)
        """
        self.db = database
        self.scanner = FileScanner()
        self.gdrive = gdrive_manager
        self.auto_backup_enabled = False
    
    def perform_baseline_scan(self, directory, user_id=None, progress_callback=None):
        """
        Perform initial baseline scan
        
        Args:
            directory: Directory to scan
            user_id: User performing the scan
            progress_callback: Progress update callback
        
        Returns:
            Scan results dictionary
        """
        # Create scan record
        scan_id = self.db.create_scan_record('baseline', user_id)
        
        try:
            # Perform scan
            results = self.scanner.scan_directory(directory, progress_callback)
            
            # Store baseline
            files_stored = self.db.store_baseline(results, scan_id)
            
            # Update scan record
            self.db.update_scan_record(
                scan_id,
                status='completed',
                total_files=len(results),
                unchanged_files=len(results),
                new_files=0,
                modified_files=0,
                deleted_files=0
            )
            
            # Update monitoring config
            self.db.update_monitor_config(
                target_directory=directory,
                last_scan=datetime.now().isoformat()
            )
            
            return {
                'success': True,
                'scan_id': scan_id,
                'total_files': len(results),
                'directory': directory,
                'summary': self.scanner.get_scan_summary(results)
            }
        
        except Exception as e:
            self.db.update_scan_record(scan_id, status='failed')
            return {
                'success': False,
                'error': str(e),
                'scan_id': scan_id
            }
    
    def perform_integrity_scan(self, directory, user_id=None, progress_callback=None):
        """
        Perform integrity scan and compare with baseline
        
        Args:
            directory: Directory to scan
            user_id: User performing the scan
            progress_callback: Progress update callback
        
        Returns:
            Comparison results
        """
        # Create scan record
        scan_id = self.db.create_scan_record('integrity', user_id)
        
        try:
            # Get baseline
            baseline = self.db.get_baseline()
            
            if not baseline:
                return {
                    'success': False,
                    'error': 'No baseline found. Please run a baseline scan first.'
                }
            
            # Perform current scan
            current_scan = self.scanner.scan_directory(directory, progress_callback)
            
            # Compare scans
            comparison = self.compare_scans(baseline, current_scan)
            
            # Update database with changes
            self._update_file_statuses(comparison)
            
            # Create alerts for critical changes
            self._create_alerts_for_changes(comparison, user_id)
            
            # Auto-backup new files to cloud
            backup_results = []
            if len(comparison['new']) > 0:
                backup_results = self._auto_backup_new_files(comparison)
            
            # Update scan record
            self.db.update_scan_record(
                scan_id,
                status='completed',
                total_files=len(current_scan),
                new_files=len(comparison['new']),
                modified_files=len(comparison['modified']),
                deleted_files=len(comparison['deleted']),
                unchanged_files=len(comparison['unchanged'])
            )
            
            # Update monitoring config
            self.db.update_monitor_config(
                last_scan=datetime.now().isoformat()
            )
            
            return {
                'success': True,
                'scan_id': scan_id,
                'comparison': comparison,
                'summary': {
                    'total_files': len(current_scan),
                    'new_files': len(comparison['new']),
                    'modified_files': len(comparison['modified']),
                    'deleted_files': len(comparison['deleted']),
                    'unchanged_files': len(comparison['unchanged'])
                }
            }
        
        except Exception as e:
            self.db.update_scan_record(scan_id, status='failed')
            return {
                'success': False,
                'error': str(e),
                'scan_id': scan_id
            }
    
    def compare_scans(self, baseline, current_scan):
        """
        Compare baseline and current scan to detect changes
        
        Args:
            baseline: Dictionary from database baseline
            current_scan: Dictionary from scanner
        
        Returns:
            Dictionary with new, modified, deleted, and unchanged files
        """
        baseline_files = set(baseline.keys())
        current_files = set(current_scan.keys())
        
        # Detect new files
        new_files = current_files - baseline_files
        
        # Detect deleted files
        deleted_files = baseline_files - current_files
        
        # Detect modified and unchanged files
        modified_files = []
        unchanged_files = []
        
        for filepath in baseline_files & current_files:
            baseline_hash = baseline[filepath]['baseline_hash']
            current_hash = current_scan[filepath]['hash']
            
            if baseline_hash != current_hash:
                modified_files.append(filepath)
            else:
                unchanged_files.append(filepath)
        
        return {
            'new': [
                {
                    'filepath': fp,
                    'hash': current_scan[fp]['hash'],
                    'size': current_scan[fp]['size'],
                    'modified': current_scan[fp]['modified']
                }
                for fp in new_files
            ],
            'modified': [
                {
                    'filepath': fp,
                    'baseline_hash': baseline[fp]['baseline_hash'],
                    'current_hash': current_scan[fp]['hash'],
                    'size': current_scan[fp]['size'],
                    'modified': current_scan[fp]['modified']
                }
                for fp in modified_files
            ],
            'deleted': [
                {
                    'filepath': fp,
                    'baseline_hash': baseline[fp]['baseline_hash']
                }
                for fp in deleted_files
            ],
            'unchanged': [
                {
                    'filepath': fp,
                    'hash': current_scan[fp]['hash'],
                    'size': current_scan[fp]['size']
                }
                for fp in unchanged_files
            ]
        }
    
    def _update_file_statuses(self, comparison):
        """Update file statuses in database based on comparison"""
        
        # Update new files
        for file_info in comparison['new']:
            print(f"🆕 New file detected: {file_info['filepath']}")
            self.db.update_file_status(
                file_info['filepath'],
                'new',
                file_info['hash']
            )
        
        # Update modified files
        for file_info in comparison['modified']:
            print(f"📝 Modified file: {file_info['filepath']}")
            self.db.update_file_status(
                file_info['filepath'],
                'modified',
                file_info['current_hash']
            )
        
        # Update deleted files
        for file_info in comparison['deleted']:
            print(f"🗑️ Deleted file: {file_info['filepath']}")
            self.db.update_file_status(
                file_info['filepath'],
                'deleted'
            )
        
        # Update unchanged files (includes previously "new" files that haven't changed)
        for file_info in comparison['unchanged']:
            self.db.update_file_status(
                file_info['filepath'],
                'unchanged',
                file_info['hash']
            )
    
    def _create_alerts_for_changes(self, comparison, user_id=None):
        """Create alerts for detected changes"""
        
        # Alert for modified files (high severity)
        for file_info in comparison['modified']:
            self.db.create_alert(
                alert_type='FILE_MODIFIED',
                severity='high',
                message=f"File modified: {file_info['filepath']}",
                filepath=file_info['filepath'],
                user_id=user_id
            )
        
        # Alert for deleted files (critical severity)
        for file_info in comparison['deleted']:
            self.db.create_alert(
                alert_type='FILE_DELETED',
                severity='critical',
                message=f"File deleted: {file_info['filepath']}",
                filepath=file_info['filepath'],
                user_id=user_id
            )
        
        # Alert for new files (low severity if many, medium if few)
        if len(comparison['new']) > 0:
            severity = 'low' if len(comparison['new']) > 10 else 'medium'
            self.db.create_alert(
                alert_type='NEW_FILES',
                severity=severity,
                message=f"{len(comparison['new'])} new file(s) detected",
                user_id=user_id
            )
    
    def _auto_backup_new_files(self, comparison):
        """
        Automatically backup new files to Google Drive
        
        Args:
            comparison: Comparison results with new files
        
        Returns:
            List of backup results
        """
        if not self.auto_backup_enabled or not self.gdrive or not self.gdrive.service:
            return []
        
        backup_results = []
        
        for file_info in comparison['new']:
            try:
                result = self.gdrive.backup_file(file_info['filepath'])
                
                if result['success']:
                    # Update database with backup info
                    self.db.update_backup_status(
                        file_info['filepath'],
                        result['file_id']
                    )
                    backup_results.append({
                        'filepath': file_info['filepath'],
                        'success': True,
                        'file_id': result['file_id']
                    })
                    print(f"✓ Auto-backed up: {file_info['filepath']}")
                else:
                    backup_results.append({
                        'filepath': file_info['filepath'],
                        'success': False,
                        'error': result.get('error')
                    })
                    print(f"✗ Failed to backup: {file_info['filepath']} - {result.get('error')}")
            
            except Exception as e:
                backup_results.append({
                    'filepath': file_info['filepath'],
                    'success': False,
                    'error': str(e)
                })
                print(f"✗ Error backing up {file_info['filepath']}: {e}")
        
        return backup_results
    
    def set_auto_backup(self, enabled):
        """
        Enable or disable auto-backup
        
        Args:
            enabled: Boolean to enable/disable auto-backup
        """
        self.auto_backup_enabled = enabled
        print(f"Auto-backup {'enabled' if enabled else 'disabled'}")
    
    def get_deleted_files_with_backup(self):
        """
        Get deleted files that have cloud backups
        
        Returns:
            List of deleted files with backup information
        """
        deleted_files = self.db.get_files_by_status('deleted')
        files_with_backup = [
            f for f in deleted_files 
            if f.get('is_backed_up') and f.get('gdrive_file_id')
        ]
        return files_with_backup
    
    def get_current_status(self):
        """
        Get current monitoring status and statistics
        
        Returns:
            Status dictionary
        """
        config = self.db.get_monitor_config()
        stats = self.db.get_statistics()
        alerts = self.db.get_alerts(unread_only=True, limit=10)
        
        # Get files by status
        modified = self.db.get_files_by_status('modified')
        new_files = self.db.get_files_by_status('new')
        deleted = self.db.get_files_by_status('deleted')
        
        return {
            'is_monitoring': config['is_monitoring'] if config else False,
            'target_directory': config['target_directory'] if config else None,
            'last_scan': config['last_scan'] if config else None,
            'statistics': stats,
            'modified_files': modified,
            'new_files': new_files,
            'deleted_files': deleted,
            'unread_alerts': alerts
        }
    
    def verify_file(self, filepath):
        """
        Verify a single file against baseline
        
        Args:
            filepath: Path to file to verify
        
        Returns:
            Verification result
        """
        baseline = self.db.get_baseline()
        
        if filepath not in baseline:
            return {
                'status': 'not_in_baseline',
                'message': 'File not in baseline'
            }
        
        baseline_hash = baseline[filepath]['baseline_hash']
        current_info = self.scanner.scan_single_file(filepath)
        
        if current_info is None:
            return {
                'status': 'error',
                'message': 'Unable to scan file'
            }
        
        if current_info['hash'] == baseline_hash:
            return {
                'status': 'unchanged',
                'message': 'File integrity verified',
                'hash': current_info['hash']
            }
        else:
            return {
                'status': 'modified',
                'message': 'File has been modified',
                'baseline_hash': baseline_hash,
                'current_hash': current_info['hash']
            }
    
    def get_file_history(self, filepath):
        """
        Get history of changes for a specific file
        
        Args:
            filepath: Path to file
        
        Returns:
            List of historical records
        """
        # This would query scan history and alerts for the file
        # For now, return basic info
        baseline = self.db.get_baseline()
        
        if filepath in baseline:
            file_data = baseline[filepath]
            return {
                'filepath': filepath,
                'baseline_hash': file_data['baseline_hash'],
                'current_status': file_data.get('status', 'unknown'),
                'is_backed_up': file_data.get('is_backed_up', False),
                'gdrive_file_id': file_data.get('gdrive_file_id')
            }
        
        return None
    
    def calculate_integrity_score(self):
        """
        Calculate overall integrity score (0-100)
        
        Returns:
            Integrity score and details
        """
        stats = self.db.get_statistics()
        total = stats['total_files']
        
        if total == 0:
            return {
                'score': 100,
                'grade': 'A+',
                'message': 'No files being monitored'
            }
        
        # Get counts
        modified = stats['file_status'].get('modified', 0)
        deleted = stats['file_status'].get('deleted', 0)
        new_files = stats['file_status'].get('new', 0)
        unchanged = stats['file_status'].get('unchanged', 0)
        
        # Calculate score (weighted)
        score = 100
        score -= (modified * 10)  # Each modified file: -10 points
        score -= (deleted * 15)   # Each deleted file: -15 points
        score -= (new_files * 2)  # Each new file: -2 points
        
        score = max(0, score)  # Don't go below 0
        
        # Determine grade
        if score >= 95:
            grade = 'A+'
            message = 'Excellent integrity'
        elif score >= 90:
            grade = 'A'
            message = 'Very good integrity'
        elif score >= 80:
            grade = 'B'
            message = 'Good integrity'
        elif score >= 70:
            grade = 'C'
            message = 'Fair integrity'
        elif score >= 60:
            grade = 'D'
            message = 'Poor integrity'
        else:
            grade = 'F'
            message = 'Critical integrity issues'
        
        return {
            'score': score,
            'grade': grade,
            'message': message,
            'details': {
                'total_files': total,
                'unchanged': unchanged,
                'modified': modified,
                'deleted': deleted,
                'new': new_files
            }
        }
