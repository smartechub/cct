import sqlite3
from datetime import datetime
import os

class Database:
    def __init__(self, db_path='data/app.db'):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_name TEXT NOT NULL,
                serial_number TEXT UNIQUE NOT NULL,
                remark TEXT,
                is_online BOOLEAN DEFAULT 0,
                last_checked TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedule_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                frequency TEXT NOT NULL,
                time TEXT NOT NULL,
                day_of_week INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_device(self, branch_name, serial_number, remark=''):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO devices (branch_name, serial_number, remark)
                VALUES (?, ?, ?)
                ON CONFLICT(serial_number) DO UPDATE SET
                    branch_name = excluded.branch_name,
                    remark = excluded.remark
            ''', (branch_name, serial_number, remark))
            
            conn.commit()
            return True
        except Exception as e:
            print(f"Error adding device: {str(e)}")
            return False
        finally:
            conn.close()
    
    def get_all_devices(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM devices ORDER BY branch_name, serial_number
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        devices = []
        for row in rows:
            devices.append({
                'id': row['id'],
                'branch_name': row['branch_name'],
                'serial_number': row['serial_number'],
                'remark': row['remark'],
                'is_online': bool(row['is_online']),
                'last_checked': row['last_checked'],
                'created_at': row['created_at']
            })
        
        return devices
    
    def update_device_status(self, serial_number, is_online):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE devices
            SET is_online = ?, last_checked = ?
            WHERE serial_number = ?
        ''', (is_online, datetime.now(), serial_number))
        
        conn.commit()
        conn.close()
    
    def delete_device(self, serial_number):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM devices WHERE serial_number = ?', (serial_number,))
        
        conn.commit()
        conn.close()
    
    def save_schedule_config(self, frequency, time, day_of_week=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO schedule_config (id, frequency, time, day_of_week, updated_at)
            VALUES (1, ?, ?, ?, ?)
        ''', (frequency, time, day_of_week, datetime.now()))
        
        conn.commit()
        conn.close()
    
    def get_schedule_config(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM schedule_config WHERE id = 1')
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'frequency': row['frequency'],
                'time': row['time'],
                'day_of_week': row['day_of_week']
            }
        return None
