// ===== APPLICATION STATE =====
// Auto-detect API base URL (works for localhost and network access)
const API_BASE = `${window.location.protocol}//${window.location.host}/api`;
const SOCKET_URL = `${window.location.protocol}//${window.location.host}`;
let socket = null;
let currentUser = null;
let refreshInterval = null;
let currentFileFilter = null; // Track current file filter

// ===== UTILITY FUNCTIONS =====

// Show toast notification
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    
    toast.innerHTML = `
        <i class="fas ${icons[type]} toast-icon"></i>
        <span class="toast-message">${escapeHtml(message)}</span>
    `;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideInLeft 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}

// Show loading overlay
function showLoading(text = 'Processing...') {
    const overlay = document.getElementById('loading-overlay');
    overlay.querySelector('.loading-text').textContent = text;
    overlay.classList.remove('hidden');
}

// Hide loading overlay
function hideLoading() {
    document.getElementById('loading-overlay').classList.add('hidden');
}

// Format date
function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleString();
}

// Format file size
function formatFileSize(bytes) {
    if (!bytes) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let size = bytes;
    let unitIndex = 0;
    
    while (size >= 1024 && unitIndex < units.length - 1) {
        size /= 1024;
        unitIndex++;
    }
    
    return `${size.toFixed(2)} ${units[unitIndex]}`;
}

// HTML escape to prevent XSS
function escapeHtml(unsafe) {
    if (!unsafe) return '';
    return unsafe
        .toString()
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// API request helper
async function apiRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        });
        
        const data = await response.json();
        
        // Handle 401 - session expired
        if (response.status === 401) {
            if (currentUser) {
                showToast('Session expired. Please login again.', 'warning');
                setTimeout(() => {
                    logout();
                }, 1500);
            }
            throw new Error('Authentication required');
        }
        
        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }
        
        return data;
    } catch (error) {
        console.error('API Error:', error);
        if (error.message !== 'Authentication required') {
            showToast(error.message, 'error');
        }
        throw error;
    }
}

// ===== AUTHENTICATION =====

// Check authentication status
async function checkAuth() {
    try {
        const data = await apiRequest('/auth/status');
        
        if (data.authenticated) {
            currentUser = data.user;
            showDashboard();
            initializeWebSocket();
            startSessionKeepAlive();  // Start session keepalive
            loadDashboardData();
        } else {
            showLogin();
        }
    } catch (error) {
        showLogin();
    }
}

// Show login page
function showLogin() {
    document.getElementById('login-page').classList.add('active');
    document.getElementById('dashboard-page').classList.remove('active');
    document.body.classList.remove('role-admin', 'role-standard');
}

// Show dashboard
function showDashboard() {
    document.getElementById('login-page').classList.remove('active');
    document.getElementById('dashboard-page').classList.add('active');
    
    // Set user info
    document.getElementById('user-name').textContent = currentUser.username;
    document.getElementById('user-role').textContent = currentUser.role;
    
    // Show/hide admin elements
    if (currentUser.role === 'admin') {
        document.body.classList.add('role-admin');
    } else {
        document.body.classList.add('role-standard');
    }
}

// Handle login
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    const btn = e.target.querySelector('.btn-login');
    btn.querySelector('.btn-text').classList.add('hidden');
    btn.querySelector('.btn-loader').classList.remove('hidden');
    btn.disabled = true;
    
    try {
        const data = await apiRequest('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
        
        if (data.success) {
            currentUser = data.user;
            showToast('Login successful!', 'success');
            showDashboard();
            initializeWebSocket();
            startSessionKeepAlive();  // Start session keepalive
            loadDashboardData();
        }
    } catch (error) {
        // Error already shown by apiRequest
    } finally {
        btn.querySelector('.btn-text').classList.remove('hidden');
        btn.querySelector('.btn-loader').classList.add('hidden');
        btn.disabled = false;
    }
});

// Handle logout
document.getElementById('logout-btn').addEventListener('click', async () => {
    logout();
});

async function logout() {
    try {
        await apiRequest('/auth/logout', { method: 'POST' });
        
        if (socket) {
            socket.disconnect();
        }
        
        stopSessionKeepAlive();  // Stop session keepalive
        if (refreshInterval) {
            clearInterval(refreshInterval);
        }
        
        showToast('Logged out successfully', 'info');
        showLogin();
    } catch (error) {
        // Error handled by apiRequest
    }
}

// Toggle password visibility
document.querySelectorAll('.toggle-password').forEach(btn => {
    btn.addEventListener('click', () => {
        const input = btn.previousElementSibling;
        if (input.type === 'password') {
            input.type = 'text';
            btn.classList.replace('fa-eye', 'fa-eye-slash');
        } else {
            input.type = 'password';
            btn.classList.replace('fa-eye-slash', 'fa-eye');
        }
    });
});

// ===== WEBSOCKET =====

