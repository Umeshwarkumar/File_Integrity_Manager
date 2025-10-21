"""
Advanced File Scanner Module
Multi-threaded file scanning with progress tracking and ignore patterns
"""

import os
import hashlib
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import fnmatch


class FileScanner:
    """Advanced file scanner with parallel processing"""
    
    def __init__(self, ignore_patterns=None, max_workers=8):
        """
        Initialize scanner
        
        Args:
            ignore_patterns: List of glob patterns to ignore
            max_workers: Number of threads for parallel processing
        """
        self.ignore_patterns = ignore_patterns or [
            '*.tmp', '*.temp', '*.log', '.git/*', '__pycache__/*',
            '*.pyc', 'node_modules/*', '.vscode/*', '*.swp',
            'Thumbs.db', '.DS_Store', '*.bak'
        ]
        self.max_workers = max_workers
        self.progress_callback = None
        self.total_files = 0
        self.scanned_files = 0
        self.lock = threading.Lock()
    
    def should_ignore(self, filepath):
        """Check if file should be ignored based on patterns"""
        relative_path = filepath.replace('\\', '/')
        
        for pattern in self.ignore_patterns:
            if fnmatch.fnmatch(relative_path, pattern):
                return True
            
            # Check if any parent directory matches
            parts = relative_path.split('/')
            for i in range(len(parts)):
                partial = '/'.join(parts[:i+1])
                if fnmatch.fnmatch(partial, pattern):
                    return True
        
        return False
    
    def calculate_file_hash(self, filepath, algorithm='sha256'):
        """
        Calculate cryptographic hash of a file
        
        Args:
            filepath: Path to the file
            algorithm: Hash algorithm (sha256, sha512, md5)
        
        Returns:
            Hexadecimal hash string or None if error
        """
        try:
            hash_func = hashlib.new(algorithm)
            
            with open(filepath, 'rb') as f:
                # Read file in chunks for memory efficiency
                for chunk in iter(lambda: f.read(8192), b''):
                    hash_func.update(chunk)
            
            return hash_func.hexdigest()
        
        except (PermissionError, FileNotFoundError, OSError) as e:
            print(f"Error hashing {filepath}: {e}")
            return None
    
    def get_file_info(self, filepath):
        """
        Get comprehensive file information
        
        Returns:
            Dictionary with hash, size, modified time, etc.
        """
        try:
            stat = os.stat(filepath)
            file_hash = self.calculate_file_hash(filepath)
            
            if file_hash is None:
                return None
            
            return {
                'hash': file_hash,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'accessed': datetime.fromtimestamp(stat.st_atime).isoformat(),
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'permissions': oct(stat.st_mode)
            }
        
        except Exception as e:
            print(f"Error getting info for {filepath}: {e}")
            return None
    
    def discover_files(self, directory):
        """
        Recursively discover all files in directory
        
        Args:
            directory: Root directory to scan
        
        Returns:
            List of file paths
        """
        files = []
        
        try:
            for root, dirs, filenames in os.walk(directory):
                # Filter out ignored directories
                dirs[:] = [d for d in dirs if not self.should_ignore(os.path.join(root, d))]
                
                for filename in filenames:
                    filepath = os.path.join(root, filename)
                    
                    if not self.should_ignore(filepath):
                        files.append(filepath)
        
        except PermissionError as e:
            print(f"Permission denied: {e}")
        
        return files
    
    def scan_file(self, filepath):
        """
        Scan a single file (thread-safe)
        
        Returns:
            Tuple of (filepath, file_info) or None if error
        """
        file_info = self.get_file_info(filepath)
        
        if file_info:
            with self.lock:
                self.scanned_files += 1
                if self.progress_callback:
                    progress = (self.scanned_files / self.total_files) * 100
                    self.progress_callback(self.scanned_files, self.total_files, progress)
            
            return (filepath, file_info)
        
        return None
    
    def scan_directory(self, directory, progress_callback=None):
        """
        Scan entire directory with multi-threading
        
        Args:
            directory: Directory path to scan
            progress_callback: Function(current, total, percentage) for progress updates
        
        Returns:
            Dictionary mapping filepath to file info
        """
        if not os.path.exists(directory):
            raise ValueError(f"Directory does not exist: {directory}")
        
        if not os.path.isdir(directory):
            raise ValueError(f"Path is not a directory: {directory}")
        
        self.progress_callback = progress_callback
        self.scanned_files = 0
        
        # Discover all files first
        print(f"Discovering files in {directory}...")
        files = self.discover_files(directory)
        self.total_files = len(files)
        print(f"Found {self.total_files} files to scan")
        
        if self.total_files == 0:
            return {}
        
        # Scan files in parallel
        results = {}
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all scan tasks
            future_to_file = {
                executor.submit(self.scan_file, filepath): filepath 
                for filepath in files
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_file):
                result = future.result()
                if result:
                    filepath, file_info = result
                    results[filepath] = file_info
        
        print(f"Scan complete: {len(results)} files processed")
        return results
    
    def scan_single_file(self, filepath):
        """
        Scan a single file and return its info
        
        Args:
            filepath: Path to the file
        
        Returns:
            File info dictionary or None
        """
        if not os.path.exists(filepath):
            return None
        
        return self.get_file_info(filepath)
    
    def quick_hash(self, filepath):
        """
        Calculate a quick hash of file (first and last 8KB + size)
        Useful for quick integrity checks on large files
        
        Returns:
            Hash string or None
        """
        try:
            stat = os.stat(filepath)
            file_size = stat.st_size
            
            hash_func = hashlib.sha256()
            
            with open(filepath, 'rb') as f:
                # Hash first 8KB
                hash_func.update(f.read(8192))
                
                # If file is larger, hash last 8KB
                if file_size > 8192:
                    f.seek(-8192, 2)
                    hash_func.update(f.read(8192))
                
                # Include file size in hash
                hash_func.update(str(file_size).encode())
            
            return hash_func.hexdigest()
        
        except Exception as e:
            print(f"Error calculating quick hash for {filepath}: {e}")
            return None
    
    def verify_file_integrity(self, filepath, expected_hash):
        """
        Verify a file's integrity against an expected hash
        
        Returns:
            Boolean indicating if file matches expected hash
        """
        current_hash = self.calculate_file_hash(filepath)
        return current_hash == expected_hash if current_hash else False
    
    def get_scan_summary(self, results):
        """
        Generate summary statistics for a scan
        
        Args:
            results: Dictionary from scan_directory()
        
        Returns:
            Summary dictionary
        """
        total_size = sum(info['size'] for info in results.values())
        
        summary = {
            'total_files': len(results),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'total_size_gb': round(total_size / (1024 * 1024 * 1024), 2),
            'timestamp': datetime.now().isoformat()
        }
        
        return summary


def format_file_size(size_bytes):
    """Format file size in human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"
