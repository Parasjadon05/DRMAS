#!/bin/bash
# Deployment script for DRMAS to Google Cloud Run

set -e

# Add gcloud to PATH if installed via Homebrew
export PATH="/opt/homebrew/share/google-cloud-sdk/bin:$PATH"

echo "============================================================"
echo "DRMAS Deployment to Google Cloud Run"
echo "============================================================"
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "❌ Google Cloud SDK not found!"
    echo ""
    echo "Please install it first:"
    echo "  macOS: brew install google-cloud-sdk"
    echo "  Or visit: https://cloud.google.com/sdk/docs/install"
    echo ""
    exit 1
fi

echo "✅ Google Cloud SDK found"
echo ""

# Check if authenticated
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    echo "⚠️  Not authenticated. Please run:"
    echo "   gcloud auth login"
    echo ""
    exit 1
fi

echo "✅ Authenticated"
echo ""

# Get project ID
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
if [ -z "$PROJECT_ID" ]; then
    echo "⚠️  No project set. Please set it:"
    echo "   gcloud config set project YOUR_PROJECT_ID"
    echo ""
    exit 1
fi

echo "✅ Project: $PROJECT_ID"
echo ""

# Enable required APIs
echo "Enabling required APIs..."
gcloud services enable run.googleapis.com --quiet || true
gcloud services enable cloudbuild.googleapis.com --quiet || true
echo "✅ APIs enabled"
echo ""

# Build and deploy
echo "Building and deploying to Cloud Run..."
echo ""

gcloud run deploy drmas \
  --source . \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 0

echo ""
echo "============================================================"
echo "✅ Deployment Complete!"
echo "============================================================"
echo ""
echo "⚠️  Don't forget to set environment variables:"
echo "   gcloud run services update drmas \\"
echo "     --update-env-vars MONGODB_URI=your_uri,TOMTOM_API_KEY=your_key"
echo ""
echo "Get your service URL:"
echo "   gcloud run services describe drmas --region us-central1 --format 'value(status.url)'"
echo ""

