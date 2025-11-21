Automated Hawaii Legislature Transcriber

This tool monitors the Hawaii House of Representatives and State Senate YouTube channels. It checks for new videos, attempts to download existing captions, and falls back to WhisperX (AI) if no captions exist.

It is designed to run on a schedule (cron) and saves results to Google Cloud Storage.

> **⚠️ Important Safety Warning**
>
> DO NOT run `startup_script.sh` on your local computer. It is designed for Cloud VMs and contains commands to shut down the machine automatically.
>
> **ALWAYS use `run_local.py` for running the tool on your laptop or desktop.**

## Project Structure

*   `run_local.py`: **(USE THIS LOCALLY)** The universal helper script for Windows, Mac, and Linux. It handles virtual environments and dependencies automatically.
*   `main.py`: The core logic entry point.
*   `transcriber.py`: Handles AI transcription (WhisperX).
*   `captions.py`: Handles downloading YouTube captions.
*   `storage.py`: Manages file saving and Cloud Storage uploads.
*   `startup_script.sh`: **(CLOUD ONLY)** Automation script for Google Compute Engine.

## Local Setup & Usage

### 1. Prerequisites (Install these first)

#### A. Python 3.10+
*   **Windows/Mac/Linux**: Download from python.org.

#### B. FFmpeg (Required for audio processing)
*   **Windows**:
    *   Download from ffmpeg.org.
    *   Extract the folder and add the `bin` folder to your System PATH.
    *   *Alternative*: `choco install ffmpeg` (if using Chocolatey).
*   **Mac**:
    *   Open Terminal and run: `brew install ffmpeg`
*   **Linux (Ubuntu/Debian)**:
    *   Run: `sudo apt update && sudo apt install ffmpeg`

#### C. NVIDIA GPU (Optional but Recommended)
If you have an NVIDIA GPU, ensure your drivers and CUDA toolkit are installed. If you do not have a GPU, the script will run on the CPU (which is much slower).

### 2. Environment Setup

Create a file named `.env` in the project folder and add your Google Cloud details:

```dotenv
GOOGLE_APPLICATION_CREDENTIALS="path/to/your-key.json"
GCP_BUCKET_NAME="your-bucket-name"
TRANSCRIPT_OUTPUT_DIR="./transcripts"
AUDIO_DIR="./temp_audio"
```

### 3. Running the Tool

You do not need to manually install `requirements.txt`. The helper script does it for you.

#### Automated Channel Scan
Scans the configured YouTube channels for new content.
```bash
python run_local.py
```

#### Manual Video Test
Process a single video URL to verify everything works.
```bash
python run_local.py --manual "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

#### Force CPU Mode
If you have GPU driver issues or want to test on a non-GPU machine:
```bash
python run_local.py --cpu
```

## Output Format

The tool saves transcripts in a structured format compatible with REST APIs.

*   **Local Folder**: `./transcripts/{VIDEO_ID}/`
*   **Cloud Bucket**: `gs://your-bucket/{VIDEO_ID}/`

### Files Generated

*   `{VIDEO_ID}.txt`: The pure transcript text with timestamps.
*   `{VIDEO_ID}_meta.json`: JSON metadata (Title, Date, Description) for API consumption.
*   `{VIDEO_ID}_meta.txt`: Readable text metadata for quick checking.