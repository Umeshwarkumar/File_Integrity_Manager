"""
Comprehensive Test Script for File Integrity Monitor
Tests all major features and bug fixes
"""

import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_database():
    """Test database initialization and queries"""
    print("\n" + "="*60)
    print("TEST 1: Database Functionality")
    print("="*60)
    
    try:
        from database import Database
        db = Database()
        print("✓ Database initialized successfully")
        
        # Test user operations
        users = db.get_all_users()
        print(f"✓ Found {len(users)} user(s) in database")
        
        # Test file filtering
        all_files = db.get_files_by_status()
        print(f"✓ Total files in database: {len(all_files)}")
        
        # Test status breakdown
        status_counts = {}
        for row in all_files:
            status = row['status'] or 'unknown'
            status_counts[status] = status_counts.get(status, 0) + 1
        
        print("✓ Status breakdown:")
        for status, count in status_counts.items():
            print(f"  - {status}: {count}")
        
        return True
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_encryption():
    """Test encryption functionality"""
    print("\n" + "="*60)
    print("TEST 2: Encryption")
    print("="*60)
    
    try:
        from encryption import get_encryption_manager
        enc = get_encryption_manager()
        print("✓ Encryption manager initialized")
        
        # Test encryption/decryption
        test_data = "Hello, World! This is a test."
        encrypted = enc.encrypt_string(test_data)
        print(f"✓ Data encrypted ({len(encrypted)} bytes)")
        
        decrypted = enc.decrypt_string(encrypted)
        print(f"✓ Data decrypted ({len(decrypted)} bytes)")
        
        if decrypted == test_data:
            print("✓ Encryption/Decryption successful - data matches!")
        else:
            print("✗ Decrypted data doesn't match original")
            return False
        
        return True
    except Exception as e:
        print(f"✗ Encryption test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gdrive():
    """Test Google Drive manager"""
    print("\n" + "="*60)
    print("TEST 3: Google Drive Manager")
    print("="*60)
    
    try:
        from gdrive_manager import GoogleDriveManager
        gdrive = GoogleDriveManager()
        print("✓ Google Drive manager initialized")
        
        print(f"✓ Credentials path: {gdrive.credentials_path}")
        print(f"✓ Token path: {gdrive.token_path}")
        print(f"✓ Credentials file exists: {os.path.exists(gdrive.credentials_path)}")
        print(f"✓ Token file exists: {os.path.exists(gdrive.token_path)}")
        print(f"✓ Currently authorized: {gdrive.is_authorized()}")
        
        if gdrive.is_authorized():
            storage_info = gdrive.get_storage_info()
            if storage_info:
                print(f"✓ Connected to: {storage_info['user_email']}")
                print(f"✓ Free space: {storage_info['free_space'] / (1024**3):.2f} GB")
            else:
                print("⚠ Could not retrieve storage info")
        
        return True
    except Exception as e:
        print(f"✗ Google Drive test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scanner():
    """Test file scanner"""
    print("\n" + "="*60)
    print("TEST 4: File Scanner")
    print("="*60)
    
    try:
        from scanner import FileScanner
        scanner = FileScanner()
        print("✓ File scanner initialized")
        
        # Test hash calculation on this file
        test_file = __file__
        file_hash = scanner.calculate_file_hash(test_file)
        print(f"✓ Calculated hash for test file: {file_hash[:16]}...")
        
        # Test file info
        info = scanner.get_file_info(test_file)
        if info:
            print(f"✓ File size: {info['size']} bytes")
            print(f"✓ File hash: {info['hash'][:16]}...")
        else:
            print("✗ Failed to get file info")
            return False
        
        return True
    except Exception as e:
        print(f"✗ Scanner test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_monitor():
    """Test file monitor"""
    print("\n" + "="*60)
    print("TEST 5: File Monitor")
    print("="*60)
    
    try:
        from database import Database
        from gdrive_manager import GoogleDriveManager
        from monitor import FileIntegrityMonitor
        
        db = Database()
        gdrive = GoogleDriveManager()
        monitor = FileIntegrityMonitor(db, gdrive)
        print("✓ File monitor initialized")
        
        # Test status retrieval
        status = monitor.get_current_status()
        print(f"✓ Monitoring active: {status['is_monitoring']}")
        print(f"✓ Target directory: {status['target_directory']}")
        print(f"✓ Modified files: {len(status.get('modified_files', []))}")
        print(f"✓ New files: {len(status.get('new_files', []))}")
        print(f"✓ Deleted files: {len(status.get('deleted_files', []))}")
        
        return True
    except Exception as e:
        print(f"✗ Monitor test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("FILE INTEGRITY MONITOR - COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    results = {
        'Database': test_database(),
        'Encryption': test_encryption(),
        'Google Drive': test_gdrive(),
        'Scanner': test_scanner(),
        'Monitor': test_monitor()
    }
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for test_name, passed_test in results.items():
        status = "✓ PASSED" if passed_test else "✗ FAILED"
        print(f"{test_name:20} {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