function initializeWebSocket() {
    socket = io(SOCKET_URL);
    
    socket.on('connect', () => {
        console.log('✓ WebSocket connected');
    });
    
    socket.on('disconnect', () => {
        console.log('✗ WebSocket disconnected');
    });
    
    socket.on('scan_progress', (data) => {
        console.log('📊 Scan progress:', data.percentage + '%');
        updateProgress(data);
    });
    
    socket.on('status_update', (data) => {
        console.log('📢 Status:', data.message);
        showToast(data.message, 'info');
        // Immediate data refresh
        Promise.all([loadDashboardData(), loadFilesData()]);
    });
    
    socket.on('baseline_complete', (data) => {
        console.log('✅ Baseline complete:', data.total_files, 'files');
        showToast(`Baseline scan complete: ${data.total_files} files`, 'success');
        
        // Immediate refresh
        Promise.all([
            loadDashboardData(),
            loadFilesData()
        ]);
    });
    
    socket.on('scan_complete', (data) => {
        console.log('✅ Scan complete:', data);
        const summary = data.summary || data; // Handle both old and new format
        showToast(`Scan complete: ${summary.total_files} files processed`, 'success');
        
        // Immediate parallel refresh
        Promise.all([
            loadDashboardData(),
            loadFilesData(),
            document.querySelector('.nav-item[data-tab="cloud"]')?.classList.contains('active') ? loadCloudStorageData() : Promise.resolve()
        ]).then(() => console.log('✓ UI refreshed'));
        
        hideProgress();
    });
    
    socket.on('files_changed', (data) => {
        console.log('🔄 Files changed:', data.type, '-', data.count, 'file(s)');
        
        // Force immediate refresh
        Promise.all([
            loadDashboardData(),
            loadFilesData()
        ]).then(() => console.log('✓ UI refreshed after file change'));
    });
    
    socket.on('backup_complete', (data) => {
        showToast(`Backup complete: ${data.filepath}`, 'success');
        
        // Immediate parallel refresh
        Promise.all([
            loadFilesData(),
            loadDashboardData(),
            document.querySelector('.nav-item[data-tab="cloud"]')?.classList.contains('active') ? loadCloudStorageData() : Promise.resolve()
        ]);
    });
    
    socket.on('restore_complete', (data) => {
        showToast(`Restore complete: ${data.filepath}`, 'success');
        
        // Immediate parallel refresh
        Promise.all([
            loadFilesData(),
            loadDashboardData(),
            document.querySelector('.nav-item[data-tab="cloud"]')?.classList.contains('active') ? loadCloudStorageData() : Promise.resolve()
        ]);
    });
    
    socket.on('conflict_resolved', (data) => {
        showToast(`Conflict resolved: ${data.action} - ${data.filepath}`, 'success');
        
        // Immediate parallel refresh
        Promise.all([
            loadFilesData(),
            loadDashboardData(),
            document.querySelector('.nav-item[data-tab="cloud"]')?.classList.contains('active') ? loadCloudStorageData() : Promise.resolve()
        ]);
    });
}

// ===== TAB NAVIGATION =====

document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => {
        const tab = item.dataset.tab;
        
        // Update nav items
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        
        // Update tab content
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        document.getElementById(`tab-${tab}`).classList.add('active');
        
        // Load tab-specific data
        switch (tab) {
            case 'overview':
                loadDashboardData();
                break;
            case 'files':
                loadFilesData();
                break;
            case 'alerts':
                loadAlertsData();
                break;
            case 'users':
                loadUsersData();
                break;
            case 'logs':
                loadLogsData();
                break;
            case 'cloud':
                loadCloudStorageData();
                break;
            case 'settings':
                loadSettingsData();
                break;
        }
    });
});

// ===== NAVIGATE TO FILES TAB WITH FILTER =====

function navigateToFiles(filter = 'all') {
    // Switch to Files tab
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    document.querySelector('[data-tab="files"]').classList.add('active');
    
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-files').classList.add('active');
    
    // Set the active filter button
    document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
    const filterBtn = document.querySelector(`[data-status="${filter}"]`);
    if (filterBtn) {
        filterBtn.classList.add('active');
    }
    
    // Set current filter and load files
    const filterValue = (filter === 'all' || !filter) ? null : filter;
    currentFileFilter = filterValue;
    
    // Load all files then apply filter
    loadFilesData(filterValue);
}

// ===== NAVIGATE TO OVERVIEW TAB =====

function navigateToOverview() {
    // Switch to Overview tab
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    document.querySelector('[data-tab="overview"]').classList.add('active');
    
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-overview').classList.add('active');
    
    // Load overview data
    loadDashboardData();
}

// ===== DASHBOARD DATA =====

async function loadDashboardData() {
    try {
        const [statusData, statsData] = await Promise.all([
            apiRequest('/monitor/status'),
            apiRequest('/stats')
        ]);
        
        console.log('📊 Dashboard data:', statusData.status.statistics);
        
        // Update stats cards
        const stats = statusData.status.statistics;
        document.getElementById('total-files').textContent = stats.total_files || 0;
        document.getElementById('modified-files').textContent = stats.file_status?.modified || 0;
        document.getElementById('new-files').textContent = stats.file_status?.new || 0;
        document.getElementById('deleted-files').textContent = stats.file_status?.deleted || 0;
        
        // Update integrity score
        const integrity = statusData.integrity_score;
        updateIntegrityScore(integrity);
        
        // Update alert count
        document.getElementById('alert-count').textContent = stats.unread_alerts || 0;
        
        // Load recent activity
        loadRecentActivity(statsData.scan_history);
        
    } catch (error) {
        console.error('Failed to load dashboard data:', error);
    }
}

