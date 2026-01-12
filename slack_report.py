"""
Slack reporting module for sending CRM sync status reports.

NOTE: This module is temporarily disabled in the cron job.
The cron job (crm_sync_report_cron.py) now focuses on resyncing failed calls 
instead of sending Slack reports. This code is kept functional for future use 
if Slack reporting is needed again.
"""
import requests
from datetime import date, datetime
from pytz import timezone
from db import init_connection, get_crm_sync_data
from config import SLACK_WEBHOOK_URL

# IST timezone
IST = timezone('Asia/Kolkata')


def generate_crm_sync_report(report_date=None):
    """
    Generate a daily CRM sync status report for the specified date.
    
    Args:
        report_date: date object for the report date. If None, uses today in IST.
    
    Returns:
        dict: Report data with CRM sync metrics grouped by userId -> batch -> calls
    """
    if report_date is None:
        # Get current date in IST
        report_date = datetime.now(IST).date()
    
    # Convert IST date to UTC date for get_crm_sync_data
    utc_report_date = report_date  # Same calendar date, treated as UTC
    
    client = init_connection()
    
    try:
        # Fetch CRM sync data
        crm_data = get_crm_sync_data(
            _client=client,
            report_date=utc_report_date
        )
        
        if not crm_data:
            return {
                "date": report_date.strftime("%Y-%m-%d"),
                "total_calls": 0,
                "success_count": 0,
                "error_count": 0,
                "user_breakdown": {},
                "data": crm_data,
            }
        
        # Calculate metrics
        total_calls = 0
        success_count = 0
        error_count = 0
        user_breakdown = {}
        
        for user_id, batches in crm_data.items():
            user_total = 0
            user_success = 0
            user_error = 0
            batch_details = []
            
            for batch_id, batch_info in batches.items():
                batch_name = batch_info.get("batchName", "Unknown Batch")
                calls = batch_info.get("calls", [])
                
                batch_total = len(calls)
                # Check status case-insensitively
                batch_success = sum(1 for call in calls if str(call.get("crmSyncedStatus", "")).lower() == "success")
                batch_error = sum(1 for call in calls if str(call.get("crmSyncedStatus", "")).lower() == "error")
                
                user_total += batch_total
                user_success += batch_success
                user_error += batch_error
                
                # Get error details for this batch
                error_calls = [
                    {
                        "phoneNumber": call.get("phoneNumber", ""),
                        "error": call.get("crmSyncError", "No error message"),
                        "callId": call.get("callId", ""),
                        "requestUUID": call.get("requestUUID", ""),
                    }
                    for call in calls if str(call.get("crmSyncedStatus", "")).lower() == "error"
                ]
                
                if batch_total > 0:
                    batch_details.append({
                        "batchName": batch_name,
                        "batchId": batch_id,
                        "totalCalls": batch_total,
                        "successCount": batch_success,
                        "errorCount": batch_error,
                        "errorCalls": error_calls,
                    })
            
            total_calls += user_total
            success_count += user_success
            error_count += user_error
            
            if user_total > 0:
                user_breakdown[user_id] = {
                    "totalCalls": user_total,
                    "successCount": user_success,
                    "errorCount": user_error,
                    "batches": batch_details,
                }
        
        return {
            "date": report_date.strftime("%Y-%m-%d"),
            "total_calls": total_calls,
            "success_count": success_count,
            "error_count": error_count,
            "user_breakdown": user_breakdown,
            "data": crm_data,
        }
    
    finally:
        # Always close the database connection
        client.close()


