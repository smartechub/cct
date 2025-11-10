import os
import sqlite3
from flask import Flask, render_template, request, jsonify, send_file
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import pytz
from dotenv import load_dotenv
import pandas as pd
from io import BytesIO
import traceback

from hik_client import HikConnectClient
from email_sender import EmailSender
from db import Database
from report_generator import ReportGenerator

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = Database()
scheduler = BackgroundScheduler()
hik_client = None
email_sender = None
report_gen = None

TIMEZONE = os.getenv('TIMEZONE', 'UTC')
tz = pytz.timezone(TIMEZONE)

device_status_cache = {}

def init_clients():
    global hik_client, email_sender, report_gen
    
    hik_account = os.getenv('HIK_ACCOUNT')
    hik_password = os.getenv('HIK_PASSWORD')
    
    print("="*80)
    print("CCTV Dashboard - Initialization")
    print("="*80)
    
    if hik_account and hik_password:
        print("✓ Hik-Connect credentials found")
        try:
            hik_client = HikConnectClient(hik_account, hik_password)
            print("✓ Hik-Connect client initialized successfully")
        except Exception as e:
            print(f"✗ Hik-Connect client initialization failed: {e}")
    else:
        print("✗ Hik-Connect credentials not configured!")
        print("  Please add the following secrets in Replit:")
        print("  - HIK_ACCOUNT: Your Hik-Connect username")
        print("  - HIK_PASSWORD: Your Hik-Connect password")
        print("  Then restart the app.")
    
    smtp_server = os.getenv('SMTP_SERVER')
    smtp_port = os.getenv('SMTP_PORT', '587')
    smtp_user = os.getenv('SMTP_USER')
    smtp_password = os.getenv('SMTP_PASSWORD')
    alert_to = os.getenv('ALERT_TO', '')
    alert_cc = os.getenv('ALERT_CC', '')
    
    if smtp_server and smtp_user and smtp_password:
        print("✓ Email configuration found")
        email_sender = EmailSender(
            smtp_server,
            int(smtp_port),
            smtp_user,
            smtp_password,
            alert_to.split(',') if alert_to else [],
            alert_cc.split(',') if alert_cc else []
        )
        print("✓ Email sender initialized")
    else:
        print("✗ Email configuration incomplete")
        print("  Email alerts and reports will not be sent")
    
    report_gen = ReportGenerator()
    print("✓ Report generator initialized")
    print("="*80)

def check_devices():
    global device_status_cache
    
    if not hik_client:
        print("Hik-Connect client not initialized")
        return
    
    devices = db.get_all_devices()
    
    for device in devices:
        serial = device['serial_number']
        try:
            is_online = hik_client.check_device_status(serial)
            previous_status = device_status_cache.get(serial)
            
            db.update_device_status(serial, is_online)
            
            if previous_status is not None and previous_status != is_online:
                if email_sender:
                    if is_online:
                        email_sender.send_online_alert(device)
                    else:
                        email_sender.send_offline_alert(device)
            
            device_status_cache[serial] = is_online
            
        except Exception as e:
            print(f"Error checking device {serial}: {str(e)}")
            traceback.print_exc()

def generate_and_send_report():
    if not email_sender or not report_gen:
        print("Email sender or report generator not initialized")
        return
    
    try:
        devices = db.get_all_devices()
        pdf_buffer = report_gen.generate_pdf_report(devices)
        email_sender.send_report(pdf_buffer)
        print(f"Report generated and sent at {datetime.now(tz)}")
    except Exception as e:
        print(f"Error generating/sending report: {str(e)}")
        traceback.print_exc()

@app.route('/')
def index():
    devices = db.get_all_devices()
    schedule_config = db.get_schedule_config()
    return render_template('dashboard.html', devices=devices, schedule=schedule_config)

@app.route('/api/devices', methods=['GET'])
def get_devices():
    devices = db.get_all_devices()
    return jsonify(devices)

@app.route('/api/status', methods=['GET'])
def get_status():
    hik_account = os.getenv('HIK_ACCOUNT')
    hik_password = os.getenv('HIK_PASSWORD')
    smtp_server = os.getenv('SMTP_SERVER')
    
    return jsonify({
        'hik_client_initialized': hik_client is not None,
        'email_sender_initialized': email_sender is not None,
        'credentials_configured': bool(hik_account and hik_password),
        'smtp_configured': bool(smtp_server),
        'hik_account': 'Set' if hik_account else 'Not set',
        'hik_password': 'Set' if hik_password else 'Not set',
        'smtp_server': smtp_server or 'Not set'
    })