function updateIntegrityScore(integrity) {
    const scoreValue = document.getElementById('integrity-score');
    const gradeValue = document.getElementById('integrity-grade');
    const message = document.getElementById('integrity-message');
    const circle = document.getElementById('score-circle');
    
    scoreValue.textContent = integrity.score;
    gradeValue.textContent = integrity.grade;
    message.textContent = integrity.message;
    
    // Update breakdown
    document.getElementById('unchanged-count').textContent = integrity.details.unchanged;
    document.getElementById('modified-count').textContent = integrity.details.modified;
    document.getElementById('deleted-count').textContent = integrity.details.deleted;
    
    // Animate circle
    const circumference = 2 * Math.PI * 90;
    const offset = circumference - (integrity.score / 100) * circumference;
    circle.style.strokeDashoffset = offset;
    
    // Change color based on score
    let color = '#10b981'; // Green
    if (integrity.score < 70) color = '#ef4444'; // Red
    else if (integrity.score < 85) color = '#f59e0b'; // Orange
    
    circle.style.stroke = color;
}

function loadRecentActivity(scanHistory) {
    const activityList = document.getElementById('recent-activity');
    
    if (!scanHistory || scanHistory.length === 0) {
        activityList.innerHTML = '<p style="color: rgba(255,255,255,0.5); text-align: center;">No recent activity</p>';
        return;
    }
    
    activityList.innerHTML = scanHistory.slice(0, 5).map(scan => `
        <div class="activity-item">
            <div class="activity-item-header">
                <span class="activity-action">
                    <i class="fas fa-${scan.scan_type === 'baseline' ? 'database' : 'sync'}"></i>
                    ${scan.scan_type === 'baseline' ? 'Baseline Scan' : 'Integrity Scan'}
                </span>
                <span class="activity-time">${formatDate(scan.started_at)}</span>
            </div>
            <div class="activity-details">
                Files: ${scan.total_files || 0} | Modified: ${scan.modified_files || 0} | 
                New: ${scan.new_files || 0} | Deleted: ${scan.deleted_files || 0}
            </div>
        </div>
    `).join('');
}

// Update progress bar
function updateProgress(data) {
    const progressSection = document.getElementById('scan-progress');
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    
    progressSection.classList.remove('hidden');
    progressFill.style.width = `${data.percentage}%`;
    progressText.textContent = `${data.percentage}%`;
}

function hideProgress() {
    setTimeout(() => {
        document.getElementById('scan-progress').classList.add('hidden');
    }, 2000);
}

// ===== MONITORING CONTROLS =====

