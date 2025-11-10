import requests
import json
import time

class HikConnectClient:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.session_id = None
        self.base_url = "https://www.hik-connect.com"
        self.customno = "1000002"
        self.featurecode = "f0778a92eb09c76139747987a4b83cf8"
        self.clienttype = "48"
        self.clientsource = "0"
        self.login()
    
    def login(self):
        try:
            login_url = f"{self.base_url}/v3/users/login/v6"
            
            headers = {
                "accept": "application/json, text/plain, */*",
                "content-type": "application/x-www-form-urlencoded",
                "appid": "Hik-Connect-Portal",
                "clientsource": self.clientsource,
                "clienttype": self.clienttype,
                "customno": self.customno,
                "featurecode": self.featurecode,
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            payload = {
                "checkSign": "false",
                "cuName": "d2Vi",
                "account": self.username,
                "password": self.password,
                "imageCode": ""
            }
            
            response = requests.post(login_url, headers=headers, data=payload, timeout=20)
            response.raise_for_status()
            
            data = response.json()
            print(f"Hik-Connect: Login response - {data}")
            
            self.session_id = (
                data.get("loginSession", {}).get("sessionId")
                or data.get("data", {}).get("token")
                or data.get("sessionid")
            )
            
            if self.session_id:
                print("Hik-Connect: Login successful")
                return True
            else:
                print(f"Hik-Connect: Session ID not found in response")
                return False
                
        except Exception as e:
            print(f"Hik-Connect: Login error - {str(e)}")
            return False
    
    def check_device_status(self, serial_number):
        if not self.session_id:
            if not self.login():
                return False
        
        devices = self.get_device_list()
        for device in devices:
            if device.get('subSerial') == serial_number or device.get('deviceSerial') == serial_number:
                status = device.get('status', 0)
                return status == 1
        
        return False
    
    def get_device_list(self, limit=300, offset=0):
        if not self.session_id:
            if not self.login():
                return []
        
        try:
            devices_url = f"{self.base_url}/v3/hcweb/devices/list"
            
            headers = {
                "accept": "application/json, text/plain, */*",
                "clientsource": self.clientsource,
                "clienttype": self.clienttype,
                "customno": self.customno,
                "featurecode": self.featurecode,
                "sessionid": self.session_id,
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "referer": "https://www.hik-connect.com/views/main/index.html"
            }
            
            params = {
                "limit": limit,
                "offset": offset
            }
            
            response = requests.get(devices_url, headers=headers, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            print(f"Hik-Connect: Device list response - {data}")
            
            return data.get('data', {}).get('data', [])
                
        except Exception as e:
            print(f"Error getting device list: {str(e)}")
            return []
