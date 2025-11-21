# Deployment Guide: Google Compute Engine (GCE) VM

This architecture uses a GPU-enabled Virtual Machine that wakes up, runs your script, and automatically shuts down to save costs.

> **🚨 CRITICAL WARNING**
>
> **DO NOT RUN `startup_script.sh` ON YOUR LOCAL COMPUTER.**
>
> This script is designed for "Ephemeral VMs." The last line of the script executes a command to power off the machine. If you run this locally, it may attempt to shut down your laptop or server.

## 1. Prepare Your GCS Bucket

Since the VM starts from scratch every time it boots, your code must live in your Google Cloud Storage bucket.

1.  **Update Code**: Make sure your local `.py` files are ready and tested.
2.  **Upload Everything**: Run the following commands in your project folder to upload all Python files and dependencies to your bucket.

    ```bash
    # Replace YOUR_BUCKET_NAME with your actual bucket name
    gsutil cp *.py gs://YOUR_BUCKET_NAME/
    gsutil cp requirements.txt gs://YOUR_BUCKET_NAME/
    ```

## 2. Create the GCE Virtual Machine

We use the "Deep Learning Image" because it comes with NVIDIA drivers pre-installed, which saves a significant amount of setup time.

Run this one-time setup command to create the instance.

```bash
gcloud compute instances create hawaii-transcriber-vm \
    --project=YOUR_PROJECT_ID \
    --zone=us-central1-a \
    --machine-type=n1-standard-4 \
    --accelerator="type=nvidia-tesla-t4,count=1" \
    --image-family=pytorch-latest-gpu \
    --image-project=deeplearning-platform-release \
    --maintenance-policy=TERMINATE \
    --scopes=https://www.googleapis.com/auth/cloud-platform \
    --metadata-from-file=startup-script=startup_script.sh \
    --boot-disk-size=100GB
```

### Command Breakdown:
*   `--metadata-from-file`: This injects your `startup_script.sh` into the VM. Ensure that file is in your current folder when running this command.
*   `--scopes`: Grants the VM full permission to access other Google Cloud services, which it needs to read/write to Storage and stop itself.
*   `--maintenance-policy=TERMINATE`: If the host hardware has an issue, the VM will be terminated instead of migrated.

> **Note**: The VM will start immediately upon creation, run the script, and then stop itself. Check the logs in your GCS bucket after about 10-15 minutes to verify that the first run was successful.

## 3. Schedule the Daily Wake-Up

We use Cloud Scheduler to "poke" the VM and turn it on automatically.

1.  Go to **Cloud Scheduler** in the Google Cloud Console.
2.  Click **Create Job** and configure it as follows:
    *   **Frequency**: `0 2 * * *` (This is a cron string for "Daily at 2 AM").
    *   **Target Type**: `HTTP`.
    *   **URL**:
        ```
        https://compute.googleapis.com/compute/v1/projects/YOUR_PROJECT_ID/zones/us-central1-a/instances/hawaii-transcriber-vm/start
        ```
    *   **HTTP Method**: `POST`.
    *   **Auth Header**: Select `Add OIDC Token`.
    *   **Service Account**: Select the **Compute Engine default service account**.

## 4. How to Update Your Code

Because the `startup_script.sh` downloads all `*.py` files from the bucket every time it boots, updating your application is simple.

1.  Edit your code locally and test your changes.
2.  Run the `gsutil` command again to upload the new versions of your files:
    ```bash
    gsutil cp *.py gs://YOUR_BUCKET_NAME/
    ```
3.  Done! The next time the VM wakes up, it will pull the new code automatically.