document.getElementById('scan-now-btn')?.addEventListener('click', async () => {
    showLoading('Starting scan...');
    
    try {
        const data = await apiRequest('/monitor/scan', { method: 'POST' });
        
        if (data.success) {
            showToast('Scan completed successfully', 'success');
            // Refresh all data after scan
            await Promise.all([
                loadDashboardData(),
                loadFilesData(),
                document.querySelector('.nav-item[data-tab="alerts"]')?.classList.contains('active') ? loadAlertsData() : Promise.resolve()
            ]);
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
});

document.getElementById('monitoring-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const directory = document.getElementById('target-directory').value;
    const interval = parseInt(document.getElementById('scan-interval').value);
    const ignorePatterns = document.getElementById('ignore-patterns').value
        .split('\n')
        .filter(p => p.trim());
    
    showLoading('Starting monitoring...');
    
    try {
        const data = await apiRequest('/monitor/start', {
            method: 'POST',
            body: JSON.stringify({ directory, interval, ignore_patterns: ignorePatterns })
        });
        
        if (data.success) {
            showToast('Monitoring started successfully', 'success');
            loadDashboardData();
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
});

document.getElementById('stop-monitoring-btn')?.addEventListener('click', async () => {
    try {
        const data = await apiRequest('/monitor/stop', { method: 'POST' });
        
        if (data.success) {
            showToast('Monitoring stopped', 'info');
        }
    } catch (error) {
        // Error handled
    }
});

// ===== FILES TAB =====

// Store all files for client-side filtering
let allFilesCache = [];

// Update filter count badges
function updateFilterCounts(statusCounts) {
    const total = Object.values(statusCounts).reduce((sum, count) => sum + count, 0);
    
    document.getElementById('count-all').textContent = total;
    document.getElementById('count-new').textContent = statusCounts['new'] || 0;
    document.getElementById('count-modified').textContent = statusCounts['modified'] || 0;
    document.getElementById('count-deleted').textContent = statusCounts['deleted'] || 0;
    document.getElementById('count-unchanged').textContent = statusCounts['unchanged'] || 0;
}

async function loadFilesData(status = undefined) {
    // Update current filter ONLY if explicitly provided
    // This preserves the filter during auto-refresh
    if (status !== undefined) {
        currentFileFilter = status;
    }
    const filterToUse = currentFileFilter;
    
    try {
        // ALWAYS fetch ALL files from server
        const endpoint = '/files';
        const data = await apiRequest(endpoint);
        
        // Cache all files
        if (data.files) {
            allFilesCache = data.files;
        }
        
        console.log(`📁 Total files fetched: ${allFilesCache.length}`);
        
        // CLIENT-SIDE FILTERING
        let filteredFiles = allFilesCache;
        
        if (filterToUse && filterToUse !== 'all') {
            filteredFiles = allFilesCache.filter(file => {
                return file.status && file.status.toLowerCase() === filterToUse.toLowerCase();
            });
            console.log(`� Filtered to ${filteredFiles.length} files with status: ${filterToUse}`);
        } else {
            console.log(`📋 Showing all ${filteredFiles.length} files`);
        }
        
        // Show status breakdown
        if (allFilesCache.length > 0) {
            const statusCounts = {};
            allFilesCache.forEach(f => {
                const s = f.status || 'unknown';
                statusCounts[s] = (statusCounts[s] || 0) + 1;
            });
            console.log('   Status breakdown:', statusCounts);
            
            // Update filter count badges
            updateFilterCounts(statusCounts);
        } else {
            // Reset all counts to 0
            updateFilterCounts({});
        }
        
        const tbody = document.getElementById('files-tbody');
        
        // Display filtered files
        displayFiles(filteredFiles, tbody);
        
    } catch (error) {
        console.error('Failed to load files:', error);
    }
}

// Display files in the table
function displayFiles(files, tbody) {
    if (!files || files.length === 0) {
        // Check if monitoring is configured
        apiRequest('/monitor/status').then(statusData => {
            if (!statusData.configured) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="5" style="text-align: center; padding: 2rem;">
                            <div style="max-width: 500px; margin: 0 auto; text-align: left;">
                                <i class="fas fa-info-circle" style="font-size: 2rem; color: #60a5fa; display: block; text-align: center; margin-bottom: 1rem;"></i>
                                <h3 style="color: #fff; margin-bottom: 0.5rem; text-align: center;">No Files Being Monitored</h3>
                                <p style="color: rgba(255,255,255,0.7); margin-bottom: 1rem; text-align: center;">
                                    To start monitoring files, please configure a directory in the Settings tab.
                                </p>
                                <ol style="color: rgba(255,255,255,0.8); line-height: 1.8;">
                                    <li>Go to the <strong>Settings</strong> tab</li>
                                    <li>Enter a <strong>Target Directory</strong> to monitor (e.g., C:\\MyFiles)</li>
                                    <li>Set the <strong>Scan Interval</strong> (how often to check for changes)</li>
                                    <li>Optionally add patterns to ignore (e.g., *.tmp, *.log)</li>
                                    <li>Click <strong>"Start Monitoring"</strong></li>
                                </ol>
                                <p style="color: rgba(255,255,255,0.6); margin-top: 1rem; font-size: 0.9rem; text-align: center;">
                                    <i class="fas fa-lightbulb"></i> The initial scan may take time depending on directory size.
                                </p>
                            </div>
                        </td>
                    </tr>
                `;
            } else {
                // Show filter-specific empty state
                const filterName = (currentFileFilter || 'selected').toUpperCase();
                const filterEmoji = {
                    'new': '📄',
                    'modified': '✏️',
                    'deleted': '🗑️',
                    'unchanged': '✅'
                }[currentFileFilter] || '📁';
                
                tbody.innerHTML = `
                    <tr>
                        <td colspan="5" style="text-align: center; padding: 2rem;">
                            <div style="max-width: 400px; margin: 0 auto;">
                                <div style="font-size: 3rem; margin-bottom: 1rem;">${filterEmoji}</div>
                                <h3 style="color: #fff; margin-bottom: 0.5rem;">No ${filterName} Files</h3>
                                <p style="color: rgba(255,255,255,0.6); font-size: 0.9rem;">
                                    ${currentFileFilter === 'new' ? 'No new files have been detected since the last scan.' : ''}
                                    ${currentFileFilter === 'modified' ? 'No files have been modified since the last scan.' : ''}
                                    ${currentFileFilter === 'deleted' ? 'No files have been deleted.' : ''}
                                    ${currentFileFilter === 'unchanged' ? 'No files remain unchanged.' : ''}
                                </p>
                                <p style="color: rgba(255,255,255,0.4); font-size: 0.85rem; margin-top: 1rem;">
                                    <i class="fas fa-sync-alt"></i> Files are scanned automatically every ${escapeHtml(String(window.scanInterval || 5))} seconds
                                </p>
                            </div>
                        </td>
                    </tr>
                `;
            }
        }).catch(() => {
            tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: rgba(255,255,255,0.5);">
                No files found with the selected filter
            </td></tr>`;
        });
        return;
    }
    
    // Render files
    tbody.innerHTML = files.map(file => {
        // Escape filepath for use in onclick attributes
        const escapedPath = file.filepath.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
        // Escape for HTML display
        const safeFilepath = escapeHtml(file.filepath);
        const displayPath = file.filepath.length > 50 ? escapeHtml(file.filepath.substring(0, 50)) + '...' : safeFilepath;
        
        return `
        <tr>
            <td title="${safeFilepath}">${displayPath}</td>
            <td><span class="status-badge status-${escapeHtml(file.status)}">${escapeHtml(file.status.toUpperCase())}</span></td>
            <td>${formatFileSize(file.file_size)}</td>
            <td>${formatDate(file.last_scanned)}</td>
            <td class="admin-only">
                ${file.is_backed_up ? 
                    `<button class="btn-icon" onclick="restoreFile('${escapedPath}', '${escapeHtml(file.gdrive_file_id)}')" title="Restore">
                        <i class="fas fa-undo"></i>
                    </button>` :
                    `<button class="btn-icon" onclick="backupFile('${escapedPath}')" title="Backup">
                        <i class="fas fa-cloud-upload-alt"></i>
                    </button>`
                }
                <button class="btn-icon" onclick="verifyFile('${escapedPath}')" title="Verify">
                    <i class="fas fa-shield-alt"></i>
                </button>
            </td>
        </tr>
    `;
    }).join('');
}

// File filter buttons - CLIENT-SIDE FILTERING
document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        e.preventDefault();
        
        // Update active button
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Get filter value
        const status = btn.dataset.status;
        const filterValue = (status === 'all' || !status) ? null : status;
        
        console.log(`🔘 Filter clicked: "${status}" → Filtering for: ${filterValue || 'all'}`);
        
        // Apply filter
        currentFileFilter = filterValue;
        
        // Re-filter and display from cache
        const tbody = document.getElementById('files-tbody');
        let filteredFiles = allFilesCache;
        
        if (filterValue) {
            filteredFiles = allFilesCache.filter(file => {
                return file.status && file.status.toLowerCase() === filterValue.toLowerCase();
            });
            console.log(`✅ Showing ${filteredFiles.length} of ${allFilesCache.length} files (status=${filterValue})`);
        } else {
            console.log(`✅ Showing all ${filteredFiles.length} files`);
        }
        
        displayFiles(filteredFiles, tbody);
    });
});

