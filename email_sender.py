import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from datetime import datetime

class EmailSender:
    def __init__(self, smtp_server, smtp_port, smtp_user, smtp_password, alert_to, alert_cc):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.alert_to = [email.strip() for email in alert_to if email.strip()]
        self.alert_cc = [email.strip() for email in alert_cc if email.strip()]
    
    def send_email(self, subject, body, attachment=None, filename=None):
        if not self.alert_to:
            print("No recipients configured")
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = ', '.join(self.alert_to)
            if self.alert_cc:
                msg['Cc'] = ', '.join(self.alert_cc)
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            if attachment and filename:
                part = MIMEApplication(attachment.getvalue(), Name=filename)
                part['Content-Disposition'] = f'attachment; filename="{filename}"'
                msg.attach(part)
            
            recipients = self.alert_to + self.alert_cc
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            print(f"Email sent: {subject}")
            return True
            
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            return False
    
    def send_offline_alert(self, device):
        subject = f"🔴 CCTV Offline Alert - {device['branch_name']}"
        body = f"""
        <html>
        <body>
            <h2 style="color: red;">Device Offline Alert</h2>
            <p>The following device has gone <strong>OFFLINE</strong>:</p>
            <table border="1" cellpadding="10" cellspacing="0">
                <tr><td><strong>Branch Name</strong></td><td>{device['branch_name']}</td></tr>
                <tr><td><strong>Serial Number</strong></td><td>{device['serial_number']}</td></tr>
                <tr><td><strong>Remark</strong></td><td>{device.get('remark', 'N/A')}</td></tr>
                <tr><td><strong>Time</strong></td><td>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
            </table>
            <p>Please check the device as soon as possible.</p>
        </body>
        </html>
        """
        return self.send_email(subject, body)
    
    def send_online_alert(self, device):
        subject = f"🟢 CCTV Online Alert - {device['branch_name']}"
        body = f"""
        <html>
        <body>
            <h2 style="color: green;">Device Back Online</h2>
            <p>The following device has come back <strong>ONLINE</strong>:</p>
            <table border="1" cellpadding="10" cellspacing="0">
                <tr><td><strong>Branch Name</strong></td><td>{device['branch_name']}</td></tr>
                <tr><td><strong>Serial Number</strong></td><td>{device['serial_number']}</td></tr>
                <tr><td><strong>Remark</strong></td><td>{device.get('remark', 'N/A')}</td></tr>
                <tr><td><strong>Time</strong></td><td>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
            </table>
        </body>
        </html>
        """
        return self.send_email(subject, body)
    
    def send_report(self, pdf_buffer):
        subject = f"CCTV Device Status Report - {datetime.now().strftime('%Y-%m-%d')}"
        body = f"""
        <html>
        <body>
            <h2>CCTV Device Status Report</h2>
            <p>Please find attached the device status report for {datetime.now().strftime('%Y-%m-%d')}.</p>
            <p>This report contains the current status of all monitored CCTV devices.</p>
        </body>
        </html>
        """
        filename = f"CCTV_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        return self.send_email(subject, body, pdf_buffer, filename)
