#!/usr/bin/env python3
"""
Hik-Connect CCTV Report (using devices/list API)
- Reads Branch Name + Serial from Excel
- Logs into Hik-Connect
- Fetches device list using paginated API
- Matches with all Excel data (Not Found if not in API) and generates a coloured PDF report
- Enhanced debugging to diagnose 'Not Found' issue
- Extracts offline device report with remarks and sends email
- Remarks: Default "-" for Online devices, Excel remark for others if available

WARNING: This version includes HARDCODED TEST CREDENTIALS for quick testing ONLY.
         DO NOT use in production or commit to version control!
         In real environments, always use environment variables.
"""

import os
import sys
import time
from datetime import datetime, timedelta
import pandas as pd
import requests
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ---------------- CONFIG ----------------
HIK_LOGIN_URL = "https://www.hik-connect.com/v3/users/login/v6"
HIK_DEVICE_LIST_URL = "https://www.hik-connect.com/v3/hcweb/devices/list"

# For TESTING PURPOSES ONLY: Hardcoded defaults (replace with your test account)
# REMOVE or override with env vars in production!
ACCOUNT = os.getenv("HIK_ACCOUNT", "light_rajasthan")
PASSWORD = os.getenv("HIK_PASSWORD", "tz7jHgGWWbEdAKvYbl78XbkAdyHoto64zmGwLmamczEbZWYtrZn8ibbAOdJ8kObrdwz8K8ac8+tUMYPMBx4ezUWaINzWYzhjN8VbK9J1P39ievtGtRPQIy73b9xnSxs1XYQLjCYFogC8gD9JgA4iPLXw7JFxf1ZfWB1OMj5s4oMn+cq1KN5d3TiVAEM3IWTS5ewWE8XnIf/QVhvoLmQYoHCyGV2m9KhrWJG1FRKxTxjROsAT0YHWscm+WGuG6bBjNjZQzeg/HN9ppfhCXgUcJeWZzCZSVIr1h3l/BWArnOpmPVVHhbEzIILgJ4GY/Bz/MKt0QLh4dooojI0apkLROg==")

if not ACCOUNT or not PASSWORD:
    sys.exit("ERROR: Set HIK_ACCOUNT and HIK_PASSWORD environment variables (or use the test defaults).")

CUSTOMNO = "1000002"
FEATURECODE = "f0778a92eb09c76139747987a4b83cf8"
CLIENTTYPE = "48"
CLIENTSOURCE = "0"

EXCEL_FILE = "cctv_devices.xlsx"
OUTPUT_PDF = f"CCTV_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
PAGE_SIZE = 300  # Increased to fetch all in one call if possible
LOGO_FILE = "logo.png"  # Placeholder, replace with actual logo file path

# Email configuration
SMTP_SERVER = "mail.lightfinance.com"  # Replace with your SMTP server
SMTP_PORT = 465
SMTP_USER = os.getenv("SMTP_USER", "no_reply@lightfinance.com")  # Replace with your email
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "L!m@F#N6261")  # Use app password for Gmail
TO_EMAIL = "Smitkumar.patel@lightfinance.com"
CC_EMAIL = "Smitkumar.patel@lightfinance.com"

# ---------------- HELPERS ----------------
def timestamp_to_str(ts_ms: int) -> str:
    """Convert millisecond epoch to readable string or '-'."""
    if not ts_ms:
        return "-"
    try:
        return datetime.fromtimestamp(ts_ms / 1000).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "-"

# ---------------- LOGIN ----------------
def login_get_session(account: str, password: str) -> str:
    headers = {
        "accept": "application/json, text/plain, */*",
        "content-type": "application/x-www-form-urlencoded",
        "appid": "Hik-Connect-Portal",
        "clientsource": CLIENTSOURCE,
        "clienttype": CLIENTTYPE,
        "customno": CUSTOMNO,
        "featurecode": FEATURECODE,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    }
    payload = {
        "checkSign": "false",
        "cuName": "d2Vi",
        "account": account,
        "password": password,
        "imageCode": ""
    }
    try:
        r = requests.post(HIK_LOGIN_URL, headers=headers, data=payload, timeout=20)
        r.raise_for_status()
        j = r.json()
        print(f"Login Response: {j}")
        sessionid = (
            j.get("loginSession", {}).get("sessionId")
            or j.get("data", {}).get("token")
            or j.get("sessionid")
        )
        if not sessionid:
            raise ValueError(f"Session ID not found in login response: {j}")
        print(f"Extracted Session ID: {sessionid}")
        return sessionid
    except requests.RequestException as e:
        print(f"Login failed: {e}")
        raise

