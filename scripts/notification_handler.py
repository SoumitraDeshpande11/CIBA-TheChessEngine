#!/usr/bin/env python3

import yaml
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import json
import os
from typing import List, Dict, Any
import logging

class NotificationHandler:
    def __init__(self, config_path: str = 'config.yaml'):
        self.config = self._load_config(config_path)
        self.setup_logging()
        self.alert_buffer = []
        self.last_notification = datetime.now()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('notifications.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('NotificationHandler')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def add_alert(self, alert: Dict[str, Any]):
        """Add an alert to the buffer and send notification if needed."""
        self.alert_buffer.append({
            'timestamp': datetime.now().isoformat(),
            **alert
        })
        
        if self._should_send_notification():
            self.send_notification()
    
    def _should_send_notification(self) -> bool:
        """Determine if a notification should be sent based on frequency and alert levels."""
        if not self.config['email']['enabled']:
            return False
        
        frequency = self.config['email']['notification_frequency']
        time_since_last = datetime.now() - self.last_notification
        
        if frequency == 'immediate':
            return any(alert['type'] == 'error' for alert in self.alert_buffer)
        elif frequency == 'hourly':
            return time_since_last >= timedelta(hours=1)
        elif frequency == 'daily':
            return time_since_last >= timedelta(days=1)
        
        return False
    
    def send_notification(self):
        """Send email notification with buffered alerts."""
        if not self.alert_buffer:
            return
        
        try:
            msg = self._create_email_message()
            self._send_email(msg)
            self.logger.info(f"Notification sent successfully to {len(self.config['email']['recipients'])} recipients")
            self.alert_buffer = []
            self.last_notification = datetime.now()
        except Exception as e:
            self.logger.error(f"Failed to send notification: {str(e)}")
    
    def _create_email_message(self) -> MIMEMultipart:
        """Create email message with alert summary."""
        msg = MIMEMultipart()
        msg['Subject'] = f"NNUE Test Dashboard Alerts - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        msg['From'] = self.config['email']['sender_email']
        msg['To'] = ', '.join(self.config['email']['recipients'])
        
        # Create HTML content
        html_content = self._generate_html_content()
        msg.attach(MIMEText(html_content, 'html'))
        
        return msg
    
    def _generate_html_content(self) -> str:
        """Generate HTML content for the email."""
        # Group alerts by type
        error_alerts = [a for a in self.alert_buffer if a['type'] == 'error']
        warning_alerts = [a for a in self.alert_buffer if a['type'] == 'warning']
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .alert {{ padding: 10px; margin: 5px 0; border-radius: 4px; }}
                .error {{ background-color: #f8d7da; border: 1px solid #f5c6cb; color: #721c24; }}
                .warning {{ background-color: #fff3cd; border: 1px solid #ffeeba; color: #856404; }}
                .timestamp {{ color: #666; font-size: 0.8em; }}
            </style>
        </head>
        <body>
            <h2>NNUE Test Dashboard Alerts</h2>
            <p>Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        
        if error_alerts:
            html += "<h3>Error Alerts</h3>"
            for alert in error_alerts:
                html += f"""
                <div class="alert error">
                    <div>{alert['message']}</div>
                    <div class="timestamp">{alert['timestamp']}</div>
                </div>
                """
        
        if warning_alerts:
            html += "<h3>Warning Alerts</h3>"
            for alert in warning_alerts:
                html += f"""
                <div class="alert warning">
                    <div>{alert['message']}</div>
                    <div class="timestamp">{alert['timestamp']}</div>
                </div>
                """
        
        html += """
            <hr>
            <p>View the full dashboard at: <a href="http://localhost:8050">http://localhost:8050</a></p>
        </body>
        </html>
        """
        
        return html
    
    def _send_email(self, msg: MIMEMultipart):
        """Send email using configured SMTP settings."""
        with smtplib.SMTP(self.config['email']['smtp_server'], self.config['email']['smtp_port']) as server:
            server.starttls()
            server.login(
                self.config['email']['sender_email'],
                self.config['email']['sender_password']
            )
            server.send_message(msg)
    
    def get_alert_summary(self) -> Dict[str, Any]:
        """Get a summary of current alerts."""
        return {
            'total_alerts': len(self.alert_buffer),
            'error_count': sum(1 for a in self.alert_buffer if a['type'] == 'error'),
            'warning_count': sum(1 for a in self.alert_buffer if a['type'] == 'warning'),
            'latest_alert': self.alert_buffer[-1] if self.alert_buffer else None,
            'last_notification': self.last_notification.isoformat()
        }

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Test notification handler')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    args = parser.parse_args()
    
    handler = NotificationHandler(args.config)
    
    # Test alerts
    handler.add_alert({
        'type': 'error',
        'message': 'Test error alert'
    })
    handler.add_alert({
        'type': 'warning',
        'message': 'Test warning alert'
    })
    
    print("Alert summary:", json.dumps(handler.get_alert_summary(), indent=2))

if __name__ == '__main__':
    main() 