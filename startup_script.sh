#!/bin/bash

# --- CONFIGURATION ---
# Replace with your actual bucket name
BUCKET_NAME="your-bucket-name-here"
ZONE="us-central1-a" 
# ---------------------

echo "--- STARTING AUTOMATED TRANSCRIPTION JOB ---"

# 1. Install System Dependencies
# Deep Learning Image usually has Python/CUDA, but needs ffmpeg
apt-get update
apt-get install -y ffmpeg

# 2. Setup Workspace
mkdir -p /app
cd /app

# 3. Download Code from Bucket
# We use a wildcard (*.py) to get main.py, config.py, storage.py, etc.
gsutil cp gs://$BUCKET_NAME/*.py .
gsutil cp gs://$BUCKET_NAME/requirements.txt .

# 4. Install Python Dependencies
# --no-cache-dir keeps the VM disk clean
pip install --no-cache-dir -r requirements.txt

# 5. Set Environment Variables
# These are exported so Python can read them via os.getenv
export GCP_BUCKET_NAME="$BUCKET_NAME"
export TRANSCRIPT_OUTPUT_DIR="/app/transcripts"
export AUDIO_DIR="/app/audio"
export WHISPER_MODEL_SIZE="medium"

# 6. Run the Application
echo "Running main.py..."
# Capture logs to a file for debugging
python3 main.py > /var/log/transcriber.log 2>&1

# 7. Upload Log to Bucket (Essential for debugging failures)
gsutil cp /var/log/transcriber.log gs://$BUCKET_NAME/logs/latest_run.log

echo "--- JOB COMPLETE. SHUTTING DOWN. ---"

# 8. SELF-DESTRUCT
# This stops the VM to prevent billing for idle time
gcloud compute instances stop $(hostname) --zone=$ZONE