def format_crm_sync_slack_message(report_data):
    """
    Format the CRM sync report data into a Slack message with blocks.
    
    Args:
        report_data: dict from generate_crm_sync_report()
    
    Returns:
        dict: Slack message payload
    """
    date_str = report_data["date"]
    total_calls = report_data["total_calls"]
    success_count = report_data["success_count"]
    error_count = report_data["error_count"]
    user_breakdown = report_data["user_breakdown"]
    
    # Get current time in IST for report generation timestamp
    current_time_ist = datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S IST')
    
    # Create summary section
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"🔄 Daily CRM Sync Status Report - {date_str}",
                "emoji": True
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*Total Calls Synced:*\n{total_calls:,}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Successful Syncs:*\n{success_count:,}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Failed Syncs:*\n{error_count:,}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Success Rate:*\n{((success_count / total_calls * 100) if total_calls > 0 else 0):.1f}%"
                }
            ]
        },
    ]
    
    # Add user breakdown
    if user_breakdown:
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*User Breakdown:*"
            }
        })
        
        # Limit to top 10 users to avoid message length issues
        sorted_users = sorted(
            user_breakdown.items(),
            key=lambda x: x[1]["errorCount"],
            reverse=True
        )[:10]
        
        for user_id, user_data in sorted_users:
            user_text = f"*User ID: {user_id[:8]}...*\n"
            user_text += f"Total: {user_data['totalCalls']} | "
            user_text += f"✅ Success: {user_data['successCount']} | "
            user_text += f"❌ Errors: {user_data['errorCount']}\n"
            
            # Show batch details if there are errors
            if user_data['errorCount'] > 0:
                user_text += "\n*Batches with errors:*\n"
                for batch in user_data['batches']:
                    if batch['errorCount'] > 0:
                        user_text += f"• {batch['batchName']}: {batch['errorCount']} errors\n"
                        # Show first 3 error calls per batch
                        for error_call in batch['errorCalls'][:3]:
                            error_msg = error_call['error'][:80] if error_call['error'] else "No error message"
                            call_id = error_call.get('callId', '')
                            request_uuid = error_call.get('requestUUID', '')
                            phone = error_call.get('phoneNumber', '')
                            
                            # Format: Phone | CallID | RequestUUID: Error
                            call_id_text = f"CallID: {call_id[:12]}..." if call_id else "CallID: N/A"
                            uuid_text = f"UUID: {request_uuid[:20]}..." if request_uuid else "UUID: N/A"
                            user_text += f"  - {phone} | {call_id_text} | {uuid_text}\n"
                            user_text += f"    Error: {error_msg}...\n"
                        if len(batch['errorCalls']) > 3:
                            user_text += f"  ... and {len(batch['errorCalls']) - 3} more errors\n"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": user_text
                }
            })
        
        if len(user_breakdown) > 10:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"... and {len(user_breakdown) - 10} more users"
                }
            })
    
    # Add footer
    blocks.append({"type": "divider"})
    blocks.append({
        "type": "context",
        "elements": [
            {
                "type": "mrkdwn",
                "text": f"Report generated at {current_time_ist}"
            }
        ]
    })
    
    return {
        "blocks": blocks
    }


def send_crm_sync_slack_report(report_date=None, webhook_url=None):
    """
    Generate and send a CRM sync status report to Slack.
    
    Args:
        report_date: date object for the report date. If None, uses today in IST.
        webhook_url: Slack webhook URL. If None, uses SLACK_WEBHOOK_URL from config.
    
    Returns:
        tuple: (success: bool, message: str)
    """
    if webhook_url is None:
        webhook_url = SLACK_WEBHOOK_URL
    
    if not webhook_url:
        return False, "Slack webhook URL is not configured. Please set SLACK_WEBHOOK_URL environment variable."
    
    try:
        # Generate report
        report_data = generate_crm_sync_report(report_date)
        
        # Format message
        slack_message = format_crm_sync_slack_message(report_data)
        
        # Send to Slack
        response = requests.post(webhook_url, json=slack_message, timeout=10)
        
        if response.status_code == 200:
            return True, f"CRM Sync report sent successfully for {report_data['date']}"
        else:
            return False, f"Failed to send report. Slack API returned status {response.status_code}: {response.text}"
    
    except requests.exceptions.RequestException as e:
        return False, f"Error sending report to Slack: {str(e)}"
    except Exception as e:
        return False, f"Error generating CRM sync report: {str(e)}"

