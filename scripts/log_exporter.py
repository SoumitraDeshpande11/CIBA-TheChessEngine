#!/usr/bin/env python3

import pandas as pd
import json
import csv
import yaml
import datetime
from typing import List, Dict, Any, Optional
import logging
from activity_logger import ActivityLogger, ActivityType

class LogExporter:
    def __init__(self, db_path: str = 'test_history.db', config_path: str = 'config.yaml'):
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.activity_logger = ActivityLogger(db_path, config_path)
        self.setup_logging()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('log_exporter.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('LogExporter')
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def export_activity_logs(self,
                           format: str = 'csv',
                           user_id: Optional[int] = None,
                           activity_type: Optional[ActivityType] = None,
                           start_time: Optional[datetime.datetime] = None,
                           end_time: Optional[datetime.datetime] = None,
                           output_path: Optional[str] = None) -> str:
        """
        Export activity logs in the specified format.
        
        Args:
            format: Export format ('csv', 'json', 'yaml', 'excel')
            user_id: Filter by user ID
            activity_type: Filter by activity type
            start_time: Filter by start time
            end_time: Filter by end time
            output_path: Path to save the exported file
        
        Returns:
            Path to the exported file
        """
        try:
            # Get logs from activity logger
            logs = self.activity_logger.get_activity_logs(
                user_id=user_id,
                activity_type=activity_type,
                start_time=start_time,
                end_time=end_time
            )
            
            if not logs:
                raise ValueError("No logs found for the specified criteria")
            
            # Convert to DataFrame
            df = pd.DataFrame(logs)
            
            # Generate output path if not provided
            if not output_path:
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                output_path = f'activity_logs_{timestamp}.{format}'
            
            # Export based on format
            if format == 'csv':
                df.to_csv(output_path, index=False)
            elif format == 'json':
                df.to_json(output_path, orient='records', indent=2)
            elif format == 'yaml':
                with open(output_path, 'w') as f:
                    yaml.dump(logs, f, default_flow_style=False)
            elif format == 'excel':
                df.to_excel(output_path, index=False)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            self.logger.info(f"Successfully exported activity logs to {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Error exporting activity logs: {str(e)}")
            raise
    
    def export_audit_trail(self,
                          format: str = 'csv',
                          user_id: Optional[int] = None,
                          resource_type: Optional[str] = None,
                          resource_id: Optional[str] = None,
                          start_time: Optional[datetime.datetime] = None,
                          end_time: Optional[datetime.datetime] = None,
                          output_path: Optional[str] = None) -> str:
        """
        Export audit trail in the specified format.
        
        Args:
            format: Export format ('csv', 'json', 'yaml', 'excel')
            user_id: Filter by user ID
            resource_type: Filter by resource type
            resource_id: Filter by resource ID
            start_time: Filter by start time
            end_time: Filter by end time
            output_path: Path to save the exported file
        
        Returns:
            Path to the exported file
        """
        try:
            # Get audit trail from activity logger
            audits = self.activity_logger.get_audit_trail(
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                start_time=start_time,
                end_time=end_time
            )
            
            if not audits:
                raise ValueError("No audit entries found for the specified criteria")
            
            # Convert to DataFrame
            df = pd.DataFrame(audits)
            
            # Generate output path if not provided
            if not output_path:
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                output_path = f'audit_trail_{timestamp}.{format}'
            
            # Export based on format
            if format == 'csv':
                df.to_csv(output_path, index=False)
            elif format == 'json':
                df.to_json(output_path, orient='records', indent=2)
            elif format == 'yaml':
                with open(output_path, 'w') as f:
                    yaml.dump(audits, f, default_flow_style=False)
            elif format == 'excel':
                df.to_excel(output_path, index=False)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            self.logger.info(f"Successfully exported audit trail to {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Error exporting audit trail: {str(e)}")
            raise
    
    def generate_summary_report(self,
                              start_time: Optional[datetime.datetime] = None,
                              end_time: Optional[datetime.datetime] = None,
                              output_path: Optional[str] = None) -> str:
        """
        Generate a summary report of activities and audit trails.
        
        Args:
            start_time: Filter by start time
            end_time: Filter by end time
            output_path: Path to save the report
        
        Returns:
            Path to the generated report
        """
        try:
            # Get logs and audits
            logs = self.activity_logger.get_activity_logs(
                start_time=start_time,
                end_time=end_time
            )
            audits = self.activity_logger.get_audit_trail(
                start_time=start_time,
                end_time=end_time
            )
            
            # Generate summary statistics
            summary = {
                'total_activities': len(logs),
                'total_audits': len(audits),
                'activity_types': {},
                'resource_types': {},
                'users': {},
                'time_range': {
                    'start': start_time.isoformat() if start_time else None,
                    'end': end_time.isoformat() if end_time else None
                }
            }
            
            # Count activity types
            for log in logs:
                activity_type = log['activity_type']
                summary['activity_types'][activity_type] = summary['activity_types'].get(activity_type, 0) + 1
                
                # Count user activities
                username = log['username']
                summary['users'][username] = summary['users'].get(username, 0) + 1
            
            # Count resource types in audit trail
            for audit in audits:
                resource_type = audit['resource_type']
                summary['resource_types'][resource_type] = summary['resource_types'].get(resource_type, 0) + 1
            
            # Generate output path if not provided
            if not output_path:
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                output_path = f'summary_report_{timestamp}.json'
            
            # Export summary
            with open(output_path, 'w') as f:
                json.dump(summary, f, indent=2)
            
            self.logger.info(f"Successfully generated summary report at {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Error generating summary report: {str(e)}")
            raise

def main():
    # Example usage
    exporter = LogExporter()
    
    # Export activity logs
    try:
        logs_path = exporter.export_activity_logs(
            format='csv',
            start_time=datetime.datetime.now() - datetime.timedelta(days=7)
        )
        print(f"Exported activity logs to: {logs_path}")
    except Exception as e:
        print(f"Error exporting activity logs: {str(e)}")
    
    # Export audit trail
    try:
        audit_path = exporter.export_audit_trail(
            format='json',
            start_time=datetime.datetime.now() - datetime.timedelta(days=7)
        )
        print(f"Exported audit trail to: {audit_path}")
    except Exception as e:
        print(f"Error exporting audit trail: {str(e)}")
    
    # Generate summary report
    try:
        report_path = exporter.generate_summary_report(
            start_time=datetime.datetime.now() - datetime.timedelta(days=7)
        )
        print(f"Generated summary report at: {report_path}")
    except Exception as e:
        print(f"Error generating summary report: {str(e)}")

if __name__ == '__main__':
    main() 