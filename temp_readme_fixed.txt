# Cars24 CRM Sync Report

Daily CRM sync status report that sends notifications to Slack at 2:00 PM IST.

## Overview

This project generates and sends daily reports about CRM sync status for calls. The report includes:
- Total calls synced
- Success and error counts
- Detailed error information with request UUIDs
- Breakdown by user and batch

## Setup

### Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file with the following variables:
```
MONGO_URI="mongodb+srv://kvkvraj83:velamagbot5@cluster0.iszx2ts.mongodb.net"
MONGO_DB="nexus_dev"
BATCH_COLLECTION="batches"
CALLS_COLLECTION="calls"
USER_ID="your_user_id_here"
SLACK_WEBHOOK_URL="your_slack_webhook_url"
```

**Note:** `USER_ID` is required. The report will only include batches belonging to this userId. If not set, it will fetch data for all users.

### Test Locally First

Before deploying, test the data fetching locally:

```bash
python test_local.py
```

This will:
- Test MongoDB connection
- Verify data fetching for a specific date
- Show sample data structure
- Check Slack configuration

### Manual Run
```bash
python crm_sync_report_cron.py
```

## Deployment to Kubernetes

### Automatic Deployment (Recommended)

The project includes a GitHub Actions workflow that automatically builds and deploys when you push to the `main` branch.

**Setup:**
1. Configure GitHub secrets:
   - `GCP_WORKLOAD_IDENTITY_PROVIDER`
   - `GCP_SERVICE_ACCOUNT`
   - `MONGO_URI`
   - `MONGO_DB`
   - `BATCH_COLLECTION`
   - `CALLS_COLLECTION`
   - `SLACK_WEBHOOK_URL`

2. Push to `main` branch - deployment happens automatically!

### Manual Deployment

1. **Build and push Docker image:**
   ```powershell
   # Windows
   .\build_and_push.ps1
   
   # Linux/Mac
   ./build_and_push.sh
   ```

2. **Create Kubernetes secret:**
   ```bash
   kubectl create secret generic cars24-secrets \
     --from-env-file=.env \
     --namespace=default
   ```

3. **Deploy CronJob:**
   ```bash
   kubectl apply -f k8s/crm_sync_cronjob.yaml
   ```

### Verify Deployment
```bash
# Check CronJob status
kubectl get cronjob cars24-crm-sync-report-cron

# View recent jobs
kubectl get jobs | grep cars24-crm-sync

# Check logs
kubectl logs -l app=cars24-crm-sync-report-cron --tail=50
```

**See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions.**

#### Local Cron (Linux/Mac)
```bash
# Add to crontab
0 14 * * * /path/to/python /path/to/crm_sync_report_cron.py
```

#### Windows Task Scheduler
Create a scheduled task to run `crm_sync_report_cron.py` at 2:00 PM daily.

## Report Structure

The report groups data by:
- **UserId** GÂ∆ **Batch** GÂ∆ **Calls**

For each call, it tracks:
- `crmSyncedStatus`: "Success" or "Error"
- `crmSyncError`: Error message (if status is Error)
- `requestUUID`: Request UUID for tracking
- `crmSyncedTime`: Timestamp of sync

## Files

### Core Application
- `config.py`: Configuration and environment variables
- `db.py`: Database connection and CRM sync data fetching
- `slack_report.py`: Report generation and Slack formatting
- `crm_sync_report_cron.py`: Cron job script
- `test_local.py`: Local testing script to verify data fetching
- `requirements.txt`: Python dependencies

### Docker & Deployment
- `docker/Dockerfile`: Docker image definition
- `build_and_push.ps1`: PowerShell script to build and push Docker image (Windows)
- `build_and_push.sh`: Bash script to build and push Docker image (Linux/Mac)
- `k8s/crm_sync_cronjob.yaml`: Kubernetes CronJob manifest
- `DEPLOYMENT.md`: Detailed deployment instructions

