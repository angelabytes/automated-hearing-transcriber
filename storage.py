import os
import json
import re
from google.cloud import storage
import config

# Initialize GCP Client
try:
    storage_client = storage.Client()
    bucket = storage_client.bucket(config.GCP_BUCKET_NAME) if config.GCP_BUCKET_NAME else None
    if bucket:
        print(f" -> Connected to GCP Bucket: {config.GCP_BUCKET_NAME}")
except Exception as e:
    print(f" -> Warning: Could not connect to GCP. Check credentials. Error: {e}")
    bucket = None

def load_processed_log():
    """Loads the log from GCS Bucket."""
    processed_ids = set()
    
    if bucket:
        blob = bucket.blob(config.LOG_FILE)
        if blob.exists():
            try:
                content = blob.download_as_text()
                processed_ids = set(json.loads(content))
                print(f" -> Loaded {len(processed_ids)} processed videos from GCS.")
            except Exception as e:
                print(f" -> Error loading log from GCS: {e}")
    elif os.path.exists(config.LOG_FILE):
        with open(config.LOG_FILE, 'r') as f:
            processed_ids = set(json.load(f))
            
    return processed_ids

def save_processed_log(processed_ids):
    """Saves the log to GCS Bucket."""
    log_list = list(processed_ids)
    
    if bucket:
        try:
            blob = bucket.blob(config.LOG_FILE)
            blob.upload_from_string(json.dumps(log_list, indent=4))
        except Exception as e:
            print(f" -> Error saving log to GCS: {e}")
    
    try:
        with open(config.LOG_FILE, 'w') as f:
            json.dump(log_list, f, indent=4)
    except:
        pass

def upload_file(local_path, destination_blob_name):
    if not bucket:
        return
    try:
        blob = bucket.blob(destination_blob_name)
        blob.upload_from_filename(local_path)
        print(f" -> Uploaded to GCP: gs://{config.GCP_BUCKET_NAME}/{destination_blob_name}")
    except Exception as e:
        print(f" -> Error uploading to GCP: {e}")

def save_results(video_info, transcript_text, video_id):
    """Saves results in a folder structure: {video_id}/{video_id}.txt"""
    
    # 1. Create a folder for this video ID
    video_folder = os.path.join(config.OUTPUT_DIR, video_id)
    if not os.path.exists(video_folder):
        os.makedirs(video_folder)
    
    # 2. Save Transcript (Pure Text with Timestamps)
    txt_filename = f"{video_id}.txt"
    txt_local_path = os.path.join(video_folder, txt_filename)
    
    with open(txt_local_path, 'w', encoding='utf-8') as f:
        f.write(transcript_text)
    
    # 3. Save Metadata (JSON for API)
    meta_json_filename = f"{video_id}_meta.json"
    meta_json_path = os.path.join(video_folder, meta_json_filename)
    
    # 4. Save Metadata (TXT for Humans/Testing)
    meta_txt_filename = f"{video_id}_meta.txt"
    meta_txt_path = os.path.join(video_folder, meta_txt_filename)
    
    upload_date = video_info.get('upload_date', 'Unknown')
    if len(upload_date) == 8:
        upload_date = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"

    # Prepare Data
    metadata = {
        "id": video_id,
        "title": video_info.get('title', 'Unknown'),
        "url": video_info.get('webpage_url', video_info.get('url', 'Unknown')),
        "upload_date": upload_date,
        "channel": video_info.get('channel', 'Unknown'),
        "description": video_info.get('description', 'No description available.'),
        "duration": video_info.get('duration', 0)
    }

    # Write JSON
    with open(meta_json_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=4)

    # Write TXT
    with open(meta_txt_path, 'w', encoding='utf-8') as f:
        f.write(f"Title: {metadata['title']}\n")
        f.write(f"Date: {metadata['upload_date']}\n")
        f.write(f"URL: {metadata['url']}\n")
        f.write(f"Channel: {metadata['channel']}\n")
        f.write("-" * 20 + "\n")
        f.write(f"Description:\n{metadata['description']}\n")
    
    print(f" -> Saved results in folder: {video_folder}")
    
    # Upload Files
    upload_file(txt_local_path, f"{video_id}/{txt_filename}")
    upload_file(meta_json_path, f"{video_id}/{meta_json_filename}")
    upload_file(meta_txt_path, f"{video_id}/{meta_txt_filename}")

def convert_srt_to_readable(srt_path):
    """Reads an SRT and returns text with timestamps: [HH:MM:SS] Text"""
    readable_lines = []
    try:
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Robust Regex to find timestamps and text blocks
        # Handles various SRT newline formats
        pattern = r'\d+\s+(\d{2}:\d{2}:\d{2}[,.]\d{3}) --> \d{2}:\d{2}:\d{2}[,.]\d{3}\s+(.*?)(?=\n\s*\d+\s+\d{2}:\d{2}:\d{2}|$)'
        matches = re.findall(pattern, content, re.DOTALL)
        
        for start_time, text in matches:
            # Clean up the text: remove newlines within the caption block
            clean_text = text.replace('\n', ' ').replace('\r', '').strip()
            # Fix timestamp format (replace comma with colon or keep as is)
            start_time = start_time.replace(',', '.')
            # Keep roughly HH:MM:SS or HH:MM:SS.mmm depending on preference
            # Here we strip milliseconds for readability if desired, or keep them
            # Let's keep it as is for precision
            
            if clean_text:
                readable_lines.append(f"[{start_time}] {clean_text}")
                
        return "\n".join(readable_lines)
    except Exception as e:
        return f"[Error parsing SRT: {e}]"