"""
CRM Sync resync cron job script.
This script runs every 5 minutes from 2:00 AM to 2:00 PM IST to resync failed CRM syncs.

Deployment Options:

1. Kubernetes CronJob (Recommended for GKE):
   - Use the k8s/crm_sync_cronjob.yaml manifest
   - Already configured to run every 5 minutes
   - Deploy with: kubectl apply -f k8s/crm_sync_cronjob.yaml

2. GCP Cloud Scheduler (Alternative for GCP):
   - Create a Cloud Scheduler job that triggers a Cloud Run job or HTTP endpoint
   - Schedule: */5 * * * * (every 5 minutes, timezone set to Asia/Kolkata)

3. Local/VM cron (Linux/Mac):
   - Add to crontab: */5 * * * * /path/to/python /path/to/crm_sync_report_cron.py
   - Make sure TZ=Asia/Kolkata is set

4. Task Scheduler (Windows):
   - Create a scheduled task to run this script every 5 minutes
"""
import sys
from datetime import datetime
from pytz import timezone
from resync import resync_failed_calls

# IST timezone
IST = timezone('Asia/Kolkata')

# Slack report functionality - COMMENTED OUT (temporarily disabled)
# from slack_report import send_crm_sync_slack_report
# from config import SLACK_WEBHOOK_URL


def main():
    """Main function to resync failed CRM syncs."""
    # Check if current time is within the allowed window (2 AM to 2 PM IST)
    current_time = datetime.now(IST)
    current_hour = current_time.hour
    
    if not (2 <= current_hour < 14):  # 2am (2) to 2pm (14:00)
        print(f"Current time is {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        print("Outside resync window (2:00 AM - 2:00 PM IST). Exiting.")
        sys.exit(0)
    
    print(f"Starting CRM sync resync at {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print("=" * 60)
    
    try:
        # Resync failed calls
        result = resync_failed_calls()
        
        if result["total"] == 0:
            print("No failed calls to resync.")
            sys.exit(0)
        
        if result["failed"] > 0:
            print(f"WARNING: {result['failed']} resyncs failed.")
            sys.exit(1)
        else:
            print(f"SUCCESS: All {result['success']} calls resynced successfully.")
            sys.exit(0)
    
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Slack report functionality - COMMENTED OUT (temporarily disabled)
    # if not SLACK_WEBHOOK_URL:
    #     print("ERROR: SLACK_WEBHOOK_URL is not configured. Please set it in your environment variables.")
    #     sys.exit(1)
    # 
    # # Get today's date
    # today = date.today()
    # 
    # print(f"Generating CRM sync status report for {today.strftime('%Y-%m-%d')}...")
    # 
    # # Send the report
    # success, message = send_crm_sync_slack_report(report_date=today)
    # 
    # if success:
    #     print(f"SUCCESS: {message}")
    #     sys.exit(0)
    # else:
    #     print(f"ERROR: {message}")
    #     sys.exit(1)


if __name__ == "__main__":
    main()

