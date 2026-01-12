import pymongo
from datetime import datetime, time, timedelta
import pytz
from bson import ObjectId
from config import (
    MONGO_URI,
    MONGO_DB,
    CALL_COLLECTION,
    BATCH_COLLECTION,
    USER_ID,
)


def init_connection():
    """Initializes a connection to MongoDB."""
    return pymongo.MongoClient(MONGO_URI)


def get_crm_sync_data(_client, report_date=None):
    """
    Fetch CRM sync status data for the specified date.
    
    Args:
        _client: MongoDB client
        report_date: date object for the report date. If None, uses today in UTC.
    
    Returns:
        dict: Dictionary with CRM sync data grouped by userId -> batchId -> call
    """
    from datetime import date
    db = _client[MONGO_DB]
    
    if report_date is None:
        report_date = date.today()
    
    # Convert date to UTC datetime range
    start_datetime_utc = datetime.combine(report_date, time.min).replace(tzinfo=pytz.utc)
    end_datetime_utc = (datetime.combine(report_date, time.min) + timedelta(days=1)).replace(tzinfo=pytz.utc)
    
    # Convert USER_ID to ObjectId if provided
    user_id_filter = None
    if USER_ID:
        try:
            user_id_filter = ObjectId(USER_ID)
        except Exception as e:
            raise ValueError(f"Invalid USER_ID format. Must be a valid ObjectId. Error: {str(e)}")
    
    # Pipeline to get calls with CRM sync data for the current date
    pipeline = []
    
    # First, filter batches by userId and updatedAt (today's date) to optimize query
    if user_id_filter:
        # Get batch IDs for the specified userId that were updated today
        db = _client[MONGO_DB]
        batches_cursor = db[BATCH_COLLECTION].find(
            {
                "userId": user_id_filter,
                "updatedAt": {
                    "$gte": start_datetime_utc,
                    "$lt": end_datetime_utc,
                }
            },
            {"_id": 1}
        )
        batch_ids = [b["_id"] for b in batches_cursor]
        
        if not batch_ids:
            # No batches found for this userId updated today
            return {}
        
        # Filter calls by batchId and updatedAt (today's date) first
        pipeline.append({
            "$match": {
                "batchId": {"$in": batch_ids},
                "updatedAt": {
                    "$gte": start_datetime_utc,
                    "$lt": end_datetime_utc,
                }
            }
        })
    else:
        # If no userId filter, still filter by updatedAt to optimize
        pipeline.append({
            "$match": {
                "updatedAt": {
                    "$gte": start_datetime_utc,
                    "$lt": end_datetime_utc,
                }
            }
        })
    
    # Unwind phoneLogs to process each call log entry
    pipeline.append({"$unwind": "$phoneLogs"})
    
    # Filter by crmSyncedTime within the date range
    pipeline.append({
        "$match": {
            "phoneLogs.crmSyncedTime": {
                "$gte": start_datetime_utc,
                "$lt": end_datetime_utc,
            }
        }
    })
    
    # Lookup batch information
    pipeline.append({
        "$lookup": {
            "from": BATCH_COLLECTION,
            "localField": "batchId",
            "foreignField": "_id",
            "as": "batchInfo"
        }
    })
    
    pipeline.append({
        "$unwind": {
            "path": "$batchInfo",
            "preserveNullAndEmptyArrays": True
        }
    })
    
    # Filter by userId after lookup (additional safety check)
    if user_id_filter:
        pipeline.append({
            "$match": {
                "batchInfo.userId": user_id_filter
            }
        })
    # Project required fields
    pipeline.append({
        "$project": {
            "_id": 1,
            "phoneNumber": 1,
            "batchId": 1,
            "batchName": "$batchInfo.batchName",
            "userId": "$batchInfo.userId",
            "crmSyncedStatus": "$phoneLogs.crmSyncedStatus",
            "crmSyncedTime": "$phoneLogs.crmSyncedTime",
            "crmSyncError": "$phoneLogs.crmSyncError",  # Error message if status is Error
            "crmSyncedError": "$phoneLogs.crmSyncedError",  # Alternative error field name
            "requestUUID": "$phoneLogs.requestUUID",  # Request UUID for tracking
            "call_status": "$phoneLogs.call_status",
            "Sid": "$phoneLogs.Sid",
        }
    })
    
    results = list(db[CALL_COLLECTION].aggregate(pipeline))
    
    # Group by userId -> batchId -> call
    grouped_data = {}
    
    for doc in results:
        # Convert ObjectIds to strings for grouping
        user_id_obj = doc.get("userId")
        batch_id_obj = doc.get("batchId")
        call_id_obj = doc.get("_id")
        
        user_id = str(user_id_obj) if user_id_obj else "Unknown"
        batch_id = str(batch_id_obj) if batch_id_obj else "Unknown"
        call_id = str(call_id_obj) if call_id_obj else "Unknown"
        
        phone_number = doc.get("phoneNumber", "")
        batch_name = doc.get("batchName", "Unknown Batch")
        
        crm_status = doc.get("crmSyncedStatus", "Unknown")
        # Try both possible error field names
        crm_error = doc.get("crmSyncError") or doc.get("crmSyncedError") or ""
        crm_sync_time = doc.get("crmSyncedTime")
        request_uuid = doc.get("requestUUID", "")
        call_status = doc.get("call_status", "")
        sid = doc.get("Sid", "")
        
        # Initialize user if not exists
        if user_id not in grouped_data:
            grouped_data[user_id] = {}
        
        # Initialize batch if not exists
        if batch_id not in grouped_data[user_id]:
            grouped_data[user_id][batch_id] = {
                "batchName": batch_name,
                "calls": []
            }
        
        # Add call data
        call_data = {
            "callId": call_id,
            "phoneNumber": phone_number,
            "crmSyncedStatus": crm_status,
            "crmSyncError": crm_error if str(crm_status).lower() == "error" else "",
            "crmSyncedTime": crm_sync_time,
            "requestUUID": request_uuid,
            "call_status": call_status,
            "Sid": sid
        }
        
        grouped_data[user_id][batch_id]["calls"].append(call_data)
    
    return grouped_data

