"""
Local test script to verify CRM sync data fetching.
Run this to test the database connection and data retrieval before deploying.
"""
import sys
from datetime import date, datetime
from pytz import timezone
from db import init_connection, get_crm_sync_data
from config import MONGO_URI, MONGO_DB, BATCH_COLLECTION, CALL_COLLECTION, SLACK_WEBHOOK_URL, USER_ID

# IST timezone
IST = timezone('Asia/Kolkata')


def test_connection():
    """Test MongoDB connection."""
    print("=" * 60)
    print("Testing MongoDB Connection...")
    print("=" * 60)
    print(f"MONGO_URI: {MONGO_URI[:50]}..." if MONGO_URI and len(MONGO_URI) > 50 else f"MONGO_URI: {MONGO_URI}")
    print(f"MONGO_DB: {MONGO_DB}")
    print(f"BATCH_COLLECTION: {BATCH_COLLECTION}")
    print(f"CALL_COLLECTION: {CALL_COLLECTION}")
    print(f"USER_ID: {USER_ID if USER_ID else 'NOT SET (will fetch all users)'}")
    print()
    
    try:
        client = init_connection()
        # Test connection by listing databases
        db_list = client.list_database_names()
        print(f"✅ Connected successfully! Found {len(db_list)} databases")
        print(f"   Databases: {', '.join(db_list[:5])}{'...' if len(db_list) > 5 else ''}")
        
        # Test database access
        db = client[MONGO_DB]
        collections = db.list_collection_names()
        print(f"✅ Database '{MONGO_DB}' accessible! Found {len(collections)} collections")
        print(f"   Collections: {', '.join(collections[:10])}{'...' if len(collections) > 10 else ''}")
        
        client.close()
        return True
    except Exception as e:
        print(f"❌ Connection failed: {str(e)}")
        return False


def test_crm_sync_data(test_date=None):
    """Test CRM sync data fetching."""
    print("\n" + "=" * 60)
    print("Testing CRM Sync Data Fetching...")
    print("=" * 60)
    
    if test_date is None:
        test_date = date.today()
    
    print(f"Fetching data for date: {test_date}")
    print()
    
    try:
        client = init_connection()
        crm_data = get_crm_sync_data(_client=client, report_date=test_date)
        client.close()
        
        if not crm_data:
            print("⚠️  No data found for this date.")
            print("   This could mean:")
            print("   - No calls were synced on this date")
            print("   - crmSyncedTime field is missing or null")
            print("   - Date format mismatch")
            return False
        
        # Print summary
        total_users = len(crm_data)
        total_batches = sum(len(batches) for batches in crm_data.values())
        total_calls = sum(
            len(batch_info.get("calls", []))
            for batches in crm_data.values()
            for batch_info in batches.values()
        )
        
        print(f"✅ Data fetched successfully!")
        print(f"   Total Users: {total_users}")
        print(f"   Total Batches: {total_batches}")
        print(f"   Total Calls: {total_calls}")
        print()
        
        # Print detailed breakdown
        print("Detailed Breakdown:")
        print("-" * 60)
        for user_id, batches in list(crm_data.items())[:5]:  # Show first 5 users
            print(f"\nUser ID: {user_id}")
            for batch_id, batch_info in list(batches.items())[:3]:  # Show first 3 batches per user
                batch_name = batch_info.get("batchName", "Unknown")
                calls = batch_info.get("calls", [])
                print(f"  └─ Batch: {batch_name} ({len(calls)} calls)")
                print(f"      Batch ID: {batch_id}")
                
                # Count success/error
                success_count = sum(1 for call in calls if str(call.get("crmSyncedStatus", "")).lower() == "success")
                error_count = sum(1 for call in calls if str(call.get("crmSyncedStatus", "")).lower() == "error")
                unknown_count = len(calls) - success_count - error_count
                
                print(f"      ✅ Success: {success_count}, ❌ Errors: {error_count}" + (f", ⚠️  Unknown: {unknown_count}" if unknown_count > 0 else ""))
                
                # Show ALL error calls (not just first 3)
                if error_count > 0:
                    error_calls = [c for c in calls if str(c.get("crmSyncedStatus", "")).lower() == "error"]
                    print(f"      Error Details ({len(error_calls)} total):")
                    for err_call in error_calls:
                        phone = err_call.get("phoneNumber", "")
                        error = err_call.get("crmSyncError", "No error message")
                        call_id = err_call.get("callId", "")
                        request_uuid = err_call.get("requestUUID", "")
                        crm_sync_time = err_call.get("crmSyncedTime", "")
                        
                        print(f"        ⚠️  Phone: {phone}")
                        print(f"           CallID: {call_id}")
                        print(f"           RequestUUID: {request_uuid}")
                        if crm_sync_time:
                            print(f"           Sync Time: {crm_sync_time}")
                        print(f"           Error: {error[:150]}{'...' if len(error) > 150 else ''}")
                        print()
        
        if total_users > 5:
            print(f"\n... and {total_users - 5} more users")
        
        return True
        
    except Exception as e:
        print(f"❌ Data fetching failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_slack_config():
    """Test Slack webhook configuration."""
    print("\n" + "=" * 60)
    print("Testing Slack Configuration...")
    print("=" * 60)
    
    if SLACK_WEBHOOK_URL:
        print(f"✅ SLACK_WEBHOOK_URL is configured")
        print(f"   URL: {SLACK_WEBHOOK_URL[:50]}...")
    else:
        print("⚠️  SLACK_WEBHOOK_URL is not configured")
        print("   Reports will not be sent to Slack")
    
    print()


def main():
    """Main test function."""
    print("\n" + "=" * 60)
    print("Cars24 CRM Sync Report - Local Test")
    print("=" * 60)
    print(f"Current time (IST): {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print()
    
    # Test 1: Connection
    if not test_connection():
        print("\n❌ Connection test failed. Please check your MongoDB configuration.")
        sys.exit(1)
    
    # Test 2: Slack config
    test_slack_config()
    
    # Test 3: Data fetching
    print("\n" + "=" * 60)
    print("Choose test date:")
    print("1. Today's date")
    print("2. Yesterday's date")
    print("3. Custom date (YYYY-MM-DD)")
    print("=" * 60)
    
    choice = input("Enter choice (1/2/3): ").strip()
    
    if choice == "1":
        test_date = date.today()
    elif choice == "2":
        from datetime import timedelta
        test_date = date.today() - timedelta(days=1)
    elif choice == "3":
        date_str = input("Enter date (YYYY-MM-DD): ").strip()
        try:
            test_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            print("Invalid date format. Using today's date.")
            test_date = date.today()
    else:
        print("Invalid choice. Using today's date.")
        test_date = date.today()
    
    if not test_crm_sync_data(test_date):
        print("\n⚠️  No data found. This might be normal if:")
        print("   - No calls were synced on the selected date")
        print("   - The date is in the future")
        print("   - crmSyncedTime field is not set for calls")
    
    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)
    print("\nTo test the full report generation, run:")
    print("  python -c \"from slack_report import generate_crm_sync_report; import json; print(json.dumps(generate_crm_sync_report(), indent=2))\"")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

