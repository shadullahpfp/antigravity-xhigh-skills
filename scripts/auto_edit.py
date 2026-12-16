import subprocess
import sys

def auto_edit(input_file, output_file):
    # EBU R128 -14 LUFS, libx264 crf 17, AAC 192k +faststart
    cmd = [
        'ffmpeg', '-i', input_file,
        '-vf', 'loudnorm=I=-14',
        '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart',
        output_file
    ]
    subprocess.run(cmd)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python auto_edit.py <input> <output>")
        sys.exit(1)
    auto_edit(sys.argv[1], sys.argv[2])
