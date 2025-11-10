function showNotification(message, type = 'success') {
    const notification = document.getElementById('notification');
    notification.textContent = message;
    notification.className = `notification ${type}`;
    notification.style.display = 'block';
    
    setTimeout(() => {
        notification.style.display = 'none';
    }, 3000);
}

function updateStats() {
    const rows = document.querySelectorAll('#devices-tbody tr');
    let online = 0;
    let offline = 0;
    
    rows.forEach(row => {
        const badge = row.querySelector('.status-badge');
        if (badge && badge.textContent.includes('Online')) {
            online++;
        } else {
            offline++;
        }
    });
    
    document.getElementById('online-count').textContent = online;
    document.getElementById('offline-count').textContent = offline;
    document.getElementById('total-count').textContent = rows.length;
}

async function syncDevices() {
    if (!confirm('This will fetch all devices from your Hik-Connect account and add them to the dashboard. Continue?')) {
        return;
    }
    
    try {
        showNotification('Syncing devices from Hik-Connect...', 'success');
        const response = await fetch('/api/sync-devices', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
            setTimeout(() => location.reload(), 2000);
        } else {
            showNotification(data.error || 'Sync failed', 'error');
        }
    } catch (error) {
        showNotification('Sync failed: ' + error.message, 'error');
    }
}

function uploadFile() {
    document.getElementById('file-input').click();
}

async function handleFileUpload() {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    
    if (!file) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
            setTimeout(() => location.reload(), 1500);
        } else {
            showNotification(data.error || 'Upload failed', 'error');
        }
    } catch (error) {
        showNotification('Upload failed: ' + error.message, 'error');
    }
    
    fileInput.value = '';
}

async function checkNow() {
    try {
        showNotification('Checking devices...', 'success');
        const response = await fetch('/api/check-now', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
            setTimeout(() => location.reload(), 2000);
        } else {
            showNotification(data.error || 'Check failed', 'error');
        }
    } catch (error) {
        showNotification('Check failed: ' + error.message, 'error');
    }
}

async function reportNow() {
    try {
        showNotification('Generating and sending report...', 'success');
        const response = await fetch('/api/report-now', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
        } else {
            showNotification(data.error || 'Report generation failed', 'error');
        }
    } catch (error) {
        showNotification('Report failed: ' + error.message, 'error');
    }
}

function showScheduleModal() {
    document.getElementById('schedule-modal').style.display = 'block';
}

function closeScheduleModal() {
    document.getElementById('schedule-modal').style.display = 'none';
}

function toggleDayOfWeek() {
    const frequency = document.getElementById('frequency').value;
    const dayGroup = document.getElementById('day-of-week-group');
    
    if (frequency === 'weekly') {
        dayGroup.style.display = 'block';
    } else {
        dayGroup.style.display = 'none';
    }
}

async function saveSchedule(event) {
    event.preventDefault();
    
    const frequency = document.getElementById('frequency').value;
    const time = document.getElementById('time').value;
    const dayOfWeek = document.getElementById('day-of-week').value;
    
    const payload = {
        frequency: frequency,
        time: time
    };
    
    if (frequency === 'weekly') {
        payload.day_of_week = dayOfWeek;
    }
    
    try {
        const response = await fetch('/api/schedule', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
            closeScheduleModal();
            updateScheduleDisplay(payload);
        } else {
            showNotification(data.error || 'Schedule update failed', 'error');
        }
    } catch (error) {
        showNotification('Schedule update failed: ' + error.message, 'error');
    }
}

function updateScheduleDisplay(schedule) {
    if (!schedule || !schedule.frequency) return;
    
    const scheduleInfo = document.getElementById('schedule-info');
    const scheduleText = document.getElementById('schedule-text');
    
    let text = '';
    if (schedule.frequency === 'daily') {
        text = `Daily at ${schedule.time}`;
    } else if (schedule.frequency === 'weekly') {
        const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
        text = `Weekly on ${days[schedule.day_of_week]} at ${schedule.time}`;
    }
    
    scheduleText.textContent = text;
    scheduleInfo.style.display = 'block';
}

async function deleteDevice(serial) {
    if (!confirm('Are you sure you want to delete this device?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/delete-device/${serial}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification(data.message, 'success');
            const row = document.querySelector(`tr[data-serial="${serial}"]`);
            if (row) {
                row.remove();
                updateStats();
            }
        } else {
            showNotification(data.error || 'Delete failed', 'error');
        }
    } catch (error) {
        showNotification('Delete failed: ' + error.message, 'error');
    }
}

window.onclick = function(event) {
    const modal = document.getElementById('schedule-modal');
    if (event.target === modal) {
        closeScheduleModal();
    }
}

fetch('/api/status')
    .then(response => response.json())
    .then(status => {
        const warning = document.getElementById('credentials-warning');
        if (!status.credentials_configured && warning) {
            warning.style.display = 'block';
        }
    })
    .catch(error => console.error('Error checking status:', error));

setInterval(() => {
    fetch('/api/devices')
        .then(response => response.json())
        .then(devices => {
            const tbody = document.getElementById('devices-tbody');
            devices.forEach(device => {
                const row = document.querySelector(`tr[data-serial="${device.serial_number}"]`);
                if (row) {
                    const statusCell = row.querySelector('.status-badge');
                    const newStatus = device.is_online ? '🟢 Online' : '🔴 Offline';
                    const newClass = device.is_online ? 'online' : 'offline';
                    
                    if (statusCell.textContent !== newStatus) {
                        statusCell.textContent = newStatus;
                        statusCell.className = `status-badge ${newClass}`;
                    }
                    
                    const cells = row.querySelectorAll('td');
                    if (cells.length > 4) {
                        cells[4].textContent = device.last_checked || 'Never';
                    }
                }
            });
            updateStats();
        })
        .catch(error => console.error('Error refreshing devices:', error));
}, 30000);
