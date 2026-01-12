#!/bin/bash

# Build and push Docker image for Cars24 CRM Sync Report
# Usage: ./build_and_push.sh [tag]

set -e

# Configuration
PROJECT_ID="avid-airway-434415-n6"
REGION="asia-south1"
REPOSITORY="weya-main"
IMAGE_NAME="cars24-crm-sync"
TAG="${1:-latest}"

FULL_IMAGE_NAME="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:${TAG}"

echo "Building Docker image: ${FULL_IMAGE_NAME}"

# Build the image
docker build -t ${FULL_IMAGE_NAME} -f docker/Dockerfile .

echo "Image built successfully!"

# Ask if user wants to push
read -p "Do you want to push the image to GCR? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    echo "Pushing image to GCR..."
    docker push ${FULL_IMAGE_NAME}
    echo "Image pushed successfully!"
    echo "Update the image in k8s/crm_sync_cronjob.yaml to: ${FULL_IMAGE_NAME}"
else
    echo "Image built but not pushed. To push manually:"
    echo "docker push ${FULL_IMAGE_NAME}"
fi

