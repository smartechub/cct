# CCTV Live Dashboard (Hik-Connect)

## Overview
A Flask-based web application for monitoring Hik-Connect CCTV devices in real-time. The system provides:
- Live online/offline status monitoring
- Email alerts for status changes
- Scheduled PDF reports
- Device management via Excel/CSV upload

## Project Structure
```
.
├── main.py                 # Flask application entry point
├── hik_client.py          # Hik-Connect API client
├── db.py                  # SQLite database management
├── email_sender.py        # Email notification handler
├── report_generator.py    # PDF report generation
├── templates/
│   └── dashboard.html     # Main dashboard UI
├── static/
│   ├── css/style.css      # Stylesheet
│   └── js/app.js          # Frontend JavaScript
└── data/
    └── app.db             # SQLite database (auto-created)
```

## Technology Stack
- **Backend**: Flask 3.0.0, APScheduler 3.10.4
- **Database**: SQLite3
- **API Client**: requests 2.31.0
- **Email**: smtplib (standard library)
- **Reports**: ReportLab 4.0.7
- **Data Processing**: pandas 2.1.3, openpyxl 3.1.2

## Features
1. **Device Monitoring**: Polls Hik-Connect API every 5 minutes
2. **Status Alerts**: Sends emails when devices go offline/online
3. **Scheduled Reports**: Daily or weekly PDF reports via email
4. **Device Management**: Upload devices via Excel/CSV
5. **Real-time Dashboard**: Auto-refreshes every 30 seconds

## Required Secrets
Configure these in Replit Secrets:
- `HIK_ACCOUNT`: Hik-Connect username
- `HIK_PASSWORD`: Hik-Connect password
- `SMTP_SERVER`: Email server (e.g., mail.lightfinance.com)
- `SMTP_PORT`: SMTP port (587 or 465)
- `SMTP_USER`: Sender email address
- `SMTP_PASSWORD`: SMTP password
- `ALERT_TO`: Comma-separated recipient emails
- `ALERT_CC`: (Optional) CC recipients
- `TIMEZONE`: Timezone (e.g., Asia/Kolkata, UTC)

## Recent Changes
- 2025-11-10: Initial project setup from GitHub import
- Created complete Flask application with all modules
- Configured for Replit deployment on port 5000

## Notes
- App runs on 0.0.0.0:5000 for Replit compatibility
- Device check interval: 5 minutes (configurable in main.py)
- Database stored in data/app.db
- Frontend auto-refreshes device status every 30 seconds