// File actions
window.backupFile = async function(filepath) {
    showLoading('Backing up file...');
    try {
        const data = await apiRequest('/gdrive/backup', {
            method: 'POST',
            body: JSON.stringify({ filepath })
        });
        
        if (data.success) {
            showToast('File backed up successfully', 'success');
            // Immediate refresh with alerts
            await Promise.all([
                loadFilesData(),
                loadDashboardData(),
                document.querySelector('.nav-item[data-tab="alerts"]')?.classList.contains('active') ? loadAlertsData() : Promise.resolve()
            ]);
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
};

window.restoreFile = async function(filepath, fileId) {
    if (!confirm(`Restore ${filepath}? This will overwrite the current file.`)) {
        return;
    }
    
    showLoading('Restoring file...');
    try {
        const data = await apiRequest('/gdrive/restore', {
            method: 'POST',
            body: JSON.stringify({ filepath, file_id: fileId })
        });
        
        if (data.success) {
            showToast('File restored successfully', 'success');
            // Immediate refresh with alerts
            await Promise.all([
                loadFilesData(),
                loadDashboardData(),
                document.querySelector('.nav-item[data-tab="alerts"]')?.classList.contains('active') ? loadAlertsData() : Promise.resolve()
            ]);
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
};

window.verifyFile = async function(filepath) {
    showLoading('Verifying file...');
    try {
        const data = await apiRequest('/files/verify', {
            method: 'POST',
            body: JSON.stringify({ filepath })
        });
        
        if (data.result.status === 'unchanged') {
            showToast('File integrity verified ✓', 'success');
        } else {
            showToast(`File status: ${data.result.status}`, 'warning');
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
};

// ===== ALERTS TAB =====

// Update alert badge count
function updateAlertBadge(count) {
    const badge = document.getElementById('alert-count');
    if (badge) {
        badge.textContent = count || 0;
        if (count > 0) {
            badge.style.display = 'inline-block';
        } else {
            badge.style.display = 'none';
        }
    }
}

// Mark individual alert as read
window.markAlertRead = async function(alertId) {
    try {
        const data = await apiRequest(`/alerts/${alertId}/read`, {
            method: 'POST'
        });
        
        if (data.success) {
            // Get current unread count and decrease by 1
            const badge = document.getElementById('alert-count');
            const currentCount = parseInt(badge.textContent) || 0;
            updateAlertBadge(Math.max(0, currentCount - 1));
            
            // Reload alerts to show updated status
            loadAlertsData();
            // Refresh dashboard stats
            loadDashboardData();
        }
    } catch (error) {
        console.error('Failed to mark alert as read:', error);
    }
};

async function loadAlertsData() {
    // Safety check: Only load if alerts tab is active
    const alertsTab = document.getElementById('tab-alerts');
    if (!alertsTab || !alertsTab.classList.contains('active')) {
        return;
    }
    
    try {
        const data = await apiRequest('/alerts');
        const alertsList = document.getElementById('alerts-list');
        
        if (!data.alerts || data.alerts.length === 0) {
            alertsList.innerHTML = '<p style="text-align: center; color: rgba(255,255,255,0.5); padding: 2rem;">No alerts</p>';
            updateAlertBadge(0);
            return;
        }
        
        // Count unread alerts
        const unreadCount = data.alerts.filter(alert => !alert.is_read).length;
        updateAlertBadge(unreadCount);
        
        alertsList.innerHTML = data.alerts.map(alert => `
            <div class="alert-item glass-effect severity-${escapeHtml(alert.severity)} ${alert.is_read ? 'read' : 'unread'}" 
                 onclick="markAlertRead(${alert.id})" 
                 style="cursor: pointer; opacity: ${alert.is_read ? '0.6' : '1'};"
                 title="${alert.is_read ? 'Already read' : 'Click to mark as read'}">
                <div class="alert-header">
                    <span class="alert-type">
                        <i class="fas fa-${alert.severity === 'critical' ? 'skull-crossbones' : 'exclamation-triangle'}"></i>
                        ${escapeHtml(alert.alert_type.replace(/_/g, ' '))}
                        ${!alert.is_read ? '<span style="margin-left: 0.5rem; background: #ef4444; padding: 0.15rem 0.5rem; border-radius: 10px; font-size: 0.75rem;">NEW</span>' : ''}
                    </span>
                    <span class="alert-time">${formatDate(alert.timestamp)}</span>
                </div>
                <div class="alert-message">${escapeHtml(alert.message)}</div>
                ${alert.filepath ? `<div style="font-size: 0.85rem; color: rgba(255,255,255,0.6); margin-top: 0.5rem;">
                    <i class="fas fa-file"></i> ${escapeHtml(alert.filepath)}
                </div>` : ''}
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Failed to load alerts:', error);
    }
}

document.getElementById('mark-all-read')?.addEventListener('click', async () => {
    try {
        const data = await apiRequest('/alerts/mark-all-read', {
            method: 'POST'
        });
        
        if (data.success) {
            showToast('All alerts marked as read', 'success');
            // Update badge immediately
            updateAlertBadge(0);
            // Reload alerts
            loadAlertsData();
            // Refresh dashboard stats
            loadDashboardData();
        }
    } catch (error) {
        console.error('Failed to mark all alerts as read:', error);
    }
});

// ===== USERS TAB =====

async function loadUsersData() {
    // Safety check: Only load if users tab is active
    const usersTab = document.getElementById('tab-users');
    if (!usersTab || !usersTab.classList.contains('active')) {
        return;
    }
    
    try {
        const data = await apiRequest('/users');
        const usersGrid = document.getElementById('users-grid');
        
        usersGrid.innerHTML = data.users.map(user => `
            <div class="settings-card glass-effect">
                <div style="display: flex; justify-content: space-between; align-items: start;">
                    <div>
                        <h3 style="margin-bottom: 0.5rem;">
                            <i class="fas fa-user"></i> ${escapeHtml(user.username)}
                        </h3>
                        <p style="color: rgba(255,255,255,0.7); font-size: 0.9rem;">
                            <span class="status-badge status-${user.role === 'admin' ? 'modified' : 'unchanged'}">
                                ${escapeHtml(user.role.toUpperCase())}
                            </span>
                        </p>
                        <p style="color: rgba(255,255,255,0.6); font-size: 0.85rem; margin-top: 0.5rem;">
                            ${escapeHtml(user.email || 'No email')}
                        </p>
                        <p style="color: rgba(255,255,255,0.5); font-size: 0.8rem;">
                            Created: ${formatDate(user.created_at)}
                        </p>
                        <p style="color: rgba(255,255,255,0.5); font-size: 0.8rem;">
                            Last login: ${formatDate(user.last_login)}
                        </p>
                    </div>
                    ${user.id !== 1 ? `
                        <button class="btn-icon" onclick="deleteUser(${user.id}, '${escapeHtml(user.username).replace(/'/g, "\\'")}')" title="Delete User">
                            <i class="fas fa-trash"></i>
                        </button>
                    ` : ''}
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Failed to load users:', error);
    }
}

document.getElementById('add-user-btn')?.addEventListener('click', () => {
    document.getElementById('add-user-modal').classList.add('active');
});

document.querySelectorAll('.modal-close').forEach(btn => {
    btn.addEventListener('click', () => {
        btn.closest('.modal').classList.remove('active');
    });
});

document.getElementById('add-user-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const userData = Object.fromEntries(formData);
    
    try {
        const data = await apiRequest('/users', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
        
        if (data.success) {
            showToast('User created successfully', 'success');
            document.getElementById('add-user-modal').classList.remove('active');
            e.target.reset();
            loadUsersData();
        }
    } catch (error) {
        // Error handled
    }
});

window.deleteUser = async function(userId, username) {
    if (!confirm(`Delete user "${username}"?`)) {
        return;
    }
    
    try {
        const data = await apiRequest(`/users/${userId}`, { method: 'DELETE' });
        
        if (data.success) {
            showToast('User deleted successfully', 'success');
            loadUsersData();
        }
    } catch (error) {
        // Error handled
    }
};

// ===== AUDIT LOGS TAB =====

async function loadLogsData() {
    // Safety check: Only load if logs tab is active
    const logsTab = document.getElementById('tab-logs');
    if (!logsTab || !logsTab.classList.contains('active')) {
        return;
    }
    
    try {
        const data = await apiRequest('/logs?limit=100');
        const tbody = document.getElementById('logs-tbody');
        
        if (!data.logs || data.logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: rgba(255,255,255,0.5);">No logs found</td></tr>';
            return;
        }
        
        tbody.innerHTML = data.logs.map(log => `
            <tr>
                <td>${formatDate(log.timestamp)}</td>
                <td>${escapeHtml(log.username)}</td>
                <td><span class="status-badge status-unchanged">${escapeHtml(log.action)}</span></td>
                <td>${escapeHtml(log.details) || 'N/A'}</td>
                <td><span class="status-badge status-${log.severity === 'critical' ? 'deleted' : log.severity === 'warning' ? 'modified' : 'unchanged'}">
                    ${escapeHtml(log.severity).toUpperCase()}
                </span></td>
            </tr>
        `).join('');
        
    } catch (error) {
        console.error('Failed to load logs:', error);
    }
}

document.getElementById('export-logs-btn')?.addEventListener('click', async () => {
    window.open(`${API_BASE}/logs/export`, '_blank');
    showToast('Exporting audit logs...', 'info');
});

// ===== CLOUD STORAGE TAB =====

async function loadCloudStorageData() {
    // Safety check: Only load if cloud tab is active
    const cloudTab = document.getElementById('tab-cloud');
    if (!cloudTab || !cloudTab.classList.contains('active')) {
        return;
    }
    
    try {
        const [statusData, conflictsData] = await Promise.all([
            apiRequest('/gdrive/status'),
            apiRequest('/gdrive/deleted-conflicts')
        ]);
        
        // Update auto-backup toggle
        const autoBackupToggle = document.getElementById('auto-backup-toggle');
        if (autoBackupToggle) {
            autoBackupToggle.checked = statusData.auto_backup_enabled || false;
        }
        
        // Update storage info
        if (statusData.storage_info) {
            const info = statusData.storage_info;
            document.getElementById('cloud-space-used').textContent = formatFileSize(info.used_space);
            document.getElementById('cloud-space-available').textContent = formatFileSize(info.total_space - info.used_space);
        }
        
        // Update conflicts list
        const conflictsList = document.getElementById('conflicts-list');
        const conflictCount = document.getElementById('conflict-count');
        
        if (conflictsData.files && conflictsData.files.length > 0) {
            conflictCount.textContent = conflictsData.files.length;
            conflictCount.style.display = 'inline-block';
            
            conflictsList.innerHTML = conflictsData.files.map(file => `
                <div class="conflict-item glass-effect" style="padding: 1rem; margin-bottom: 1rem; border-left: 4px solid #f59e0b;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <div style="font-weight: 600; margin-bottom: 0.5rem;">
                                <i class="fas fa-file"></i> ${escapeHtml(file.filepath)}
                            </div>
                            <div style="font-size: 0.9rem; color: rgba(255,255,255,0.7);">
                                Size: ${formatFileSize(file.file_size)} | 
                                Last seen: ${formatDate(file.last_scanned)}
                            </div>
                        </div>
                        <div style="display: flex; gap: 0.5rem;">
                            <button class="btn btn-sm btn-success" onclick="resolveConflict('${escapeHtml(file.filepath).replace(/\\/g, '\\\\')}', '${escapeHtml(file.gdrive_file_id)}', 'restore')" title="Restore from cloud">
                                <i class="fas fa-undo"></i> Restore
                            </button>
                            <button class="btn btn-sm btn-danger" onclick="resolveConflict('${escapeHtml(file.filepath).replace(/\\/g, '\\\\')}', '${escapeHtml(file.gdrive_file_id)}', 'delete')" title="Delete from cloud">
                                <i class="fas fa-trash"></i> Delete
                            </button>
                        </div>
                    </div>
                </div>
            `).join('');
        } else {
            conflictCount.style.display = 'none';
            conflictsList.innerHTML = `
                <div style="text-align: center; padding: 2rem; color: rgba(255,255,255,0.5);">
                    <i class="fas fa-check-circle" style="font-size: 3rem; margin-bottom: 1rem;"></i>
                    <p>No deletion conflicts found. All good!</p>
                </div>
            `;
        }
        
        // Get total backed up files count
        const filesData = await apiRequest('/files');
        if (filesData.files) {
            const backedUpCount = filesData.files.filter(f => f.is_backed_up).length;
            document.getElementById('cloud-total-files').textContent = backedUpCount;
        }
        
    } catch (error) {
        console.error('Failed to load cloud storage data:', error);
    }
}

// Auto-backup toggle handler
document.getElementById('auto-backup-toggle')?.addEventListener('change', async (e) => {
    const enabled = e.target.checked;
    
    try {
        const data = await apiRequest('/gdrive/auto-backup', {
            method: 'POST',
            body: JSON.stringify({ enabled })
        });
        
        if (data.success) {
            showToast(`Auto-backup ${enabled ? 'enabled' : 'disabled'}`, 'success');
        }
    } catch (error) {
        // Revert toggle on error
        e.target.checked = !enabled;
    }
});

// Resolve deletion conflict
window.resolveConflict = async function(filepath, fileId, action) {
    const actionText = action === 'restore' ? 'restore this file from cloud' : 'permanently delete this file from cloud';
    
    if (!confirm(`Are you sure you want to ${actionText}?\n\nFile: ${filepath}`)) {
        return;
    }
    
    showLoading(`${action === 'restore' ? 'Restoring' : 'Deleting'} file...`);
    
    try {
        const data = await apiRequest('/gdrive/resolve-conflict', {
            method: 'POST',
            body: JSON.stringify({
                filepath,
                file_id: fileId,
                action
            })
        });
        
        if (data.success) {
            showToast(
                action === 'restore' ? 'File restored successfully!' : 'File deleted from cloud',
                'success'
            );
            // Immediate parallel refresh
            await Promise.all([
                document.querySelector('.nav-item[data-tab="cloud"]')?.classList.contains('active') ? loadCloudStorageData() : Promise.resolve(),
                loadFilesData(),
                loadDashboardData()
            ]);
        }
    } catch (error) {
        // Error handled by apiRequest
    } finally {
        hideLoading();
    }
};

// ===== SETTINGS TAB =====

async function loadSettingsData() {
    // Safety check: Only load if settings tab is active
    const settingsTab = document.getElementById('tab-settings');
    if (!settingsTab || !settingsTab.classList.contains('active')) {
        return;
    }
    
    try {
        const gdriveData = await apiRequest('/gdrive/status');
        
        const authStatus = document.getElementById('gdrive-auth-status');
        const authorizeBtn = document.getElementById('authorize-gdrive-btn');
        const resetBtn = document.getElementById('reset-gdrive-btn');
        
        if (gdriveData.authorized) {
            authStatus.textContent = 'Authorized ✓';
            authStatus.style.color = '#10b981';
            authorizeBtn.style.display = 'none';
            resetBtn.style.display = 'inline-block';
        } else {
            authStatus.textContent = 'Not Authorized';
            authStatus.style.color = '#ef4444';
            authorizeBtn.style.display = 'inline-block';
            resetBtn.style.display = 'none';
        }
        
        if (gdriveData.storage_info) {
            const info = gdriveData.storage_info;
            document.getElementById('storage-used').textContent = formatFileSize(info.used_space);
            document.getElementById('storage-total').textContent = formatFileSize(info.total_space);
            
            const percentage = (info.used_space / info.total_space) * 100;
            document.getElementById('storage-fill').style.width = `${percentage}%`;
            document.getElementById('gdrive-storage-info').classList.remove('hidden');
        } else {
            document.getElementById('gdrive-storage-info').classList.add('hidden');
        }
        
    } catch (error) {
        console.error('Failed to load settings:', error);
    }
}

document.getElementById('authorize-gdrive-btn')?.addEventListener('click', async () => {
    showLoading('Starting Google Drive authorization...');
    
    try {
        const data = await apiRequest('/gdrive/authorize', { method: 'POST' });
        
        if (data.success) {
            showToast(data.message || 'Please complete authorization in the browser window that opened.', 'info');
            
            // Listen for authorization completion
            socket.on('gdrive_authorized', (result) => {
                hideLoading();
                if (result.success) {
                    showToast('Google Drive authorized successfully!', 'success');
                    loadSettingsData();
                } else {
                    showToast(`Authorization failed: ${result.error || 'Unknown error'}`, 'error');
                }
            });
        }
    } catch (error) {
        hideLoading();
        // Error handled
    }
});

// Reset Google Drive authorization
document.getElementById('reset-gdrive-btn')?.addEventListener('click', async () => {
    if (!confirm('Are you sure you want to reset Google Drive authorization? You will need to re-authorize.')) {
        return;
    }
    
    showLoading('Resetting authorization...');
    
    try {
        const data = await apiRequest('/gdrive/reset', { method: 'POST' });
        
        if (data.success) {
            showToast('Authorization reset successfully. Please authorize again.', 'success');
            loadSettingsData();
        }
    } catch (error) {
        // Error handled
    } finally {
        hideLoading();
    }
});

// Download local backup
document.getElementById('download-backup-btn')?.addEventListener('click', async () => {
    const includeUnchanged = document.getElementById('include-unchanged').checked;
    const progressDiv = document.getElementById('backup-progress');
    const progressFill = document.getElementById('backup-progress-fill');
    const progressText = document.getElementById('backup-progress-text');
    
    showLoading('Creating backup...');
    progressDiv.style.display = 'block';
    
    try {
        const response = await fetch(`${API_BASE}/backup/download`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include',
            body: JSON.stringify({ include_unchanged: includeUnchanged })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to create backup');
        }
        
        // Get filename from Content-Disposition header
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = 'backup.zip';
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
            if (filenameMatch && filenameMatch[1]) {
                filename = filenameMatch[1].replace(/['"]/g, '');
            }
        }
        
        // Download the file
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        showToast('Backup downloaded successfully!', 'success');
        
        // Animate progress complete
        progressFill.style.width = '100%';
        progressText.textContent = '100%';
        
        setTimeout(() => {
            progressDiv.style.display = 'none';
            progressFill.style.width = '0%';
            progressText.textContent = '0%';
        }, 2000);
        
    } catch (error) {
        showToast(error.message || 'Failed to download backup', 'error');
        progressDiv.style.display = 'none';
    } finally {
        hideLoading();
    }
});

// ===== AUTO-REFRESH =====

// Session keepalive - refresh every 5 minutes
let sessionKeepAlive = null;

function startSessionKeepAlive() {
    sessionKeepAlive = setInterval(async () => {
        if (currentUser) {
            try {
                await fetch(`${API_BASE}/auth/status`, { credentials: 'include' });
            } catch (error) {
                console.error('Session keepalive failed:', error);
            }
        }
    }, 300000); // 5 minutes
}

function stopSessionKeepAlive() {
    if (sessionKeepAlive) {
        clearInterval(sessionKeepAlive);
        sessionKeepAlive = null;
    }
}

function startAutoRefresh() {
    refreshInterval = setInterval(() => {
        const activeTab = document.querySelector('.nav-item.active')?.dataset.tab;
        
        console.log(`🔄 Auto-refresh: ${activeTab} tab`);
        
        switch (activeTab) {
            case 'overview':
                loadDashboardData();
                break;
            case 'files':
                loadFilesData();
                break;
            case 'alerts':
                loadAlertsData();
                break;
            case 'cloud':
                loadCloudStorageData();
                break;
        }
    }, 2000); // Refresh every 2 seconds (ultra-fast updates)
}

// ===== INITIALIZATION =====

document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    startAutoRefresh();
});
