"""
Simple test script to verify CRM sync resync functionality.
Just runs normally - if there are failed calls, it will resync them.
"""
import sys
from datetime import datetime
from pytz import timezone
from resync import resync_failed_calls

# IST timezone
IST = timezone('Asia/Kolkata')


def main():
    """Main test function - runs resync normally."""
    print("\n" + "=" * 60)
    print("Cars24 CRM Sync Resync - Test")
    print("=" * 60)
    
    current_time = datetime.now(IST)
    print(f"Current time (IST): {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print()
    
    # Check time window
    current_hour = current_time.hour
    if not (2 <= current_hour < 14):
        print("⚠️  Outside resync window (2:00 AM - 2:00 PM IST)")
        print("   Resync will be skipped. Testing anyway...")
        print()
    
    try:
        # Run resync normally
        result = resync_failed_calls()
        
        print("\n" + "=" * 60)
        print("Test Complete!")
        print("=" * 60)
        
        if result["total"] == 0:
            print("✅ No failed calls found - nothing to resync")
        elif result["failed"] == 0:
            print(f"✅ All {result['success']} calls resynced successfully")
        else:
            print(f"⚠️  {result['failed']} out of {result['total']} resyncs failed")
        
        sys.exit(0)
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(0)
