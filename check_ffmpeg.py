import imageio_ffmpeg as iff
import subprocess
import os

try:
    ffmpeg_exe = iff.get_ffmpeg_exe()
    print(f"FFmpeg path from imageio: {ffmpeg_exe}")
    
    if os.path.exists(ffmpeg_exe):
        print("FFmpeg executable exists.")
        result = subprocess.run([ffmpeg_exe, "-version"], capture_output=True, text=True)
        print(f"FFmpeg version output:\n{result.stdout[:100]}...")
    else:
        print("FFmpeg executable NOT found at path.")
        
except Exception as e:
    print(f"Error checking ffmpeg: {e}")
