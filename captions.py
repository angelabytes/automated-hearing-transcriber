import os
import yt_dlp
import config
import storage

def download_existing(video_info):
    """Attempts to download official YouTube captions, convert to readable text, and delete srt."""
    video_id = video_info['id']    
    video_url = video_info.get('webpage_url', f"https://www.youtube.com/watch?v={video_id}")
    print(f"Checking for YouTube captions for {video_id}...")
    
    # 1. Define the specific folder for this video
    video_folder = os.path.join(config.OUTPUT_DIR, video_id)
    if not os.path.exists(video_folder):
        os.makedirs(video_folder)
    
    # 2. Set output template to save INSIDE the video folder
    output_template = os.path.join(video_folder, f"{video_id}.%(ext)s")
    
    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitlesformat': 'srt',
        'subtitleslangs': ['en.*'], 
        'outtmpl': output_template,
        'quiet': True
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            ydl.extract_info(video_url, download=True)
            
            # 3. Find the file INSIDE the video folder
            found_srt = None
            # Check if folder exists before listing (it should, but good safety)
            if os.path.exists(video_folder):
                for f in os.listdir(video_folder):
                    if f.startswith(video_id) and f.endswith('.srt'):
                        found_srt = os.path.join(video_folder, f)
                        break
            
            if found_srt and os.path.exists(found_srt):
                print(f" -> Found captions: {os.path.basename(found_srt)}")
                
                # Convert to Readable Text with Timestamps
                readable_text = storage.convert_srt_to_readable(found_srt)
                
                storage.save_results(video_info, readable_text, video_id)
                
                # Delete the temp SRT
                try:
                    os.remove(found_srt)
                except OSError:
                    pass
                
                return True
            else:
                print(" -> No caption file found after download attempt.")
                
        except Exception as e:
            print(f" -> yt-dlp check failed: {e}")
            
    return False