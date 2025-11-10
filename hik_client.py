import requests
import json
import time

class HikConnectClient:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.session_id = None
        self.base_url = "https://api.hik-connect.com"
        self.login()
    
    def login(self):
        try:
            login_url = f"{self.base_url}/v3/users/login/v2"
            payload = {
                "account": self.username,
                "password": self.password
            }
            
            response = requests.post(login_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data.get('sessionId')
                print("Hik-Connect: Login successful")
                return True
            else:
                print(f"Hik-Connect: Login failed - {response.status_code}")
                return False
        except Exception as e:
            print(f"Hik-Connect: Login error - {str(e)}")
            return False
    
    def check_device_status(self, serial_number):
        if not self.session_id:
            if not self.login():
                return False
        
        try:
            status_url = f"{self.base_url}/v3/devicesStatus/v1"
            headers = {
                "sessionId": self.session_id
            }
            params = {
                "deviceSerial": serial_number
            }
            
            response = requests.get(status_url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('code') == '0':
                    is_online = data.get('status', {}).get('online', False)
                    return is_online
                else:
                    return False
            elif response.status_code == 401:
                if self.login():
                    return self.check_device_status(serial_number)
                return False
            else:
                return False
                
        except Exception as e:
            print(f"Error checking device {serial_number}: {str(e)}")
            return False
    
    def get_device_list(self):
        if not self.session_id:
            if not self.login():
                return []
        
        try:
            devices_url = f"{self.base_url}/v3/devices/v1"
            headers = {
                "sessionId": self.session_id
            }
            
            response = requests.get(devices_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('devices', [])
            else:
                return []
                
        except Exception as e:
            print(f"Error getting device list: {str(e)}")
            return []
