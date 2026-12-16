import subprocess
import sys

def make_qa_sheet(input_file, output_sheet):
    # Contact sheet: 4x3 images
    # Run volumedetect
    cmd_vol = [
        'ffmpeg', '-i', input_file,
        '-af', 'volumedetect', '-f', 'null', '-'
    ]
    subprocess.run(cmd_vol, stderr=subprocess.PIPE)
    
    # Generate 4x3 thumbnail
    cmd_sheet = [
        'ffmpeg', '-i', input_file,
        '-vf', 'fps=1/5,scale=320:240,tile=2x2',
        '-frames:v', '1', output_sheet
    ]
    subprocess.run(cmd_sheet)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python make_qa_sheet.py <input> <output_png>")
        sys.exit(1)
    make_qa_sheet(sys.argv[1], sys.argv[2])
