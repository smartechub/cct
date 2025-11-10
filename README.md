# CCTV Live Dashboard (Hik-Connect)

A small Flask + APScheduler app you can deploy on Replit to:
- Show live online/offline status of your Hik-Connect devices
- Email alerts when a device goes **offline** and again when it comes **back online**
- Generate & email a full device report on a schedule (daily/weekly) or on-demand
- Import device list from Excel/CSV (Branch Name, Serial Number, Remark)

## Quick Start (Replit)
1. Create a new Replit -> "Import from ZIP" -> Upload the ZIP you downloaded.
2. Open **Secrets** in Replit and add:
   - `HIK_ACCOUNT` = your Hik-Connect username
   - `HIK_PASSWORD` = your Hik-Connect password (encrypted string from portal if required)
   - `SMTP_SERVER` = e.g. `mail.lightfinance.com`
   - `SMTP_PORT` = e.g. `587` or `465`
   - `SMTP_USER` = sender email address
   - `SMTP_PASSWORD` = SMTP password
   - `ALERT_TO` = comma separated email(s) to receive alerts
   - `ALERT_CC` = optional comma separated email(s)
   - `TIMEZONE` = e.g. `Asia/Kolkata`
3. Click **Run**. Replit will install dependencies and start the app on port 8000.
4. Open the webview (or the public URL).

## Upload Device List
- Use the **Upload** button on the dashboard to upload an Excel/CSV with columns:
  `Branch Name`, `Serial Number`, `Remark`
- The server stores devices in an SQLite DB (`data/app.db`).

## Scheduling Reports
- In the dashboard, set a schedule (daily/weekly) and a time.
- Reports are generated as PDF and emailed to the configured recipients.

## Notes & Security
- Configure secrets ONLY via Replit "Secrets". No hardcoding credentials.
- Keep your Replit private.
- If Hik-Connect rotates or changes APIs, update `hik_client.py` accordingly.
- This demo polls every 5 minutes by default (configurable).

## Local Run
```bash
pip install -r requirements.txt
export FLASK_ENV=development
python main.py
```