# ---------------- FETCH DEVICE LIST ----------------
def fetch_device_list(sessionid: str, offset: int = 0, limit: int = PAGE_SIZE) -> list[dict]:
    """Fetch a page of devices from the API."""
    headers = {
        "accept": "application/json, text/plain, */*",
        "clientsource": CLIENTSOURCE,
        "clienttype": CLIENTTYPE,
        "customno": CUSTOMNO,
        "featurecode": FEATURECODE,
        "sessionid": sessionid,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "accept-language": "en-US,en;q=0.9",
        "cache-control": "max-age=0",
        "if-modified-since": "0",
        "priority": "u=1, i",
        "referer": "https://www.hik-connect.com/views/main/index.html",
        "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "withcredentials": "true"
    }
    params = {
        "limit": limit,
        "offset": offset
    }
    try:
        r = requests.get(HIK_DEVICE_LIST_URL, headers=headers, params=params, timeout=15)
        r.raise_for_status()
        json_resp = r.json()
        print(f"API Response (offset {offset}): {json_resp}")
        return json_resp.get("data", {}).get("data", [])
    except requests.HTTPError as e:
        print(f"HTTP Error at offset {offset}: {e}")
        if r.status_code == 401:
            raise requests.HTTPError("401 – session expired")
        return []
    except requests.RequestException as e:
        print(f"Request failed at offset {offset}: {e}")
        return []

def fetch_all_devices(sessionid: str) -> dict[str, dict]:
    """Fetch all devices by paginating through the API and return a map {subSerial: device}."""
    all_devices = {}
    offset = 0
    while True:
        devices = fetch_device_list(sessionid, offset)
        if not devices:
            break
        for dev in devices:
            all_devices[dev.get("subSerial")] = dev
        offset += PAGE_SIZE
        time.sleep(1)  # Avoid rate limiting
    return all_devices

# ---------------- PDF GENERATION ----------------
def generate_pdf(device_data: list[dict], output_path: str):
    # Use current system time
    current_time = datetime.now()
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )
    elements = []
    styles = getSampleStyleSheet()

    # Add logo at top left with left alignment
    if os.path.isfile(LOGO_FILE):
        logo = Image(LOGO_FILE, width=100, height=50, hAlign="LEFT")
        elements.append(logo)
        elements.append(Spacer(1, 10))

    # Centered header
    header_style = ParagraphStyle(
        name="CenteredHeader",
        parent=styles["Heading1"],
        alignment=TA_CENTER
    )
    elements.append(Paragraph("CCTV Device Status Report", header_style))

    # Meta with current system time in IST
    elements.append(Paragraph(
        f"Generated on: {current_time.strftime('%Y-%m-%d %H:%M:%S')} IST",
        ParagraphStyle(name="meta", fontSize=9, alignment=TA_LEFT)
    ))
    elements.append(Spacer(1, 12))

    # Table data with "Remark" from Excel or "-"
    table_data = [["S.No", "Branch Name", "Serial Number", "Status", "Remark"]]
    for i, d in enumerate(device_data, start=1):
        table_data.append([i, d["branch"], d["serial"], d["status"], d["last_seen"]])

    # Narrow table with reduced column widths
    col_widths = [30, 120, 120, 60, 150]
    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
    ])

    for row_idx, row in enumerate(table_data[1:], start=1):
        status = str(row[3]).lower()
        if status == "online":
            bg = colors.HexColor("#DFF2E1")
            txt = colors.HexColor("#1A7F2A")
        elif status == "offline":
            bg = colors.HexColor("#F8D7DA")
            txt = colors.HexColor("#8B1A21")
        else:  # Not Found / unknown
            bg = colors.HexColor("#FFF3CD")
            txt = colors.HexColor("#856404")

        tbl_style.add("BACKGROUND", (3, row_idx), (3, row_idx), bg)
        tbl_style.add("TEXTCOLOR", (3, row_idx), (3, row_idx), txt)

    table.setStyle(tbl_style)
    elements.append(table)

    doc.build(elements)
    print(f"PDF generated: {output_path}")

# ---------------- EMAIL FUNCTION ----------------
def send_email(subject, body, to_email, cc_email, attachment_path):
    msg = MIMEMultipart()
    msg['From'] = SMTP_USER
    msg['To'] = to_email
    msg['Cc'] = cc_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'plain'))

    with open(attachment_path, 'rb') as attachment:
        part = MIMEText(attachment.read(), 'pdf')
        part.add_header('Content-Disposition', 'attachment', filename=os.path.basename(attachment_path))
        msg.attach(part)

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        print("Email sent successfully!")
    except Exception as e:
        print(f"Failed to send email: {e}")

