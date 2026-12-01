#!/usr/bin/env bash
# Cleanup script for Azure & Cloud Run resources
set -e

echo "Cleaning up Cloud Resources to avoid unintended charges..."

RESOURCE_GROUP=${1:-"rg-hr-assistant-free"}
if command -v az &> /dev/null; then
    echo "Deleting Azure Resource Group: $RESOURCE_GROUP"
    az group delete --name "$RESOURCE_GROUP" --yes --no-wait || true
fi

if command -v gcloud &> /dev/null; then
    echo "Deleting Cloud Run service..."
    gcloud run services delete hr-policy-assistant --region us-central1 --quiet || true
fi

echo "Resource cleanup triggered successfully!"

