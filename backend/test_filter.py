"""Test file filtering to diagnose the issue"""
import sqlite3
import sys

# Connect to database
conn = sqlite3.connect('file_monitor.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Test 1: Get all files
print("=" * 50)
print("TEST 1: Get all files")
print("=" * 50)
cursor.execute('SELECT filepath, status FROM monitored_files ORDER BY last_scanned DESC')
all_files = cursor.fetchall()
print(f"Total files in database: {len(all_files)}")

# Show status breakdown
status_counts = {}
for row in all_files:
    status = row['status']
    status_counts[status] = status_counts.get(status, 0) + 1
print(f"Status breakdown: {status_counts}")
print()

# Show first 5 files
print("First 5 files:")
for row in all_files[:5]:
    print(f"  - {row['filepath'][:50]:<50} | Status: {row['status']}")
print()

# Test 2: Filter by 'new'
print("=" * 50)
print("TEST 2: Filter by status = 'new'")
print("=" * 50)
cursor.execute("SELECT filepath, status FROM monitored_files WHERE status = ? ORDER BY last_scanned DESC", ('new',))
new_files = cursor.fetchall()
print(f"Files with status 'new': {len(new_files)}")
for row in new_files[:5]:
    print(f"  - {row['filepath'][:50]:<50} | Status: {row['status']}")
print()

# Test 3: Filter by 'modified'
print("=" * 50)
print("TEST 3: Filter by status = 'modified'")
print("=" * 50)
cursor.execute("SELECT filepath, status FROM monitored_files WHERE status = ? ORDER BY last_scanned DESC", ('modified',))
modified_files = cursor.fetchall()
print(f"Files with status 'modified': {len(modified_files)}")
for row in modified_files[:5]:
    print(f"  - {row['filepath'][:50]:<50} | Status: {row['status']}")
print()

# Test 4: Check for case sensitivity issues
print("=" * 50)
print("TEST 4: Check for case variations")
print("=" * 50)
cursor.execute("SELECT DISTINCT status FROM monitored_files")
distinct_statuses = [row['status'] for row in cursor.fetchall()]
print(f"Distinct status values in database: {distinct_statuses}")
print()

# Test 5: Show if there are NULL or empty statuses
cursor.execute("SELECT COUNT(*) FROM monitored_files WHERE status IS NULL OR status = ''")
null_count = cursor.fetchone()[0]
print(f"Files with NULL or empty status: {null_count}")

conn.close()
print()
print("=" * 50)
print("Test complete!")
print("=" * 50)
