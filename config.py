from dotenv import load_dotenv
import os

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB")

# Collections we actually use
AGENTS_COLLECTION = os.getenv("AGENTS_COLLECTION")
USERS_COLLECTION = os.getenv("USERS_COLLECTION")
ORG_COLLECTION = os.getenv("ORG_COLLECTION")
BATCH_COLLECTION = os.getenv("BATCH_COLLECTION", "batches")
CALL_COLLECTION = os.getenv("CALLS_COLLECTION", "calls")
PHONES_COLLECTION = os.getenv("PHONES_COLLECTION")
VOCALYST_COLLECTION = os.getenv("VOCALYST_COLLECTION")

# User ID to filter batches (required for CRM sync report)
USER_ID = os.getenv("USER_ID")

# Dashboard password key
DASHBOARD_PASSWORD_KEY = os.getenv("DASHBOARD_PASSWORD_KEY")

# Slack webhook URL for daily reports
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")

