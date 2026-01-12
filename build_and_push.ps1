# Build and push Docker image for Cars24 CRM Sync Report
# Usage: .\build_and_push.ps1 [tag]

param(
    [string]$Tag = "latest"
)

# Configuration
$PROJECT_ID = "avid-airway-434415-n6"
$REGION = "asia-south1"
$REPOSITORY = "weya-main"
$IMAGE_NAME = "cars24-crm-sync"

$FULL_IMAGE_NAME = "${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:${Tag}"

Write-Host "Building Docker image: $FULL_IMAGE_NAME" -ForegroundColor Green

# Build the image
docker build -t $FULL_IMAGE_NAME -f docker/Dockerfile .

if ($LASTEXITCODE -eq 0) {
    Write-Host "Image built successfully!" -ForegroundColor Green
    
    $push = Read-Host "Do you want to push the image to GCR? (y/n)"
    if ($push -eq "y" -or $push -eq "Y") {
        Write-Host "Pushing image to GCR..." -ForegroundColor Yellow
        docker push $FULL_IMAGE_NAME
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Image pushed successfully!" -ForegroundColor Green
            Write-Host "Update the image in k8s/crm_sync_cronjob.yaml to: $FULL_IMAGE_NAME" -ForegroundColor Cyan
        } else {
            Write-Host "Failed to push image" -ForegroundColor Red
        }
    } else {
        Write-Host "Image built but not pushed. To push manually:" -ForegroundColor Yellow
        Write-Host "docker push $FULL_IMAGE_NAME" -ForegroundColor Cyan
    }
} else {
    Write-Host "Failed to build image" -ForegroundColor Red
    exit 1
}

