"""
Resync module for retrying failed CRM syncs.
"""
import requests
import time
from datetime import datetime, date
from pytz import timezone
from db import init_connection, get_crm_sync_data

# IST timezone
IST = timezone('Asia/Kolkata')

# API endpoint for resyncing
BASE_URL = "https://api.weya.live/producer/api/v1/upload-data-crm"


def resync_call(callId, requestUUID):
    """
    Call API to resync a single call.
    
    Args:
        callId: The call ID (ObjectId as string)
        requestUUID: The request UUID
    
    Returns:
        tuple: (success: bool, status_code: int, response_text: str)
    """
    url = f"{BASE_URL}?callId={callId}&requestUUID={requestUUID}"
    
    try:
        response = requests.get(url, timeout=30)
        return True, response.status_code, response.text
    except requests.exceptions.RequestException as e:
        return False, 0, str(e)
    except Exception as e:
        return False, 0, str(e)


def get_failed_calls_today(_client):
    """
    Get all failed calls from today that need to be resynced.
    
    Args:
        _client: MongoDB client
    
    Returns:
        list: List of dictionaries with callId and requestUUID for failed calls
    """
    today = date.today()
    crm_data = get_crm_sync_data(_client=_client, report_date=today)
    
    failed_calls = []
    
    for user_id, batches in crm_data.items():
        for batch_id, batch_info in batches.items():
            calls = batch_info.get("calls", [])
            
            for call in calls:
                crm_status = str(call.get("crmSyncedStatus", "")).lower()
                if crm_status == "error":
                    call_id = call.get("callId", "")
                    request_uuid = call.get("requestUUID", "")
                    
                    if call_id and request_uuid:
                        failed_calls.append({
                            "callId": call_id,
                            "requestUUID": request_uuid,
                            "phoneNumber": call.get("phoneNumber", ""),
                            "batchName": batch_info.get("batchName", "Unknown"),
                        })
    
    return failed_calls


def resync_failed_calls():
    """
    Resync all failed calls from today.
    Processes calls with 30-second delay between requests.
    
    Returns:
        dict: Summary of resync results
    """
    client = init_connection()
    
    try:
        # Get failed calls from today
        failed_calls = get_failed_calls_today(_client=client)
        
        if not failed_calls:
            print("No failed calls found for today. Nothing to resync.")
            return {
                "total": 0,
                "success": 0,
                "failed": 0,
                "skipped": 0
            }
        
        print(f"Found {len(failed_calls)} failed calls to resync.")
        print("-" * 60)
        
        success_count = 0
        failed_count = 0
        
        for idx, call_info in enumerate(failed_calls, 1):
            call_id = call_info["callId"]
            request_uuid = call_info["requestUUID"]
            phone = call_info["phoneNumber"]
            batch_name = call_info["batchName"]
            
            print(f"\n[{idx}/{len(failed_calls)}] Resyncing call:")
            print(f"  Phone: {phone}")
            print(f"  CallID: {call_id}")
            print(f"  RequestUUID: {request_uuid}")
            print(f"  Batch: {batch_name}")
            
            success, status_code, response = resync_call(call_id, request_uuid)
            
            if success:
                print(f"  ✅ Status: {status_code}")
                print(f"  Response: {response[:200]}")
                success_count += 1
            else:
                print(f"  ❌ Error: {response}")
                failed_count += 1
            
            # Wait 30 seconds before next request (except for the last one)
            if idx < len(failed_calls):
                print(f"\nWaiting 30 seconds before next request...")
                time.sleep(30)
        
        print("\n" + "=" * 60)
        print("Resync Summary:")
        print(f"  Total: {len(failed_calls)}")
        print(f"  ✅ Success: {success_count}")
        print(f"  ❌ Failed: {failed_count}")
        print("=" * 60)
        
        return {
            "total": len(failed_calls),
            "success": success_count,
            "failed": failed_count,
            "skipped": 0
        }
    
    finally:
        client.close()
