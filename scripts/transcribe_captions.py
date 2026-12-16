import sys
import json

# Placeholder for offline faster-whisper and ASS generator
def transcribe(file_path):
    print(f"Transcribing {file_path}")
    # In a real scenario, this would invoke faster-whisper
    # and generate .ass subtitles
    pass

if __name__ == "__main__":
    # Graceful bootstrap prompt if missing dependencies
    try:
        import faster_whisper
    except ImportError:
        print("Error: faster-whisper not found. Run bootstrap.sh --media")
        sys.exit(1)
    
    if len(sys.argv) < 2:
        print("Usage: python transcribe_captions.py <file>")
        sys.exit(1)
    transcribe(sys.argv[1])