# ---------------- MAIN ----------------
def main():
    # ---- 1. Read Excel -------------------------------------------------
    print(f"Reading Excel file '{EXCEL_FILE}' ...")
    if not os.path.isfile(EXCEL_FILE):
        sys.exit(f"File not found: {EXCEL_FILE}")

    df = pd.read_excel(EXCEL_FILE)
    df.columns = [c.strip() for c in df.columns]

    required = {"Branch Name", "Serial Number", "Remark"}
    if not required.issubset(df.columns):
        sys.exit(f"Excel must contain columns {required}. Found: {list(df.columns)}")

    df["Serial Number"] = df["Serial Number"].astype(str).str.strip()
    branches = df.to_dict(orient="records")
    print(f"Loaded {len(branches)} devices from Excel.")

    # ---- 2. Login ------------------------------------------------------
    print("Logging into Hik-Connect ...")
    try:
        sessionid = login_get_session(ACCOUNT, PASSWORD)
        print("Login successful.")
    except Exception as e:
        sys.exit(f"Login failed: {e}")

    # ---- 3. Fetch all devices as map -----------------------------------
    print("Fetching device list from Hik-Connect...")
    try:
        device_map = fetch_all_devices(sessionid)
        print(f"Fetched {len(device_map)} devices from API.")
    except Exception as e:
        sys.exit(f"Failed to fetch devices: {e}")

    # ---- 4. Build full list from Excel, with status from API if available ----
    device_data = []
    offline_data = []
    for rec in branches:
        serial = rec["Serial Number"]
        info = device_map.get(serial, None)
        if info:
            raw_status = info.get("status", 0)  # 1 = Online, 2 = Offline
            status = "Online" if raw_status == 1 else "Offline" if raw_status == 2 else "Not Found"
            last_seen = "-" if status == "Online" else rec["Remark"] if pd.notna(rec["Remark"]) else "-"
        else:
            status = "Not Found"
            last_seen = rec["Remark"] if pd.notna(rec["Remark"]) else "-"

        device_data.append({
            "branch": rec["Branch Name"],
            "serial": serial,
            "status": status,
            "last_seen": last_seen
        })
        if status.lower() in ["offline", "not found"]:
            offline_data.append({
                "branch": rec["Branch Name"],
                "status": status,
                "last_seen": last_seen
            })

    # ---- 5. Generate PDF ------------------------------------------------
    generate_pdf(device_data, OUTPUT_PDF)

    # ---- 6. Prepare and Send Email for Offline Devices -----------------
    if offline_data:
        # Build email body
        table_rows = "\n".join([f"{d['branch']}\t{d['status']}\t{d['last_seen']}" for d in offline_data])
        email_body = f"""Dear Branch Team,

Please find below the CCTV status of your branches; please check your internet cable if any issue persists; and please contact the IT team.

कृपया अपनी शाखाओं की सीसीटीवी स्थिति नीचे देखें; कृपया अपना इंटरनेट केबल जांचें; यदि समस्या बनी रहती है तो आईटी टीम से संपर्क करें।

કૃપા કરીને તમારી શાખાઓની સીસીટીવી સ્થિતિ નીચે શોધો; કૃપા કરીને તમારી ઇન્ટરનેટ કેબલ તપાસો; જો સમસ્યા ચાલુ રહે તો કૃપા કરીને IT ટીમનો સંપર્ક કરો.

Dear RM's,
The CCTV cameras at the following branches are showing as offline; please coordinate with your branch BMs to resolve the issue as soon as possible.
निम्नलिखित शाखाओं के सीसीटीवी कैमरे ऑफ़लाइन दिख रहे हैं; कृपया समस्या को यथाशीघ्र हल करने के लिए अपनी शाखा के बीएम के साथ समन्वय करें।
નીચેની શાખાઓ પરના સીસીટીવી કેમેરા ઑફલાઇન તરીકે દેખાઈ રહ્યા છે; શક્ય તેટલી વહેલી તકે સમસ્યાનો ઉકેલ લાવવા માટે કૃપા કરીને તમારી શાખા BM સાથે સંકલન કરો

Since the branch has been offline for more than 3 days, CBM,DM, SH, please coordinate with your branch.

Branch Name\tCCTV Status\tRemark
{table_rows}
"""

        subject = f"CCTV Offline Report - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST"
        send_email(subject, email_body, TO_EMAIL, CC_EMAIL, OUTPUT_PDF)
    else:
        print("No offline devices found, no email sent.")

    print("All done!")

if __name__ == "__main__":
    main()
