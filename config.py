import os
import torch
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Command-line arguments
parser = argparse.ArgumentParser(description='Transcribe YouTube channels.')
parser.add_argument('--cpu', action='store_true', help='Force CPU execution.')
args, _ = parser.parse_known_args()

FORCE_CPU = args.cpu

# Paths & Settings
CHANNELS = [
    "https://www.youtube.com/@hawaiihouseofrepresentatives",
    "https://www.youtube.com/@hawaiisenate"
]

GCP_BUCKET_NAME = os.getenv("GCP_BUCKET_NAME")
OUTPUT_DIR = os.getenv("TRANSCRIPT_OUTPUT_DIR", "/tmp/transcripts")
AUDIO_DIR = os.getenv("AUDIO_DIR", "/tmp/audio")
LOG_FILE = "processed_log.json"

# Whisper Settings
# Default to 'large-v2' for best accuracy (T4 GPU handles this easily)
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "large-v2")

# If the main model crashes (Out of Memory), try these in order
MODEL_FALLBACKS = ["medium", "base"]

DEVICE = "cpu" if FORCE_CPU else ("cuda" if torch.cuda.is_available() else "cpu")
BATCH_SIZE = 16
COMPUTE_TYPE = "float16" if DEVICE == "cuda" else "int8"

if FORCE_CPU:
    print(" -> Config: Running on CPU (forced).")