@app.route('/api/upload', methods=['POST'])
def upload_devices():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if not file.filename or file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        if file.filename.endswith('.xlsx') or file.filename.endswith('.xls'):
            df = pd.read_excel(file)
        else:
            df = pd.read_csv(file)
        
        required_cols = ['Branch Name', 'Serial Number', 'Remark']
        if not all(col in df.columns for col in required_cols):
            return jsonify({'error': f'Missing required columns: {required_cols}'}), 400
        
        count = 0
        for _, row in df.iterrows():
            remark_value = row.get('Remark', '')
            db.add_device(
                str(row['Branch Name']),
                str(row['Serial Number']),
                str(remark_value) if remark_value else ''
            )
            count += 1
        
        return jsonify({'message': f'Successfully uploaded {count} devices'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sync-devices', methods=['POST'])
def sync_devices():
    if not hik_client:
        return jsonify({
            'error': 'Hik-Connect credentials not configured',
            'message': 'Please add HIK_ACCOUNT and HIK_PASSWORD to Replit Secrets and restart the app.',
            'instructions': [
                '1. Click "Secrets" in the left sidebar (lock icon)',
                '2. Add HIK_ACCOUNT with your Hik-Connect username',
                '3. Add HIK_PASSWORD with your Hik-Connect password',
                '4. Click "Stop" then "Run" to restart the app'
            ]
        }), 400
    
    try:
        api_devices = hik_client.get_device_list()
        
        if not api_devices:
            return jsonify({'error': 'No devices found in Hik-Connect account'}), 404
        
        count = 0
        for device in api_devices:
            serial = device.get('subSerial', device.get('deviceSerial', ''))
            name = device.get('name', device.get('deviceName', 'Unknown'))
            device_type = device.get('deviceType', '')
            
            if serial:
                db.add_device(
                    branch_name=name,
                    serial_number=serial,
                    remark=device_type
                )
                count += 1
        
        return jsonify({'message': f'Successfully synced {count} devices from Hik-Connect API'})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Sync failed: {str(e)}'}), 500

@app.route('/api/check-now', methods=['POST'])
def check_now():
    try:
        check_devices()
        return jsonify({'message': 'Device check completed'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/report-now', methods=['POST'])
def report_now():
    try:
        generate_and_send_report()
        return jsonify({'message': 'Report generated and sent'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/schedule', methods=['POST'])
def set_schedule():
    data = request.json
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    frequency = data.get('frequency')
    time_str = data.get('time')
    day_of_week = data.get('day_of_week')
    
    if not frequency or not time_str:
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        db.save_schedule_config(frequency, time_str, day_of_week)
        
        scheduler.remove_all_jobs()
        
        if frequency == 'daily':
            hour, minute = map(int, time_str.split(':'))
            scheduler.add_job(
                generate_and_send_report,
                CronTrigger(hour=hour, minute=minute, timezone=tz),
                id='report_job'
            )
        elif frequency == 'weekly':
            hour, minute = map(int, time_str.split(':'))
            scheduler.add_job(
                generate_and_send_report,
                CronTrigger(day_of_week=int(day_of_week), hour=hour, minute=minute, timezone=tz),
                id='report_job'
            )
        
        return jsonify({'message': 'Schedule updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete-device/<serial>', methods=['DELETE'])
def delete_device(serial):
    try:
        db.delete_device(serial)
        return jsonify({'message': 'Device deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    init_clients()
    db.init_db()
    
    scheduler.add_job(
        check_devices,
        'interval',
        minutes=5,
        id='device_check_job'
    )
    
    schedule_config = db.get_schedule_config()
    if schedule_config:
        try:
            frequency = schedule_config['frequency']
            time_str = schedule_config['time']
            day_of_week = schedule_config.get('day_of_week')
            
            if frequency == 'daily':
                hour, minute = map(int, time_str.split(':'))
                scheduler.add_job(
                    generate_and_send_report,
                    CronTrigger(hour=hour, minute=minute, timezone=tz),
                    id='report_job'
                )
            elif frequency == 'weekly':
                hour, minute = map(int, time_str.split(':'))
                scheduler.add_job(
                    generate_and_send_report,
                    CronTrigger(day_of_week=int(day_of_week), hour=hour, minute=minute, timezone=tz),
                    id='report_job'
                )
        except Exception as e:
            print(f"Error loading saved schedule: {str(e)}")
    
    scheduler.start()
    
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
