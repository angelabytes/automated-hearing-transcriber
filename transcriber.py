import os
import gc
import torch
import whisperx
import yt_dlp
import config
import storage

def load_model():
    """Loads WhisperX model with automatic fallback if VRAM is exceeded."""
    models_to_try = [config.WHISPER_MODEL_SIZE]
    if config.MODEL_FALLBACKS:
        models_to_try.extend(config.MODEL_FALLBACKS)
    
    models_to_try = list(dict.fromkeys(models_to_try))

    for model_name in models_to_try:
        print(f"Attempting to load WhisperX model '{model_name}' onto {config.DEVICE}...")
        try:
            model = whisperx.load_model(model_name, config.DEVICE, compute_type=config.COMPUTE_TYPE)
            print(f" -> Success: Model '{model_name}' loaded.")
            return model
        except Exception as e:
            print(f" -> Failed to load '{model_name}'. Error: {e}")
            print(" -> Cleaning up memory and trying next fallback...")
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    
    print("Critical Error: All model sizes failed to load.")
    return None

def cleanup_model(model):
    if model:
        del model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

def format_seconds(seconds):
    """Converts seconds to HH:MM:SS format."""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

def generate_transcript(video_info, model, progress_bar):
    video_id = video_info['id']
    video_title = video_info.get('title', 'Unknown')
    video_url = video_info.get('webpage_url', f"https://www.youtube.com/watch?v={video_id}")
    
    print(f" -> No captions found. Starting WhisperX AI transcription for: {video_title}")
    
    if not os.path.exists(config.AUDIO_DIR):
        os.makedirs(config.AUDIO_DIR)
        
    audio_path = os.path.join(config.AUDIO_DIR, f"{video_id}.wav")
    
    # Download Audio
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(config.AUDIO_DIR, f"{video_id}.%(ext)s"),
        'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'wav', 'preferredquality': '192'}],
        'quiet': True
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])

    if not os.path.exists(audio_path):
        return False

    try:
        progress_bar.set_description("Transcribing")
        audio = whisperx.load_audio(audio_path)
        result = model.transcribe(audio, batch_size=config.BATCH_SIZE, task="transcribe")
        
        progress_bar.set_description("Aligning")
        progress_bar.update(int(progress_bar.total * 0.5) - progress_bar.n)

        detected_lang = result["language"]
        print(f" -> Detected language: {detected_lang}")

        try:
            model_a, metadata = whisperx.load_align_model(language_code=detected_lang, device=config.DEVICE)
            result = whisperx.align(result["segments"], model_a, metadata, audio, config.DEVICE, return_char_alignments=False)
            del model_a
        except Exception as e:
            print(f" -> Alignment skipped: {e}")

        progress_bar.update(progress_bar.total - progress_bar.n)

        # Build transcript with timestamps [HH:MM:SS] Text
        transcript_lines = []
        for seg in result["segments"]:
            start_time = format_seconds(seg['start'])
            text = seg['text'].strip()
            transcript_lines.append(f"[{start_time}] {text}")

        storage.save_results(video_info, "\n".join(transcript_lines), video_id)
        
        return True
    except Exception as e:
        print(f" -> WhisperX Error: {e}")
        return False
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)