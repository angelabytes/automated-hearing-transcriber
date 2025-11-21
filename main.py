import yt_dlp
from tqdm import tqdm
import config
import storage
import captions
import transcriber

def get_channel_videos(channel_url):
    print(f"Scanning channel: {channel_url}...")
    ydl_opts = {
        'extract_flat': True,
        'quiet': True,
        'playlistend': 10,
    }
    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            result = ydl.extract_info(channel_url, download=False)
            if 'entries' in result:
                for entry in result['entries']:
                    if entry and entry.get('id'):
                        videos.append(entry)
        except Exception as e:
            print(f"Error scanning channel {channel_url}: {e}")
    return videos

def main():
    processed_videos = storage.load_processed_log()
    
    # Load the WhisperX model once at the start
    model = transcriber.load_model()
    if not model:
        return
    
    for channel in config.CHANNELS:
        videos = get_channel_videos(channel)
        for video_info in videos:
            v_id = video_info['id']
            if v_id in processed_videos:
                continue
            
            print(f"\nProcessing New Video: {video_info.get('title')}")
            
            with tqdm(total=100, desc="Progress", unit="%") as progress_bar:
                # 1. Try existing captions
                success = captions.download_existing(video_info)
                
                if success:
                    progress_bar.update(100)
                    progress_bar.set_description("Captions Found")
                else:
                    # 2. Fallback to WhisperX
                    success = transcriber.generate_transcript(video_info, model, progress_bar)
                
                if success:
                    processed_videos.add(v_id)
                    storage.save_processed_log(processed_videos)
    
    print("Job finished. Cleaning up resources.")
    transcriber.cleanup_model(model)

if __name__ == "__main__":
    main()