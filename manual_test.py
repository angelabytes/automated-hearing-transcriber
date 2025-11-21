import argparse
import sys
import yt_dlp
from tqdm import tqdm
import config
import storage
import captions
import transcriber

def get_single_video_info(url):
    print(f"--- Fetching metadata for: {url} ---")
    ydl_opts = {
        'quiet': True,
        'extract_flat': False,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            return ydl.extract_info(url, download=False)
        except Exception as e:
            print(f"Error fetching video info: {e}")
            return None

def main():
    parser = argparse.ArgumentParser(description="Manual Video Tester")
    parser.add_argument("url", nargs="?", help="YouTube Video URL")
    parser.add_argument("--mode", choices=["auto", "captions", "whisper"], default="auto", 
                        help="Force a specific processing mode")
    parser.add_argument('--cpu', action='store_true', help='Force CPU execution.')
    
    args = parser.parse_args()

    # Handle URL input (Argument vs Interactive)
    url = args.url
    if not url:
        print("\nMANUAL TEST MODE")
        print("----------------")
        try:
            # Prompt user if no URL was provided in command line
            url = input("Paste a YouTube URL: ").strip()
        except KeyboardInterrupt:
            print("\nExiting.")
            return

    if not url:
        print("No URL provided. Exiting.")
        return

    # Fetch Info
    video_info = get_single_video_info(url)
    if not video_info:
        return

    v_title = video_info.get('title', 'Unknown')
    v_id = video_info.get('id', 'Unknown')
    print(f"Found: {v_title} [{v_id}]")
    
    # --- CAPTIONS MODE ---
    if args.mode == "captions":
        print("\n[Testing Captions Only]")
        success = captions.download_existing(video_info)
        print(f"Result: {'Success (Saved)' if success else 'Failed (No captions found)'}")

    # --- WHISPER MODE ---
    elif args.mode == "whisper":
        print("\n[Testing Whisper Only]")
        model = transcriber.load_model()
        if model:
            with tqdm(total=100, desc="Whisper Progress") as pbar:
                success = transcriber.generate_transcript(video_info, model, pbar)
            print(f"Result: {'Success (Saved)' if success else 'Failed'}")
            transcriber.cleanup_model(model)

    # --- AUTO MODE ---
    else:
        print("\n[Testing Auto Mode]")
        # 1. Try Captions
        success = captions.download_existing(video_info)
        if success:
            print("-> Captions downloaded successfully.")
        else:
            print("-> No captions found. Falling back to Whisper...")
            # 2. Try Whisper
            model = transcriber.load_model()
            if model:
                with tqdm(total=100, desc="Whisper Progress") as pbar:
                    success = transcriber.generate_transcript(video_info, model, pbar)
                print(f"Result: {'Whisper Success' if success else 'Whisper Failed'}")
                transcriber.cleanup_model(model)

if __name__ == "__main__":
    main()